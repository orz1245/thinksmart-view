import ast
import importlib.util
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'device' / 'system' / 'bin'))


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestCm01NewFeatures(unittest.TestCase):
    def test_ota_and_deps_repo_switched_to_orz1245(self):
        ota_src = (ROOT / 'device/system/bin/thinksmart_ota.py').read_text(encoding='utf-8')
        deps_src = (ROOT / 'device/system/bin/thinksmart_deps.py').read_text(encoding='utf-8')
        self.assertIn("'repo': 'orz1245/thinksmart-view'", ota_src)
        self.assertNotIn('fubin0478/thinksmart-view', ota_src)
        self.assertIn('orz1245/thinksmart-view', deps_src)
        self.assertNotIn('fubin0478/thinksmart-view', deps_src)
        ast.parse(ota_src, filename='thinksmart_ota.py')
        ast.parse(deps_src, filename='thinksmart_deps.py')

    def test_netease_url_validation_and_config_roundtrip(self):
        import thinksmart_netease as ne
        ok_url, err = ne.validate_base_url('http' + '://192.168.1.50:3000/')
        self.assertEqual(err, '')
        self.assertTrue(ok_url.endswith(':3000'))

        _, bad_scheme = ne.validate_base_url('file:///etc/passwd')
        self.assertTrue(bad_scheme)
        _, link_local = ne.validate_base_url('http' + '://169.254.169.254/latest')
        self.assertTrue(link_local)

        with tempfile.TemporaryDirectory() as td:
            cfg_file = Path(td) / 'netease.json'
            saved = ne.save_config(
                {'enabled': True, 'base_url': ok_url, 'cookie': 'MUSIC_U=secret', 'quality': 'lossless', 'uid': 42, 'nickname': 'Tester'},
                cfg_file,
            )
            loaded = ne.load_config(cfg_file)
            self.assertEqual(loaded['quality'], 'lossless')
            self.assertEqual(loaded['uid'], 42)
            pub = ne.public_config(saved)
            self.assertTrue(pub['logged_in'])
            self.assertNotIn('cookie', pub)

    def test_netease_normalize_song(self):
        import thinksmart_netease as ne
        s = ne.normalize_song({
            'id': 123456,
            'name': '晴天',
            'ar': [{'name': '周杰伦'}],
            'al': {'name': '叶惠美', 'picUrl': 'https' + '://example.com/a.jpg'},
            'dt': 269000,
        })
        self.assertEqual(s['mid'], 'netease:123456')
        self.assertEqual(s['artist'], '周杰伦')
        self.assertEqual(s['duration'], 269)

    def test_motion_wake_metrics_and_quiet_hours(self):
        p = ROOT / 'device/hardware/alibaba-cm01/system/bin/cm01-motion-wake.py'
        self.assertTrue(os.stat(p).st_mode & stat.S_IXUSR)
        mod = _load_module('cm01_motion_wake', p)
        still = bytes([100] * 1000)
        mad, ratio = mod.frame_motion_metrics(still, still)
        self.assertEqual(mad, 0.0)
        self.assertEqual(ratio, 0.0)
        self.assertFalse(mod.detect_motion(still, still))

        moved = bytes([100] * 500 + [180] * 500)
        mad2, ratio2 = mod.frame_motion_metrics(still, moved)
        self.assertGreater(mad2, 30.0)
        self.assertAlmostEqual(ratio2, 0.5)
        self.assertTrue(mod.detect_motion(still, moved))

        self.assertTrue(mod.in_quiet_hours(23))
        self.assertTrue(mod.in_quiet_hours(3))
        self.assertFalse(mod.in_quiet_hours(12))

    def test_dlna_wrapper_uuid_and_service(self):
        p = ROOT / 'device/system/bin/thinksmart-dlna'
        self.assertTrue(os.stat(p).st_mode & stat.S_IXUSR)
        src = p.read_text(encoding='utf-8')
        ast.parse(src, filename=str(p))
        svc = (ROOT / 'device/configs/systemd-user/thinksmart-dlna.service').read_text(encoding='utf-8')
        self.assertIn('/usr/local/bin/thinksmart-dlna', svc)

    def test_plugins_registered_default_false(self):
        import thinksmart_plugins as tp
        for pid in ('dlna', 'motion_wake', 'camera_pip', 'android'):
            self.assertIn(pid, tp.PLUGIN_BY_ID)
            self.assertFalse(tp.PLUGIN_BY_ID[pid]['default'], f'{pid} should default False')

    def test_routes_and_frontend_assets_present(self):
        qq_py = (ROOT / 'device/qqmusic/thinksmart-qqmusic.py').read_text(encoding='utf-8')
        ast.parse(qq_py, filename='thinksmart-qqmusic.py')
        for ep in ('/api/music/netease/config', '/api/music/netease/qr/create', '/api/music/netease/play', '/netease_panel.js'):
            self.assertIn(ep, qq_py)
        self.assertTrue((ROOT / 'device/qqmusic/web/netease_panel.js').is_file())
        self.assertIn('/netease_panel.js', (ROOT / 'device/qqmusic/web/index.html').read_text(encoding='utf-8'))

        hm_py = (ROOT / 'device/home/thinksmart-home.py').read_text(encoding='utf-8')
        ast.parse(hm_py, filename='thinksmart-home.py')
        for ep in ('/api/home/android/apps', '/api/home/android/launch', '/api/home/android/stop', '/api/home/cameras', '/cm01_extras.js'):
            self.assertIn(ep, hm_py)
        self.assertTrue((ROOT / 'device/home/web/cm01_extras.js').is_file())
        self.assertIn('/cm01_extras.js', (ROOT / 'device/home/web/index.html').read_text(encoding='utf-8'))

    def test_waydroid_switcher_files_and_launch_validation(self):
        sw_py = ROOT / 'device/hardware/alibaba-cm01/system/bin/cm01-switcher.py'
        sw_cli = ROOT / 'device/hardware/alibaba-cm01/system/bin/cm01-waydroid'
        sw_svc = ROOT / 'device/hardware/alibaba-cm01/systemd-system/cm01-switcher.service'
        sw_ico = ROOT / 'device/hardware/alibaba-cm01/share/cm01-back-icon.png'

        for p in (sw_py, sw_cli, sw_svc, sw_ico):
            self.assertTrue(p.is_file(), f'missing {p}')

        self.assertTrue(sw_ico.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))

        sw_src = sw_py.read_text(encoding='utf-8')
        ast.parse(sw_src, filename=str(sw_py))
        for tok in ('/api/launch', '/api/start', '/api/stop', '/api/status', '/back', '/icon.png', 'do_OPTIONS'):
            self.assertIn(tok, sw_src)

        sw_mod = _load_module('cm01_switcher', sw_py)
        self.assertEqual(sw_mod.validate_package('com.netease.cloudmusic'), 'com.netease.cloudmusic')
        for bad in ('', '../bad', 'a;id', 'a' * 130):
            self.assertEqual(sw_mod.validate_package(bad), '')

        cli_src = sw_cli.read_text(encoding='utf-8')
        for tok in ('start)', 'stop)', 'status)', 'install)', 'launch)'):
            self.assertIn(tok, cli_src)

        svc_src = sw_svc.read_text(encoding='utf-8')
        self.assertIn('/usr/local/bin/cm01-switcher.py', svc_src)


if __name__ == '__main__':
    unittest.main()
