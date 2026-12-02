"""Read-only card watcher: B19 object layouts parse into a de-duplicated catalog (fake memory)."""
import json
from pathlib import Path
import struct
import tempfile
import unittest

from tests.reasoning_test_paths import reasoning_temp_root
from tools.card_library_watcher import (CARD_FIELDS, LIB_FIELDS, READ_SIZE, identity, parse_object, plausible,
    write_catalog)

STRING_CLASS = 0x7FF6_0000_1000


class FakeMemory:
    def __init__(self):
        self.blocks = {STRING_CLASS: b'\0' * 16}
        self.next = 0x2000_0000

    def string(self, text):
        data = text.encode('utf-16-le')
        raw = struct.pack('<QQi', STRING_CLASS, 0, len(text)) + data + b'\0\0'
        address, self.next = self.next, self.next + 0x1000
        self.blocks[address] = raw
        return address

    def object(self, size, values):
        raw = bytearray(size + 8)
        for offset, kind, value in values:
            fmt = {'q': '<q', 'i': '<i', 'Q': '<Q', 'f': '<f'}[kind]
            struct.pack_into(fmt, raw, offset, value)
        address, self.next = self.next, self.next + 0x1000
        self.blocks[address] = bytes(raw)
        return address

    def read(self, address, size):
        for base, raw in self.blocks.items():
            if base <= address and address + size <= base + len(raw):
                return raw[address - base:address - base + size]
        raise OSError('unmapped')

    def is_readable(self, address, size):
        try:
            self.read(address, size); return True
        except OSError:
            return False


class WatcherParseTests(unittest.TestCase):
    def test_library_entry_and_match_card_parse_and_catalog(self):
        memory = FakeMemory()
        name = memory.string('Phản Dame Toàn Phần')
        text = memory.string('Phản lại 100% sát thương bạn nhận vào, trong 2 lượt. Tốn 200 mana, hồi chiêu 1 lượt.')
        element = memory.string('REFLECT_FULL')
        kind = memory.string('SUPPORT')
        entry = memory.object(READ_SIZE['library'], [(0x10, 'q', 51), (0x18, 'Q', kind), (0x20, 'Q', name),
            (0x28, 'Q', text), (0x30, 'Q', element), (0x38, 'i', 100), (0x40, 'q', 200), (0x48, 'i', 200)])
        card = memory.object(READ_SIZE['card'], [(0x10, 'q', 9), (0x18, 'q', 51), (0x20, 'Q', name),
            (0x28, 'Q', text), (0x30, 'Q', element), (0x38, 'i', 100), (0x48, 'q', 200), (0x94, 'i', 1)])
        library = parse_object(memory, entry, LIB_FIELDS, READ_SIZE['library'])
        match = parse_object(memory, card, CARD_FIELDS, READ_SIZE['card'])
        self.assertEqual(('Phản Dame Toàn Phần', 'REFLECT_FULL', 100, 200), (library['name'],
            library['elementTypeCard'], library['value'], library['conditionUse']))
        self.assertEqual((51, 1, 200), (match['cardId'], match['cooldownTurns'], match['conditionUse']))
        self.assertTrue(plausible(library, 'library') and plausible(match, 'card'))
        self.assertNotEqual(identity(library, 'library'), identity(match, 'card'))
        with tempfile.TemporaryDirectory(dir=reasoning_temp_root()) as folder:
            out = Path(folder)
            catalog = {identity(library, 'library'): dict(library, source='library'),
                       identity(match, 'card'): dict(match, source='card')}
            write_catalog(out, catalog)
            self.assertEqual(2, len(json.loads((out / 'card_catalog.json').read_text(encoding='utf-8'))))
            self.assertIn('Phản Dame Toàn Phần', (out / 'card_catalog.md').read_text(encoding='utf-8'))

    def test_stale_words_and_secret_looking_strings_are_dropped(self):
        good = dict(cardId=27, name='Phản Dame Toàn Phần', elementTypeCard='REFLECT_FULL', description='Phản lại 100%',
                    conditionUse=200, cooldownTurns=1, level=1)
        self.assertTrue(plausible(good, 'card'))
        self.assertFalse(plausible(dict(good, elementTypeCard='hlCupMote3'), 'card'))  # UI node, not a card type
        self.assertFalse(plausible(dict(good, elementTypeCard='eyJhbGciOiJIUzUxMiJ9.eyJzdWIiOiIx.sig'), 'card'))
        self.assertFalse(plausible(dict(good, description=''), 'card'))

    def test_a_broken_string_rejects_the_whole_record(self):
        memory = FakeMemory()
        broken = memory.object(READ_SIZE['library'], [(0x20, 'Q', 0x1234_5678)])  # name points nowhere
        self.assertIsNone(parse_object(memory, broken, LIB_FIELDS, READ_SIZE['library']))
        self.assertFalse(plausible(None, 'library'))


if __name__ == '__main__':
    unittest.main()
