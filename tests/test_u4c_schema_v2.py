"""U4c: the common problem reader accepts v1 and additive v2 engines; the writer stays v1."""
import unittest

from pokiguard_v2.reasoning_common_problem import ENGINE_VERSIONS, VERSION, CommonIntent
from pokiguard_v2.reasoning_snapshot import FrozenJSON


def intent(engine):
    return CommonIntent('simple', FrozenJSON.of(dict(play_style='simple')), FrozenJSON.of(dict(engine=engine)),
                        FrozenJSON.of({}))


class SchemaV2Tests(unittest.TestCase):
    def test_v1_and_v2_engines_are_readable_and_v1_stays_the_writer(self):
        self.assertEqual('common_reasoning.v1', VERSION)
        for engine in sorted(ENGINE_VERSIONS):
            self.assertEqual(engine, CommonIntent.from_dict(intent(engine).to_dict()).versions.plain()['engine'])
        with self.assertRaises(ValueError):
            intent('common_reasoning.v3')


if __name__ == '__main__':
    unittest.main()
