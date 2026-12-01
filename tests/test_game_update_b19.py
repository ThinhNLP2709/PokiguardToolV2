"""B19 exact build bindings and unchanged runtime logic, separate from B1/B2."""
from __future__ import annotations

import ast
import hashlib
import importlib
from pathlib import Path
import unittest
from unittest.mock import patch

from pokiguard_v2.compatibility import profile as p
from pokiguard_v2.game_location import SUPPORTED_GAME_ASSEMBLY_SHA256

ROOT = Path(__file__).resolve().parents[1]
B19 = '2b04f6cf842233b8cc62e99a849d680ebe09be008e6aba2fc8315b52158af095'
B17 = 'bb456547ac1df7f5b036c3d738496e9c375b977a309547a80b7e7dd87b411bc7'


class B19ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = p.load_contract()
        cls.previous = p.load_json(ROOT/'src/pokiguard_v2/resources/compatibility_b17.json')
        cls.migration = p.load_json(ROOT/'tests/fixtures/compatibility/b19_migration_20261201.json')

    def test_only_exact_b19_is_builtin_and_contract_matches_it(self):
        self.assertEqual(frozenset({B19}), SUPPORTED_GAME_ASSEMBLY_SHA256)
        self.assertNotIn(B17, SUPPORTED_GAME_ASSEMBLY_SHA256)
        self.assertEqual('PetPuzzle 1.7.4-b19', self.contract['baseline'])
        self.assertEqual(B19, self.contract['identity']['files']['assembly']['sha256'])
        self.assertEqual('a5ef98ddf5b74b1cd020ecb0d87080190b1e8b50517389f26bdf483f722431c2',
                         self.contract['identity']['files']['metadata']['sha256'])

    def test_all_39_runtime_roots_use_the_new_binding_keys(self):
        expected = set()
        for name, row in self.migration['reviewed_files'].items():
            module = importlib.import_module('pokiguard_v2.' + Path(name).stem)
            for constant, (old, new) in row['constants'].items():
                if not constant.endswith('TYPE_INFO_RVA'):
                    continue
                with self.subTest(constant=constant):
                    self.assertNotEqual(old, new)
                    self.assertEqual(new, getattr(module, constant))
                    expected.add(new)
        self.assertEqual(39, len(expected))
        self.assertEqual(expected, {r['rva'] for r in self.contract['roots']})
        self.assertEqual(35, len({new-old for r in self.migration['reviewed_files'].values()
            for name, (old, new) in r['constants'].items() if name.endswith('TYPE_INFO_RVA')}))

    def test_baseline_managed_abi_and_named_typeinfo_signatures_are_preserved(self):
        self.assertEqual(self.previous['type_keys'], self.contract['type_keys'])
        self.assertEqual(self.previous['types'], self.contract['types'])
        for kind in ('header', 'enums'):
            for name, value in self.previous[kind].items():
                self.assertEqual(value, self.contract[kind][name], name)
        identities = lambda c: {r['name']: r['signature'] for r in c['roots']}
        self.assertEqual(identities(self.previous), identities(self.contract))
        self.assertEqual(self.previous['native_signatures'], self.contract['native_signatures'])
        self.assertEqual(set(self.previous['native_methods']), set(self.contract['native_methods']))
        self.assertEqual(1724, len(self.contract['enums']))
        self.assertEqual(55, len(self.contract['types']))
        self.assertEqual(69, len(self.contract['native_methods']))

    def test_source_shape_changes_only_the_reviewed_constants(self):
        for name, record in self.migration['reviewed_files'].items():
            tree = ast.parse((ROOT/name).read_bytes())
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    if ast.get_docstring(node):
                        node.body = node.body[1:]
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and
                        t.id in record['constants'] for t in node.targets):
                    node.value = ast.Constant(None)
            shape = ast.dump(tree, include_attributes=False).encode()
            self.assertEqual(record['baseline_ast_sha256'], hashlib.sha256(shape).hexdigest(), name)

    def test_native_bridge_is_one_consistent_exact_build(self):
        from pokiguard_v2 import native_card_ui as native
        self.assertEqual(0x46C61C0, native._COMPONENT_GO_ICALL)
        self.assertEqual((0x1CF60FC, 'f6c301740d488bcbe8276155fe488bd8eb03488b1b4885db'),
                         native._UNMARSHAL_SIGNATURE)
        self.assertEqual([native._COMPONENT_GO_ICALL, *native._UNMARSHAL_SIGNATURE],
                         self.contract['native_bridge'])

    def test_old_contract_profile_cannot_be_rebound_to_b19(self):
        from tests.test_compatibility_migration import baseline_profile
        previous = baseline_profile(self.previous).to_dict()
        with self.assertRaisesRegex(p.CompatibilityError, 'PROFILE_CONTRACT_MISMATCH'):
            p.RuntimeProfile.from_dict(previous, self.contract)
        previous['contract_sha256'] = p.digest(self.contract)
        previous['identity'] = self.contract['identity']
        with self.assertRaisesRegex(p.CompatibilityError, 'PROFILE_BINDINGS_INVALID'):
            p.RuntimeProfile.from_dict(previous, self.contract)

    def test_b19_install_does_not_download_or_apply_a_profile(self):
        from pokiguard_v2.compatibility.service import migrate
        from pokiguard_v2.game_location import GameExecutableSelection
        from tempfile import TemporaryDirectory
        from tests.reasoning_test_paths import reasoning_temp_root
        with TemporaryDirectory(dir=reasoning_temp_root()) as temporary:
            root = Path(temporary)
            selection = GameExecutableSelection(root/'game', root/'game/PetPuzzle-1.7.4.exe', (1,7,4))
            with patch('pokiguard_v2.game_location.resolve_game_executable', return_value=selection), \
                 patch('pokiguard_v2.compatibility.service.install_identity', return_value=self.contract['identity']), \
                 patch('pokiguard_v2.compatibility.toolchain.dump') as dump, \
                 patch('pokiguard_v2.compatibility.probe.live_probe') as probe:
                result = migrate(selection.executable, root=root/'compatibility')
            self.assertEqual('builtin', result.status)
            dump.assert_not_called()
            probe.assert_not_called()
            self.assertFalse((root/'compatibility').exists())


class B19LocalReverseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = ROOT/'reverse/reverse_1.7.4-b19'
        if not (cls.directory/'script.json').is_file():
            raise unittest.SkipTest('local B19 reverse is not installed')
        from pokiguard_v2.compatibility.exports import dumper_script, dumper_types
        cls.script = dumper_script(str(cls.directory))
        cls.types = dumper_types(str(cls.directory))

    def test_reverse_identifies_exact_version_19_and_each_typeinfo(self):
        from pokiguard_v2.compatibility.exports import unique
        versions = [row for (image, name), row in self.types.items() if image == 'Assembly-CSharp'
                    and 'public const string VERSION = "1.7.4.19";' in row['text']]
        self.assertEqual(1, len(versions))
        for row in p.load_contract()['roots']:
            current = unique(self.script['ScriptMetadata'], row['name'])
            self.assertEqual((row['rva'], row['signature']), (current['Address'], current['Signature']))

    def test_coop_stats_and_callback_keep_their_exact_owner(self):
        from pokiguard_v2.compatibility.exports import unique
        from pokiguard_v2.il2cpp_external import ACTIVE_PLAYER_STATS_TYPE_INFO_RVA
        coop = unique(self.script['ScriptMetadata'], 'Active.PlayerStats_TypeInfo')
        pvp = unique(self.script['ScriptMetadata'], 'ActivePVP.PlayerStats_TypeInfo')
        self.assertEqual(ACTIVE_PLAYER_STATS_TYPE_INFO_RVA, coop['Address'])
        self.assertNotEqual(coop['Address'], pvp['Address'])
        callback = unique(self.script['ScriptMethod'], 'ChatService.<>c__DisplayClass328_0$$<OnWebSocketMessage>b__0')
        self.assertGreater(callback['Address'], 0)
        fields = self.types['Assembly-CSharp', 'ChatService.<>c__DisplayClass328_0']['fields']
        self.assertEqual({'type':'string', 'offset':0x18}, fields['json'])
        self.assertEqual({'type':'ChatMessageDTO', 'offset':0x20}, fields['message'])


if __name__ == '__main__':
    unittest.main()
