#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify the optional local ComfyUI AI backend end to end."""
from __future__ import annotations

import json, pathlib
from verify_replica import req, upload, SAMPLE

OUT = pathlib.Path(__file__).resolve().parent / 'verification'
OUT.mkdir(exist_ok=True)
report = {'checks': [], 'ok': True}

def check(name, cond, detail=''):
    report['checks'].append({'name': name, 'ok': bool(cond), 'detail': detail})
    if not cond: report['ok'] = False
    print(('PASS' if cond else 'FAIL'), name, detail)

health = req('/api/health')
check('comfy_available', health.get('comfyAvailable') is True, json.dumps(health, ensure_ascii=False))
u = upload(SAMPLE)
res = req('/api/generate', 'POST', {
    'scene': 'architecture', 'imageUrl': u['url'], 'buildingType': '住宅建筑',
    'prompt': 'modern residential building, sunny day, realistic architectural rendering',
    'mode': 'universal', 'style': '明亮晴天', 'resolution': '1.5K', 'count': 2,
})
check('api_comfy_backend', res.get('backend') == 'comfyui', str(res.get('backend')))
check('api_comfy_results', len(res.get('results', [])) == 2, str(len(res.get('results', []))))

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe', headless=True, args=['--no-sandbox'])
        pg = b.new_page(viewport={'width': 1600, 'height': 1000}, ignore_https_errors=True)
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://127.0.0.1:8766', wait_until='networkidle', timeout=30000)
        pg.locator('.scene-card[data-key="architecture"]').click()
        pg.locator('[data-next]').first.click()
        pg.locator('#fileInput').set_input_files(str(SAMPLE))
        pg.wait_for_timeout(600)
        pg.locator('#step2 [data-next]').click()
        pg.locator('#step3 [data-next]').click()
        pg.locator('#step4 [data-next]').click()
        pg.locator('#count').select_option('1')
        pg.locator('#generateBtn').click()
        pg.wait_for_selector('#resultGrid img', timeout=300000)
        check('browser_comfy_result', pg.locator('#resultGrid img').count() == 1)
        pg.screenshot(path=str(OUT / 'browser_comfy_result.png'), full_page=True)
        check('browser_comfy_no_errors', not errors, '; '.join(errors[:3]))
        b.close()
except Exception as e:
    check('browser_comfy_e2e', False, f'{type(e).__name__}: {e}')

(OUT / 'report_comfy.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('REPORT', OUT / 'report_comfy.json', 'OK' if report['ok'] else 'FAIL')
