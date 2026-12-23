(function () {
  'use strict';
  if (document.getElementById('ts-netease-fab')) return;

  const style = document.createElement('style');
  style.textContent = `
    #ts-netease-fab {
      position: fixed; right: 18px; top: 14px; z-index: 950;
      height: 44px; padding: 0 16px; border-radius: 999px;
      background: #c20c0c; color: #fff; font-weight: 700; font-size: 15px;
      border: none; cursor: pointer; box-shadow: 0 6px 18px rgba(0,0,0,.35);
    }
    #ts-netease-modal {
      position: fixed; inset: 0; z-index: 980; display: none;
      background: rgba(8,10,16,.78); align-items: center; justify-content: center;
      padding: 20px;
    }
    #ts-netease-modal.open { display: flex; }
    .ts-ne-card {
      width: min(820px, 94vw); max-height: 86vh; overflow: hidden;
      background: #141824; color: #f2f5fb; border-radius: 22px;
      border: 1px solid rgba(255,255,255,.1); display: flex; flex-direction: column;
    }
    .ts-ne-head {
      display: flex; align-items: center; justify-content: space-between;
      padding: 16px 20px; border-bottom: 1px solid rgba(255,255,255,.08);
    }
    .ts-ne-head h3 { margin: 0; font-size: 20px; }
    .ts-ne-tabs { display: flex; gap: 8px; padding: 12px 20px 0; flex-wrap: wrap; }
    .ts-ne-btn {
      height: 38px; padding: 0 14px; border-radius: 12px; border: 1px solid rgba(255,255,255,.12);
      background: #1f2638; color: #f2f5fb; font-size: 14px; cursor: pointer;
    }
    .ts-ne-btn.primary { background: #c20c0c; border-color: #c20c0c; font-weight: 700; }
    .ts-ne-body { padding: 16px 20px 20px; overflow-y: auto; flex: 1; }
    .ts-ne-row { display: flex; gap: 8px; margin-bottom: 12px; }
    .ts-ne-input {
      flex: 1; height: 40px; padding: 0 12px; border-radius: 10px;
      border: 1px solid rgba(255,255,255,.14); background: #0d111a; color: #fff; font-size: 14px;
    }
    .ts-ne-list { display: flex; flex-direction: column; gap: 8px; }
    .ts-ne-item {
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      padding: 10px 14px; border-radius: 12px; background: #1a2132; cursor: pointer;
    }
    .ts-ne-item:active { opacity: .8; }
    .ts-ne-meta { min-width: 0; flex: 1; }
    .ts-ne-title { font-size: 15px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .ts-ne-sub { font-size: 13px; color: #9aa5ba; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .ts-ne-msg { font-size: 13px; color: #9aa5ba; margin: 6px 0 12px; }
    .ts-ne-qr { width: 180px; height: 180px; border-radius: 12px; background: #fff; padding: 6px; }
  `;
  document.head.appendChild(style);

  const fab = document.createElement('button');
  fab.id = 'ts-netease-fab';
  fab.textContent = '网易云';
  document.body.appendChild(fab);

  const modal = document.createElement('div');
  modal.id = 'ts-netease-modal';
  modal.innerHTML = `
    <div class="ts-ne-card">
      <div class="ts-ne-head">
        <h3>网易云音乐</h3>
        <button class="ts-ne-btn" id="tsNeClose">关闭</button>
      </div>
      <div class="ts-ne-tabs">
        <button class="ts-ne-btn primary" data-ne-tab="recommend">每日推荐</button>
        <button class="ts-ne-btn" data-ne-tab="playlists">我的歌单</button>
        <button class="ts-ne-btn" data-ne-tab="search">搜索</button>
        <button class="ts-ne-btn" data-ne-tab="config">API 与登录</button>
      </div>
      <div class="ts-ne-body" id="tsNeBody"></div>
    </div>
  `;
  document.body.appendChild(modal);

  const bodyEl = modal.querySelector('#tsNeBody');
  let qrTimer = null;
  let activeTab = 'recommend';

  function clearQrTimer() {
    if (qrTimer) { clearInterval(qrTimer); qrTimer = null; }
  }

  function esc(s) {
    return String(s || '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  async function api(path, opts) {
    const r = await fetch(path, opts);
    return r.json();
  }

  async function playSong(song) {
    const res = await api('/api/music/netease/play', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(song),
    });
    if (!res.ok) alert(res.error || '播放失败');
  }

  function renderSongs(songs, emptyText) {
    if (!songs || !songs.length) {
      bodyEl.innerHTML = `<div class="ts-ne-msg">${esc(emptyText || '暂无歌曲')}</div>`;
      return;
    }
    const list = document.createElement('div');
    list.className = 'ts-ne-list';
    songs.forEach(s => {
      const row = document.createElement('div');
      row.className = 'ts-ne-item';
      row.innerHTML = `<div class="ts-ne-meta"><div class="ts-ne-title">${esc(s.name)}</div><div class="ts-ne-sub">${esc(s.artist)}${s.album ? ' · ' + esc(s.album) : ''}</div></div><button class="ts-ne-btn primary">播放</button>`;
      row.onclick = () => playSong(s);
      list.appendChild(row);
    });
    bodyEl.innerHTML = '';
    bodyEl.appendChild(list);
  }

  async function renderTab(tab) {
    clearQrTimer();
    activeTab = tab;
    modal.querySelectorAll('[data-ne-tab]').forEach(b => b.classList.toggle('primary', b.dataset.neTab === tab));

    if (tab === 'config') {
      const d = await api('/api/music/netease/config');
      const c = (d && d.netease) || {};
      bodyEl.innerHTML = `
        <div class="ts-ne-msg">填写局域网或本机 NeteaseCloudMusicApi 地址（例如 NAS 上的 3000 端口）。</div>
        <div class="ts-ne-row">
          <input class="ts-ne-input" id="tsNeUrl" placeholder="例如 NAS 地址 + 3000 端口" value="${esc(c.base_url)}">
          <select class="ts-ne-input" id="tsNeQual" style="max-width:130px">
            <option value="standard" ${c.quality === 'standard' ? 'selected' : ''}>标准</option>
            <option value="higher" ${c.quality === 'higher' ? 'selected' : ''}>较高</option>
            <option value="exhigh" ${c.quality === 'exhigh' ? 'selected' : ''}>极高</option>
            <option value="lossless" ${c.quality === 'lossless' ? 'selected' : ''}>无损</option>
            <option value="hires" ${c.quality === 'hires' ? 'selected' : ''}>Hi-Res</option>
          </select>
          <button class="ts-ne-btn primary" id="tsNeSave">保存</button>
        </div>
        <div class="ts-ne-row">
          <button class="ts-ne-btn" id="tsNeQrBtn">扫码登录</button>
          <button class="ts-ne-btn" id="tsNeTestBtn">检查连接</button>
          ${c.logged_in ? '<button class="ts-ne-btn" id="tsNeLogout">退出登录</button>' : ''}
        </div>
        <div class="ts-ne-msg" id="tsNeStat">${c.logged_in ? '已登录：' + esc(c.nickname || ('UID ' + c.uid)) : '未登录'}</div>
        <div id="tsNeQrWrap"></div>
      `;
      bodyEl.querySelector('#tsNeSave').onclick = async () => {
        const res = await api('/api/music/netease/config', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            enabled: true,
            base_url: bodyEl.querySelector('#tsNeUrl').value.trim(),
            quality: bodyEl.querySelector('#tsNeQual').value,
          }),
        });
        bodyEl.querySelector('#tsNeStat').textContent = res.ok ? '已保存配置' : (res.error || '保存失败');
      };
      bodyEl.querySelector('#tsNeTestBtn').onclick = async () => {
        const res = await api('/api/music/netease/test', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ base_url: bodyEl.querySelector('#tsNeUrl').value.trim() }),
        });
        bodyEl.querySelector('#tsNeStat').textContent = res.ok
          ? (res.logged_in ? '连接正常，已登录：' + res.nickname : '连接正常（未登录）')
          : (res.error || '连接失败');
      };
      bodyEl.querySelector('#tsNeQrBtn').onclick = async () => {
        clearQrTimer();
        const qr = await api('/api/music/netease/qr/create', { method: 'POST', body: '{}' });
        if (!qr.ok || !qr.qrimg) {
          bodyEl.querySelector('#tsNeStat').textContent = qr.error || '获取二维码失败';
          return;
        }
        bodyEl.querySelector('#tsNeQrWrap').innerHTML = `<img class="ts-ne-qr" src="${esc(qr.qrimg)}" alt="网易云登录二维码">`;
        bodyEl.querySelector('#tsNeStat').textContent = '请用网易云音乐 App 扫码登录…';
        qrTimer = setInterval(async () => {
          const chk = await api('/api/music/netease/qr/check', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ key: qr.key }),
          });
          if (!chk.ok) return;
          if (chk.code === 803 || chk.logged_in) {
            clearQrTimer();
            bodyEl.querySelector('#tsNeStat').textContent = '登录成功：' + (chk.nickname || '');
            bodyEl.querySelector('#tsNeQrWrap').innerHTML = '';
          } else if (chk.code === 800) {
            clearQrTimer();
            bodyEl.querySelector('#tsNeStat').textContent = '二维码已过期，请重试';
          }
        }, 2500);
      };
      const lo = bodyEl.querySelector('#tsNeLogout');
      if (lo) lo.onclick = async () => { await api('/api/music/netease/logout', { method: 'POST', body: '{}' }); renderTab('config'); };
      return;
    }

    if (tab === 'search') {
      bodyEl.innerHTML = `
        <div class="ts-ne-row">
          <input class="ts-ne-input" id="tsNeQ" placeholder="输入歌名或歌手">
          <button class="ts-ne-btn primary" id="tsNeGo">搜索</button>
        </div>
        <div id="tsNeRes"></div>
      `;
      const doSearch = async () => {
        const q = bodyEl.querySelector('#tsNeQ').value.trim();
        if (!q) return;
        const res = await api('/api/music/netease/search', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ q }),
        });
        if (!res.ok) { bodyEl.querySelector('#tsNeRes').textContent = res.error || '搜索失败'; return; }
        const wrap = bodyEl.querySelector('#tsNeRes');
        wrap.innerHTML = '';
        const list = document.createElement('div');
        list.className = 'ts-ne-list';
        (res.songs || []).forEach(s => {
          const row = document.createElement('div');
          row.className = 'ts-ne-item';
          row.innerHTML = `<div class="ts-ne-meta"><div class="ts-ne-title">${esc(s.name)}</div><div class="ts-ne-sub">${esc(s.artist)}</div></div><button class="ts-ne-btn primary">播放</button>`;
          row.onclick = () => playSong(s);
          list.appendChild(row);
        });
        wrap.appendChild(list);
      };
      bodyEl.querySelector('#tsNeGo').onclick = doSearch;
      bodyEl.querySelector('#tsNeQ').onkeydown = e => { if (e.key === 'Enter') doSearch(); };
      return;
    }

    bodyEl.innerHTML = '<div class="ts-ne-msg">加载中…</div>';
    if (tab === 'recommend') {
      const res = await api('/api/music/netease/recommend');
      if (!res.ok) { bodyEl.innerHTML = `<div class="ts-ne-msg">${esc(res.error || '请先在「API 与登录」配置并登录')}</div>`; return; }
      renderSongs(res.songs, '暂无每日推荐（请确认已登录）');
      return;
    }
    if (tab === 'playlists') {
      const res = await api('/api/music/netease/playlists');
      if (!res.ok) { bodyEl.innerHTML = `<div class="ts-ne-msg">${esc(res.error || '加载歌单失败')}</div>`; return; }
      const pls = res.playlists || [];
      if (!pls.length) { bodyEl.innerHTML = '<div class="ts-ne-msg">暂无歌单，请先扫码登录</div>'; return; }
      const list = document.createElement('div');
      list.className = 'ts-ne-list';
      pls.forEach(pl => {
        const row = document.createElement('div');
        row.className = 'ts-ne-item';
        row.innerHTML = `<div class="ts-ne-meta"><div class="ts-ne-title">${esc(pl.name)}</div><div class="ts-ne-sub">${pl.count} 首</div></div><button class="ts-ne-btn">打开</button>`;
        row.onclick = async () => {
          bodyEl.innerHTML = '<div class="ts-ne-msg">加载歌单曲目…</div>';
          const tr = await api('/api/music/netease/playlist/tracks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id: pl.id }),
          });
          if (!tr.ok) { bodyEl.innerHTML = `<div class="ts-ne-msg">${esc(tr.error || '加载失败')}</div>`; return; }
          renderSongs(tr.songs, '歌单为空');
        };
        list.appendChild(row);
      });
      bodyEl.innerHTML = '';
      bodyEl.appendChild(list);
    }
  }

  fab.onclick = () => { modal.classList.add('open'); renderTab(activeTab); };
  modal.querySelector('#tsNeClose').onclick = () => { clearQrTimer(); modal.classList.remove('open'); };
  modal.querySelectorAll('[data-ne-tab]').forEach(b => { b.onclick = () => renderTab(b.dataset.neTab); });
})();
