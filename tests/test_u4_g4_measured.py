"""D-U4 G4 live-measure tactics: per-tier passive-trigger damage measured from
live boss HP drops, shared across a run's matches on the opt-in route, and
consumed as serialized facts so host and worker plan identically."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import unittest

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


class G4PlanMeasuredTests(unittest.TestCase):
    def test_a_measured_exact_tier_at_or_above_boss_hp_prefers_the_killtrigger(self):
        seen = 0
        for case, state, moves in denial_states():
            minimum = min(m.sword_risk.opponent_sword_reply_effective_max for m in moves)
            activated = [m for m in moves
                if m.sword_risk.opponent_sword_reply_effective_max == minimum
                and milestone(m.total.total_effective)]
            if not activated:
                continue
            measured = dict(per_tier={t: 999_999_999 for t in (9, 10, 11, 12, 13)}, casts=5)
            plan = plan_g4(state, moves, reasoning=False, clock=lambda: 0, measured=measured)
            self.assertEqual(plan.step, 'MEASURED_KILLTRIGGER')
            self.assertEqual(plan.facts['killtrigger_candidates'], len(activated))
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
                per_tier={str(t): 999_999_999 for t in (9, 10, 11, 12, 13)}, casts=5)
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
        self.assertEqual(measured['bound'], 'BOSS_HP_DROP_LOWER_BOUND_ZERO_SWORD_TRIGGER_ONLY')
        problem2 = build_problem(
            packet(state, basic_policy_config(GameplayConfig()),
                baseline, capability(), None, True),
            run_id='SYNTHETIC_G4_MEASURED', generation=1,
            observed_ns=now, read_end_ns=now)
        self.assertNotIn('g4_measured', problem2.facts.plain())


if __name__ == '__main__':
    unittest.main()
