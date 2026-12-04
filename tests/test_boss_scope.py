"""Lobby-known boss island drives the boss card model (user 04/12/2026)."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pokiguard_v2 import boss_scope
from pokiguard_v2.basic_policy import BasicPolicyEngine


def groups(*names):
    return {i: SimpleNamespace(group_index=i, group_name=name, island_name=name) for i, name in enumerate(names)}


class BossScopeTests(unittest.TestCase):
    def scope(self, island, group_index, islands):
        table = groups(*islands)
        with patch.object(boss_scope, "read_chinh_phuc_room",
                   return_value=(SimpleNamespace(enemy_pet_id=153), ())), \
             patch.object(boss_scope, "read_chinh_phuc_target_metadata",
                          return_value=SimpleNamespace(pet_name="Voltlynx", island_name=island, group_name=island,
                                                       group_index=group_index)), \
             patch.object(boss_scope, "read_chinh_phuc_island_metadata", side_effect=lambda r, i: table.get(i)):
            return boss_scope.read_current_boss_scope(object())

    def test_declared_islands_and_map_order_place_the_boss(self):
        islands = ("Đảo Khởi Đầu", "Đảo Liên Minh", "Đảo Liên Minh II", "Đảo Cổ Đại", "Đảo Băng Hà")
        self.assertEqual("ANCIENT_OR_LATER", self.scope("Đảo Sấm Sét", 9, islands)["scope"])  # declared
        self.assertEqual("BEFORE_ANCIENT", self.scope("Đảo Liên Minh", 1, islands)["scope"])  # declared
        self.assertEqual("ANCIENT_OR_LATER", self.scope("Đảo Băng Hà", 4, islands)["scope"])  # after Cổ Đại
        self.assertEqual("BEFORE_ANCIENT", self.scope("Đảo Khởi Đầu", 0, islands)["scope"])
        self.assertIsNone(self.scope("Đảo Lạ", 2, ("A", "B", "C"))["scope"])  # Cổ Đại not found

    def test_engine_scope_reaches_the_planners(self):
        engine = BasicPolicyEngine(galaxy_reasoning=True, support_cards=True)
        engine.set_boss_scope("BEFORE_ANCIENT")
        self.assertEqual("BEFORE_ANCIENT", engine._cycle_planner.boss_scope)
        engine.set_boss_scope("nonsense")
        self.assertIsNone(engine._burst_planner.boss_scope)


if __name__ == '__main__':
    unittest.main()
