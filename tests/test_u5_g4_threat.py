"""U5 trial switch for G4: next-boss-turn card threat raises protection, never outranks a proven kill."""
from types import SimpleNamespace
import unittest

from pokiguard_v2.galaxy_shadow_sword import milestone, plan_g4
from pokiguard_v2.reasoning_common_planner import _g4_choice
from tests.test_u4_g4_common import g4_problems
from tests.test_u4_g4_measured import TIERS, certain, denial_states


def threatened(state, *, hp, mana=600, rage=130, attack=50_000):
    boss = SimpleNamespace(**dict(vars(state.opponents[0]), mana=mana, power=rage, attack=attack, shield=0))
    player = SimpleNamespace(**dict(vars(state.player), hp=hp, shield=0))
    return SimpleNamespace(player=player, opponents=(boss,))


class G4BossTurnRulesTests(unittest.TestCase):
    def test_switch_off_keeps_decisions_and_facts(self):
        for case, state, moves in denial_states():
            off = plan_g4(state, moves, reasoning=True, clock=lambda: 0)
            explicit = plan_g4(state, moves, reasoning=True, clock=lambda: 0, boss_turn_rules=False)
            self.assertEqual((off.selected.move, off.step), (explicit.selected.move, explicit.step))
            self.assertNotIn('boss_card_threat', off.facts)

    def test_a_possible_lethal_card_raises_protection(self):
        seen = 0
        for case, state, moves in denial_states():
            high = max(state.player.max_hp, 1)
            calm = threatened(state, hp=high, attack=1)
            plain = plan_g4(calm, moves, reasoning=True, clock=lambda: 0, boss_turn_rules=True,
                boss_tier='BEFORE_ANCIENT_ISLAND')
            if plain.step in ('HEALING_COMBO', 'PROTECTING_TRIGGER', 'PROTECT'):
                continue
            danger = threatened(state, hp=high, attack=high)  # 4 x attack exceeds our HP
            plan = plan_g4(danger, moves, reasoning=True, clock=lambda: 0, boss_turn_rules=True,
                boss_tier='BEFORE_ANCIENT_ISLAND')
            self.assertEqual('LETHAL_POSSIBLE', plan.facts['boss_card_threat']['lethal'])
            self.assertTrue(plan.facts['pressure_proxy'])
            seen += 1
        self.assertGreater(seen, 0)

    @__import__("unittest.mock").mock.patch("pokiguard_v2.galaxy_glank.CONQUEST_EVOLUTION_REQUIRED", False)
    def test_a_proven_kill_still_comes_first(self):
        for case, state, moves in denial_states():
            if not any(milestone(m.total.total_effective) for m in moves):
                continue
            danger = threatened(state, hp=1000, attack=state.player.max_hp)
            plan = plan_g4(danger, moves, reasoning=True, clock=lambda: 0, measured=certain(),
                boss_turn_rules=True, boss_tier='BEFORE_ANCIENT_ISLAND')
            self.assertEqual('MEASURED_KILLTRIGGER', plan.step)
            return
        self.skipTest('no trigger case')

    def test_no_cast_below_cost_for_a_declared_tier(self):
        case, state, moves = next(iter(denial_states()))
        quiet = threatened(state, hp=1000, mana=100, attack=state.player.max_hp)
        plan = plan_g4(quiet, moves, reasoning=True, clock=lambda: 0, boss_turn_rules=True,
            boss_tier='BEFORE_ANCIENT_ISLAND')
        self.assertEqual('NO_CAST', plan.facts['boss_card_threat']['lethal'])

    def test_common_facts_switch_reaches_the_g4_choice(self):
        for problem in g4_problems():
            facts = dict(problem.facts.plain(), u5_rules=True)
            _, diag = _g4_choice(problem, facts, lambda: 0)
            _, again = _g4_choice(problem, facts, lambda: 0)
            self.assertEqual(diag, again)  # deterministic for worker and host
            return


class U5ProblemFactsTests(unittest.TestCase):
    def test_facts_and_snapshot_id_only_change_when_the_switch_is_on(self):
        import time
        from pokiguard_v2.reasoning_common_evidence import build_problem
        from tests.test_reasoning_common_evidence import fixture
        value = fixture(); now = time.perf_counter_ns()
        off = build_problem(value, run_id='U5', generation=1, observed_ns=now, read_end_ns=now)
        again = build_problem(value, run_id='U5', generation=1, observed_ns=now, read_end_ns=now, u5_rules=False)
        on = build_problem(value, run_id='U5', generation=1, observed_ns=now, read_end_ns=now, u5_rules=True)
        self.assertEqual(off.snapshot_id, again.snapshot_id)
        self.assertNotIn('boss_card_threat', off.facts.plain())
        self.assertNotEqual(off.snapshot_id, on.snapshot_id)
        threat = on.facts.plain()['boss_card_threat']
        self.assertEqual('THE_CHUONG', threat['card']); self.assertIsNone(threat['probability'])

    def test_trial_switch_needs_common_authority(self):
        from pokiguard_v2.reasoning_ui_session import _profile_trial_rules
        self.assertIs(False, _profile_trial_rules(None, object(), 'u5_rules'))



class CardDenialTests(unittest.TestCase):
    def test_a_drain_that_may_pull_the_boss_below_cost_blocks_a_lethal_card(self):
        from pokiguard_v2.state import GemType
        seen = 0
        for case, state, moves in denial_states():
            minimum = min(m.sword_risk.opponent_sword_reply_effective_max for m in moves)
            drains = [m for m in moves if m.total.effective(GemType.DRAIN) > 0
                      and m.sword_risk.opponent_sword_reply_effective_max == minimum]
            if not drains:
                continue
            danger = threatened(state, hp=1000, mana=170, attack=state.player.max_hp)
            plain = plan_g4(danger, moves, reasoning=True, clock=lambda: 0, boss_turn_rules=True,
                boss_tier='BEFORE_ANCIENT_ISLAND')
            self.assertNotEqual('CARD_DENIAL', plain.step)  # no measured Drain amount: UNKNOWN, no credit
            plan = plan_g4(danger, moves, reasoning=True, clock=lambda: 0, boss_turn_rules=True,
                boss_tier='BEFORE_ANCIENT_ISLAND', drain_per_cell=(1, 45))
            self.assertEqual('CARD_DENIAL', plan.step)
            self.assertGreater(plan.selected.total.effective(GemType.DRAIN), 0)
            seen += 1
        if seen == 0:
            self.skipTest('no native case has a minimum-reply Drain move')


if __name__ == '__main__':
    unittest.main()
