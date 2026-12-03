"""G5 Galaxy Aquar / G17 Galaxy Hollyfrost Fox (B19): card identity, BASIC target guard, reasoning holds."""
from dataclasses import replace
import unittest

from pokiguard_v2.basic_policy import PolicyAction
from pokiguard_v2.board_simulator import evaluate_all_moves
from pokiguard_v2.galaxy_profiles import current_profile
from pokiguard_v2.state import BoardState, CellState, GemType
from tests.test_galaxy_glank import facts
from tests.test_galaxy_pet_reasoning import cap as base_cap, history, policy, state as base_state


def cap(element):
    return replace(base_cap(element), effective_mana_cost=200, effective_power_cost=150)


def board(background, targets=(), lines=()):
    """Two-gem checkerboard (no Sword, no 3-line) with isolated target gems placed on it."""
    a, b = background
    grid = [[a if (r + c) % 2 == 0 else b for c in range(8)] for r in range(8)]
    for r, c, gem in tuple(targets) + tuple(lines):
        grid[r][c] = gem
    return BoardState(tuple(tuple(CellState(r, c, grid[r][c], 1) for c in range(8)) for r in range(8)))


def state(cells, mana=1000, rage=250, turn=9):
    """Healthy player and a calm boss (no Rage stored), so protection does not decide the cast."""
    s = base_state(mana, rage, turn)
    own = replace(s.player, hp=s.player.max_hp)
    boss = replace(s.opponents[0], power=0, mana=0, attack=2000, shield=0)
    return replace(s, board=cells, player=own, opponents=(boss,), participants=(own, boss))


SPREAD = ((0, 0), (0, 4), (2, 2), (2, 6), (4, 0), (4, 4), (6, 2), (6, 6))


def scattered(gems):
    return tuple((r, c, gem) for (r, c), gem in zip(SPREAD, gems))


class IdentityTests(unittest.TestCase):
    def test_b19_cards_map_to_the_user_aliases(self):
        s = state(board((GemType.SHIELD, GemType.HEALTH)))
        self.assertEqual("G5", current_profile(cap("GALAXY_AQUAR"), s.battle.session_key).alias)
        self.assertEqual("G17", current_profile(cap("GALAXY_FROSTFOX"), s.battle.session_key).alias)


class BasicTargetGuardTests(unittest.TestCase):
    def test_basic_fires_only_with_target_gems_on_the_board(self):
        with_targets = state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA, GemType.DRAIN])))
        empty = state(board((GemType.SHIELD, GemType.HEALTH)))
        engine = policy(enabled=False)
        self.assertIs(PolicyAction.PET_SKILL, engine.decide(with_targets, pet_skill_capability=cap("GALAXY_AQUAR")).action)
        self.assertIsNot(PolicyAction.PET_SKILL, engine.decide(empty, pet_skill_capability=cap("GALAXY_AQUAR")).action)


class ReasoningBurstTests(unittest.TestCase):
    def decide(self, engine, s, element="GALAXY_AQUAR", count=0):
        last = s.battle.turn_number - 2 if count else None
        return engine.decide(s, pet_skill_capability=cap(element), skill_rush_match_context=history(s, count, last))

    def test_a_full_board_fires_at_once(self):
        s = state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA] * 6 + [GemType.DRAIN] * 2)))
        result = self.decide(policy(), s)
        self.assertEqual("GALAXY_G5_FIRE_FULL_BOARD", result.trace.policy_step)
        self.assertEqual({"mana": 6, "drain": 2}, facts(result)["target_counts"])

    def test_few_targets_hold_with_a_target_preserving_swap_then_fire_at_the_limit(self):
        from pokiguard_v2.galaxy_burst import HOLD_LIMIT
        s = state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA] * 2 + [GemType.DRAIN] * 2)))
        engine = policy()
        for hold in range(HOLD_LIMIT):
            result = self.decide(engine, s)
            self.assertEqual("GALAXY_G5_HOLD_FOR_TARGETS", result.trace.policy_step)
            self.assertIs(PolicyAction.SWAP, result.action)
            (chosen,) = [m for m in evaluate_all_moves(s.board) if m.move == result.move]
            self.assertEqual(0, chosen.total.cells(GemType.MANA) + chosen.total.cells(GemType.DRAIN))
            self.assertEqual(0, chosen.sword_effective)
        self.assertEqual("GALAXY_G5_FIRE_HOLD_LIMIT", self.decide(engine, s).trace.policy_step)

    def test_no_hold_when_a_boss_drain_could_make_the_cast_unaffordable(self):
        from unittest.mock import patch
        s = state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA] * 2 + [GemType.DRAIN])),
                  mana=200, rage=150)
        with patch("pokiguard_v2.galaxy_burst.drain_reply_possible", return_value=True):
            result = self.decide(policy(), s)
        self.assertIs(PolicyAction.PET_SKILL, result.action)
        self.assertEqual("GALAXY_G5_FIRE_NO_SAFE_HOLD", result.trace.policy_step)
        roomy = state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA] * 2 + [GemType.DRAIN])))
        with patch("pokiguard_v2.galaxy_burst.drain_reply_possible", return_value=True):
            self.assertEqual("GALAXY_G5_HOLD_FOR_TARGETS", self.decide(policy(), roomy).trace.policy_step)

    def test_drain_reply_scan(self):
        from pokiguard_v2.galaxy_burst import drain_reply_possible
        line = board((GemType.SHIELD, GemType.HEALTH), (), ((5, 0, GemType.DRAIN), (5, 1, GemType.DRAIN),
                                                          (5, 3, GemType.DRAIN)))
        self.assertTrue(drain_reply_possible(line.cells))
        self.assertFalse(drain_reply_possible(board((GemType.SHIELD, GemType.HEALTH),
                                                    scattered([GemType.DRAIN] * 3)).cells))

    def test_third_cast_bursts_the_seals(self):
        s = state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA] * 2 + [GemType.DRAIN])))
        self.assertEqual("GALAXY_G5_FIRE_SEAL_BURST", self.decide(policy(), s, count=2).trace.policy_step)

    def test_g17_freezes_with_nine_tails_even_on_a_thin_board(self):
        s = state(board((GemType.SHIELD, GemType.RAGE), scattered([GemType.HEALTH, GemType.DRAIN])))
        engine = policy()
        self.decide(engine, s, "GALAXY_FROSTFOX")
        engine._burst_planner.tail_health = 9 * 12
        result = self.decide(engine, s, "GALAXY_FROSTFOX")
        self.assertEqual("GALAXY_G17_FIRE_FREEZE", result.trace.policy_step)
        self.assertEqual(0, engine._burst_planner.tail_health)

    def test_measured_per_hit_damage_proves_a_kill_on_a_thin_board(self):
        s = state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA, GemType.DRAIN])))
        engine = policy()
        self.decide(engine, s)
        engine._burst_planner.measure.samples = [60_000, 70_000]
        engine._burst_planner.measure.sample_total = 2
        pending = self.decide(engine, s)
        self.assertNotEqual("GALAXY_G5_FIRE_MEASURED_KILL", pending.trace.policy_step)  # boss not evolved yet
        self.assertEqual("BOSS_EVOLUTION_PENDING", facts(pending).get("kill_blocked"))
        engine._burst_planner.measure.evolved = True
        result = self.decide(engine, s)
        self.assertEqual("GALAXY_G5_FIRE_MEASURED_KILL", result.trace.policy_step)
        self.assertGreaterEqual(facts(result)["kill_damage_lower_bound"], facts(result)["kill_effective_hp"])

    def test_no_target_gems_means_no_cast_and_charging_continues(self):
        s = state(board((GemType.SHIELD, GemType.HEALTH)))
        result = self.decide(policy(), s)
        self.assertIsNot(PolicyAction.PET_SKILL, result.action)



class ServerCounterTests(unittest.TestCase):
    def turn_end(self, s, a, b, c, seq=40):
        from pokiguard_v2.server_event_evidence import project_server_event
        envelope = dict(type='MATCH_TURN_END', matchId=s.battle.match_id, matchPayload=dict(srvSeq=seq, turnNumber=20,
            playersStateDelta={s.battle.local_username: dict(gxA=a, gxB=b, gxC=c, hp=1)}))
        project_server_event(envelope, expected_match_id=s.battle.match_id, raw_sha256='a' * 64)

    def test_g17_uses_the_server_tail_count_for_the_freeze(self):
        s = state(board((GemType.SHIELD, GemType.RAGE), scattered([GemType.HEALTH, GemType.DRAIN])))
        s = replace(s, battle=replace(s.battle, local_username='Hoang Thien De'))
        self.turn_end(s, 9, 0, 4)
        result = ReasoningBurstTests.decide(self, policy(), s, "GALAXY_FROSTFOX")
        self.assertEqual("GALAXY_G17_FIRE_FREEZE", result.trace.policy_step)
        self.assertEqual("SERVER_MATCH_TURN_END_GXA", facts(result)["tail_support"])
        self.assertEqual(4, facts(result)["health_toward_next_tail"])

    def test_g5_reads_seals_and_armor_from_the_server(self):
        s = state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA] * 2 + [GemType.DRAIN])))
        s = replace(s, battle=replace(s.battle, local_username='Hoang Thien De 2'))
        self.turn_end(s, 2, 1, 1, seq=41)
        result = ReasoningBurstTests.decide(self, policy(), s)
        self.assertEqual("GALAXY_G5_FIRE_SEAL_BURST", result.trace.policy_step)
        f = facts(result)
        self.assertEqual(("SERVER_MATCH_TURN_END_GXA", 1, True), (f["seal_support"], f["armor_turns_left"], f["armor_up"]))



class TailPreferenceTests(unittest.TestCase):
    def test_g17_charging_prefers_health_and_g1_g3_rank_is_unchanged(self):
        from types import SimpleNamespace
        from pokiguard_v2.galaxy_burst import GalaxyBurstPlanner
        from pokiguard_v2.galaxy_cycle import GalaxyCyclePlanner
        move = SimpleNamespace(total=SimpleNamespace(cells=lambda gem: 4 if gem is GemType.HEALTH else 0))
        burst = GalaxyBurstPlanner()
        self.assertEqual(0, burst._move_preference(move))  # outside G17 charging
        burst._charging_alias = "G17"
        self.assertEqual(-4, burst._move_preference(move))
        burst._charging_alias = "G5"
        self.assertEqual(0, burst._move_preference(move))
        self.assertEqual(0, GalaxyCyclePlanner()._move_preference(move))

    def test_g17_support_moves_eat_health_before_shield_at_full_hp(self):
        s = state(board((GemType.SHIELD, GemType.RAGE), (), ((3, 0, GemType.HEALTH), (3, 1, GemType.HEALTH),
                  (2, 2, GemType.HEALTH))), mana=0, rage=0)
        result = ReasoningBurstTests.decide(self, policy(), s, "GALAXY_FROSTFOX")
        self.assertIs(PolicyAction.SWAP, result.action)
        (chosen,) = [m for m in evaluate_all_moves(s.board) if m.move == result.move]
        best = max(m.total.cells(GemType.HEALTH) for m in evaluate_all_moves(s.board) if m.sword_effective == 0)
        self.assertEqual(best, chosen.total.cells(GemType.HEALTH))



class FirstSkillManaTests(unittest.TestCase):
    def test_before_the_first_skill_mana_or_drain_comes_before_rage(self):
        lines = ((3, 0, GemType.MANA), (3, 1, GemType.MANA), (4, 2, GemType.MANA),
                 (6, 0, GemType.RAGE), (6, 1, GemType.RAGE), (7, 2, GemType.RAGE))
        s = state(board((GemType.SHIELD, GemType.HEALTH), (), lines), mana=50, rage=50)
        result = ReasoningBurstTests.decide(self, policy(), s)
        (chosen,) = [m for m in evaluate_all_moves(s.board) if m.move == result.move]
        self.assertGreater(chosen.total.cells(GemType.MANA), 0)



class BossResourceLineTests(unittest.TestCase):
    def test_the_line_scan_covers_mana_as_well_as_drain(self):
        from pokiguard_v2.galaxy_burst import drain_reply_possible
        mana = board((GemType.SHIELD, GemType.HEALTH), (), ((5, 0, GemType.MANA), (5, 1, GemType.MANA),
                                                          (5, 3, GemType.MANA)))
        self.assertTrue(drain_reply_possible(mana.cells, GemType.MANA))
        self.assertFalse(drain_reply_possible(mana.cells, GemType.DRAIN))


if __name__ == '__main__':
    unittest.main()
