"""U7 model pack loader: owner-signed, scoped, pinned per run; runtime never learns.

Plan section 4.4. A pack is `pokiguard.reasoning.model_pack.v1` JSON plus an
Ed25519 signature over its canonical bytes with the domain below. The public
key is pinned in resources; the private key stays with the owner outside the
repository. A missing, unsigned, tampered or out-of-scope pack is never an
error that stops the tool: the caller keeps the current structural weights
and shows the reason. This module never writes a pack and never imports the
owner's lab tools.
"""
import hashlib
import json
from pathlib import Path

SCHEMA = 'pokiguard.reasoning.model_pack.v1'
DOMAIN = b'PokiguardToolV2.reasoning-model.v1\x00'
RESOURCE = Path(__file__).resolve().parent / 'resources/reasoning_model'
SUPPORTS = frozenset(('UNKNOWN', 'HEURISTIC', 'USER_DECLARED', 'EMPIRICAL_VALIDATED', 'VERIFIED_FOR_SCOPE'))
ENGINE = 'common_reasoning.v1'


def canonical(pack):
    return json.dumps(pack, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def _validate(pack):
    if type(pack) is not dict or pack.get('schema') != SCHEMA:
        return 'MODEL_PACK_SCHEMA'
    manifest, payload = pack.get('manifest'), pack.get('payload')
    if type(manifest) is not dict or type(payload) is not dict:
        return 'MODEL_PACK_SHAPE'
    for key in ('pack_id', 'version', 'created_utc', 'engine_compat', 'scope', 'approval'):
        if key not in manifest:
            return 'MODEL_PACK_MANIFEST_' + key.upper()
    if ENGINE not in (manifest.get('engine_compat') or ()):
        return 'MODEL_PACK_ENGINE_INCOMPATIBLE'
    for name, entry in payload.items():
        if type(entry) is not dict or entry.get('support') not in SUPPORTS:
            return 'MODEL_PACK_SUPPORT_LABEL'
        if entry.get('support') == 'EMPIRICAL_VALIDATED' and type(entry.get('samples')) is not int:
            return 'MODEL_PACK_SAMPLES_REQUIRED'
    return None


def verify_pack(pack_bytes, signature_hex, public_key_bytes):
    """(pack, None) when the signature and schema hold, else (None, reason)."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        pack = json.loads(pack_bytes.decode('utf-8'))
        Ed25519PublicKey.from_public_bytes(public_key_bytes).verify(bytes.fromhex(signature_hex),
            DOMAIN + canonical(pack))
    except Exception as exc:
        return None, 'MODEL_PACK_SIGNATURE_' + type(exc).__name__
    reason = _validate(pack)
    return (None, reason) if reason else (pack, None)


def in_scope(pack, *, style, game_build_sha256=None):
    scope = pack['manifest'].get('scope') or {}
    styles, builds = scope.get('styles'), scope.get('game_builds')
    if styles is not None and style is not None and style not in styles:
        return False
    return builds is None or game_build_sha256 in builds


def load_pinned_pack(*, style, game_build_sha256=None, directory=RESOURCE):
    """Return dict(pack, pack_sha256, reason). pack None keeps the structural weights."""
    directory = Path(directory)
    try:
        pack_bytes = (directory / 'pack.json').read_bytes()
        signature = (directory / 'pack.sig').read_text(encoding='ascii').strip()
        public_key = bytes.fromhex((directory / 'public_key.hex').read_text(encoding='ascii').strip())
    except FileNotFoundError:
        return dict(pack=None, pack_sha256=None, reason='MODEL_PACK_ABSENT_STRUCTURAL_WEIGHTS')
    except Exception as exc:
        return dict(pack=None, pack_sha256=None, reason='MODEL_PACK_UNREADABLE_' + type(exc).__name__)
    pack, reason = verify_pack(pack_bytes, signature, public_key)
    if pack is None:
        return dict(pack=None, pack_sha256=None, reason=reason)
    if not in_scope(pack, style=style, game_build_sha256=game_build_sha256):
        return dict(pack=None, pack_sha256=None, reason='MODEL_PACK_OUT_OF_SCOPE')
    return dict(pack=pack, pack_sha256=hashlib.sha256(canonical(pack)).hexdigest(), reason='MODEL_PACK_PINNED')


_CACHE = {}


def pinned_value(name, *, style):
    """One payload entry of the pack pinned for this process and style, or None (read once)."""
    if style not in _CACHE:
        _CACHE[style] = load_pinned_pack(style=style)
    pack = _CACHE[style]['pack']
    return None if pack is None else (pack.get('payload') or {}).get(name)


def model_pack_status():
    """Short Vietnamese line for the AI tab: which model pack this tool would pin (read-only)."""
    result = load_pinned_pack(style=None)
    if result['pack'] is not None:
        manifest = result['pack']['manifest']
        return f"Gói model: {manifest['pack_id']} {manifest['version']} (đã ký)"
    if result['reason'] == 'MODEL_PACK_ABSENT_STRUCTURAL_WEIGHTS':
        return 'Gói model: chưa có gói đã ký; dùng trọng số cấu trúc hiện tại'
    return f"Gói model: không dùng được ({result['reason']}); dùng trọng số cấu trúc hiện tại"
