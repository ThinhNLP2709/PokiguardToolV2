"""U5 refill: unknown cells are hazards and bounds, never a distribution or a safety proof."""
import unittest

from pokiguard_v2.board_simulator import evaluate_all_moves
from pokiguard_v2.reasoning_refill import compare, refill_hazard
from tests.test_u4_g4_measured import denial_states


class RefillTests(unittest.TestCase):
    def test_post_move_boards_report_bounds_without_probability(self):
        seen = 0
        for case, state, moves in denial_states():
            for move in moves[:5]:
                hazard = refill_hazard(move.result)
                self.assertIsNone(hazard['probability']); self.assertFalse(hazard['safety_certified'])
                self.assertGreaterEqual(hazard['unknown_cells'], 0)
                self.assertIn(hazard['status'], ('NO_UNKNOWN_CELLS', 'HAZARD', 'NO_KNOWN_ONE_CELL_HAZARD'))
                seen += 1
        self.assertGreater(seen, 0)

    def test_compare_classes(self):
        self.assertEqual('MORE_HAZARD', compare(dict(effective_swords=1), dict(effective_swords=3)))
        self.assertEqual('SAME_HAZARD', compare(dict(effective_swords=2), dict(effective_swords=2)))
        self.assertEqual('UNKNOWN', compare(None, dict(effective_swords=2)))


if __name__ == '__main__':
    unittest.main()
