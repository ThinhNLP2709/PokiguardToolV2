"""Bounded evidence for other server events already read by the combat transport tap.

User decision 29/11/2026 (DECISIONS, D-U2 extension): MATCH_BOSS_ACTION,
MATCH_SKILL_CAST and MATCH_TURN_END travel in the same dispatcher queue whose
raw JSON the tap already reads. This module only projects that JSON. It reads
no process memory, grants no board or action authority and fits no damage
formula. The payload schema is not yet known, so keys are kept as structure,
numbers and enum-like labels are kept, and every other string is hashed.
"""
import hashlib
import json
import math
import re

from .combat_outcome_evidence import CombatOutcomeCapture

SCHEMA = 'pokiguard.server_event_evidence.v1'
SERVER_EVENT_TYPES = frozenset(('MATCH_BOSS_ACTION', 'MATCH_SKILL_CAST', 'MATCH_TURN_END'))
TYPES_SEEN_EVENT = 'SERVER_EVENT_TYPES_SEEN'
MAX_EVENT_BYTES = 8192
MAX_ITEMS = 32
MAX_KEYS = 48
MAX_DEPTH = 4
MAX_TYPES_PER_MATCH = 32
_LABEL = re.compile(r'[A-Z][A-Z0-9_]{0,47}')
# Maps keyed by account name (live MATCH_TURN_END: playersStateDelta{<username>: {...}}).
IDENTITY_MAPS = frozenset(('playersStateDelta', 'playersState', 'players'))


def _scalar(value):
    if value is None or type(value) in (bool, int):
        return value
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        # Enum-like server labels stay readable; names, ids and free text are hashed.
        if _LABEL.fullmatch(value):
            return value
        return 'sha256:' + hashlib.sha256(value.encode('utf-8')).hexdigest()[:16]
    return dict(kind=type(value).__name__)


def _key(key, identity):
    text = str(key)
    return ('sha256:' + hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]) if identity else text[:48]


def _project(value, depth=0, identity=False):
    if type(value) is dict:
        if depth >= MAX_DEPTH:
            return dict(kind='dict', keys=len(value))
        keys = sorted(value, key=str)
        out = {_key(key, identity): _project(value[key], depth + 1, str(key) in IDENTITY_MAPS)
               for key in keys[:MAX_KEYS]}
        if len(keys) > MAX_KEYS:
            out['_truncated_keys'] = len(keys) - MAX_KEYS
        return out
    if type(value) is list:
        if depth >= MAX_DEPTH:
            return dict(kind='list', items=len(value))
        items = [_project(item, depth + 1) for item in value[:MAX_ITEMS]]
        if len(value) > MAX_ITEMS:
            items.append(dict(_truncated_items=len(value) - MAX_ITEMS))
        return items
    return _scalar(value)


def _sequence(envelope):
    payload = envelope.get('matchPayload') if type(envelope.get('matchPayload')) is dict else {}
    for source in (envelope, payload):
        for key in ('seq', 'serverSeq', 'sequence', 'srvSeq'):
            value = source.get(key)
            if type(value) is int and value >= 0:
                return value
    return None


def _capture(evidence, reason):
    raw = json.dumps(evidence, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False)
    if len(raw.encode()) > MAX_EVENT_BYTES:
        evidence = dict(evidence, payload=dict(truncated=True, original_bytes=len(raw.encode()),
            top_level_keys=evidence.get('payload_keys')))
        raw = json.dumps(evidence, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False)
    return CombatOutcomeCapture('CAPTURED', reason, payload_json=raw)


# Latest per-player GalaxyNew counters (gxA/gxB/gxC) from MATCH_TURN_END, keyed by match and
# hashed account name. Live 02/12/2026: G17 gxA = tails, gxC = Health gems toward the next tail;
# G5 gxA = seals, gxB = own turns until the next armor, gxC = armor up. Read-only evidence.
_COUNTERS = {}
_COUNTERS_LOCK = __import__('threading').Lock()


def account_tag(name):
    return 'sha256:' + hashlib.sha256(str(name).encode('utf-8')).hexdigest()[:16]


def _record_counters(envelope, match_id):
    body = envelope.get('matchPayload')
    players = body.get('playersStateDelta') if type(body) is dict else None
    sequence = _sequence(envelope)
    if type(players) is not dict or type(sequence) is not int:
        return
    with _COUNTERS_LOCK:
        if len(_COUNTERS) > 64:
            _COUNTERS.clear()
        for name, state in players.items():
            if type(state) is dict and all(type(state.get(k)) is int for k in ('gxA', 'gxB', 'gxC')):
                key = (match_id, account_tag(name))
                if key not in _COUNTERS or _COUNTERS[key]['server_sequence'] <= sequence:
                    _COUNTERS[key] = dict(server_sequence=sequence, gxA=state['gxA'], gxB=state['gxB'], gxC=state['gxC'],
                                          turn=body.get('turnNumber') if type(body.get('turnNumber')) is int else None)


def player_counters(match_id, username):
    """Latest server counters for this match and player, or None (never a default zero)."""
    if type(match_id) is not str or not username:
        return None
    with _COUNTERS_LOCK:
        value = _COUNTERS.get((match_id, account_tag(username)))
        return dict(value) if value is not None else None


def project_server_event(envelope, *, expected_match_id, raw_sha256):
    """Structure of one already-read server event, or None when it is not ours."""
    if (type(envelope) is not dict or envelope.get('type') not in SERVER_EVENT_TYPES
            or envelope.get('matchId') != expected_match_id or type(raw_sha256) is not str):
        return None
    if envelope['type'] == 'MATCH_TURN_END':
        try:
            _record_counters(envelope, expected_match_id)
        except Exception:
            pass  # Evidence only: a malformed counter never blocks the projection.
    body = envelope.get('matchPayload')
    if type(body) is not dict:
        body = {key: value for key, value in envelope.items() if key not in ('matchId', 'type')}
    evidence = dict(schema=SCHEMA, event_type=envelope['type'], match_id=expected_match_id,
        server_sequence=_sequence(envelope), raw_sha256=raw_sha256,
        top_level_keys=sorted(str(key)[:48] for key in envelope)[:MAX_KEYS],
        payload_keys=sorted(str(key)[:48] for key in body)[:MAX_KEYS],
        payload=_project(body), interpretation='STRUCTURE_ONLY_SCHEMA_UNKNOWN',
        damage_prediction=False, input_authority=False)
    return _capture(evidence, 'SERVER_EVENT_EVIDENCE_NOT_A_DAMAGE_FORMULA')


def project_event_types(match_id, counts):
    """Per-match histogram of envelope types seen in the queue (bounded)."""
    if type(match_id) is not str or type(counts) is not dict:
        return None
    types = {str(key)[:48]: int(value) for key, value in sorted(counts.items(), key=lambda item: str(item[0]))
             if type(value) is int and value >= 0}
    evidence = dict(schema=SCHEMA, event_type=TYPES_SEEN_EVENT, match_id=match_id,
        server_sequence=None, types=dict(list(types.items())[:MAX_TYPES_PER_MATCH]),
        damage_prediction=False, input_authority=False)
    return _capture(evidence, 'SERVER_EVENT_TYPES_SEEN')


def project_safely(envelope, *, expected_match_id, raw_sha256):
    try:
        return project_server_event(envelope, expected_match_id=expected_match_id, raw_sha256=raw_sha256)
    except Exception:
        return None  # Diagnostic-only: evidence is lost, gameplay is unchanged.
