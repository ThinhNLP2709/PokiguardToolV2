"""D-U4 G4 live-measure tactics: per-tier passive-trigger damage measured from
live boss HP drops, shared across a run's matches on the opt-in route, and
consumed as serialized facts so host and worker plan identically."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pokiguard_v2.basic_policy import BasicPolicyEngine
from pokiguard_v2.board_simulator import evaluate_all_moves
from pokiguard_v2.galaxy_glank import CastMeasure
from pokiguard_v2.galaxy_shadow_sword import G4_MEASURE_KEY, milestone, plan_g4
from pokiguard_v2.pet_configuration import GameplayConfig, basic_policy_config
from pokiguard_v2.reasoning_common_evidence import build_problem, packet
from pokiguard_v2.reasoning_common_planner import _g4_choice
from pokiguard_v2.reasoning_common_problem import FrozenJSON
from pokiguard_v2.state import BoardState, CellState, GemType
from tests.test_basic_policy import combat_state
from tests.test_phase3c1_pet_skill_policy import capability, session_state
from tests.test_reasoning_action_candidates import confirmed_reset_view
from tests.test_u4_g4_common import g4_problems

FIXTURE = Path(__file__).parent / 'fixtures/g4_native_denial_20261122.json'


def denial_states():
    for case in json.loads(FIXTURE.read_bytes())['cases']:
        board = BoardState(tuple(tuple(CellState(r, c, GemType(g), n)
            for c, (g, n) in enumerate(row)) for r, row in enumerate(case['board'])))
        state = SimpleNamespace(player=SimpleNamespace(**case['player']),
            opponents=(SimpleNamespace(**case['boss']),))
        yield case, state, evaluate_all_moves(board)


def g4_config():
    return basic_policy_config(GameplayConfig.from_dict(dict(
        play_style='galaxy_shadow_sword', main_pet='galaxy',
        evolution='none', damage_card='pet_passive')))


def boss_state(state, *, hp, max_hp=None):
    boss = replace(state.opponents[0], hp=hp,
        max_hp=state.opponents[0].max_hp if max_hp is None else max_hp)
    return replace(state, opponents=(boss,), participants=(state.player, boss))


class G4CastMeasureTests(unittest.TestCase):
    def setUp(self):
        CastMeasure.shared_store().clear()

    def test_zero_sword_trigger_drop_becomes_an_exact_tier_sample(self):
        measure = CastMeasure()
        first = combat_state(boss_hp=84180, turn=7)
        measure.observe(first, first.opponents[0])
        measure.fired(first, first.opponents[0], 11, sword=0, tier=9)
        second = boss_state(combat_state(boss_hp=84180, turn=8), hp=30000)
        measure.observe(second, second.opponents[0])
        self.assertEqual(measure.value_for(9), 54180)
        self.assertIsNone(measure.value_for(10))
        self.assertIsNone(measure.value())
        self.assertEqual(measure.tier_values(), {9: 54180})
        self.assertEqual(measure.cast_count(), 1)
        self.assertEqual(measure.contaminated, 0)

    def test_sword_in_the_trigger_move_marks_the_drop_contaminated(self):
        measure = CastMeasure()
        first = combat_state(boss_hp=84180, turn=7)
        measure.observe(first, first.opponents[0])
        measure.fired(first, first.opponents[0], 12, sword=3, tier=9)
        second = boss_state(combat_state(boss_hp=84180, turn=8), hp=10000)
        measure.observe(second, second.opponents[0])
        self.assertEqual(measure.tier_values(), {})
        self.assertIsNone(measure.value_for(9))
        self.assertEqual(measure.contaminated, 1)

    def test_boss_restoration_marks_evolved_and_drops_the_pending_sample(self):
        measure = CastMeasure()
        first = combat_state(boss_hp=40000, turn=7)
        measure.observe(first, first.opponents[0])
        measure.fired(first, first.opponents[0], 9, sword=0, tier=9)
        restored = boss_state(combat_state(boss_hp=80000, turn=8), hp=80000)
        measure.observe(restored, restored.opponents[0])
        self.assertTrue(measure.evolved)
        self.assertIsNone(measure.pending)
        self.assertEqual(measure.tier_values(), {})

    def test_a_non_triggering_sent_swap_clears_the_pending_record(self):
        measure = CastMeasure()
        first = combat_state(boss_hp=84180, turn=7)
        measure.fired(first, first.opponents[0], 9, tier=9)
        self.assertIsNotNone(measure.pending)
        measure.fired(first, first.opponents[0], 0)
        self.assertIsNone(measure.pending)

    def test_a_different_boss_signature_discards_tier_samples(self):
        measure = CastMeasure()
        first = combat_state(boss_hp=84180, turn=7)
        measure.observe(first, first.opponents[0])
        measure.fired(first, first.opponents[0], 9, sword=0, tier=9)
        second = boss_state(combat_state(boss_hp=84180, turn=8), hp=30000)
        measure.observe(second, second.opponents[0])
        self.assertEqual(measure.tier_values(), {9: 54180})
        other = boss_state(combat_state(boss_hp=84180, turn=9), hp=60000, max_hp=200000)
        measure.observe(other, other.opponents[0])
        self.assertEqual(measure.tier_values(), {})
        self.assertIsNone(measure.value_for(9))

    def test_shared_store_keeps_samples_across_matches_of_one_process(self):
        shared = CastMeasure.shared(G4_MEASURE_KEY)
        self.assertIs(shared, CastMeasure.shared(G4_MEASURE_KEY))
        first = combat_state(boss_hp=84180, turn=7)
        shared.observe(first, first.opponents[0])
        shared.fired(first, first.opponents[0], 9, sword=0, tier=9)
        second = boss_state(combat_state(boss_hp=84180, turn=8), hp=30000)
        shared.observe(second, second.opponents[0])
        shared.reset_match()
        # A fresh engine's view of the same registry entry keeps the sample.
        self.assertEqual(CastMeasure.shared(G4_MEASURE_KEY).value_for(9), 54180)
        self.assertIsNone(shared.pending)
        self.assertFalse(shared.evolved)


TIERS = (9, 10, 11, 12, 13)


def certain(value=999_999_999, samples=2):
    return dict(per_tier={t: value for t in TIERS}, counts={t: samples for t in TIERS}, casts=5)


def with_boss_shield(state, shield):
    boss = SimpleNamespace(**dict(vars(state.opponents[0]), shield=shield))
    return SimpleNamespace(player=state.player, opponents=(boss,))


def low_hp(state):
    player = SimpleNamespace(**dict(vars(state.player), hp=max(1, state.player.max_hp // 10)))
    return SimpleNamespace(player=player, opponents=state.opponents)


# Kill tactics after the boss evolution; the Chinh Phục evolution rule is tested on its own.
@patch("pokiguard_v2.galaxy_glank.CONQUEST_EVOLUTION_REQUIRED", False)
class G4LowerBoundTests(unittest.TestCase):
    def record(self, measure, drop, turn):
        first = combat_state(boss_hp=5_000_000, turn=turn)
        measure.observe(first, first.opponents[0])
        measure.fired(first, first.opponents[0], 9, sword=0, tier=9)
        second = boss_state(combat_state(boss_hp=5_000_000, turn=turn + 1), hp=5_000_000 - drop)
        measure.observe(second, second.opponents[0])
        measure.reset_match()

    def test_the_bound_keeps_the_smallest_sample_after_the_window_rolls(self):
        # Live tier-9 drops varied 0.87M..1.09M; a window minimum rose when the
        # low sample rolled out and certified kills the history did not support.
        measure = CastMeasure()
        for turn, drop in enumerate((870_413, 1_082_276, 1_179_224, 1_219_572, 1_225_135, 1_088_711)):
            self.record(measure, drop, 10 + 2 * turn)
        self.assertEqual(measure.value_for(9), 870_413)
        self.assertEqual(measure.tier_values(), {9: 870_413})
        self.assertEqual(measure.tier_counts(), {9: 6})
        self.assertEqual(measure.cast_count(), 6)
        self.assertEqual(len(measure.tier_samples[9]), 4)

    def test_a_new_boss_body_resets_the_floor_and_counts(self):
        measure = CastMeasure()
        self.record(measure, 900_000, 10)
        other = boss_state(combat_state(boss_hp=84180, turn=20), hp=60000, max_hp=200000)
        measure.observe(other, other.opponents[0])
        self.assertEqual(measure.tier_values(), {})
        self.assertEqual(measure.tier_counts(), {})
        self.assertEqual(measure.cast_count(), 0)


# Kill tactics after the boss evolution; the Chinh Phục evolution rule is tested on its own.
@patch("pokiguard_v2.galaxy_glank.CONQUEST_EVOLUTION_REQUIRED", False)
class G4KillCertificationTests(unittest.TestCase):
    def trigger_case(self):
        for case, state, moves in denial_states():
            if any(milestone(m.total.total_effective) for m in moves):
                return state, moves
        self.skipTest('no trigger case')

    def test_boss_shield_is_part_of_the_kill_threshold(self):
        state, moves = self.trigger_case()
        hp = state.opponents[0].hp
        for shield, expected in ((0, True), (hp, False)):
            with self.subTest(shield=shield):
                plan = plan_g4(with_boss_shield(state, shield), moves, reasoning=False,
                    clock=lambda: 0, measured=certain(value=hp + 1))
                self.assertEqual(plan.step == 'MEASURED_KILLTRIGGER', expected)
                self.assertEqual(plan.facts['kill_effective_hp'], hp + shield)

    def test_an_unpublished_boss_shield_cannot_certify_a_kill(self):
        state, moves = self.trigger_case()
        plan = plan_g4(with_boss_shield(state, None), moves, reasoning=False,
            clock=lambda: 0, measured=certain())
        self.assertNotEqual(plan.step, 'MEASURED_KILLTRIGGER')
        self.assertIsNone(plan.facts['kill_effective_hp'])

    def test_one_sample_of_a_tier_cannot_certify_a_kill(self):
        state, moves = self.trigger_case()
        plan = plan_g4(state, moves, reasoning=False, clock=lambda: 0, measured=certain(samples=1))
        self.assertNotEqual(plan.step, 'MEASURED_KILLTRIGGER')
        plan = plan_g4(state, moves, reasoning=False, clock=lambda: 0, measured=certain(samples=2))
        self.assertEqual(plan.step, 'MEASURED_KILLTRIGGER')
        self.assertEqual(plan.facts['kill_min_samples'], 2)

    def test_a_proven_kill_precedes_protection_under_pressure(self):
        seen = 0
        for case, state, moves in denial_states():
            if not any(milestone(m.total.total_effective) for m in moves):
                continue
            pressed = low_hp(state)
            unmeasured = plan_g4(pressed, moves, reasoning=True, clock=lambda: 0, measured=dict(per_tier={}))
            if unmeasured.step not in ('HEALING_COMBO', 'PROTECTING_TRIGGER', 'PROTECT'):
                continue
            plan = plan_g4(pressed, moves, reasoning=True, clock=lambda: 0, measured=certain())
            self.assertEqual(plan.step, 'MEASURED_KILLTRIGGER')
            self.assertTrue(milestone(plan.selected.total.total_effective))
            seen += 1
        self.assertGreater(seen, 0)

    def test_a_kill_outside_the_minimum_reply_pool_is_taken(self):
        seen = 0
        for case, state, moves in denial_states():
            minimum = min(m.sword_risk.opponent_sword_reply_effective_max for m in moves)
            outside = [m for m in moves if milestone(m.total.total_effective)
                and m.sword_risk.opponent_sword_reply_effective_max > minimum]
            inside = {milestone(m.total.total_effective) for m in moves
                if m.sword_risk.opponent_sword_reply_effective_max == minimum} - {0}
            tiers = {milestone(m.total.total_effective) for m in outside} - inside
            if not tiers:
                continue
            tier = min(tiers)
            measured = dict(per_tier={tier: 999_999_999}, counts={tier: 2}, casts=2)
            plan = plan_g4(state, moves, reasoning=False, clock=lambda: 0, measured=measured)
            self.assertEqual(plan.step, 'MEASURED_KILLTRIGGER')
            self.assertEqual(milestone(plan.selected.total.total_effective), tier)
            self.assertGreater(plan.selected.sword_risk.opponent_sword_reply_effective_max, minimum)
            seen += 1
        if seen == 0:
            self.skipTest('no native case has a tier only outside the minimum-reply pool')


# Kill tactics after the boss evolution; the Chinh Phục evolution rule is tested on its own.
@patch("pokiguard_v2.galaxy_glank.CONQUEST_EVOLUTION_REQUIRED", False)
class G4PlanMeasuredTests(unittest.TestCase):
    def test_a_measured_exact_tier_at_or_above_boss_hp_prefers_the_killtrigger(self):
        seen = 0
        for case, state, moves in denial_states():
            triggers = [m for m in moves if milestone(m.total.total_effective)]
            if not triggers:
                continue
            plan = plan_g4(state, moves, reasoning=False, clock=lambda: 0, measured=certain())
            self.assertEqual(plan.step, 'MEASURED_KILLTRIGGER')
            # S01: every legal trigger is a candidate, not only the minimum-reply pool.
            self.assertEqual(plan.facts['killtrigger_candidates'], len(triggers))
            self.assertEqual(plan.facts['measured_casts'], 5)
            self.assertEqual(plan.facts['measured_damage_per_tier'],
                {t: 999_999_999 for t in (9, 10, 11, 12, 13)})
            seen += 1
        self.assertGreater(seen, 0)

    def test_measured_shortfall_or_missing_tier_keeps_the_declared_trigger(self):
        seen = 0
        for case, state, moves in denial_states():
            present = {milestone(m.total.total_effective) for m in moves} - {0}
            if not present:
                continue
            for measured in (None, dict(per_tier={9: 1}, casts=1),
                    dict(per_tier={t: 1 for t in present})):
                plan = plan_g4(state, moves, reasoning=False, clock=lambda: 0,
                    measured=measured)
                self.assertNotEqual(plan.step, 'MEASURED_KILLTRIGGER')
            absent = next(t for t in (9, 10, 11, 12, 13) if t not in present)
            plan = plan_g4(state, moves, reasoning=False, clock=lambda: 0,
                measured=dict(per_tier={absent: 999_999_999}))
            self.assertNotEqual(plan.step, 'MEASURED_KILLTRIGGER')
            seen += 1
        self.assertGreater(seen, 0)

    def test_serialized_facts_with_string_tier_keys_plan_identically(self):
        seen = 0
        for problem in g4_problems():
            plain = problem.facts.plain()
            _, base_diag = _g4_choice(problem, plain, lambda: 0)
            if base_diag['g4_step'] != 'TRIGGER':
                continue
            facts = dict(plain)
            facts['g4_measured'] = dict(
                per_tier={str(t): 999_999_999 for t in TIERS},
                counts={str(t): 2 for t in TIERS}, casts=5)
            facts['opponent'] = dict(facts['opponent'], shield=facts['opponent'].get('shield') or 0)
            first, diag = _g4_choice(problem, facts, lambda: 0)
            second, diag2 = _g4_choice(problem, facts, lambda: 0)
            self.assertEqual(diag['g4_step'], 'MEASURED_KILLTRIGGER')
            self.assertEqual((first, diag), (second, diag2))
            seen += 1
        if seen == 0:
            self.skipTest('no TRIGGER-step corpus case to re-rank')
        self.assertGreater(seen, 0)

    def test_measured_must_be_a_dict_or_none(self):
        state, moves = next(iter(denial_states()))[1:]
        for bad in ('x', 5, [9], True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                plan_g4(state, moves, measured=bad)


class G4MeasuredWiringTests(unittest.TestCase):
    def setUp(self):
        CastMeasure.shared_store().clear()

    def test_engine_records_the_sent_trigger_and_resolves_the_sample(self):
        engine = BasicPolicyEngine(g4_config(), galaxy_reasoning=True)
        measure = engine._g4_measure
        self.assertIsNotNone(measure)
        for case, state, moves in denial_states():
            if not any(milestone(m.total.total_effective) for m in moves):
                continue
            board = BoardState(tuple(tuple(CellState(r, c, GemType(g), n)
                for c, (g, n) in enumerate(row)) for r, row in enumerate(case['board'])))
            first = replace(session_state(mana=0, rage=0, boss_hp=84180),
                board=board, battle=replace(session_state(mana=0, rage=0).battle,
                    turn_number=7))
            decision = engine.decide(first, pet_skill_capability=capability())
            pending = measure.pending
            if decision.action.name != 'SWAP' or pending is None:
                continue
            sent = next((m for m in moves
                if (m.move.first, m.move.second) in
                ((decision.move.first, decision.move.second),
                 (decision.move.second, decision.move.first))), None)
            self.assertIsNotNone(sent)
            self.assertEqual(pending['tier'], milestone(sent.total.total_effective))
            self.assertEqual(pending['sword'], sent.sword_effective)
            second = boss_state(replace(first, battle=replace(first.battle, turn_number=8)),
                hp=84180 - 40000)
            engine.decide(second, pet_skill_capability=capability())
            if pending['sword'] == 0:
                self.assertEqual(measure.value_for(pending['tier']), 40000)
            else:
                self.assertIsNone(measure.value_for(pending['tier']))
            return
        self.skipTest('no denial case produced a pending trigger')

    def test_problem_facts_expose_the_shared_measure_only_for_g4(self):
        measure = CastMeasure.shared(G4_MEASURE_KEY)
        first = combat_state(boss_hp=84180, turn=7)
        measure.observe(first, first.opponents[0])
        measure.fired(first, first.opponents[0], 9, sword=0, tier=9)
        second = boss_state(combat_state(boss_hp=84180, turn=8), hp=30000)
        measure.observe(second, second.opponents[0])
        state = session_state(mana=0, rage=0)
        state, _ = confirmed_reset_view(state)
        engine = BasicPolicyEngine(g4_config(), galaxy_reasoning=True)
        baseline = engine.decide(state, pet_skill_capability=capability())
        import time
        now = time.perf_counter_ns()
        problem = build_problem(
            packet(state, engine.config, baseline, capability(), None, True),
            run_id='SYNTHETIC_G4_MEASURED', generation=1,
            observed_ns=now, read_end_ns=now)
        measured = problem.facts.plain()['g4_measured']
        self.assertEqual(measured['per_tier'], {'9': 54180})
        self.assertEqual(measured['casts'], 1)
        self.assertEqual(measured['bound'], 'RUN_MIN_BOSS_HP_DROP_ZERO_SWORD_TRIGGER_ONLY')
        problem2 = build_problem(
            packet(state, basic_policy_config(GameplayConfig()),
                baseline, capability(), None, True),
            run_id='SYNTHETIC_G4_MEASURED', generation=1,
            observed_ns=now, read_end_ns=now)
        self.assertNotIn('g4_measured', problem2.facts.plain())


if __name__ == '__main__':
    unittest.main()
