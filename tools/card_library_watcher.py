"""Read-only watcher for card definitions the game has received (B19 only).

  python tools/card_library_watcher.py [--seconds 900] [--interval 5]

While it runs, open the in-game Library -> Cards tab and flip pages: the client
keeps every loaded `CardLibEntryDTO` from /api/library/cards in memory. Entering
a match also creates `CardData` objects for the selected cards. The watcher scans
private writable heap regions for objects of those two classes, reads their
fields with B19 Il2CppDumper offsets, de-duplicates them and writes:

  <out>/cards.jsonl         every newly seen entry (one JSON per line)
  <out>/card_catalog.json   all unique entries so far
  <out>/card_catalog.md     human-readable list (Vietnamese labels)

Read-only (PROCESS_QUERY_INFORMATION | PROCESS_VM_READ): no game call, no
write, no input. Refuses to run unless GameAssembly.dll is the dumped B19 build.
"""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src'), str(ROOT / 'tools')]

REVERSE = ROOT / 'reverse/reverse_1.7.4-b19'
# B19 script.json ScriptMetadata (TypeInfo slots) and dump.cs field offsets.
CARD_LIB_ENTRY_TYPE_INFO_RVA = 0x43F6208
CARD_DATA_TYPE_INFO_RVA = 0x4435BF0
# The DTO slot can stay an encoded metadata usage while the view's own slot is live (seen 03/12/2026):
# then walk CardLibView._cards (List<CardLibEntryDTO> at +0x78; List._items +0x10, _size +0x18).
CARD_LIB_VIEW_TYPE_INFO_RVA = 0x445EC30
VIEW_CARDS_OFFSET, LIST_ITEMS_OFFSET, LIST_SIZE_OFFSET, ARRAY_DATA_OFFSET = 0x78, 0x10, 0x18, 0x20
LIB_FIELDS = dict(refId=(0x10, 'i64'), kind=(0x18, 'str'), name=(0x20, 'str'), description=(0x28, 'str'),
    elementTypeCard=(0x30, 'str'), value=(0x38, 'i32'), conditionUse=(0x40, 'i64'), mana=(0x48, 'i32'),
    power=(0x4C, 'i32'), dame=(0x50, 'i32'), artKey=(0x58, 'str'))
CARD_FIELDS = dict(id=(0x10, 'i64'), cardId=(0x18, 'i64'), name=(0x20, 'str'), description=(0x28, 'str'),
    elementTypeCard=(0x30, 'str'), value=(0x38, 'i32'), maxLevel=(0x3C, 'i32'), count=(0x40, 'i32'),
    level=(0x44, 'i32'), conditionUse=(0x48, 'i64'), power=(0x50, 'i64'), damageMultiplier=(0x70, 'f32'),
    skillType=(0x78, 'str'), manaCost=(0x80, 'i32'), powerCost=(0x84, 'i32'), cooldownTurns=(0x94, 'i32'))
READ_SIZE = dict(library=0x60, card=0x98)


def parse_object(memory, address, fields, size):
    """Read one managed object; None when any field fails validation (never a partial record)."""
    from pokiguard_v2.il2cpp_layout import read_il2cpp_string
    raw = memory.read(address, size)
    if len(raw) != size:
        return None
    record = {}
    for name, (offset, kind) in fields.items():
        if kind == 'i64':
            record[name] = struct.unpack_from('<q', raw, offset)[0]
        elif kind == 'i32':
            record[name] = struct.unpack_from('<i', raw, offset)[0]
        elif kind == 'f32':
            value = struct.unpack_from('<f', raw, offset)[0]
            record[name] = round(value, 4) if value == value and abs(value) < 1e6 else None
        else:
            pointer = struct.unpack_from('<Q', raw, offset)[0]
            if pointer == 0:
                record[name] = None
                continue
            try:
                record[name] = read_il2cpp_string(memory, pointer, max_length=4000)
            except Exception:
                return None
    return record


_TYPE = __import__('re').compile(r'^[A-Z][A-Z0-9_]{1,40}$')
# Stale heap words can point at unrelated strings (UI node names, even a session token).
_SECRET = __import__('re').compile(r'eyJ[A-Za-z0-9_-]{8,}\.|[A-Za-z0-9_-]{40,}')


def plausible(record, kind):
    """Keep only well-formed card records; anything that looks like a secret drops the record."""
    if record is None or not record.get('name') or len(record['name']) > 120:
        return False
    if any(type(v) is str and _SECRET.search(v) for v in record.values()):
        return False
    numbers = [v for k, v in record.items() if type(v) is int]
    if any(abs(v) > 10**12 for v in numbers):
        return False
    if kind == 'library':
        return (record.get('refId') or 0) >= 0
    return (_TYPE.match(record.get('elementTypeCard') or '') is not None and bool(record.get('description'))
            and (record.get('cardId') or 0) > 0 and 0 <= (record.get('cooldownTurns') or 0) <= 99
            and 0 <= (record.get('conditionUse') or 0) <= 100_000 and 0 <= (record.get('level') or 0) <= 999)


def identity(record, kind):
    if kind == 'library':
        return ('library', record.get('kind'), record.get('refId'), record.get('name'))
    return ('card', record.get('cardId'), record.get('elementTypeCard'), record.get('name'), record.get('level'))


def view_entries(memory, view_addresses, max_entries=5000):
    """Entry object addresses held by CardLibView._cards of each candidate view (validated reads only)."""
    found = []
    for view in view_addresses:
        try:
            lst = struct.unpack('<Q', memory.read(view + VIEW_CARDS_OFFSET, 8))[0]
            items = struct.unpack('<Q', memory.read(lst + LIST_ITEMS_OFFSET, 8))[0]
            size = struct.unpack('<i', memory.read(lst + LIST_SIZE_OFFSET, 4))[0]
            if not 0 < size <= max_entries:
                continue
            raw = memory.read(items + ARRAY_DATA_OFFSET, 8 * size)
            found.extend(v for v in struct.unpack(f'<{size}Q', raw) if v)
        except Exception:
            continue
    return found


def write_catalog(out, catalog):
    entries = sorted(catalog.values(), key=lambda e: (e['source'], str(e.get('elementTypeCard')), str(e.get('name'))))
    (out / 'card_catalog.json').write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# Thẻ đã đọc được', '', f'Cập nhật {datetime.now():%d/%m/%Y %H:%M:%S}. '
             'Thư viện = dữ liệu server gửi khi mở Thư viện; Trong trận = thẻ đang có trong bộ của trận.', '']
    for source, title in (('library', 'Thư viện (CardLibEntryDTO)'), ('card', 'Trong trận / bộ thẻ (CardData)')):
        rows = [e for e in entries if e['source'] == source]
        lines += [f'## {title}: {len(rows)} thẻ', '', '| Tên | Loại | Giá trị | Mana cần | Hồi chiêu | Mô tả |',
                  '|---|---|---:|---:|---:|---|']
        for e in rows:
            text = (e.get('description') or '').replace('\n', ' ').replace('|', '/')[:220]
            lines.append(f"| {e.get('name')} | {e.get('elementTypeCard') or e.get('kind')} | {e.get('value')} | "
                         f"{e.get('conditionUse')} | {e.get('cooldownTurns', '')} | {text} |")
        lines.append('')
    (out / 'card_catalog.md').write_text('\n'.join(lines), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--seconds', type=int, default=900)
    parser.add_argument('--interval', type=float, default=5.0)
    parser.add_argument('--max-region-mib', type=int, default=64)
    parser.add_argument('--out', type=Path, default=None)
    args = parser.parse_args()
    from pokiguard_v2.memory_scan import bounded_private_writable_regions, scan_aligned_qwords
    from tools.runtime_common import attach_target
    out = (args.out or ROOT / f'temp/reasoning/card_watch_{datetime.now():%Y%m%d_%H%M%S}').resolve()
    out.mkdir(parents=True, exist_ok=True)
    expected = json.dumps(json.loads((REVERSE / 'provenance_20261201.json').read_text(encoding='utf-8')))
    catalog, started = {}, time.monotonic()
    with attach_target() as target:
        assembly = Path(target.game_assembly.path)
        build = hashlib.sha256(assembly.read_bytes()).hexdigest()
        if build not in expected:
            raise SystemExit(f'GameAssembly {build[:12]} is not the dumped B19 build; offsets would be guesses.')
        from pokiguard_v2.il2cpp_external import is_canonical_user_pointer

        def resolve():
            # A slot still holds an encoded metadata usage until the game first uses the class
            # (the Library screen for CardLibEntryDTO); only a readable pointer is a class.
            found = {}
            for kind, rva in (('library', CARD_LIB_ENTRY_TYPE_INFO_RVA), ('card', CARD_DATA_TYPE_INFO_RVA),
                              ('view', CARD_LIB_VIEW_TYPE_INFO_RVA)):
                value = struct.unpack('<Q', target.memory.read(target.game_assembly.base + rva, 8))[0]
                found[kind] = value if is_canonical_user_pointer(value) and target.memory.is_readable(value, 8) else 0
            return found

        classes = resolve()
        print('watching; classes', {k: hex(v) for k, v in classes.items()}, 'out', out, flush=True)
        with (out / 'cards.jsonl').open('a', encoding='utf-8') as log:
            while time.monotonic() - started < args.seconds:
                tick = time.monotonic()
                if not all(classes.values()):
                    classes = resolve()
                needles = {kind: value for kind, value in classes.items() if value}
                if not needles:
                    time.sleep(args.interval)
                    continue
                regions = bounded_private_writable_regions(target.memory.iter_readable_regions(),
                    max_region_size=args.max_region_mib * 1024 * 1024)
                scan = scan_aligned_qwords(target.memory, regions, needles)
                matches = {k: v for k, v in scan.matches.items() if k != 'view'}
                if 'view' in scan.matches:
                    entries = view_entries(target.memory, scan.matches['view'])
                    matches['library'] = tuple(sorted(set(matches.get('library', ())) | set(entries)))
                fresh = 0
                for kind, hits in matches.items():
                    fields = LIB_FIELDS if kind == 'library' else CARD_FIELDS
                    for address in hits:
                        try:
                            record = parse_object(target.memory, address, fields, READ_SIZE[kind])
                        except Exception:
                            continue
                        if not plausible(record, kind):
                            continue
                        key = identity(record, kind)
                        if key in catalog:
                            continue
                        record.update(source=kind, first_seen=datetime.now().isoformat(timespec='seconds'))
                        catalog[key] = record
                        log.write(json.dumps(record, ensure_ascii=False) + '\n')
                        fresh += 1
                if fresh:
                    log.flush()
                    write_catalog(out, catalog)
                counts = {k: sum(1 for e in catalog.values() if e['source'] == k) for k in ('library', 'card')}
                counts['views'] = len(scan.matches.get('view', ()))
                print(f'{datetime.now():%H:%M:%S} scan {time.monotonic() - tick:.1f}s new {fresh} total {counts}',
                      flush=True)
                time.sleep(max(0.0, args.interval - (time.monotonic() - tick)))
    write_catalog(out, catalog)
    print('done', out)


if __name__ == '__main__':
    main()
