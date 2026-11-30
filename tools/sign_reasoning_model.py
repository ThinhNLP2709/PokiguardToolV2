"""Owner-only model pack signing (U7). Never imported by the runtime.

  python tools/sign_reasoning_model.py keygen --private OUTSIDE_REPO/key.pem
  python tools/sign_reasoning_model.py sign --pack DRAFT.json --private KEY.pem
      -> writes src/pokiguard_v2/resources/reasoning_model/{pack.json,pack.sig,public_key.hex}

The private key must stay outside the repository; keep an offline backup (D-U7).
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
from pokiguard_v2.reasoning_model import DOMAIN, RESOURCE, _validate, canonical  # noqa: E402


def keygen(private_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    private_path = Path(private_path).resolve()
    if private_path.is_relative_to(ROOT):
        raise ValueError('keep the private key outside the repository')
    if private_path.exists():
        raise ValueError('a key already exists at this path; never overwrite the owner key')
    private_path.parent.mkdir(parents=True, exist_ok=True)
    key = Ed25519PrivateKey.generate()
    private_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    print('private key written outside the repository:', private_path)


def sign(pack_path, private_path, out=RESOURCE):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    pack = json.loads(Path(pack_path).read_text(encoding='utf-8'))
    reason = _validate(pack)
    if reason:
        raise ValueError(reason)
    key = load_pem_private_key(Path(private_path).read_bytes(), password=None)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    (out / 'pack.json').write_bytes(canonical(pack))
    (out / 'pack.sig').write_text(key.sign(DOMAIN + canonical(pack)).hex(), encoding='ascii')
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    (out / 'public_key.hex').write_text(public.hex(), encoding='ascii')
    print('signed', pack['manifest']['pack_id'], '->', out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('keygen'); p.add_argument('--private', required=True)
    p = sub.add_parser('sign'); p.add_argument('--pack', required=True); p.add_argument('--private', required=True)
    args = parser.parse_args()
    keygen(args.private) if args.command == 'keygen' else sign(args.pack, args.private)


if __name__ == '__main__':
    main()
