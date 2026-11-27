"""U4c: on the common route G2 keeps its Shield-on-board tactic; the common core may not collect more Shield."""
from types import SimpleNamespace as NS
import unittest

from pokiguard_v2.basic_policy import PlayStyle, PolicyAction
from pokiguard_v2.reasoning_common_selection import galaxy_strategy_allows


def decision(step, *, shield=0, mana=0, missing_mana=100):
    candidate = NS(sword_effective=0, known_sword_consumed=0, safe=True, known_mana_gain=mana, known_rage_gain=0,
                   total_resources=(('shield', shield, shield), ('mana', mana, mana)))
    return NS(action=PolicyAction.SWAP, trace=NS(policy_step=step, selected_candidate=candidate,
                                                 missing_mana=missing_mana, missing_rage=0))


class G2GuardTests(unittest.TestCase):
    config = NS(play_style=PlayStyle.GALAXY)

    def test_g2_rejects_a_proposal_that_eats_more_shield(self):
        base = decision('GALAXY_G2_RESOURCE', shield=0, mana=3)
        self.assertFalse(galaxy_strategy_allows(self.config, base, decision('X', shield=3, mana=3)))
        self.assertTrue(galaxy_strategy_allows(self.config, base, decision('X', shield=0, mana=4)))

    def test_other_galaxy_pets_keep_the_old_order(self):
        base = decision('GALAXY_G1_RESOURCE', shield=0, mana=3)
        self.assertTrue(galaxy_strategy_allows(self.config, base, decision('X', shield=3, mana=3)))


if __name__ == '__main__':
    unittest.main()
