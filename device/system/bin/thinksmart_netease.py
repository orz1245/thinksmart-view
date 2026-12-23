"""Netease Cloud Music client backed by a self-hosted NeteaseCloudMusicApi instance.

Pure Python stdlib implementation with strict URL validation, 0600 cookie persistence,
QR login, daily recommendations, personal FM, playlists, search, playback URLs, and lyrics.
"""
from __future__ import annotations

import ipaddress
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

MAX_API_BYTES = 2 * 1024 * 1024
VALID_QUALITIES = ('standard', 'higher', 'exhigh', 'lossless', 'hires')
DEFAULT_CONFIG: dict[str, Any] = {
    'enabled': False,
    'base_url': '',
    'cookie': '',
    'quality': 'exhigh',
    'uid': 0,
    'nickname': '',
    'avatar': '',
}


def config_path() -> Path:
    env = os.environ.get('THINKSMART_NETEASE_CONFIG', '').strip()
    if env:
        return Path(env)
    return Path.home() / '.local' / 'share' / 'thinksmart' / 'netease.json'


def validate_base_url(url: str) -> tuple[str, str]:
    raw = str(url or '').strip().rstrip('/')
    if not raw:
        return '', ''
    parsed = urllib.parse.urlsplit(raw)
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        return '', 'API 地址必须是 http:// 或 https:// 开头'
    host = (parsed.hostname or '').strip().lower()
    if not host:
        return '', 'API 地址缺少主机名'
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            return '', '不允许使用链路本地或保留地址'
    except ValueError:
        pass
    return f'{parsed.scheme}://{parsed.netloc}{parsed.path}'.rstrip('/'), ''


def load_config(path: Path | None = None) -> dict[str, Any]:
    p = path or config_path()
    out = dict(DEFAULT_CONFIG)
    try:
        data = json.loads(p.read_text(encoding='utf-8'))
        if isinstance(data, dict):
            for k in DEFAULT_CONFIG:
                if k in data:
                    out[k] = data[k]
    except (OSError, ValueError, TypeError):
        pass
    if out.get('quality') not in VALID_QUALITIES:
        out['quality'] = 'exhigh'
    out['enabled'] = bool(out.get('enabled'))
    out['base_url'] = str(out.get('base_url') or '').strip().rstrip('/')
    out['cookie'] = str(out.get('cookie') or '').strip()
    try:
        out['uid'] = int(out.get('uid') or 0)
    except (TypeError, ValueError):
        out['uid'] = 0
    out['nickname'] = str(out.get('nickname') or '').strip()
    out['avatar'] = str(out.get('avatar') or '').strip()
    return out


def save_config(cfg: dict[str, Any], path: Path | None = None) -> dict[str, Any]:
    p = path or config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    clean = dict(DEFAULT_CONFIG)
    for k in DEFAULT_CONFIG:
        if k in cfg:
            clean[k] = cfg[k]
    if clean.get('quality') not in VALID_QUALITIES:
        clean['quality'] = 'exhigh'
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(clean, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, p)
    return clean


def public_config(cfg: dict[str, Any]) -> dict[str, Any]:
    return {
        'enabled': bool(cfg.get('enabled')),
        'base_url': str(cfg.get('base_url') or ''),
        'quality': str(cfg.get('quality') or 'exhigh'),
        'logged_in': bool(cfg.get('cookie')),
        'uid': int(cfg.get('uid') or 0),
        'nickname': str(cfg.get('nickname') or ''),
        'avatar': str(cfg.get('avatar') or ''),
    }


def _api_request(
    base_url: str,
    endpoint: str,
    params: dict[str, Any] | None = None,
    cookie: str = '',
    timeout: float = 12.0,
) -> dict[str, Any]:
    clean_base, err = validate_base_url(base_url)
    if err or not clean_base:
        raise ValueError(err or '请先配置网易云 API 地址')
    q = dict(params or {})
    q['timestamp'] = str(int(time.time() * 1000))
    if cookie:
        q['cookie'] = cookie
    url = f'{clean_base}/{endpoint.lstrip("/")}?{urllib.parse.urlencode(q)}'
    req = urllib.request.Request(
        url,
        headers={
            'Accept': 'application/json',
            'User-Agent': 'ThinkSmartView-Netease/1.0',
        },
        method='GET',
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(MAX_API_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'网易云 API 返回 HTTP {exc.code}') from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f'无法连接网易云 API: {exc}') from exc
    if len(raw) > MAX_API_BYTES:
        raise RuntimeError('网易云 API 响应过大')
    try:
        data = json.loads(raw.decode('utf-8'))
    except ValueError as exc:
        raise RuntimeError('网易云 API 返回了无效 JSON') from exc
    if not isinstance(data, dict):
        raise RuntimeError('网易云 API 响应格式异常')
    return data


def normalize_song(item: dict[str, Any]) -> dict[str, Any]:
    sid = str(item.get('id') or '')
    artists = item.get('ar') or item.get('artists') or []
    artist_str = ' / '.join(
        str(a.get('name') or '').strip() for a in artists if isinstance(a, dict) and a.get('name')
    )
    album = item.get('al') or item.get('album') or {}
    album_name = str(album.get('name') or '').strip() if isinstance(album, dict) else ''
    cover = str(album.get('picUrl') or '').strip() if isinstance(album, dict) else ''
    dur_ms = item.get('dt') or item.get('duration') or 0
    try:
        duration = max(0, int(dur_ms) // 1000)
    except (TypeError, ValueError):
        duration = 0
    return {
        'id': sid,
        'mid': f'netease:{sid}',
        'source': 'netease',
        'name': str(item.get('name') or '').strip(),
        'artist': artist_str,
        'album': album_name,
        'cover': cover,
        'duration': duration,
    }


def login_status(cfg: dict[str, Any]) -> dict[str, Any]:
    data = _api_request(cfg['base_url'], '/login/status', cookie=cfg.get('cookie', ''))
    inner = data.get('data') if isinstance(data.get('data'), dict) else data
    profile = inner.get('profile') if isinstance(inner.get('profile'), dict) else None
    if profile and profile.get('userId'):
        return {
            'logged_in': True,
            'uid': int(profile.get('userId') or 0),
            'nickname': str(profile.get('nickname') or ''),
            'avatar': str(profile.get('avatarUrl') or ''),
        }
    return {'logged_in': False, 'uid': 0, 'nickname': '', 'avatar': ''}


def qr_create(cfg: dict[str, Any]) -> dict[str, Any]:
    key_resp = _api_request(cfg['base_url'], '/login/qr/key')
    key = ((key_resp.get('data') or {}) if isinstance(key_resp.get('data'), dict) else {}).get('unikey') or ''
    if not key:
        raise RuntimeError('未能获取网易云登录二维码 key')
    img_resp = _api_request(cfg['base_url'], '/login/qr/create', {'key': key, 'qrimg': 'true'})
    d = img_resp.get('data') if isinstance(img_resp.get('data'), dict) else {}
    return {
        'key': key,
        'qrurl': str(d.get('qrurl') or ''),
        'qrimg': str(d.get('qrimg') or ''),
    }


def qr_check(cfg: dict[str, Any], key: str, path: Path | None = None) -> dict[str, Any]:
    resp = _api_request(cfg['base_url'], '/login/qr/check', {'key': key})
    code = int(resp.get('code') or 0)
    msg = str(resp.get('message') or '')
    out: dict[str, Any] = {'code': code, 'message': msg, 'logged_in': False}
    if code == 803:
        cookie = str(resp.get('cookie') or '').strip()
        if cookie:
            cfg = dict(cfg)
            cfg['cookie'] = cookie
            try:
                st = login_status(cfg)
                cfg['uid'] = st['uid']
                cfg['nickname'] = st['nickname']
                cfg['avatar'] = st['avatar']
            except Exception:
                pass
            save_config(cfg, path)
            out['logged_in'] = True
            out['nickname'] = cfg.get('nickname', '')
            out['uid'] = cfg.get('uid', 0)
    return out


def recommend_songs(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    data = _api_request(cfg['base_url'], '/recommend/songs', cookie=cfg.get('cookie', ''))
    daily = ((data.get('data') or {}) if isinstance(data.get('data'), dict) else {}).get('dailySongs') or []
    return [normalize_song(s) for s in daily if isinstance(s, dict) and s.get('id')]


def personal_fm(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    data = _api_request(cfg['base_url'], '/personal_fm', cookie=cfg.get('cookie', ''))
    items = data.get('data') if isinstance(data.get('data'), list) else []
    return [normalize_song(s) for s in items if isinstance(s, dict) and s.get('id')]


def user_playlists(cfg: dict[str, Any], uid: int | None = None) -> list[dict[str, Any]]:
    target_uid = uid or int(cfg.get('uid') or 0)
    if not target_uid:
        st = login_status(cfg)
        target_uid = st['uid']
    if not target_uid:
        return []
    data = _api_request(
        cfg['base_url'],
        '/user/playlist',
        {'uid': str(target_uid), 'limit': '50'},
        cookie=cfg.get('cookie', ''),
    )
    raw = data.get('playlist') if isinstance(data.get('playlist'), list) else []
    out = []
    for pl in raw:
        if not isinstance(pl, dict) or not pl.get('id'):
            continue
        out.append({
            'id': str(pl['id']),
            'name': str(pl.get('name') or '').strip(),
            'cover': str(pl.get('coverImgUrl') or '').strip(),
            'count': int(pl.get('trackCount') or 0),
        })
    return out


def playlist_tracks(cfg: dict[str, Any], playlist_id: str, limit: int = 100) -> list[dict[str, Any]]:
    pid = str(playlist_id or '').strip()
    if not pid.isdigit():
        raise ValueError('无效的歌单 ID')
    data = _api_request(
        cfg['base_url'],
        '/playlist/track/all',
        {'id': pid, 'limit': str(max(1, min(200, int(limit))))},
        cookie=cfg.get('cookie', ''),
    )
    songs = data.get('songs') if isinstance(data.get('songs'), list) else []
    return [normalize_song(s) for s in songs if isinstance(s, dict) and s.get('id')]


def search_songs(cfg: dict[str, Any], keywords: str, limit: int = 30) -> list[dict[str, Any]]:
    kw = str(keywords or '').strip()
    if not kw:
        return []
    data = _api_request(
        cfg['base_url'],
        '/cloudsearch',
        {'keywords': kw, 'type': '1', 'limit': str(max(1, min(50, int(limit))))},
        cookie=cfg.get('cookie', ''),
    )
    result = data.get('result') if isinstance(data.get('result'), dict) else {}
    songs = result.get('songs') if isinstance(result.get('songs'), list) else []
    return [normalize_song(s) for s in songs if isinstance(s, dict) and s.get('id')]


def song_url(cfg: dict[str, Any], song_id: str, level: str | None = None) -> dict[str, Any]:
    sid = str(song_id or '').strip()
    if not sid.isdigit():
        raise ValueError('无效的歌曲 ID')
    lv = level if level in VALID_QUALITIES else str(cfg.get('quality') or 'exhigh')
    data = _api_request(
        cfg['base_url'],
        '/song/url/v1',
        {'id': sid, 'level': lv},
        cookie=cfg.get('cookie', ''),
    )
    arr = data.get('data') if isinstance(data.get('data'), list) else []
    first = arr[0] if arr and isinstance(arr[0], dict) else {}
    url = str(first.get('url') or '').strip()
    return {
        'id': sid,
        'url': url,
        'level': str(first.get('level') or lv),
        'br': int(first.get('br') or 0),
        'type': str(first.get('type') or ''),
    }


def song_lyric(cfg: dict[str, Any], song_id: str) -> dict[str, str]:
    sid = str(song_id or '').strip()
    if not sid.isdigit():
        return {'lyric': '', 'tlyric': ''}
    data = _api_request(cfg['base_url'], '/lyric', {'id': sid}, cookie=cfg.get('cookie', ''))
    lrc = data.get('lrc') if isinstance(data.get('lrc'), dict) else {}
    tlrc = data.get('tlyric') if isinstance(data.get('tlyric'), dict) else {}
    return {
        'lyric': str(lrc.get('lyric') or ''),
        'tlyric': str(tlrc.get('lyric') or ''),
    }
