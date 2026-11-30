"""U9 Tier 1 lab: boss card cast frequency per boss with a fit/holdout agreement gate."""
import json
from pathlib import Path
import tempfile
import unittest

from tests.reasoning_test_paths import reasoning_temp_root
from tools.reasoning_lab.boss_entries import MIN_SAMPLES, entries, scan


def outcome(kind, seq, match, **payload):
    return dict(event='dispatcher_combat_outcome', combatOutcome=dict(evidence=dict(event_type=kind,
        server_sequence=seq, match_id=match, payload=payload)))


class BossEntryTests(unittest.TestCase):
    def test_only_boss_turns_at_or_above_cost_count_and_small_samples_stay_heuristic(self):
        with tempfile.TemporaryDirectory(dir=reasoning_temp_root()) as folder:
            rows = []
            for turn in range(6):
                rows.append(outcome('MATCH_TURN_END', 2 * turn, 'M_1', bossMana=200, bossHpMax=100,
                    currentTurnPlayer='BOSS_ID', playersStateDelta={'me': {}}))
                if turn % 2:
                    rows.append(outcome('MATCH_BOSS_ACTION', 2 * turn + 1, 'M_1', action='CARD_ATTACK'))
            rows.append(outcome('MATCH_TURN_END', 20, 'M_1', bossMana=200, bossHpMax=100,
                currentTurnPlayer='me', playersStateDelta={'me': {}}))  # our turn: not counted
            rows.append(outcome('MATCH_TURN_END', 22, 'M_1', bossMana=100, bossHpMax=100,
                currentTurnPlayer='BOSS_ID', playersStateDelta={'me': {}}))  # below cost: not counted
            path = Path(folder) / 'combat.jsonl'
            path.write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
            stats = scan([path])
        (entry,) = entries(stats).values()
        self.assertEqual(6, entry['samples']); self.assertAlmostEqual(.5, entry['cast_frequency_at_or_above_cost'])
        self.assertEqual('HEURISTIC', entry['support'])
        self.assertLess(entry['samples'], 2 * MIN_SAMPLES)

    def test_agreeing_fit_and_holdout_halves_validate(self):
        stats = {'100': {'fit': [20, 8], 'holdout': [12, 5]}, '200': {'fit': [20, 2], 'holdout': [12, 9]}}
        result = entries(stats)
        self.assertEqual('EMPIRICAL_VALIDATED', result['100']['support'])
        self.assertEqual('HEURISTIC', result['200']['support'])



class DrainEntryTests(unittest.TestCase):
    def test_stolen_amount_per_drain_cell_by_resource(self):
        from tools.reasoning_lab.boss_entries import drain_entries
        samples = {'MANA': {'fit': [30.0] * 12, 'holdout': [31.0] * 11}, 'POWER': {'fit': [20.0] * 3, 'holdout': []}}
        result = drain_entries(samples)
        self.assertEqual('EMPIRICAL_VALIDATED', result['MANA']['support'])
        self.assertEqual([30.0, 31.0], result['MANA']['per_cell'])
        self.assertEqual('HEURISTIC', result['POWER']['support'])


if __name__ == '__main__':
    unittest.main()
