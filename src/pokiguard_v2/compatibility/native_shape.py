"""Relocation-aware native contract with the original bounded helper scope.

Protect complete reachable named routines and instruction-aligned 48-byte
prefixes of unnamed helpers (the v1 gate protected raw 48-byte prefixes).
Keep call identities, branch destinations, constants and writable-slot aliasing.
This is not a proof of the game's entire transitive native implementation.
"""
from __future__ import annotations

import bisect
import re
import struct

from .audit import NativeAudit
from .exports import unique
from .profile import digest, require


class NativeShapeAudit(NativeAudit):
    MAX_HELPERS = 256
    MAX_INSTRUCTIONS = 20000
    HELPER_BYTES = 48
    # Native IL2CPP exception-factory type-name literals, reviewed at their
    # LEA argument sites. Read only through NUL; the adjacent pooled string
    # belongs to another object and can move independently.
    EXCEPTION_NAMES = (b'MissingMethodException\0', b'NullReferenceException\0', b'InvalidCastException\0')

    def __init__(self, assembly, script):
        super().__init__(assembly, script)
        for row in script.get('ScriptMetadataMethod', ()):
            self.metadata.setdefault(row['Address'], []).append([row['Name'], row.get('Signature') or ''])
        self.strings = {r['Address']: r['Value'] for r in script.get('ScriptString', ())}
        self.pe.parse_data_directories(directories=[1])
        self.imports = {item.address - self.pe.OPTIONAL_HEADER.ImageBase:
            [library.dll.decode('ascii').lower(), item.name.decode('ascii') if item.name else item.ordinal]
            for library in getattr(self.pe, 'DIRECTORY_ENTRY_IMPORT', ()) for item in library.imports}
        self._rows_cache = {}

    def _end(self, start):
        index = bisect.bisect_right(self.addresses, start)
        require(index < len(self.addresses), 'METHOD_END_UNKNOWN')
        end = self.addresses[index]
        require(0 < end - start < 2**20, 'METHOD_SIZE_INVALID')
        return end

    def reachable(self, start, *, prefix=False):
        from capstone.x86 import X86_OP_IMM
        key = start, prefix
        if key in self._rows_cache:
            return self._rows_cache[key]
        end = self._end(start)
        limit = min(end, start + self.HELPER_BYTES) if prefix else end
        pending, found = [start], {}
        while pending:
            address = pending.pop()
            if address in found or address >= limit:
                continue
            section = self.pe.get_section_by_rva(address)
            require(section is not None and section.Characteristics & 0x20000000,
                    'NATIVE_TARGET_NOT_CODE', hex(address))
            ins = next(self.disassembler.disasm(self.pe.get_data(address, min(15, end-address)),
                                                address, count=1), None)
            require(ins is not None and ins.address + ins.size <= end, 'NATIVE_DECODE_INCOMPLETE')
            found[address] = ins
            require(len(found) <= self.MAX_INSTRUCTIONS, 'NATIVE_GRAPH_TOO_LARGE')
            if ins.mnemonic.startswith('ret') or ins.mnemonic in {'int3', 'ud2'}:
                continue
            if ins.mnemonic.startswith('j'):
                if len(ins.operands) == 1 and ins.operands[0].type == X86_OP_IMM:
                    target = ins.operands[0].imm
                    if start <= target < limit:
                        pending.append(target)
                if ins.mnemonic == 'jmp':
                    continue
            following = address + ins.size
            require(following < end or prefix and following >= limit, 'NATIVE_CFG_FALLTHROUGH')
            if following < limit:
                pending.append(following)
        result = [found[k] for k in sorted(found)]
        self._rows_cache[key] = result
        return result

    def graph(self, name):
        from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP
        entry = unique(self.script['ScriptMethod'], name)['Address']
        helpers, aliases, records = {}, {}, []

        def callee(address):
            if address in self.methods:
                return ['method', sorted(self.methods[address])]
            require(self.pe.get_section_by_rva(address) is not None, 'NATIVE_TARGET_UNKNOWN')
            if address not in helpers:
                require(len(helpers) < self.MAX_HELPERS, 'NATIVE_GRAPH_TOO_LARGE')
                helpers[address] = len(helpers)
            return ['helper', helpers[address]]

        def reference(ins, operand):
            address = ins.address + ins.size + operand.mem.disp
            if address in self.imports:
                return ['import', self.imports[address]]
            if address in self.metadata:
                return ['metadata', sorted(self.metadata[address])]
            if address in self.strings:
                return ['string', self.strings[address]]
            if address == 0 and ins.mnemonic == 'lea':
                return ['image_base']
            section = self.pe.get_section_by_rva(address)
            require(section is not None, 'RIP_OUTSIDE_IMAGE', hex(address))
            if section.Characteristics & 0x80000000:
                if address not in aliases:
                    aliases[address] = len(aliases)
                return ['writable_slot', aliases[address], operand.size]
            if ins.mnemonic == 'lea' and ins.op_str.startswith('r8, '):
                for literal in self.EXCEPTION_NAMES:
                    if self.pe.get_data(address, len(literal)) == literal:
                        return ['exception_type_name', literal.hex()]
            size = 32 if ins.mnemonic == 'lea' else operand.size
            require(size > 0, 'NATIVE_CONSTANT_UNKNOWN')
            raw = self.pe.get_data(address, size)
            require(len(raw) == size, 'NATIVE_CONSTANT_UNREADABLE')
            return ['constant', raw.hex(), size]

        def encode(start, prefix):
            rows = self.reachable(start, prefix=prefix)
            indices = {r.address: i for i, r in enumerate(rows)}
            end = self._end(start)
            tables = {}
            # MSVC's bounded two-table switch: image-base LEA, byte remap,
            # RVA table, then indirect jump. Preserve every remap byte and
            # include each destination's helper prefix, never mask an RVA
            # just because it happens to occur as an immediate displacement.
            if prefix and len(rows) >= 10 and [r.mnemonic for r in rows[:10]] == [
                    'lea', 'cmp', 'ja', 'lea', 'lea', 'movsxd', 'movzx', 'mov', 'add', 'jmp']:
                expected = ['eax, [rcx - 1]', None, None, 'eax, [rcx - 1]', None,
                            'rcx, eax', None, None, 'rcx, rdx', 'rcx']
                require(all(value is None or rows[i].op_str == value for i, value in enumerate(expected)),
                        'NATIVE_SWITCH_UNKNOWN')
                base_op = rows[4].operands[1]
                require(base_op.type == X86_OP_MEM and base_op.mem.base == X86_REG_RIP and
                        rows[4].address + rows[4].size + base_op.mem.disp == 0 and
                        rows[4].op_str.startswith('rdx, '), 'NATIVE_SWITCH_UNKNOWN')
                require(rows[1].op_str.startswith('eax, ') and rows[1].operands[1].type == X86_OP_IMM,
                        'NATIVE_SWITCH_UNKNOWN')
                count = rows[1].operands[1].imm + 1
                require(0 < count <= 4096, 'NATIVE_SWITCH_TOO_LARGE')
                map_rva = rows[6].operands[1].mem.disp
                jump_rva = rows[7].operands[1].mem.disp
                require(rows[6].op_str == f'eax, byte ptr [rdx + rcx + {hex(map_rva)}]' and
                        rows[7].op_str == f'ecx, dword ptr [rdx + rax*4 + {hex(jump_rva)}]', 'NATIVE_SWITCH_UNKNOWN')
                remap = self.pe.get_data(map_rva, count)
                require(len(remap) == count, 'NATIVE_SWITCH_UNREADABLE')
                targets = self.pe.get_data(jump_rva, 4 * (max(remap) + 1))
                require(len(targets) == 4 * (max(remap) + 1), 'NATIVE_SWITCH_UNREADABLE')
                addresses = [r[0] for r in struct.iter_unpack('<I', targets)]
                require(all(start <= a < end for a in addresses), 'NATIVE_SWITCH_TARGET_INVALID')
                tables[rows[6].address] = (map_rva, ['switch_map', remap.hex()])
                tables[rows[7].address] = (jump_rva, ['switch_cases', [callee(a) for a in addresses]])
            tokens = []
            for ins in rows:
                op = ins.op_str
                refs = [reference(ins, operand) for operand in ins.operands
                        if operand.type == X86_OP_MEM and operand.mem.base == X86_REG_RIP]
                if refs:
                    require(len(refs) == 1, 'RIP_TARGET_AMBIGUOUS')
                    op = re.sub(r'\[rip[^]]*\]', 'REFERENCE', op)
                if ins.address in tables:
                    address, table = tables[ins.address]
                    op = op.replace(hex(address), 'TABLE'); refs.append(table)
                if (ins.mnemonic == 'call' or ins.mnemonic.startswith('j')) and len(ins.operands) == 1 and ins.operands[0].type == X86_OP_IMM:
                    address = ins.operands[0].imm
                    if address in indices:
                        op = 'INS:' + str(indices[address])
                    elif prefix and ins.mnemonic.startswith('j') and start <= address < end:
                        op = 'PREFIX_EXIT:' + str(address - start)
                    else:
                        op = 'CALLEE'; refs.append(callee(address))
                tokens.append([ins.mnemonic, op.replace(' ', ''), refs])
            return tokens

        records.append(encode(entry, False))
        position = 0
        while position < len(helpers):
            address = next(a for a, index in helpers.items() if index == position)
            records.append(encode(address, True)); position += 1
            require(sum(map(len, records)) <= self.MAX_INSTRUCTIONS, 'NATIVE_GRAPH_TOO_LARGE')
        return records

    def fingerprint(self, name):
        return digest(self.graph(name))
