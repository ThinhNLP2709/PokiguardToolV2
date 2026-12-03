"""Reasoning resilience: Galaxy/G4 keep per-pet tactics when the common core is gone,
G4 arms its measured evidence on the common route, and faults name their exception."""
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from pokiguard_v2.basic_policy import PlayStyle
from pokiguard_v2.desktop_control_plane import DesktopConfig
from pokiguard_v2.gameplay_profile import AuditionMode, PetSkillFireCondition
from pokiguard_v2.pet_configuration import DamageCardMode, EvolutionTarget, MainPetType
from pokiguard_v2.reasoning_diagnostics import DiagnosticBuffer, LogLimits
from pokiguard_v2.reasoning_galaxy import GalaxyReasoningSession
from pokiguard_v2.reasoning_settings import AISettings
from pokiguard_v2.reasoning_snapshot import FrozenJSON
from pokiguard_v2.reasoning_ui_session import UIReasoningSession, create_ui_reasoning_session
from tests.reasoning_test_paths import reasoning_temp_root


def config(style, **kwargs):
    base = dict(play_style=style, ai=AISettings(False, 4000, True), boss_id='2526', boss_name='Mumu',
                max_match_attempts=5)
    if style is PlayStyle.GALAXY_SHADOW_SWORD:
        base.update(main_pet=MainPetType.GALAXY, evolution=EvolutionTarget.NONE,
            damage_card=DamageCardMode.PET_PASSIVE, pet_skill_fire_condition=PetSkillFireCondition.AUTO_COMBO,
            audition_mode=AuditionMode.NO_ACTION, pet_skill_fire_value=None)
    elif style is PlayStyle.GALAXY:
        base.update(main_pet=MainPetType.NORMAL, evolution=EvolutionTarget.GALAXY,
            damage_card=DamageCardMode.PET_SKILL, pet_skill_fire_condition=PetSkillFireCondition.SKILL_COST_READY,
            audition_mode=AuditionMode.NO_ACTION, pet_skill_fire_value=None)
    else:
        base.update(evolution=EvolutionTarget.NONE, damage_card=DamageCardMode.PET_PASSIVE,
            pet_skill_fire_value=4, boss_id='1436', boss_name='Lieyun')
    base.update(kwargs)
    return replace(DesktopConfig(), **base)


def authority():
    components = FrozenJSON.of(dict(controller_tail_ms=150., selector_extra_ms=2., final_input_ms=3000.,
        command_wait_ms=10.))
    return SimpleNamespace(runtime_sha256='r' * 64, calibration_sha256='c' * 64, game_build_sha256='g' * 64,
        valid_until_ns=time.perf_counter_ns() + 3600 * 10**9, reserve_components=components,
        contract_sha256='k' * 64, decision_sha256='d' * 64, identity='i' * 64, reserve_ms=3200,
        root_read_policy=None, policy_json='{}')


class Sink:
    def __init__(self, directory, *, limits):
        self.buffer = DiagnosticBuffer(limits)

    def flush(self, *_):
        return True

    def stop(self):
        pass

    def close(self, *_):
        return True


def bridge_factory(**kwargs):
    bridge = SimpleNamespace(stopped=False, disabled=False, counts=Counter(), observation=None,
        result_ready=threading.Event(), timing_diagnostics=DiagnosticBuffer(LogLimits()),
        runner=SimpleNamespace(counters=Counter(processes=1, reaped=0)), thread=SimpleNamespace(is_alive=lambda: False))
    def stop():
        bridge.stopped = True
    def close(*_):
        stop(); bridge.runner.counters['reaped'] = 1
        return True
    bridge.stop = stop; bridge.close = close
    return bridge


def wait(predicate, timeout=5):
    deadline = time.perf_counter() + timeout
    while not predicate():
        if time.perf_counter() >= deadline:
            raise AssertionError('owner did not finish')
        time.sleep(.005)


class Workspace(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=reasoning_temp_root())
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def session(self, style, name='ui'):
        observer = Mock()
        session = UIReasoningSession(config(style), authority(), directory=self.directory / name,
            observer=observer, bridge_factory=bridge_factory, sink_factory=Sink)
        self.addCleanup(lambda: session.wait_closed(5)); self.addCleanup(session.stop)
        session.bind_run('SYNTHETIC_FARM', self.directory / ('farm_' + name))
        return session, observer


def reasons(observer):
    return [call.args[0].reason for call in observer.call_args_list if call.args]


class CommonRouteArmingTests(Workspace):
    def test_galaxy_and_g4_arm_their_measured_tactics_on_the_common_route(self):
        for style in (PlayStyle.GALAXY, PlayStyle.GALAXY_SHADOW_SWORD, PlayStyle.DEMON_AEGIS_FARM):
            with self.subTest(style=style):
                session, _ = self.session(style, style.value)
                options = session.prepare_options()
                self.assertIn('selection_adapter', options)
                self.assertEqual(options.get('galaxy_reasoning') is True,
                    style is not PlayStyle.DEMON_AEGIS_FARM)
                options['swap_timing_adapter'].stop(); options['selection_adapter'].stop()
                wait(lambda: session.bundle is None)


class PerPetFallbackTests(Workspace):
    def test_a_faulted_common_session_keeps_galaxy_and_g4_per_pet_tactics(self):
        expected = {PlayStyle.GALAXY_SHADOW_SWORD: ({'galaxy_reasoning': True, 'g4_reasoning_budget_ms': 250},
                        'UI_REASONING_G4_PER_PET_FALLBACK'),
                    PlayStyle.GALAXY: ({'galaxy_reasoning': True, 'support_cards': True},
                                       'UI_REASONING_GALAXY_PER_PET_FALLBACK'),
                    PlayStyle.DEMON_AEGIS_FARM: ({}, None)}
        for style, (options, reason) in expected.items():
            with self.subTest(style=style):
                session, observer = self.session(style, style.value)
                session._fault('UI_REASONING_WORKER_OR_SELECTION_FAULT')
                for _ in range(3):  # every later match of the run
                    self.assertEqual(options, session.prepare_options())
                if reason is not None:
                    self.assertIn(reason, reasons(observer))
                    self.assertEqual(3, session.per_pet_fallbacks)
                self.assertEqual('UI_REASONING_WORKER_OR_SELECTION_FAULT', session.first_fault)

    def test_stop_still_ends_reasoning_for_every_style(self):
        session, _ = self.session(PlayStyle.GALAXY_SHADOW_SWORD)
        session._fault('UI_REASONING_WORKER_OR_SELECTION_FAULT')
        session.stop()
        self.assertEqual({}, session.prepare_options())

    def test_a_broken_g4_common_profile_runs_per_pet_tactics_not_basic(self):
        data_root = self.directory / 'data'
        profile = data_root / 'preferences/reasoning_acceptance/common.json'
        profile.parent.mkdir(parents=True)
        profile.write_text(json.dumps(dict(play_style='galaxy_shadow_sword')), encoding='utf-8')
        observer = Mock()
        session = create_ui_reasoning_session(config(PlayStyle.GALAXY_SHADOW_SWORD),
            paths=SimpleNamespace(data_root=data_root), game_executable=self.directory / 'missing.exe',
            directory=self.directory / 'ui_fallback', observer=observer)
        self.assertIs(type(session), GalaxyReasoningSession)
        self.assertTrue(session.fallback_reason.startswith('UI_REASONING_'))
        session.bind_run('SYNTHETIC_FARM', self.directory / 'farm_fallback')
        self.assertEqual({'galaxy_reasoning': True, 'g4_reasoning_budget_ms': 250}, session.prepare_options())
        self.assertIn('UI_REASONING_G4_PER_PET_FALLBACK', reasons(observer))
        binding = json.loads((self.directory / 'ui_fallback/session.json').read_text(encoding='utf-8'))
        self.assertEqual(session.fallback_reason, binding['common_profile_fallback'])
        session.stop()

    def test_a_broken_common_profile_for_other_styles_stays_basic(self):
        data_root = self.directory / 'data'
        profile = data_root / 'preferences/reasoning_acceptance/common.json'
        profile.parent.mkdir(parents=True)
        profile.write_text(json.dumps(dict(play_style='demon_aegis_farm')), encoding='utf-8')
        session = create_ui_reasoning_session(config(PlayStyle.DEMON_AEGIS_FARM),
            paths=SimpleNamespace(data_root=data_root), game_executable=self.directory / 'missing.exe',
            directory=self.directory / 'ui_demon', observer=Mock())
        self.assertIsNone(session)


class FaultLabelTests(unittest.TestCase):
    def test_observation_and_selection_faults_name_the_exception(self):
        from pokiguard_v2.reasoning_common_selection import (CONTEXT, CommonSelectionBridge,
            observe_common_safely)
        from pokiguard_v2.reasoning_selection import select_safely
        from tests.test_reasoning_common_evidence import fixture
        from tests.test_reasoning_common_selection import admission
        from tests.test_reasoning_pilot import MemorySink
        value = fixture(); state, cfg, base, *_ = value
        for case in ('observe', 'select'):
            with self.subTest(case=case):
                bridge = CommonSelectionBridge(admission=admission(cfg), diagnostics=MemorySink(), enabled=True)
                captured = []
                original = bridge.diagnostics.enqueue
                bridge.diagnostics.enqueue = lambda raw, original=original: captured.append(raw) or original(raw)
                try:
                    now = time.perf_counter_ns()
                    if case == 'observe':
                        bridge.observe = Mock(side_effect=AttributeError('boom'))
                        self.assertFalse(observe_common_safely(bridge, None, cfg, observed_ns=now,
                            read_end_ns=now, context=CONTEXT))
                        reason, exception = 'COMMON_OBSERVATION_EXCEPTION', 'AttributeError'
                    else:
                        bridge.select = Mock(side_effect=KeyError('boom'))
                        result = select_safely(bridge, state, base, cfg, now_ns=now, input_allowed=True,
                            context=CONTEXT)
                        self.assertIs(base, result.decision)
                        reason, exception = 'SELECTOR_EXCEPTION', 'KeyError'
                    self.assertTrue(bridge.disabled)
                    payloads = [json.loads(raw)['payload'] for raw in captured]
                    record = next(p for p in payloads if p.get('reason') == reason)
                    self.assertEqual(exception, record['exception'])
                    self.assertIn(':', record['exception_at'])
                    self.assertNotIn('/', record['exception_at'])
                finally:
                    self.assertTrue(bridge.close())


if __name__ == '__main__':
    unittest.main()
