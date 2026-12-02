"""Support-card plan (D-C1..D-C5): library allowlist, one card per turn, top-up, heal, reflect."""
from types import SimpleNamespace
import unittest

from pokiguard_v2.card_effects import plan_support_card, usable_support_cards


def card(element, ref, value, cost=0, **kw):
    base = dict(element_type=element, card_id=ref, value=value, condition_use=cost, count=5, ui_interactable=True,
                is_placeholder=False, action_pending=False, has_used_this_turn=False, has_used_this_match=False)
    base.update(kw)
    return SimpleNamespace(**base)


def state(hp=80_000, max_hp=100_000, mana=300, shield=0):
    return SimpleNamespace(player=SimpleNamespace(hp=hp, max_hp=max_hp, mana=mana, shield=shield))


MANA, RAGE = card("MANA", 1, 101), card("POWER", 2, 50)
HEAL_250, HEAL_CELL = card("HEALTH", 3, 252), card("HEAL_CELL", 17, 50)
HEAL_20 = card("HEAL_PCT", 19, 20)
REFLECT = card("REFLECT_FULL", 27, 101, cost=200)


class SupportCardTests(unittest.TestCase):
    def test_only_library_cards_and_one_support_card_per_turn(self):
        stranger = card("MANA", 999, 500)
        self.assertEqual([MANA], usable_support_cards([MANA, stranger], mana=0))
        used = card("POWER", 2, 50, has_used_this_turn=True)
        self.assertEqual([], usable_support_cards([MANA, used], mana=0))
        self.assertEqual([], usable_support_cards([card("HEAL_CELL", 17, 50, has_used_this_match=True)], mana=0))

    def test_the_engine_card_state_shape_is_accepted(self):
        engine_card = SimpleNamespace(element_type="MANA", card_id=1, value=101, condition_use=None, count=None,
            interactable=True, is_placeholder=False, action_pending=False, has_used_this_turn=False,
            has_used_this_match=False)
        self.assertEqual([engine_card], usable_support_cards([engine_card], mana=0))

    def test_top_up_mana_or_rage_so_the_skill_fires_this_turn(self):
        advice = plan_support_card(state(), [MANA, RAGE], missing_mana=80)
        self.assertEqual(("MANA", "TOP_UP_FOR_SKILL"), (advice.family, advice.reason))
        advice = plan_support_card(state(), [MANA, RAGE], missing_rage=40)
        self.assertEqual("RAGE", advice.family)
        self.assertIsNone(plan_support_card(state(), [MANA], missing_mana=150))  # 101 cannot cover 150

    def test_low_hp_uses_the_smallest_sufficient_heal_and_keeps_heal_cell(self):
        advice = plan_support_card(state(hp=34_000), [HEAL_250, HEAL_20, HEAL_CELL])
        self.assertIs(HEAL_20, advice.card)  # 20% covers the gap to 35%; Hồi Sinh Tế Bào is kept
        advice = plan_support_card(state(hp=10_000), [HEAL_250, HEAL_CELL])
        self.assertIs(HEAL_CELL, advice.card)  # nothing smaller is enough

    def test_a_boss_hit_of_half_the_bar_triggers_a_heal(self):
        advice = plan_support_card(state(hp=60_000), [HEAL_20, HEAL_CELL], boss_hit_upper=40_000)
        self.assertEqual("HEAL_BOSS_THREAT", advice.reason)

    def test_reflect_when_the_boss_skill_is_ready_without_starving_the_pet_skill(self):
        advice = plan_support_card(state(mana=450), [REFLECT], boss_skill_ready=True, protect_skill_mana=200)
        self.assertEqual("REFLECT", advice.family)
        self.assertIsNone(plan_support_card(state(mana=300), [REFLECT], boss_skill_ready=True, protect_skill_mana=200))
        advice = plan_support_card(state(mana=300), [REFLECT], needs_resource_gems=True, boss_swords=8)
        self.assertEqual("REFLECT_MANY_BOSS_SWORDS", advice.reason)



class EngineSupportCardTests(unittest.TestCase):
    def test_reasoning_tops_up_mana_with_a_card_that_spends_no_turn(self):
        from dataclasses import replace
        from pokiguard_v2.basic_policy import BasicPolicyEngine, PolicyAction
        from pokiguard_v2.pet_configuration import basic_policy_config
        from tests.test_galaxy import galaxy_config
        from tests.test_galaxy_burst import board, cap, scattered, state as burst_state
        from tests.test_phase3c1_pet_skill_policy import attack_card
        from pokiguard_v2.state import GemType
        s = burst_state(board((GemType.SHIELD, GemType.HEALTH), scattered([GemType.MANA] * 6)), mana=150, rage=250)
        mana_card = replace(attack_card(), element_type="MANA", card_id=1, value=101, condition_use=0, count=10,
                            interactable=True, has_used_this_turn=False, has_used_this_match=False,
                            action_pending=False, is_placeholder=False, name="Hồi mana")
        s = replace(s, cards=(mana_card,))
        engine = BasicPolicyEngine(basic_policy_config(galaxy_config()), galaxy_reasoning=True, support_cards=True)
        decision = engine.decide(s, pet_skill_capability=cap("GALAXY_AQUAR"))
        self.assertIs(PolicyAction.CAST, decision.action)
        self.assertEqual("SUPPORT_CARD_TOP_UP_FOR_SKILL", decision.trace.policy_step)
        self.assertFalse(decision.consumes_turn); self.assertTrue(decision.requires_state_reread)
        self.assertEqual(mana_card.object_address, decision.card_object_address)
        off = BasicPolicyEngine(basic_policy_config(galaxy_config()), galaxy_reasoning=True)
        self.assertNotEqual("SUPPORT_CARD_TOP_UP_FOR_SKILL", off.decide(s, pet_skill_capability=cap("GALAXY_AQUAR")).trace.policy_step)


if __name__ == '__main__':
    unittest.main()
