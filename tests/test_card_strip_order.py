"""Card strip order rules (user 03/12/2026) as an extension of the accepted layout contract."""
import unittest

from pokiguard_v2.gameplay_ui import resolve_runtime_card_strip

CARRIED = (101, 102, 103, 104, 105)
SKILL = 900


def layout(*, fusion, main=None, rendered=CARRIED, count=None):
    expected = len(CARRIED) + int(fusion) + int(main is not None)
    return resolve_runtime_card_strip(selected_card_data_addresses=CARRIED, rendered_card_data_addresses=rendered,
        cards_in_hand_count=expected if count is None else count, fusion_expected=fusion,
        fusion_skill_card_data_address=None, main_skill_card_data_address=main)


class CardStripOrderTests(unittest.TestCase):
    def test_rule1_normal_pet_without_evolution_shows_only_the_carried_cards(self):
        got = layout(fusion=False)
        self.assertTrue(got.resolved)
        self.assertEqual(tuple((c, i) for i, c in enumerate(CARRIED)), got.card_slots)
        self.assertIsNone(got.fusion_slot)

    def test_rule2_fusion_first_then_the_carried_cards(self):
        got = layout(fusion=True)
        self.assertEqual(0, got.fusion_slot)
        self.assertEqual(tuple((c, i + 1) for i, c in enumerate(CARRIED)), got.card_slots)

    def test_rule3_main_pet_skill_first_then_fusion_then_carried(self):
        got = layout(fusion=False, main=SKILL, rendered=CARRIED + (SKILL,))
        self.assertTrue(got.resolved)
        self.assertEqual((0, None), (got.pet_skill_slot, got.fusion_slot))
        self.assertEqual(tuple((c, i + 1) for i, c in enumerate(CARRIED)), got.card_slots)
        both = layout(fusion=True, main=SKILL, rendered=CARRIED + (SKILL,))
        self.assertEqual((0, 1), (both.pet_skill_slot, both.fusion_slot))
        self.assertEqual(tuple((c, i + 2) for i, c in enumerate(CARRIED)), both.card_slots)

    def test_an_unexpected_card_still_fails_closed(self):
        self.assertFalse(layout(fusion=False, rendered=CARRIED + (SKILL,)).resolved)  # no main skill declared
        self.assertFalse(layout(fusion=False, main=SKILL, rendered=CARRIED + (SKILL,), count=6 + 1).resolved)


if __name__ == '__main__':
    unittest.main()
