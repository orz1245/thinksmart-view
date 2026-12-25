(function () {
  'use strict';

  const style = document.createElement('style');
  style.textContent = `
    @keyframes cm01Spin { to { transform: rotate(360deg); } }
    @keyframes cm01FadeIn { from { opacity: 0; transform: scale(.96); } to { opacity: 1; transform: scale(1); } }

    #cm01-android-sheet {
      position: fixed; inset: 0; z-index: 960; display: none;
      background: rgba(6, 10, 18, .72);
      -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px);
      align-items: center; justify-content: center;
      padding: 24px;
    }
    #cm01-android-sheet.open { display: flex; }
    .cm01-sheet-card {
      width: min(740px, 86vw);
      background: #141d30; color: #f4f7fc;
      border-radius: 32px; padding: 34px 36px;
      border: 1px solid rgba(255, 255, 255, .12);
      box-shadow: 0 28px 64px rgba(0, 0, 0, .5);
      animation: cm01FadeIn .18s ease-out;
    }
    .cm01-sheet-head {
      display: flex; justify-content: space-between; align-items: center;
      gap: 16px; margin-bottom: 26px;
    }
    .cm01-sheet-title { display: flex; align-items: center; gap: 16px; min-width: 0; }
    .cm01-android-badge {
      width: 52px; height: 52px; border-radius: 16px; flex: none;
      background: rgba(16, 185, 129, .2); color: #34d399;
      display: flex; align-items: center; justify-content: center;
    }
    .cm01-android-badge svg { width: 30px; height: 30px; }
    .cm01-sheet-title h3 { margin: 0; font-size: 30px; line-height: 1.2; font-weight: 700; }
    .cm01-sheet-title p { margin: 4px 0 0; font-size: 17px; color: #9aa7bd; }
    .cm01-close-btn {
      height: 48px; padding: 0 22px; border-radius: 999px;
      background: rgba(255, 255, 255, .09); color: #e2e8f0;
      font-size: 18px; font-weight: 600; border: 1px solid rgba(255, 255, 255, .1);
      cursor: pointer; flex: none;
    }
    .cm01-close-btn:active { transform: scale(.97); opacity: .85; }
    .cm01-app-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-bottom: 22px; }
    .cm01-app-btn {
      height: 84px; border-radius: 20px; padding: 0 20px;
      background: #1e2a42; color: #f4f7fc;
      font-size: 23px; font-weight: 700;
      display: flex; align-items: center; justify-content: center; gap: 14px;
      border: 1px solid rgba(255, 255, 255, .09);
      cursor: pointer; transition: transform .12s ease, opacity .12s ease;
    }
    .cm01-app-btn .cm01-ico { font-size: 28px; line-height: 1; }
    .cm01-app-btn:active { transform: scale(.97); opacity: .88; }
    .cm01-app-btn.primary {
      background: linear-gradient(135deg, #10b981, #059669);
      color: #ffffff; border-color: rgba(255, 255, 255, .18);
      font-size: 22px;
    }
    .cm01-app-btn.secondary {
      background: rgba(59, 130, 246, .18);
      color: #93c5fd; border-color: rgba(96, 165, 250, .3);
      font-size: 20px;
    }
    .cm01-sheet-foot { display: flex; gap: 16px; }
    .cm01-sheet-foot .cm01-app-btn { flex: 1; height: 68px; }
    .cm01-grid-msg {
      grid-column: 1 / -1; text-align: center; padding: 26px 12px;
      font-size: 20px; color: #9aa7bd;
    }

    /* Full-screen switching status overlay */
    #cm01-switch-overlay {
      position: fixed; inset: 0; z-index: 990; display: none;
      background: radial-gradient(circle at 50% 35%, rgba(20, 42, 74, .94), rgba(6, 10, 18, .96));
      -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px);
      align-items: center; justify-content: center; padding: 24px;
    }
    #cm01-switch-overlay.open { display: flex; }
    .cm01-sw-card {
      width: min(560px, 84vw);
      background: rgba(20, 29, 48, .96); color: #f4f7fc;
      border-radius: 32px; padding: 44px 40px; text-align: center;
      border: 1px solid rgba(255, 255, 255, .12);
      box-shadow: 0 32px 72px rgba(0, 0, 0, .55);
      animation: cm01FadeIn .2s ease-out;
    }
    .cm01-sw-ring {
      position: relative; width: 84px; height: 84px; margin: 0 auto 26px;
      display: flex; align-items: center; justify-content: center;
    }
    .cm01-sw-ring::before {
      content: ''; position: absolute; inset: 0; border-radius: 50%;
      border: 5px solid rgba(52, 211, 153, .18);
      border-top-color: #34d399;
      animation: cm01Spin .9s linear infinite;
    }
    #cm01-switch-overlay.is-stop .cm01-sw-ring::before {
      border-color: rgba(96, 165, 250, .2);
      border-top-color: #60a5fa;
    }
    .cm01-sw-ring .cm01-sw-ico { font-size: 34px; line-height: 1; }
    .cm01-sw-title { margin: 0 0 12px; font-size: 34px; line-height: 1.25; font-weight: 700; }
    .cm01-sw-sub { margin: 0 0 28px; font-size: 20px; line-height: 1.45; color: #9aa7bd; }
    .cm01-sw-hide {
      height: 48px; padding: 0 26px; border-radius: 999px;
      background: rgba(255, 255, 255, .09); color: #dbe4f2;
      font-size: 18px; font-weight: 600; border: 1px solid rgba(255, 255, 255, .1);
      cursor: pointer;
    }
    .cm01-sw-hide:active { opacity: .82; }

    /* Light theme adaptation */
    html[data-theme="light"] #cm01-android-sheet { background: rgba(28, 24, 18, .42); }
    html[data-theme="light"] .cm01-sheet-card {
      background: #faf8f4; color: #1f2430;
      border-color: rgba(28, 24, 18, .1);
      box-shadow: 0 28px 64px rgba(28, 24, 18, .22);
    }
    html[data-theme="light"] .cm01-sheet-title p { color: #5f6775; }
    html[data-theme="light"] .cm01-android-badge { background: #d1fae5; color: #047857; }
    html[data-theme="light"] .cm01-close-btn { background: #eae5dc; color: #363c48; border-color: rgba(28, 24, 18, .08); }
    html[data-theme="light"] .cm01-app-btn { background: #efebe3; color: #1f2430; border-color: rgba(28, 24, 18, .08); }
    html[data-theme="light"] .cm01-app-btn.primary { background: linear-gradient(135deg, #10b981, #059669); color: #ffffff; border-color: transparent; }
    html[data-theme="light"] .cm01-app-btn.secondary { background: #dbeafe; color: #1d4ed8; border-color: rgba(29, 78, 216, .18); }
    html[data-theme="light"] .cm01-grid-msg { color: #5f6775; }
    html[data-theme="light"] #cm01-switch-overlay { background: rgba(246, 243, 237, .9); }
    html[data-theme="light"] .cm01-sw-card {
      background: #ffffff; color: #1f2430;
      border-color: rgba(28, 24, 18, .1);
      box-shadow: 0 28px 64px rgba(28, 24, 18, .18);
    }
    html[data-theme="light"] .cm01-sw-sub { color: #5f6775; }
    html[data-theme="light"] .cm01-sw-hide { background: #eae5dc; color: #363c48; border-color: rgba(28, 24, 18, .08); }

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
    <div class="cm01-sheet-card" role="dialog" aria-modal="true" aria-label="Android 双系统">
      <div class="cm01-sheet-head">
        <div class="cm01-sheet-title">
          <div class="cm01-android-badge" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M5 11a7 7 0 0 1 14 0v1H5z"/>
              <path d="M8.5 5.2L7 3M15.5 5.2L17 3"/>
              <circle cx="9.5" cy="9.5" r=".7" fill="currentColor"/>
              <circle cx="14.5" cy="9.5" r=".7" fill="currentColor"/>
              <rect x="5" y="12" width="14" height="7" rx="2"/>
            </svg>
          </div>
          <div>
            <h3>Android 双系统</h3>
            <p>选择快捷应用，或直接进入安卓桌面</p>
          </div>
        </div>
        <button class="cm01-close-btn" id="cm01AndClose" type="button">关闭</button>
      </div>
      <div class="cm01-app-grid" id="cm01AndGrid"></div>
      <div class="cm01-sheet-foot">
        <button class="cm01-app-btn primary" id="cm01AndDesk" type="button">进入安卓桌面</button>
        <button class="cm01-app-btn secondary" id="cm01AndStop" type="button">切回并恢复音频</button>
      </div>
    </div>
  `;
  document.body.appendChild(sheet);

  // --- Switching Status Overlay ---
  const swOverlay = document.createElement('div');
  swOverlay.id = 'cm01-switch-overlay';
  swOverlay.innerHTML = `
    <div class="cm01-sw-card" role="status" aria-live="polite">
      <div class="cm01-sw-ring"><span class="cm01-sw-ico" id="cm01SwIco">🤖</span></div>
      <h2 class="cm01-sw-title" id="cm01SwTitle">正在切换到 Android…</h2>
      <p class="cm01-sw-sub" id="cm01SwSub">正在启动 Waydroid 系统，请稍候…</p>
      <button class="cm01-sw-hide" id="cm01SwHide" type="button">隐藏提示</button>
    </div>
  `;
  document.body.appendChild(swOverlay);

  let _swTimer = null;
  function showSwitchOverlay(title, sub, ico, isStop) {
    if (_swTimer) { clearTimeout(_swTimer); _swTimer = null; }
    swOverlay.querySelector('#cm01SwTitle').textContent = title;
    swOverlay.querySelector('#cm01SwSub').textContent = sub;
    swOverlay.querySelector('#cm01SwIco').textContent = ico || '🤖';
    swOverlay.classList.toggle('is-stop', !!isStop);
    swOverlay.classList.add('open');
    _swTimer = setTimeout(() => hideSwitchOverlay(), 45000);
  }
  function hideSwitchOverlay() {
    if (_swTimer) { clearTimeout(_swTimer); _swTimer = null; }
    swOverlay.classList.remove('open');
  }
  swOverlay.querySelector('#cm01SwHide').onclick = hideSwitchOverlay;

  const notify = msg => { if (typeof window.toast === 'function') window.toast(msg); };

  sheet.addEventListener('click', e => { if (e.target === sheet) sheet.classList.remove('open'); });

  async function openAndroidSheet() {
    sheet.classList.add('open');
    const grid = sheet.querySelector('#cm01AndGrid');
    grid.innerHTML = '<div class="cm01-grid-msg">正在加载快捷应用…</div>';
    try {
      const res = await fetch('/api/home/android/apps').then(r => r.json());
      const list = res.apps || [];
      grid.innerHTML = '';
      if (!list.length) {
        grid.innerHTML = '<div class="cm01-grid-msg">暂无快捷应用，可直接进入安卓桌面</div>';
        return;
      }
      list.forEach(app => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'cm01-app-btn';
        const ico = document.createElement('span');
        ico.className = 'cm01-ico';
        ico.textContent = app.icon || '📱';
        const label = document.createElement('span');
        label.textContent = app.name;
        b.appendChild(ico);
        b.appendChild(label);
        b.onclick = async () => {
          sheet.classList.remove('open');
          showSwitchOverlay(`正在打开 ${app.name}…`, '正在启动 Waydroid 并拉起应用，请稍候…', app.icon || '📱', false);
          try {
            const r = await fetch('/api/home/android/launch', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ package: app.package }),
            });
            if (!r.ok && r.status !== 409) {
              hideSwitchOverlay();
              notify(`启动 ${app.name} 失败`);
            }
          } catch (_) {
            hideSwitchOverlay();
            notify('切换服务未响应');
          }
        };
        grid.appendChild(b);
      });
    } catch (_) {
      grid.innerHTML = '<div class="cm01-grid-msg">加载快捷方式失败</div>';
    }
  }

  sheet.querySelector('#cm01AndClose').onclick = () => sheet.classList.remove('open');
  sheet.querySelector('#cm01AndDesk').onclick = async () => {
    sheet.classList.remove('open');
    showSwitchOverlay('正在切换到 Android…', '正在启动 Waydroid 系统，请稍候…', '🤖', false);
    try {
      const r = await fetch('/api/home/android/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      if (!r.ok && r.status !== 409) {
        hideSwitchOverlay();
        notify('启动 Android 失败');
      }
    } catch (_) {
      hideSwitchOverlay();
      notify('切换服务未响应');
    }
  };
  sheet.querySelector('#cm01AndStop').onclick = async () => {
    sheet.classList.remove('open');
    showSwitchOverlay('正在切回 ThinkSmart 桌面…', 'Android 正在停止并恢复桌面音频…', '🏠', true);
    try {
      await fetch('/api/home/android/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      setTimeout(() => { hideSwitchOverlay(); notify('已切回桌面并恢复音频'); }, 2200);
    } catch (_) {
      hideSwitchOverlay();
      notify('切换服务未响应');
    }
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
