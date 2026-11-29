"""D-U6 (29/11/2026): hold a ready skill only without a possible lethal boss card;
defer evolution only for a certified kill this turn (BASIC unchanged)."""
from dataclasses import replace
import unittest

from pokiguard_v2.board_simulator import evaluate_all_moves
from pokiguard_v2.galaxy_glank import GlankPlanner
from tests.test_u4_g2_measured import at_turn, t13_state, with_boss


def armed(state, *, mana, attack):
    boss = replace(state.opponents[0], mana=mana, max_mana=1792, attack=attack)
    return replace(state, opponents=(boss,), participants=(state.player, boss))


class SkillHoldTests(unittest.TestCase):
    def decide(self, state):
        planner = GlankPlanner()
        planner.measure.samples = [40_000]
        return planner.decide(state, evaluate_all_moves(state.board), can_cast=True, missing_mana=0,
            missing_rage=0, protection_ratio=None, pass_allowed=True)

    def test_a_possible_lethal_card_fires_the_skill_instead_of_holding(self):
        base = with_boss(at_turn(t13_state(), 7), hp=600_000)
        calm = self.decide(armed(base, mana=0, attack=1))
        self.assertIn(calm.step, ('GALAXY_G2_SETUP_KILLSHOT', 'GALAXY_G2_FIRE_SHIELDS_AT_RISK'))
        self.assertIn(calm.facts['boss_card_lethal'], ('NO_CAST', 'NOT_LETHAL'))
        danger = self.decide(armed(base, mana=400, attack=base.player.max_hp))
        self.assertEqual('LETHAL_POSSIBLE', danger.facts['boss_card_lethal'])
        self.assertEqual('GALAXY_G2_FIRE_PROTECTION', danger.step)

    def test_a_card_that_cannot_kill_keeps_the_measured_hold(self):
        base = with_boss(at_turn(t13_state(), 7), hp=600_000)
        decision = self.decide(armed(base, mana=400, attack=1))
        self.assertEqual('NOT_LETHAL', decision.facts['boss_card_lethal'])
        self.assertIn(decision.step, ('GALAXY_G2_SETUP_KILLSHOT', 'GALAXY_G2_FIRE_SHIELDS_AT_RISK'))


class EvolutionDeferralTests(unittest.TestCase):
    def test_reasoning_keeps_evolution_first_without_a_certified_kill(self):
        from pokiguard_v2.basic_policy import BasicPolicyEngine
        from pokiguard_v2.pet_configuration import GameplayConfig, basic_policy_config
        from tests.test_phase3c1_pet_skill_policy import capability, session_state
        config = basic_policy_config(GameplayConfig.from_dict(dict(play_style='galaxy_shadow_sword',
            main_pet='normal', evolution='galaxy', damage_card='pet_passive')))
        state = session_state(mana=250, rage=0)
        basic = BasicPolicyEngine(config).decide(state, pet_skill_capability=capability())
        reasoning = BasicPolicyEngine(config, galaxy_reasoning=True).decide(state, pet_skill_capability=capability())
        self.assertEqual(basic.action, reasoning.action)
        self.assertEqual(basic.trace.policy_step, reasoning.trace.policy_step)


if __name__ == '__main__':
    unittest.main()
