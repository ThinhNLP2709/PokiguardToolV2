"""U7: signed, scoped model packs; absent/invalid packs keep structural weights; runtime never learns."""
import ast
import json
from pathlib import Path
import tempfile
import unittest

from pokiguard_v2.reasoning_model import DOMAIN, canonical, load_pinned_pack, verify_pack
from tests.reasoning_test_paths import reasoning_temp_root

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / 'src/pokiguard_v2/resources/reasoning_model/pack_v0.draft.json'


def signed(directory, pack, key=None):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = key or Ed25519PrivateKey.generate()
    (directory / 'pack.json').write_bytes(canonical(pack))
    (directory / 'pack.sig').write_text(key.sign(DOMAIN + canonical(pack)).hex(), encoding='ascii')
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    (directory / 'public_key.hex').write_text(public.hex(), encoding='ascii')
    return key


class ModelPackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=reasoning_temp_root()); self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.pack = json.loads(DRAFT.read_text(encoding='utf-8'))

    def test_absent_pack_keeps_structural_weights(self):
        result = load_pinned_pack(style='simple', directory=self.dir)
        self.assertIsNone(result['pack']); self.assertEqual('MODEL_PACK_ABSENT_STRUCTURAL_WEIGHTS', result['reason'])

    def test_a_signed_pack_is_pinned_and_tampering_or_scope_is_rejected(self):
        signed(self.dir, self.pack)
        ok = load_pinned_pack(style='simple', directory=self.dir)
        self.assertEqual('MODEL_PACK_PINNED', ok['reason']); self.assertEqual(64, len(ok['pack_sha256']))
        tampered = dict(self.pack, payload=dict(self.pack['payload'], extra=dict(support='HEURISTIC')))
        (self.dir / 'pack.json').write_bytes(canonical(tampered))
        self.assertTrue(load_pinned_pack(style='simple', directory=self.dir)['reason'].startswith('MODEL_PACK_SIGNATURE_'))
        scoped = dict(self.pack, manifest=dict(self.pack['manifest'], scope=dict(styles=['galaxy'])))
        signed(self.dir, scoped)
        self.assertEqual('MODEL_PACK_OUT_OF_SCOPE', load_pinned_pack(style='simple', directory=self.dir)['reason'])

    def test_schema_and_support_labels_are_required(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        key = Ed25519PrivateKey.generate()
        from cryptography.hazmat.primitives import serialization
        public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        bad = dict(self.pack, payload=dict(x=dict(support='GUESSED')))
        sig = key.sign(DOMAIN + canonical(bad)).hex()
        self.assertEqual((None, 'MODEL_PACK_SUPPORT_LABEL'), verify_pack(canonical(bad), sig, public))
        empirical = dict(self.pack, payload=dict(x=dict(support='EMPIRICAL_VALIDATED')))
        sig = key.sign(DOMAIN + canonical(empirical)).hex()
        self.assertEqual((None, 'MODEL_PACK_SAMPLES_REQUIRED'), verify_pack(canonical(empirical), sig, public))

    def test_runtime_never_imports_owner_tools(self):
        for path in (ROOT / 'src/pokiguard_v2').glob('*.py'):
            tree = ast.parse(path.read_text(encoding='utf-8-sig'))
            for node in ast.walk(tree):
                names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                         else [node.module or ''] if isinstance(node, ast.ImportFrom) else [])
                for name in names:
                    self.assertFalse(name.startswith(('tools.reasoning_lab', 'tools.sign_reasoning_model')),
                                     f'{path.name} imports {name}')


if __name__ == '__main__':
    unittest.main()
