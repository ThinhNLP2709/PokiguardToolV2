"""D-U4 live-measure tactics: within-run cast measurement, measured one-shot
holds and the capped-Rage post-evolution Sword conversion for G2."""
import json
from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import patch

from pokiguard_v2.board_simulator import evaluate_all_moves
from pokiguard_v2.galaxy_cycle import GalaxyCyclePlanner
from pokiguard_v2.galaxy_glank import CastMeasure, GlankPlanner
from pokiguard_v2.state import GemType
from tests.test_galaxy_glank import replay_state
from tests.test_phase3c1_pet_skill_policy import session_state
from tests.test_phase3c3_skill_rush_policy import (
    FAILED_B1_TURN_13_ROWS, board_from_names,
)

CASES = json.loads(
    (Path(__file__).parent / "fixtures/galaxy_glank_20261115/replay.json").read_text())["cases"]


def t13_state(**overrides):
    state = session_state(mana=250, rage=250, boss_hp=overrides.pop("boss_hp", 300_000))
    board = board_from_names(FAILED_B1_TURN_13_ROWS)
    return replace(state, board=board, **overrides)


def with_boss(state, *, hp, max_hp=1_200_000, shield=0):
    # Live snapshots always publish the boss Shield; killshots must cover HP + Shield.
    boss = replace(state.opponents[0], hp=hp, max_hp=max_hp, power=0, shield=shield)
    return replace(state, opponents=(boss,), participants=(state.player, boss))


def at_turn(state, turn):
    return replace(state, battle=replace(state.battle, turn_number=turn))


# Kill tactics after the boss evolution; the Chinh Phục evolution rule is tested on its own.
@patch("pokiguard_v2.galaxy_glank.CONQUEST_EVOLUTION_REQUIRED", False)
class G2MeasuredKillshotTests(unittest.TestCase):
    def test_cast_hp_drop_is_measured_and_enables_a_certified_killshot(self):
        planner = GlankPlanner()
        first = with_boss(at_turn(t13_state(), 7), hp=300_000)
        decision = planner.decide(first, (), can_cast=True, missing_mana=0, missing_rage=0,
                                  protection_ratio=None, pass_allowed=True)
        self.assertEqual(decision.step, "GALAXY_G2_FIRE_NOMINAL_FINISH")
        self.assertIsNotNone(planner.measure.pending)
        followup = with_boss(at_turn(t13_state(), 8), hp=150_000)
        decision = planner.decide(followup, (), can_cast=True, missing_mana=0, missing_rage=0,
                                  protection_ratio=None, pass_allowed=True)
        self.assertEqual(decision.step, "GALAXY_G2_FIRE_MEASURED_KILLSHOT")
        self.assertEqual(decision.facts["measured_casts"], 1)
        self.assertAlmostEqual(decision.facts["measured_damage_per_shield"], 150_000 / 13, places=3)
        self.assertEqual(decision.facts["measured_damage_bound"], "BOSS_HP_DROP_LOWER_BOUND")

    def test_measured_shortfall_holds_then_releases_at_the_bound(self):
        planner = GlankPlanner()
        planner.measure.samples = [40_000]
        state = with_boss(at_turn(t13_state(), 7), hp=600_000)
        decision = planner.decide(state, evaluate_all_moves(state.board), can_cast=True,
                                missing_mana=0, missing_rage=0, protection_ratio=None,
                                pass_allowed=True)
        self.assertIn(decision.step, ("GALAXY_G2_SETUP_KILLSHOT", "GALAXY_G2_FIRE_SHIELDS_AT_RISK"))
        planner2 = GlankPlanner()
        planner2.measure.samples = [40_000]
        planner2.decide(state, (), can_cast=True, missing_mana=0, missing_rage=0,
                        protection_ratio=None, pass_allowed=True)
        planner2.killshot_holds = 8
        decision = planner2.decide(at_turn(state, 8), (), can_cast=True, missing_mana=0,
                                   missing_rage=0, protection_ratio=None, pass_allowed=True)
        self.assertEqual(decision.step, "GALAXY_G2_FIRE_KILLSHOT_HOLD_LIMIT")

    def test_boss_shield_raises_the_measured_killshot_threshold(self):
        planner = GlankPlanner()
        planner.measure.samples = [40_000]
        board_state = at_turn(t13_state(), 7)
        predicted = 40_000 * planner.decide(with_boss(board_state, hp=100_000), (), can_cast=True,
            missing_mana=0, missing_rage=0, protection_ratio=None,
            pass_allowed=True).facts["shield_effective"]
        for shield, expected in ((0, True), (predicted, False)):
            with self.subTest(shield=shield):
                planner = GlankPlanner()
                planner.measure.samples = [40_000]
                decision = planner.decide(with_boss(board_state, hp=predicted - 1, shield=shield), (),
                    can_cast=True, missing_mana=0, missing_rage=0, protection_ratio=None,
                    pass_allowed=True)
                self.assertEqual(decision.step == "GALAXY_G2_FIRE_MEASURED_KILLSHOT", expected)
                self.assertEqual(decision.facts["boss_effective_hp"], predicted - 1 + shield)

    def test_unpublished_boss_shield_cannot_certify_a_killshot(self):
        planner = GlankPlanner()
        planner.measure.samples = [40_000]
        decision = planner.decide(with_boss(at_turn(t13_state(), 7), hp=1, shield=None), (),
            can_cast=True, missing_mana=0, missing_rage=0, protection_ratio=None, pass_allowed=True)
        self.assertNotEqual(decision.step, "GALAXY_G2_FIRE_MEASURED_KILLSHOT")
        self.assertIsNone(decision.facts["boss_effective_hp"])

    def test_the_per_shield_bound_keeps_the_smallest_recorded_sample(self):
        measure = CastMeasure()
        for turn, (before, after) in enumerate(((900_000, 500_000), (500_000, 50_000), (800_000, 350_000),
                (700_000, 250_000), (600_000, 150_000), (500_000, 40_000))):
            first = with_boss(at_turn(t13_state(), 10 + 2 * turn), hp=before)
            measure.observe(first, first.opponents[0])
            measure.fired(first, first.opponents[0], 10)
            second = with_boss(at_turn(t13_state(), 11 + 2 * turn), hp=after)
            measure.observe(second, second.opponents[0])
        self.assertEqual(len(measure.samples), 4)
        self.assertEqual(measure.value(), 40_000)
        self.assertEqual(measure.sample_count(), 6)

    def test_unknown_measured_damage_keeps_the_declared_fire_chain(self):
        planner = GlankPlanner()
        state = with_boss(at_turn(t13_state(), 7), hp=300_000)
        decision = planner.decide(state, (), can_cast=True, missing_mana=0, missing_rage=0,
                                  protection_ratio=None, pass_allowed=True)
        self.assertEqual(decision.step, "GALAXY_G2_FIRE_NOMINAL_FINISH")

    def test_measured_samples_do_not_cross_a_different_boss_body(self):
        planner = GlankPlanner()
        planner.measure.signature = 84180
        planner.measure.samples = [40_000]
        state = with_boss(at_turn(t13_state(), 7), hp=300_000, max_hp=999_999)
        decision = planner.decide(state, (), can_cast=True, missing_mana=0, missing_rage=0,
                                  protection_ratio=None, pass_allowed=True)
        self.assertEqual(decision.facts["measured_casts"], 0)
        self.assertIsNone(decision.facts["measured_damage_per_shield"])
        self.assertEqual(decision.step, "GALAXY_G2_FIRE_NOMINAL_FINISH")


class G2CappedRageSwordTests(unittest.TestCase):
    def sword_state(self):
        case = next(c for c in CASES if c["pet"] == "g2" and c["turn"] == 15)
        state = replay_state(case)
        board = state.board
        evals = evaluate_all_moves(board)
        swords = tuple(m for m in evals if m.sword_effective > 0 and m.sword_risk.safe
                       and m.total.effective(GemType.MANA) == 0 and m.total.effective(GemType.RAGE) == 0)
        self.assertTrue(swords)
        return state, swords

    def decide(self, planner, state, turn, hp, *, missing_mana=160):
        state = with_boss(at_turn(state, turn), hp=hp)
        state = replace(state, player=replace(state.player, mana=40, power=250))
        _, swords = self.sword_state()
        return planner.decide(state, swords, can_cast=False, missing_mana=missing_mana,
                              missing_rage=0, protection_ratio=None, pass_allowed=True)

    def test_capped_rage_sword_only_after_the_one_time_boss_evolution(self):
        planner = GlankPlanner()
        state, _ = self.sword_state()
        denied = self.decide(planner, state, 15, 300_000)
        self.assertEqual(denied.step, "GALAXY_G2_WAIT_RAGE_PRESERVE")
        self.assertEqual(denied.facts["sword_allowance"], "NONE")
        allowed = self.decide(planner, state, 16, 960_000)
        self.assertEqual(allowed.step, "GALAXY_G2_SWORD_RAGE_CAPPED")
        self.assertEqual(allowed.facts["sword_allowance"], "RAGE_CAPPED_MANA_ONLY_MISSING_POST_EVOLVE")
        self.assertTrue(allowed.facts["boss_evolve_observed"])
        self.assertTrue(allowed.facts["rage_capped"])

    def test_capped_rage_sword_requires_mana_to_be_the_only_missing_cost(self):
        planner = GlankPlanner()
        state, _ = self.sword_state()
        self.decide(planner, state, 15, 300_000)
        self.decide(planner, state, 16, 960_000)
        denied = self.decide(planner, state, 17, 900_000, missing_mana=0)
        self.assertEqual(denied.step, "GALAXY_G2_WAIT_RAGE_PRESERVE")


# Kill tactics after the boss evolution; the Chinh Phục evolution rule is tested on its own.
@patch("pokiguard_v2.galaxy_glank.CONQUEST_EVOLUTION_REQUIRED", False)
class CastMeasureTests(unittest.TestCase):
    def setUp(self):
        CastMeasure._SHARED.clear()

    def test_cycle_planner_measures_each_cast_and_marks_the_evolution(self):
        planner = GalaxyCyclePlanner()
        first = with_boss(at_turn(t13_state(), 7), hp=300_000)
        planner.observe(first)
        planner.measure.fired(first, first.opponents[0], 1)
        hit = with_boss(at_turn(t13_state(), 8), hp=100_000)
        planner.observe(hit)
        self.assertEqual(planner.measure.value(), 200_000)
        evolved = with_boss(at_turn(t13_state(), 9), hp=960_000)
        planner.observe(evolved)
        self.assertTrue(planner.measure.evolved)

    def test_evolution_heal_masked_by_cast_damage_is_still_detected(self):
        measure = CastMeasure()
        # Live Argilpus: pre-cast 71%, post-evolve exactly 80% of 1,212,567.
        pre = with_boss(at_turn(t13_state(), 7), hp=864_239, max_hp=1_212_567)
        measure.observe(pre, pre.opponents[0])
        post = with_boss(at_turn(t13_state(), 8), hp=970_053, max_hp=1_212_567)
        measure.observe(post, post.opponents[0])
        self.assertTrue(measure.evolved)

    def test_routine_regen_or_a_partial_heal_is_not_the_evolution(self):
        measure = CastMeasure()
        high = with_boss(at_turn(t13_state(), 7), hp=970_053, max_hp=1_212_567)
        measure.observe(high, high.opponents[0])
        regen = with_boss(at_turn(t13_state(), 8), hp=975_678, max_hp=1_212_567)
        measure.observe(regen, regen.opponents[0])
        self.assertFalse(measure.evolved)
        low = with_boss(at_turn(t13_state(), 9), hp=400_000, max_hp=1_212_567)
        measure.observe(low, low.opponents[0])
        partial = with_boss(at_turn(t13_state(), 10), hp=520_000, max_hp=1_212_567)
        measure.observe(partial, partial.opponents[0])
        self.assertFalse(measure.evolved)

    def test_shared_measures_carry_probed_damage_across_match_planners(self):
        store = CastMeasure.shared_store()
        first_match = GlankPlanner(measure=CastMeasure.shared("GALAXY_2"))
        fired = with_boss(at_turn(t13_state(), 7), hp=300_000)
        decision = first_match.decide(fired, (), can_cast=True, missing_mana=0,
                                      missing_rage=0, protection_ratio=None, pass_allowed=True)
        self.assertEqual(decision.step, "GALAXY_G2_FIRE_NOMINAL_FINISH")
        drop = with_boss(at_turn(t13_state(), 8), hp=150_000)
        first_match.decide(drop, (), can_cast=True, missing_mana=0, missing_rage=0,
                           protection_ratio=None, pass_allowed=True)
        # The farm controller builds a fresh planner per attempt; the shared
        # store keeps the probed bound so the next match starts informed.
        next_match = GlankPlanner(measure=CastMeasure.shared("GALAXY_2"))
        base = t13_state()
        other_session = replace(base.battle.session_key, lifecycle_epoch=2, match_id="M_OTHER")
        later = replace(base, battle=replace(base.battle, session_key=other_session,
                                             match_id="M_OTHER", turn_number=7))
        later = with_boss(later, hp=140_000)
        decision = next_match.decide(later, (), can_cast=True, missing_mana=0,
                                     missing_rage=0, protection_ratio=None, pass_allowed=True)
        self.assertEqual(decision.step, "GALAXY_G2_FIRE_MEASURED_KILLSHOT")
        self.assertEqual(decision.facts["measured_casts"], 1)
        self.assertIs(store["GALAXY_2"], next_match.measure)

    def test_a_rejected_cast_expires_instead_of_absorbing_a_later_drop(self):
        measure = CastMeasure()
        fired = with_boss(at_turn(t13_state(), 7), hp=300_000)
        measure.fired(fired, fired.opponents[0], 13)
        late = with_boss(at_turn(t13_state(), 11), hp=310_000)
        measure.observe(late, late.opponents[0])
        self.assertIsNone(measure.pending)
        self.assertEqual(measure.samples, [])



class ConquestEvolutionTests(unittest.TestCase):
    def test_no_measured_killshot_before_the_boss_evolution_is_observed(self):
        planner = GlankPlanner()
        planner.measure.samples = [40_000]
        state = with_boss(at_turn(t13_state(), 7), hp=1)
        decision = planner.decide(state, (), can_cast=True, missing_mana=0, missing_rage=0,
                                  protection_ratio=None, pass_allowed=True)
        self.assertNotEqual(decision.step, "GALAXY_G2_FIRE_MEASURED_KILLSHOT")
        planner.measure.evolved = True
        decision = planner.decide(at_turn(state, 8), (), can_cast=True, missing_mana=0, missing_rage=0,
                                  protection_ratio=None, pass_allowed=True)
        self.assertEqual(decision.step, "GALAXY_G2_FIRE_MEASURED_KILLSHOT")


if __name__ == "__main__":
    unittest.main()
