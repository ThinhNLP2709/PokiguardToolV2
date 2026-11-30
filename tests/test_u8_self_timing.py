"""U8 E4: in-session self-timing admission for runs without a calibrated common profile."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from pokiguard_v2.basic_policy import PlayStyle
from pokiguard_v2.desktop_control_plane import DesktopConfig
from pokiguard_v2.reasoning_self_timing import (MIN_SAMPLES, SelfTimedReasoningSession, review_session_timing,
    self_timed_authority)
from pokiguard_v2.reasoning_settings import AISettings
from tests.reasoning_test_paths import reasoning_temp_root

RUN = 'SELF_TIMING:test'


def source(index):
    return dict(session=dict(lifecycle_epoch=1, board_instance=7, match_id='M_1'), srv_seq=index, board_hash='b' * 64,
                turn=index, current_turn_player='me', critical_state_hash='c' * 64)


def record(index, *, read_ms=5, run_id=RUN):
    base = 1_000_000_000 * index
    times = dict(observed_ns=base, observation_read_end_ns=base + read_ms * 1_000_000,
        decision_exit_ns=base + 20_000_000, preflight_start_ns=base + 30_000_000,
        read_end_ns=base + 35_000_000, validation_end_ns=base + 36_000_000, executor_return_ns=base + 900_000_000)
    return dict(event_type='reasoning.swap_timing', correlation=dict(run_id=run_id), payload=dict(times,
        autonomous_source=source(index), status='RETURNED', required_input_completed=True, sent_clicks=2,
        click_status='SENT', preflight_failure=None, input_mode='foreground', board_input_mode='two_click',
        timer_source='MatchService.server_tick', input_parameters=dict(cursor_settle_seconds=.06,
        mouse_button_hold_seconds=.075)))


def combat(index):
    identity = dict(source=source(index))
    return [dict(event='action_sent', action='SWAP', identity=identity),
            dict(event='action_result', result='SWAP_ACKNOWLEDGED', action=dict(identity=identity))]


class ReviewTests(unittest.TestCase):
    def test_enough_clean_acknowledged_swaps_are_accepted_with_their_maxima(self):
        rows = [row for i in range(MIN_SAMPLES) for row in combat(i)]
        review = review_session_timing([record(i) for i in range(MIN_SAMPLES)], rows, run_id=RUN)
        self.assertEqual('ACCEPTED', review['status'])
        self.assertAlmostEqual(10.0, review['components']['controller_tail_ms'])
        self.assertAlmostEqual(870.0, review['components']['final_input_ms'])
        self.assertEqual(MIN_SAMPLES, review['samples'])

    def test_slow_reads_missing_acks_wrong_runs_and_untimed_swaps_are_rejected(self):
        rows = [row for i in range(MIN_SAMPLES) for row in combat(i)]
        records = [record(i) for i in range(MIN_SAMPLES)]
        slow = review_session_timing([record(0, read_ms=150)] + records[1:], rows, run_id=RUN)
        self.assertEqual('UI_REASONING_SELF_TIMING_TOO_FEW_SAMPLES', slow['reason'])
        self.assertEqual(1, slow['rejections']['INVALID_INTERVAL_OR_SLOW_READ'])
        untimed = review_session_timing(records[1:], rows, run_id=RUN)
        self.assertEqual('UI_REASONING_SELF_TIMING_SENT_SWAP_UNTIMED', untimed['reason'])
        wrong = review_session_timing([record(i, run_id='OTHER') for i in range(MIN_SAMPLES)], rows, run_id=RUN)
        self.assertEqual('REJECTED', wrong['status'])
        no_ack = review_session_timing(records, [r for r in rows if r['event'] == 'action_sent'], run_id=RUN)
        self.assertEqual(MIN_SAMPLES, no_ack['rejections']['MISSING_OR_AMBIGUOUS_SENT_ACK_JOIN'])

    def test_authority_carries_the_reviewed_reserve(self):
        rows = [row for i in range(MIN_SAMPLES) for row in combat(i)]
        review = review_session_timing([record(i) for i in range(MIN_SAMPLES)], rows, run_id=RUN)
        config = replace(DesktopConfig(play_style=PlayStyle.SIMPLE), ai=AISettings(False, 4000, True))
        with (patch('pokiguard_v2.reasoning_ui_profile.runtime_source_identity', return_value=('a' * 64, {}, None)),
              patch('pokiguard_v2.game_location.validate_supported_game_assembly', return_value='d' * 64),
              patch('pokiguard_v2.reasoning_operational.host_fingerprint', return_value='e' * 64)):
            authority = self_timed_authority(config, review, paths=None, game_executable='D:/pc/game.exe')
        self.assertEqual(MIN_SAMPLES, authority.calibration_samples)
        self.assertGreaterEqual(authority.reserve_ms, 1000)
        with self.assertRaises(ValueError):
            self_timed_authority(config, dict(review, status='REJECTED'), paths=None, game_executable='x')


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=reasoning_temp_root()); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def session(self, collector):
        class Sink:
            def __init__(self, directory, *, limits): self.directory = directory
            def flush(self, *_): return True
            def stop(self): pass
            def close(self, *_): return True
        config = replace(DesktopConfig(play_style=PlayStyle.SIMPLE), ai=AISettings(False, 4000, True))
        observer = Mock()
        session = SelfTimedReasoningSession(config, paths=None, game_executable='x', directory=self.root / 'ui',
            observer=observer, sink_factory=Sink, collector_factory=lambda **_: collector)
        session.run_id = RUN  # the records below are correlated to this run id
        session.bind_run('FARM', self.root / 'farm')
        return session, observer

    def write(self, session, records, rows):
        (session.directory / 'measure/reasoning.1.jsonl').write_text(
            '\n'.join(json.dumps(r) for r in records), encoding='utf-8')
        match = self.root / 'farm/matches/attempt_001'; match.mkdir(parents=True)
        (match / 'combat.jsonl').write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')

    def test_match_one_measures_then_a_rejected_review_stays_basic(self):
        collector = SimpleNamespace(stopped=False, stop=lambda: None)
        session, observer = self.session(collector)
        self.assertEqual({'swap_timing_adapter': collector}, session.prepare_options())
        self.assertEqual({}, session.prepare_options())  # same match still running
        collector.stopped = True
        self.write(session, [], [])
        # Too few samples: keep measuring in the next matches, up to the bound.
        from pokiguard_v2.reasoning_self_timing import MAX_MEASURE_MATCHES
        for _ in range(MAX_MEASURE_MATCHES - 1):
            self.assertEqual({'swap_timing_adapter': collector}, session.prepare_options())
        self.assertEqual({}, session.prepare_options())
        review = json.loads((session.directory / 'self_timing_review.json').read_text())
        self.assertEqual('REJECTED', review['status'])
        self.assertEqual({}, session.prepare_options())  # rest of the run stays BASIC
        self.assertIn('UI_REASONING_SELF_TIMING_TOO_FEW_SAMPLES', [c.args[0].reason for c in observer.call_args_list])

    def test_an_accepted_review_hands_later_matches_to_the_common_session(self):
        session, _ = self.session(SimpleNamespace(stopped=True, stop=lambda: None))
        session.prepare_options()  # match 1
        self.write(session, [record(i) for i in range(MIN_SAMPLES)],
                   [row for i in range(MIN_SAMPLES) for row in combat(i)])
        inner = Mock(); inner.prepare_options.return_value = {'selection_adapter': 'bridge'}
        with patch.object(SelfTimedReasoningSession, '_start_inner', return_value=inner):
            self.assertEqual({'selection_adapter': 'bridge'}, session.prepare_options())
            self.assertEqual({'selection_adapter': 'bridge'}, session.prepare_options())
        self.assertEqual('ACCEPTED', session.review['status'])
        session.stop(); inner.stop.assert_called_once()

    def test_only_solo_common_styles_without_a_profile_are_self_timed(self):
        from pokiguard_v2.reasoning_ui_session import create_ui_reasoning_session
        for style, expected in ((PlayStyle.SIMPLE, SelfTimedReasoningSession),
                                (PlayStyle.DEMON_AEGIS_FARM, type(None))):
            with self.subTest(style=style):
                config = replace(DesktopConfig(play_style=style), ai=AISettings(False, 4000, True))
                session = create_ui_reasoning_session(config, paths=SimpleNamespace(data_root=self.root / style.value),
                    game_executable='x', directory=self.root / ('ui_' + style.value), observer=Mock())
                self.assertIs(expected, type(session))


if __name__ == '__main__':
    unittest.main()
