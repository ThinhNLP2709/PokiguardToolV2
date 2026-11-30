"""U9 Tier 1, first entries: per-boss card cast frequency and Drain amount per unit from local logs.

  python tools/reasoning_lab/boss_entries.py --logs DIR [DIR ...] --out candidate.json

Reads combat.jsonl files only. Matches are split by match id into fit/holdout
(stable hash); an entry is EMPIRICAL_VALIDATED only when both halves have
samples and agree within the stated tolerance, otherwise it stays HEURISTIC.
The output is a candidate payload for an owner-reviewed, signed model pack.
"""
import argparse
import glob
import hashlib
import json
from pathlib import Path

CARD_COST = 160
MIN_SAMPLES = 10
TOLERANCE = 0.15


def _tag(value):
    text = str(value)
    return text if text.startswith('sha256:') else 'sha256:' + hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def _holdout(match_id):
    return int(hashlib.sha256(str(match_id).encode()).hexdigest()[:8], 16) % 10 < 3


def scan(files):
    """Per boss max HP: boss turns with Mana >= cost and how many cast (MATCH_BOSS_ACTION CARD_ATTACK)."""
    stats = {}
    for path in files:
        events = []
        for raw in Path(path).read_text(encoding='utf-8').splitlines():
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            evidence = ((row.get('combatOutcome') or {}).get('evidence') or {})
            if row.get('event') == 'dispatcher_combat_outcome' and evidence.get('event_type') in (
                    'MATCH_TURN_END', 'MATCH_BOSS_ACTION'):
                events.append((evidence.get('server_sequence') or -1, evidence))
        events.sort(key=lambda item: item[0])
        ends = [i for i, (_, e) in enumerate(events) if e['event_type'] == 'MATCH_TURN_END']
        for position, index in enumerate(ends):
            payload = events[index][1].get('payload') or {}
            mana, boss = payload.get('bossMana'), payload.get('bossHpMax')
            nxt = ends[position + 1] if position + 1 < len(ends) else len(events)
            between = [e for _, e in events[index + 1:nxt]]
            if type(mana) is not int or type(boss) is not int or mana < CARD_COST:
                continue
            # The turn that starts here belongs to the boss when its owner is not a player.
            players = {_tag(key) for key in (payload.get('playersStateDelta') or {})}
            if _tag(payload.get('currentTurnPlayer')) in players:
                continue
            cast = any(e['event_type'] == 'MATCH_BOSS_ACTION' and (e.get('payload') or {}).get('action') == 'CARD_ATTACK'
                       for e in between)
            key = str(boss)
            split = 'holdout' if _holdout(events[index][1].get('match_id')) else 'fit'
            entry = stats.setdefault(key, {'fit': [0, 0], 'holdout': [0, 0]})
            entry[split][0] += 1; entry[split][1] += int(cast)
    return stats


def entries(stats):
    out = {}
    for boss, halves in stats.items():
        (fit_n, fit_c), (hold_n, hold_c) = halves['fit'], halves['holdout']
        rate = (fit_c + hold_c) / (fit_n + hold_n) if fit_n + hold_n else None
        agree = (fit_n >= MIN_SAMPLES and hold_n >= MIN_SAMPLES
                 and abs(fit_c / fit_n - hold_c / hold_n) <= TOLERANCE)
        out[boss] = dict(support='EMPIRICAL_VALIDATED' if agree else 'HEURISTIC', samples=fit_n + hold_n,
                         cast_frequency_at_or_above_cost=rate, fit=[fit_n, fit_c], holdout=[hold_n, hold_c],
                         key='BOSS_MAX_HP', tolerance=TOLERANCE)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--logs', nargs='+', required=True); parser.add_argument('--out', required=True)
    args = parser.parse_args()
    files = [f for d in args.logs for f in glob.glob(str(Path(d) / '**/combat.jsonl'), recursive=True)]
    payload = dict(boss_card_cast=entries(scan(files)), drain=drain_entries(scan_drain(files)), files=len(files))
    Path(args.out).write_text(json.dumps(payload, indent=2), encoding='utf-8')
    print(json.dumps(payload, indent=2)[:2000])



def scan_drain(files):
    """Our Drain moves: stolen amount per destroyed Drain cell, per stolen resource (MANA/POWER)."""
    out = {}
    for path in files:
        for raw in Path(path).read_text(encoding='utf-8').splitlines():
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            evidence = ((row.get('combatOutcome') or {}).get('evidence') or {})
            if row.get('event') != 'dispatcher_combat_outcome' or evidence.get('actor_identity') == 'BOSS':
                continue
            cells = (evidence.get('destroyed_by_tag') or {}).get('trang Dot')
            steals = [s for s in evidence.get('steps', []) if s.get('kind') == 'STEAL' and s.get('source') != 'BOSS']
            if type(cells) is not int or cells <= 0 or not steals:
                continue
            split = 'holdout' if _holdout(evidence.get('match_id')) else 'fit'
            for step in steals:
                kind = str(step.get('steal_type') or 'UNKNOWN')
                if type(step.get('amount')) is int:
                    out.setdefault(kind, {'fit': [], 'holdout': []})[split].append(step['amount'] / cells)
    return out


def drain_entries(samples):
    """Per-cell stolen amount bounds; validated only when both halves agree on the range."""
    result = {}
    for kind, halves in samples.items():
        values = halves['fit'] + halves['holdout']
        agree = (len(halves['fit']) >= MIN_SAMPLES and len(halves['holdout']) >= MIN_SAMPLES
                 and abs(max(halves['fit']) - max(halves['holdout'])) <= TOLERANCE * max(values))
        result[kind] = dict(support='EMPIRICAL_VALIDATED' if agree else 'HEURISTIC', samples=len(values),
                            per_cell=[min(values), max(values)], key='STOLEN_PER_DESTROYED_DRAIN_CELL')
    return result


if __name__ == '__main__':
    main()
