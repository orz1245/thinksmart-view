(function () {
  'use strict';

  const style = document.createElement('style');
  style.textContent = `
    #cm01-android-sheet {
      position: fixed; inset: 0; z-index: 960; display: none;
      background: rgba(6,9,15,.72); align-items: center; justify-content: center;
    }
    #cm01-android-sheet.open { display: flex; }
    .cm01-sheet-card {
      width: min(560px, 90vw); background: #141c2e; color: #f2f5fb;
      border-radius: 26px; padding: 22px; border: 1px solid rgba(255,255,255,.1);
    }
    .cm01-sheet-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
    .cm01-sheet-head h3 { margin: 0; font-size: 22px; }
    .cm01-app-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin-bottom: 16px; }
    .cm01-app-btn {
      height: 62px; border-radius: 16px; background: #1d2840; color: #f2f5fb;
      font-size: 17px; font-weight: 700; display: flex; align-items: center; justify-content: center; gap: 10px;
      border: 1px solid rgba(255,255,255,.08); cursor: pointer;
    }
    .cm01-app-btn.primary { background: #1e8e5a; }
    .cm01-sheet-foot { display: flex; gap: 10px; }
    .cm01-sheet-foot .cm01-app-btn { flex: 1; height: 50px; font-size: 15px; }

    #cm01-pip-fab {
      position: fixed; right: 18px; bottom: 112px; z-index: 920; display: none;
      height: 44px; padding: 0 14px; border-radius: 999px;
      background: rgba(20,28,46,.92); color: #f2f5fb; font-size: 15px; font-weight: 700;
      border: 1px solid rgba(255,255,255,.16); cursor: pointer;
    }
    #cm01-pip-box {
      position: fixed; right: 18px; bottom: 112px; z-index: 930; display: none;
      width: 440px; height: 290px; background: #0c1220; border-radius: 20px;
      overflow: hidden; border: 1px solid rgba(255,255,255,.16);
      box-shadow: 0 12px 32px rgba(0,0,0,.5); flex-direction: column;
    }
    #cm01-pip-box.open { display: flex; }
    .cm01-pip-bar {
      height: 40px; padding: 0 12px; display: flex; align-items: center; justify-content: space-between;
      background: #141c2e; font-size: 14px; font-weight: 700;
    }
    .cm01-pip-body { flex: 1; background: #000; position: relative; }
    .cm01-pip-body iframe, .cm01-pip-body img { width: 100%; height: 100%; border: 0; object-fit: cover; display: block; }
  `;
  document.head.appendChild(style);

  // --- Waydroid App Shortcuts Sheet ---
  const sheet = document.createElement('div');
  sheet.id = 'cm01-android-sheet';
  sheet.innerHTML = `
    <div class="cm01-sheet-card">
      <div class="cm01-sheet-head">
        <h3>Android 快捷启动</h3>
        <button class="cm01-app-btn" id="cm01AndClose" style="height:38px;padding:0 14px;font-size:14px;">关闭</button>
      </div>
      <div class="cm01-app-grid" id="cm01AndGrid"></div>
      <div class="cm01-sheet-foot">
        <button class="cm01-app-btn primary" id="cm01AndDesk">进入安卓桌面</button>
        <button class="cm01-app-btn" id="cm01AndStop">切回并恢复音频</button>
      </div>
    </div>
  `;
  document.body.appendChild(sheet);

  const notify = msg => { if (typeof window.toast === 'function') window.toast(msg); };

  async function openAndroidSheet() {
    sheet.classList.add('open');
    const grid = sheet.querySelector('#cm01AndGrid');
    grid.innerHTML = '';
    try {
      const res = await fetch('/api/home/android/apps').then(r => r.json());
      (res.apps || []).forEach(app => {
        const b = document.createElement('button');
        b.className = 'cm01-app-btn';
        b.textContent = `${app.icon || '📱'} ${app.name}`;
        b.onclick = async () => {
          sheet.classList.remove('open');
          notify(`正在打开 ${app.name}…`);
          try {
            const r = await fetch('/api/home/android/launch', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ package: app.package }),
            });
            if (!r.ok && r.status !== 409) notify(`启动 ${app.name} 失败`);
          } catch (_) { notify('切换服务未响应'); }
        };
        grid.appendChild(b);
      });
    } catch (_) {
      grid.innerHTML = '<div style="grid-column:1/-1;color:#9aa5ba">加载快捷方式失败</div>';
    }
  }

  sheet.querySelector('#cm01AndClose').onclick = () => sheet.classList.remove('open');
  sheet.querySelector('#cm01AndDesk').onclick = async () => {
    sheet.classList.remove('open');
    notify('正在切换到 Android…');
    try {
      const r = await fetch('/api/home/android/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      if (!r.ok && r.status !== 409) notify('启动 Android 失败');
    } catch (_) { notify('切换服务未响应'); }
  };
  sheet.querySelector('#cm01AndStop').onclick = async () => {
    sheet.classList.remove('open');
    try {
      await fetch('/api/home/android/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      notify('已切回桌面并恢复音频');
    } catch (_) { notify('切换服务未响应'); }
  };

  window.openCm01AndroidSheet = openAndroidSheet;

  // --- Camera PiP Floating Widget ---
  const pipFab = document.createElement('button');
  pipFab.id = 'cm01-pip-fab';
  pipFab.textContent = '📹 监控';
  document.body.appendChild(pipFab);

  const pipBox = document.createElement('div');
  pipBox.id = 'cm01-pip-box';
  pipBox.innerHTML = `
    <div class="cm01-pip-bar">
      <span id="cm01PipTitle">监控画面</span>
      <div style="display:flex;gap:8px">
        <button id="cm01PipNext" style="color:#7fd4ff;font-size:13px">切换</button>
        <button id="cm01PipClose" style="color:#ff9a9a;font-size:13px">收起</button>
      </div>
    </div>
    <div class="cm01-pip-body" id="cm01PipBody"></div>
  `;
  document.body.appendChild(pipBox);

  let cams = [];
  let camIdx = 0;
  let snapTimer = null;

  function renderCam() {
    if (snapTimer) { clearInterval(snapTimer); snapTimer = null; }
    const body = pipBox.querySelector('#cm01PipBody');
    const c = cams[camIdx];
    if (!c) { body.innerHTML = ''; return; }
    pipBox.querySelector('#cm01PipTitle').textContent = c.name || '监控画面';
    if (c.kind === 'iframe') {
      body.innerHTML = `<iframe src="${c.url}" allow="autoplay; fullscreen"></iframe>`;
    } else if (c.kind === 'mjpeg') {
      body.innerHTML = `<img src="${c.url}" alt="${c.name}">`;
    } else {
      const img = document.createElement('img');
      const refresh = () => { img.src = c.url + (c.url.includes('?') ? '&' : '?') + '_t=' + Date.now(); };
      refresh();
      snapTimer = setInterval(refresh, 3000);
      body.innerHTML = '';
      body.appendChild(img);
    }
  }

  pipFab.onclick = () => { pipFab.style.display = 'none'; pipBox.classList.add('open'); renderCam(); };
  pipBox.querySelector('#cm01PipClose').onclick = () => {
    if (snapTimer) { clearInterval(snapTimer); snapTimer = null; }
    pipBox.querySelector('#cm01PipBody').innerHTML = '';
    pipBox.classList.remove('open');
    if (cams.length) pipFab.style.display = 'block';
  };
  pipBox.querySelector('#cm01PipNext').onclick = () => {
    if (!cams.length) return;
    camIdx = (camIdx + 1) % cams.length;
    renderCam();
  };

  fetch('/api/home/cameras').then(r => r.json()).then(d => {
    if (d && d.ok && d.enabled && Array.isArray(d.cameras) && d.cameras.length) {
      cams = d.cameras;
      pipFab.style.display = 'block';
    }
  }).catch(() => {});
})();
