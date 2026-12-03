"""Diệt Thế Ấn, the boss card from Ancient Island on (user 04/12/2026)."""
from types import SimpleNamespace
import unittest

from pokiguard_v2.reasoning_effects import DIET_THE_AN, diet_the_an_threat
from pokiguard_v2.state import GemType


def cells(swords=(), drains=0, unknown=0):
    row = [SimpleNamespace(gem=GemType.SHIELD, multiplier=1)] * 8
    grid = [list(row) for _ in range(8)]
    for i, mult in enumerate(swords):
        grid[0][i] = SimpleNamespace(gem=GemType.SWORD, multiplier=mult)
    for i in range(drains):
        grid[1][i] = SimpleNamespace(gem=GemType.DRAIN, multiplier=1)
    for i in range(unknown):
        grid[2][i] = SimpleNamespace(gem=GemType.UNKNOWN, multiplier=None)
    return grid


class DietTheAnTests(unittest.TestCase):
    def test_declared_card(self):
        self.assertEqual((200, 100, 2, 2), (DIET_THE_AN["mana_cost"], DIET_THE_AN["rage_cost"],
                                            DIET_THE_AN["sword_attack_multiplier"], DIET_THE_AN["cooldown_turns"]))

    def test_readiness_counts_its_mana_and_rage_cards_as_possible(self):
        board = cells((1, 2))
        self.assertEqual("READY", diet_the_an_threat(dict(mana=200, rage=95, attack=1000), board)["readiness"])
        self.assertEqual("POSSIBLE", diet_the_an_threat(dict(mana=100, rage=45, attack=1000), board)["readiness"])
        self.assertEqual("NOT_READY", diet_the_an_threat(dict(mana=50, rage=200, attack=1000), board)["readiness"])
        self.assertEqual("UNKNOWN", diet_the_an_threat(dict(mana=None, rage=1, attack=1000), board)["readiness"])

    def test_damage_is_every_sword_left_at_twice_attack(self):
        threat = diet_the_an_threat(dict(mana=300, rage=150, attack=2_500), cells((1, 2, 3), drains=2))
        self.assertEqual(dict(low=30_000, high=30_000, support="USER_DECLARED"), threat["damage_if_cast"])
        self.assertEqual((6, 2), (threat["sword_load"], threat["drain_gems"]))
        open_top = diet_the_an_threat(dict(mana=300, rage=150, attack=2_500), cells((1,), unknown=3))
        self.assertIsNone(open_top["damage_if_cast"]["high"])  # unknown cells may hold more Swords


if __name__ == '__main__':
    unittest.main()
