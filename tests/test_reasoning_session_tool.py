"""tools/reasoning_session.py encodes the live-session pitfalls without touching the game."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.reasoning_test_paths import reasoning_temp_root

ROOT = Path(__file__).resolve().parents[1]


class SessionToolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=reasoning_temp_root()); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_reasoning_preferences_load_with_reasoning_on_and_basic_intelligence(self):
        from pokiguard_v2.desktop_preferences import DesktopPreferenceStore
        from tools.reasoning_session import reasoning_preferences
        source = ROOT / 'tests/fixtures/desktop_preferences_g4_mumu.json'
        raw = json.loads(source.read_text(encoding='utf-8'))
        live = reasoning_preferences(raw, 5)
        path = self.root / 'preferences.json'; path.write_text(json.dumps(live), encoding='utf-8')
        loaded = DesktopPreferenceStore(path).load()
        self.assertTrue(loaded.loaded, loaded.warnings); self.assertFalse(loaded.warnings)
        self.assertTrue(loaded.config.ai.reasoning_enabled)
        self.assertEqual((5, 5), (loaded.config.target_completed_matches, loaded.config.max_match_attempts))
        self.assertEqual('basic', loaded.config.intelligence.value)
        self.assertEqual(raw['config']['ai']['reasoning_enabled'], False)  # the input is not mutated

    def test_launch_uses_explicit_preferences_a_new_artifacts_dir_and_a_log_file(self):
        from tools import reasoning_session
        session = self.root / 'session'; (session / 'reasoning').mkdir(parents=True); (session / 'reasoning/ui').mkdir()
        (session / 'prepared.json').write_text(json.dumps(dict(request='R.json', request_sha256='abc')), encoding='utf-8')
        with patch.object(reasoning_session.subprocess, 'Popen') as popen:
            popen.return_value.pid = 4242
            for mode in ('calibration', 'reasoning'):
                reasoning_session.launch(session, mode)
        calls = [call.args[0] for call in popen.call_args_list]
        self.assertIn('--preferences', calls[0]); self.assertIn('--basic-calibration-sha256', calls[0])
        self.assertIn(str((session / 'reasoning/preferences.json').resolve()), calls[1])
        self.assertTrue(calls[1][calls[1].index('--artifacts') + 1].endswith('ui2'))  # never reuse an artifacts dir
        for call in popen.call_args_list:
            # stdout is a real log file, never a pipe that a reader could close.
            self.assertTrue(str(getattr(call.kwargs['stdout'], 'name', '')).endswith('_stdout.log'))
            self.assertIn('POKIGUARD_V2_DATA_ROOT', call.kwargs['env'])


if __name__ == '__main__':
    unittest.main()
