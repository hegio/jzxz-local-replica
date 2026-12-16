const state = {
  step: 1,
  config: null,
  scene: 'architecture',
  imageUrl: '',
  buildingType: '',
  prompt: '',
  mode: 'universal',
  model: '',
  style: '明亮晴天',
  resolution: '4MP测试',
  count: 1,
  generationCount: 0,
};

const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];

function toast(el, msg) { el.textContent = msg; clearTimeout(el._t); el._t = setTimeout(() => el.textContent = '', 2600); }

function setStep(n) {
  state.step = n;
  $$('.panel').forEach((p, i) => p.classList.toggle('hidden', i + 1 !== n));
  $$('.step').forEach(s => {
    const k = +s.dataset.step;
    s.classList.toggle('active', k === n);
    s.classList.toggle('done', k < n);
  });
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function renderScenes() {
  const grid = $('#sceneGrid');
  grid.innerHTML = state.config.scenes.map(s => `
    <div class="scene-card ${state.scene === s.key ? 'active' : ''}" data-key="${s.key}">
      <img src="/assets/${s.key}_home.webp" alt="${s.name}">
      <button>${s.name}</button>
    </div>`).join('');
  $$('.scene-card', grid).forEach(card => card.onclick = () => {
    state.scene = card.dataset.key;
    renderScenes();
  });
}

function typesForScene() {
  const c = state.config;
  if (state.scene === 'indoor') return c.indoorTypes;
  if (state.scene === 'landscape') return c.landscapeTypes;
  if (state.scene === 'planning') return c.planningTypes;
  return c.buildingTypes;
}

function renderTypes() {
  const types = typesForScene();
  if (!types.includes(state.buildingType)) state.buildingType = types[0];
  $('#typeChips').innerHTML = types.map(t => `<div class="chip ${t === state.buildingType ? 'active' : ''}">${t}</div>`).join('');
  $$('.chip').forEach(ch => ch.onclick = () => {
    state.buildingType = ch.textContent;
    renderTypes();
  });
}

function renderModes() {
  $('#modeList').innerHTML = state.config.modes.map(m => `
    <div class="mode-card ${state.mode === m.key ? 'active' : ''}" data-key="${m.key}">
      <h3>${m.name}${m.badge ? `<span class="badge">${m.badge}</span>` : ''}</h3>
      <span class="select">${state.mode === m.key ? '已选择' : '选择'}</span>
      <p>${m.desc}</p>
    </div>`).join('');
  $$('.mode-card').forEach(card => card.onclick = () => { state.mode = card.dataset.key; renderModes(); });
}

function renderModels() {
  const sel = $('#modelSelect');
  const models = state.config.models || [];
  if (!models.length) return;
  if (!models.some(m => m.key === state.model)) state.model = models[0].key;
  const groups = {};
  models.forEach(m => { (groups[m.group || '其他'] ||= []).push(m); });
  sel.innerHTML = Object.entries(groups).map(([name, items]) =>
    `<optgroup label="${name}">${items.map(m => `<option value="${m.key}" title="${m.desc || ''}">${m.name}</option>`).join('')}</optgroup>`
  ).join('');
  sel.value = state.model;
  const current = models.find(m => m.key === state.model);
  $('#modelHint').textContent = current ? current.desc : '';
}

function renderStyles() {
  $('#styleGrid').innerHTML = state.config.styles.map(s => `<div class="style-item ${state.style === s ? 'active' : ''}">${s}</div>`).join('');
  $$('.style-item').forEach(el => el.onclick = () => { state.style = el.textContent; renderStyles(); });
}

async function api(path, options) {
  const r = await fetch(path, options);
  return await r.json();
}

async function uploadFile(file) {
  if (!file) return;
  const fd = new FormData(); fd.append('file', file, file.name);
  const res = await api('/api/upload', { method: 'POST', body: fd });
  if (res.error) return toast($('#toast2'), res.error);
  state.imageUrl = res.url;
  $('#preview').src = res.url;
  $('#preview').classList.remove('hidden');
}

async function loadHistory() {
  const r = await api('/api/history');
  state.generationCount = r.total;
  $('#genCountTop').textContent = r.total;
  $('#historyArea').textContent = r.history.length
    ? `最近生成：${r.history.slice(-3).map(h => `${h.time} ${h.scene}/${h.style} ×${h.count}`).join('；')} · 累计 ${r.total} 张，本地无上限`
    : '本地无次数限制，生成记录仅保存在本机。';
}

async function generate() {
  if (!state.imageUrl) { toast($('#toast2'), '请先上传底图'); setStep(2); return; }
  const btn = $('#generateBtn'); btn.disabled = true; btn.textContent = '渲染中…';
  const custom = $('#customStyle').value.trim();
  const res = await api('/api/generate', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      scene: state.scene, imageUrl: state.imageUrl, buildingType: state.buildingType,
      prompt: $('#prompt').value.trim() || state.prompt, mode: state.mode, model: state.model,
      style: custom || state.style, resolution: state.resolution, count: state.count,
    }),
  });
  btn.disabled = false; btn.textContent = '开始渲染';
  if (res.error) { alert(res.error); return; }
  $('#resultArea').classList.remove('hidden');
  $('#resultMeta').textContent = `请求 ${res.requestId} · ${res.backend === 'comfyui' ? '本地AI' : '本地渲染'} · ${res.enhancedBy ? 'Magpie提示词增强' : '原始提示词'} · 无限制 · 累计 ${res.generationCount} 张`;
  $('#resultGrid').innerHTML = res.results.map(r => `<img src="${r.url}" alt="渲染结果 ${r.filename}" title="${r.width}×${r.height}">`).join('');
  await loadHistory();
}

async function init() {
  state.config = await api('/api/config');
  $('#resolution').innerHTML = state.config.resolutions.map(r => `<option ${r === state.resolution ? 'selected' : ''}>${r}</option>`).join('');
  renderScenes(); renderTypes(); renderModes(); renderModels(); renderStyles(); setStep(1); await loadHistory();

  $$('[data-next]').forEach(b => b.onclick = () => {
    if (state.step === 3) state.prompt = $('#prompt').value.trim();
    setStep(Math.min(5, state.step + 1));
  });
  $$('[data-prev]').forEach(b => b.onclick = () => setStep(Math.max(1, state.step - 1)));

  $('#fileInput').onchange = e => uploadFile(e.target.files[0]);
  $('#pasteInput').onchange = e => uploadFile(e.target.files[0]);
  const dz = $('#dropZone');
  dz.ondragover = e => { e.preventDefault(); dz.classList.add('drag'); };
  dz.ondragleave = () => dz.classList.remove('drag');
  dz.ondrop = e => { e.preventDefault(); dz.classList.remove('drag'); uploadFile(e.dataTransfer.files[0]); };
  document.addEventListener('paste', e => {
    const item = [...(e.clipboardData?.items || [])].find(i => i.type.startsWith('image/'));
    if (item) uploadFile(item.getAsFile());
  });

  $('#modelSelect').onchange = e => { state.model = e.target.value; renderModels(); };
  $('#resolution').onchange = e => state.resolution = e.target.value;
  $('#count').onchange = e => state.count = +e.target.value;
  $('#generateBtn').onclick = generate;
}
init();
