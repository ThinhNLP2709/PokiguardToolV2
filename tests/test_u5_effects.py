"""U5 effect intervals: section 4.3 Drain denial classes, boss card threat, abstention."""
import unittest

from pokiguard_v2.reasoning_effects import (BOSS_CARD, Interval, boss_card_damage, card_threat, denial,
    drain_amount, drain_card_denial, readiness, resource_before_decision)


class DenialIntervalTests(unittest.TestCase):
    def classify(self, mana, threshold, *, drain=(0, 0), pump=(0, 0), cap=None):
        return readiness(resource_before_decision(mana, cap, drained=drain, self_pump=pump), threshold)

    def test_below_threshold_stays_below(self):
        self.assertEqual('NOT_READY', self.classify(100, (160, 160)))

    def test_above_threshold_but_drain_pulls_below_is_a_certain_denial(self):
        without, with_drain = self.classify(200, (160, 160)), self.classify(200, (160, 160), drain=(60, 60))
        self.assertEqual(('READY', 'NOT_READY'), (without, with_drain))
        self.assertEqual('CERTAIN', denial(with_drain, without))

    def test_partial_block_550_over_500_with_drain_100_and_pump_0_to_100(self):
        without = self.classify(550, (500, 500), pump=(0, 100))
        with_drain = self.classify(550, (500, 500), drain=(100, 100), pump=(0, 100))
        self.assertEqual(('READY', 'PARTIAL'), (without, with_drain))
        self.assertEqual('PARTIAL', denial(with_drain, without))

    def test_still_ready_in_every_scenario_has_no_blocking_value(self):
        self.assertEqual('NONE', denial(self.classify(700, (500, 500), drain=(0, 100)),
                                        self.classify(700, (500, 500))))

    def test_floor_cap_and_threshold_interval(self):
        self.assertEqual(0, resource_before_decision(50, drained=(100, 100), self_pump=(0, 0)).low)
        self.assertEqual(1792, resource_before_decision(1700, 1792, self_pump=(0, 500)).high)
        self.assertEqual('PARTIAL', self.classify(160, (150, 170)))

    def test_unknown_inputs_abstain_or_widen_instead_of_becoming_zero(self):
        self.assertEqual('UNKNOWN', self.classify(None, (160, 160)))
        self.assertEqual('UNKNOWN', readiness(Interval(10, 20), None))
        unknown_pump = resource_before_decision(100, self_pump=None)
        self.assertEqual((100, None), (unknown_pump.low, unknown_pump.high))
        self.assertEqual('PARTIAL', readiness(unknown_pump, (160, 160)))
        unknown_drain = resource_before_decision(200, drained=None, self_pump=(0, 0))
        self.assertEqual((0, 200), (unknown_drain.low, unknown_drain.high))
        self.assertEqual('UNKNOWN', denial('UNKNOWN', 'READY'))


class BossCardTests(unittest.TestCase):
    def test_damage_matches_the_live_exact_hits(self):
        self.assertEqual((10096, 10096), (boss_card_damage(2524, 30).low, boss_card_damage(2524, 30).high))
        self.assertEqual((13125, 13125), (boss_card_damage(2524, 120).low, boss_card_damage(2524, 120).high))
        self.assertEqual((10096, 13125), (boss_card_damage(2524, 97).low, boss_card_damage(2524, 97).high))
        self.assertEqual((None, None), (boss_card_damage(None, 120).low, boss_card_damage(0, 120).high))
        self.assertEqual(160, BOSS_CARD['mana_cost'])

    def test_threat_is_never_a_certain_cast_or_a_probability(self):
        boss = dict(mana=200, max_mana=1792, rage=130, attack=2524, hp=1, shield=0)
        threat = card_threat(boss, dict(hp=10000, shield=1000), tier='BEFORE_ANCIENT_ISLAND')
        self.assertEqual(('READY', 'LETHAL_POSSIBLE'), (threat['readiness'], threat['lethal']))
        self.assertFalse(threat['cast_certain']); self.assertIsNone(threat['probability'])
        self.assertEqual('NOT_LETHAL', card_threat(boss, dict(hp=292374, shield=0),
            tier='BEFORE_ANCIENT_ISLAND')['lethal'])

    def test_known_tier_below_cost_cannot_cast_but_an_unknown_tier_may_self_pump(self):
        boss = dict(mana=120, max_mana=1792, rage=0, attack=2524)
        self.assertEqual('NO_CAST', card_threat(boss, dict(hp=5000), tier='BEFORE_ANCIENT_ISLAND')['lethal'])
        unknown = card_threat(boss, dict(hp=5000), tier=None)
        self.assertEqual(('PARTIAL', 'LETHAL_POSSIBLE'), (unknown['readiness'], unknown['lethal']))
        self.assertEqual('UNKNOWN', card_threat(dict(mana=None), dict(hp=5000))['lethal'])


class DrainTests(unittest.TestCase):
    def test_boss_shield_blocks_drain_unless_hit_first(self):
        self.assertEqual((0, 0), drain_amount(3, boss_shield=500))
        self.assertEqual((0, 120), drain_amount(3, boss_shield=500, hits_boss_first=True, per_unit=(20, 40)))
        self.assertIsNone(drain_amount(3, boss_shield=0))  # unknown amount per unit

    def test_drain_denial_classes(self):
        boss = dict(mana=200, max_mana=1792, rage=0, attack=2524, shield=0)
        own = dict(hp=5000, shield=0)
        self.assertEqual('UNKNOWN', drain_card_denial(boss, own, 3, tier='BEFORE_ANCIENT_ISLAND')['denial'])
        partial = drain_card_denial(boss, own, 3, tier='BEFORE_ANCIENT_ISLAND', per_unit=(20, 40))
        self.assertEqual(('PARTIAL', 'READY', 'PARTIAL'),
            (partial['denial'], partial['without_drain'], partial['with_drain']))
        blocked = drain_card_denial(dict(boss, shield=300), own, 3, tier='BEFORE_ANCIENT_ISLAND', per_unit=(20, 40))
        self.assertEqual('NONE', blocked['denial'])


if __name__ == '__main__':
    unittest.main()
