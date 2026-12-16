#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verification harness for the local AI模型渲染 replica."""
from __future__ import annotations

import json, pathlib, time, urllib.request, urllib.error
from PIL import Image, ImageDraw

BASE = 'http://127.0.0.1:8766'
ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / 'verification'
OUT.mkdir(exist_ok=True)
SAMPLE = OUT / 'verify_base.png'
if not SAMPLE.exists():
    im = Image.new('RGB', (900, 700), '#d8e2ec')
    d = ImageDraw.Draw(im)
    d.rectangle((100, 100, 800, 600), fill='#aab9c7', outline='#334155', width=8)
    d.polygon([(100, 300), (360, 100), (800, 300)], fill='#8296a9')
    d.text((300, 640), 'LOCAL REPLICA TEST', fill='#1e293b')
    im.save(SAMPLE)


def req(path, method='GET', body=None, headers=None):
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode('utf-8')
    h = headers or {}
    if body is not None and not isinstance(body, bytes):
        h['Content-Type'] = 'application/json'
    r = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.loads(resp.read().decode('utf-8'))


def upload(path: pathlib.Path):
    boundary = '----airenderlocalboundary'
    name = path.name
    raw = path.read_bytes()
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
        f'Content-Type: image/png\r\n\r\n'
    ).encode() + raw + f'\r\n--{boundary}--\r\n'.encode()
    return req('/api/upload', 'POST', body, {'Content-Type': f'multipart/form-data; boundary={boundary}'})


def main():
    report = {'checks': [], 'ok': True}
    def check(name, cond, detail=''):
        report['checks'].append({'name': name, 'ok': bool(cond), 'detail': detail})
        if not cond: report['ok'] = False
        print(('PASS' if cond else 'FAIL'), name, detail)

    req('/api/reset', 'POST', {})
    health = req('/api/health')
    check('health_unlimited', health.get('ok') and health.get('unlimited') is True, json.dumps(health, ensure_ascii=False))
    cfg = req('/api/config')
    check('config_scenes_4', len(cfg['scenes']) == 4)
    check('config_modes_5', len(cfg['modes']) == 5)
    check('config_styles_48', len(cfg['styles']) == 48, str(len(cfg['styles'])))
    up = upload(SAMPLE)
    check('upload_ok', bool(up.get('url')), json.dumps(up, ensure_ascii=False))

    total_target = 60  # far beyond the original 6/15/50 trial quotas
    modes = ['universal', 'professional', 'realistic', 'renderer', 'accurate']
    styles = cfg['styles'][:12]
    i = 0
    while i < total_target:
        count = min(3, total_target - i)
        res = req('/api/generate', 'POST', {
            'scene': ['architecture', 'indoor', 'landscape', 'planning'][i % 4],
            'imageUrl': up['url'],
            'buildingType': '住宅建筑',
            'prompt': f'verify {i+1}',
            'mode': modes[i % len(modes)],
            'style': styles[i % len(styles)],
            'resolution': ['1.5K', '2K'][i % 2],
            'count': count,
        })
        if not res.get('ok'):
            check(f'generate_{i}', False, str(res))
            break
        i += count
    hist = req('/api/history')
    check('unlimited_60_generations', hist['total'] >= 60, f"total={hist['total']}")
    check('history_recorded', len(hist['history']) >= 20, f"records={len(hist['history'])}")
    check('no_quota_field', 'remaining' not in hist and all('remaining' not in h for h in hist['history']))

    # browser end-to-end wizard verification
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe', headless=True, args=['--no-sandbox'])
            pg = b.new_page(viewport={'width': 1600, 'height': 1000}, ignore_https_errors=True)
            errors = []
            pg.on('pageerror', lambda e: errors.append(str(e)))
            pg.goto(BASE, wait_until='networkidle', timeout=30000)
            check('browser_step1', pg.locator('#sceneGrid .scene-card').count() == 4)
            pg.locator('.scene-card[data-key="indoor"]').click()
            pg.locator('[data-next]').first.click()
            pg.locator('#fileInput').set_input_files(str(SAMPLE))
            pg.wait_for_timeout(800)
            check('browser_preview', pg.locator('#preview').is_visible())
            pg.locator('#step2 [data-next]').click()
            check('browser_step3_types', pg.locator('#typeChips .chip').count() >= 8)
            pg.locator('#prompt').fill('浏览器端到端验证')
            pg.locator('#step3 [data-next]').click()
            check('browser_step4_modes', pg.locator('#modeList .mode-card').count() == 5)
            pg.locator('.mode-card[data-key="professional"]').click()
            pg.locator('#step4 [data-next]').click()
            check('browser_step5_styles', pg.locator('#styleGrid .style-item').count() == 48)
            pg.locator('#count').select_option('3')
            pg.locator('#generateBtn').click()
            pg.wait_for_selector('#resultGrid img', timeout=60000)
            imgs = pg.locator('#resultGrid img').count()
            check('browser_results_3', imgs == 3, f'imgs={imgs}')
            pg.screenshot(path=str(OUT / 'browser_result.png'), full_page=True)
            check('browser_no_errors', not errors, '; '.join(errors[:3]))
            b.close()
    except Exception as e:
        check('browser_e2e', False, f'{type(e).__name__}: {e}')

    (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('REPORT', OUT / 'report.json', 'OK' if report['ok'] else 'FAIL')


if __name__ == '__main__':
    main()
