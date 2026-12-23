import ast
import importlib.util
import json
import os
import stat
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'device' / 'system' / 'bin'))


class TestCm01Fixes(unittest.TestCase):
    def test_hardware_json_has_bt_fields(self):
        hw = json.loads((ROOT / 'device/hardware/alibaba-cm01/etc/thinksmart-hardware.json').read_text(encoding='utf-8'))
        self.assertEqual(hw.get('bt_name'), 'CM-01')
        self.assertEqual(hw.get('bt_latency'), '80ms')

    def test_android_plugin_default_false(self):
        import thinksmart_plugins as tp
        self.assertFalse(tp.PLUGIN_BY_ID['android']['default'])

    def test_cm01_scripts_executable_and_no_audioop(self):
        cam = ROOT / 'device/hardware/alibaba-cm01/system/bin/s5kc505a_cam_helper'
        mic = ROOT / 'device/hardware/alibaba-cm01/system/bin/thinksmart-mic'
        for p in (cam, mic):
            self.assertTrue(os.stat(p).st_mode & stat.S_IXUSR, f'{p} missing +x')
        mic_src = mic.read_text(encoding='utf-8')
        self.assertNotIn('import audioop', mic_src)
        self.assertIn("os.environ.get('XDG_RUNTIME_DIR')", mic_src)
        self.assertNotIn("pactl('unload-module', 'module-pipe-source')", mic_src)

    def test_cam_helper_env_int_and_no_os_exit(self):
        cam = ROOT / 'device/hardware/alibaba-cm01/system/bin/s5kc505a_cam_helper'
        src = cam.read_text(encoding='utf-8')
        self.assertNotIn('os._exit(', src)
        self.assertIn('select.select(', src)
        self.assertIn('stat.S_ISCHR(', src)

    def test_bt_latency_helper_and_bt_helper_name(self):
        bt_path = ROOT / 'device/xiaozhi-client/thinksmart_client/bt.py'
        bt_src = bt_path.read_text(encoding='utf-8')
        self.assertIn("return '20ms'", bt_src)
        self.assertNotIn("'--latency', '80ms'", bt_src)

        bh_path = ROOT / 'device/xiaozhi-client/thinksmart_client/bt_helper.py'
        bh_src = bh_path.read_text(encoding='utf-8')
        self.assertNotIn("NAME = 'CM-01'", bh_src)
        self.assertIn("return 'ThinkSmart View'", bh_src)

    def test_admin_edgetts_try_inside_retry_loop(self):
        adm_src = (ROOT / 'device/admin/thinksmart-admin.py').read_text(encoding='utf-8')
        idx = adm_src.index('EdgeTTS preview attempt')
        snippet = adm_src[max(0, idx - 900):idx + 200]
        loop_pos = snippet.index('for attempt in range(3):')
        try_pos = snippet.index('try:\n                                p = await asyncio.create_subprocess_exec')
        self.assertGreater(try_pos, loop_pos)

    def test_home_android_start_checks_plugin_and_sanitizes_error(self):
        home_src = (ROOT / 'device/home/thinksmart-home.py').read_text(encoding='utf-8')
        idx = home_src.index('async def post_android_start(')
        snippet = home_src[idx:idx + 600]
        self.assertIn("_plg_on('android')", snippet)
        self.assertNotIn("'error': str(exc)", snippet)

    def test_all_modified_python_files_parse(self):
        files = [
            'device/hardware/alibaba-cm01/system/bin/s5kc505a_cam_helper',
            'device/hardware/alibaba-cm01/system/bin/thinksmart-mic',
            'device/xiaozhi-client/thinksmart_client/bt.py',
            'device/xiaozhi-client/thinksmart_client/bt_helper.py',
            'device/system/bin/thinksmart_plugins.py',
            'device/admin/thinksmart-admin.py',
            'device/home/thinksmart-home.py',
        ]
        for rel in files:
            src = (ROOT / rel).read_text(encoding='utf-8')
            ast.parse(src, filename=rel)


    def test_duplicate_cm01_backlight_files_removed(self):
        self.assertFalse((ROOT / 'device/hardware/alibaba-cm01/system/bin/idle-blanker.py').exists())
        self.assertFalse((ROOT / 'device/hardware/alibaba-cm01/system/bin/thinksmart_display.py').exists())
        ib = (ROOT / 'device/kiosk/idle-blanker.py').read_text(encoding='utf-8')
        sd = (ROOT / 'device/kiosk/thinksmart_display.py').read_text(encoding='utf-8')
        self.assertIn('_load_hw_backlight', ib)
        self.assertIn('_load_hw_backlight', sd)
        ast.parse(ib, filename='device/kiosk/idle-blanker.py')
        ast.parse(sd, filename='device/kiosk/thinksmart_display.py')

    def test_hardware_json_screen_and_backlight(self):
        hw = json.loads((ROOT / 'device/hardware/alibaba-cm01/etc/thinksmart-hardware.json').read_text(encoding='utf-8'))
        self.assertEqual(hw['screen']['width'], 1920)
        self.assertEqual(hw['screen']['height'], 1200)
        self.assertEqual(hw['backlight']['max'], 63)
        self.assertEqual(hw['backlight']['manual_min'], 4)

    def test_cm01_1920x1200_page_adaptation(self):
        tu = (ROOT / 'device/tutor/web/index.html').read_text(encoding='utf-8')
        self.assertNotIn('width: 1280px; height: 800px;', tu)
        for rel in (
            'device/tutor/web/index.html',
            'device/home/web/index.html',
            'device/qqmusic/web/index.html',
            'device/monitor/web/index.html',
        ):
            src = (ROOT / rel).read_text(encoding='utf-8')
            self.assertIn('min-width: 1600px', src, rel)
            self.assertIn('min-height: 1000px', src, rel)


if __name__ == '__main__':
    unittest.main()
