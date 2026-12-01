"""Normalize storage relocation and compiler debug information, keeping payloads.

D3DStripShader(STRIP_DEBUG_INFO), from the Windows system compiler, removes only
debug information. Shader instructions, reflection and signatures remain hashed.
Never load a DLL from the game or execute shader code.
"""
from __future__ import annotations
import ctypes
import hashlib
import struct

from .profile import require, digest


def strip_shader(raw):
    compiler = ctypes.WinDLL('d3dcompiler_47.dll', winmode=0x800)  # System32 only
    call = compiler.D3DStripShader
    call.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)]
    call.restype = ctypes.c_long
    source, blob = ctypes.create_string_buffer(raw), ctypes.c_void_p()
    require(call(source, len(raw), 2, ctypes.byref(blob)) == 0 and blob.value,
            'UI_SHADER_DEBUG_STRIP_FAILED')
    vtable = ctypes.cast(blob, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    method = ctypes.WINFUNCTYPE
    try:
        pointer = method(ctypes.c_void_p, ctypes.c_void_p)(vtable[3])(blob)
        size = method(ctypes.c_size_t, ctypes.c_void_p)(vtable[4])(blob)
        require(0 < size <= len(raw), 'UI_SHADER_SIZE_INVALID')
        return ctypes.string_at(pointer, size)
    finally:
        method(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])(blob)


def shader_entry(raw):
    """Keep opaque entries exact; strip a single bounded DXBC container only."""
    starts, position = [], raw.find(b'DXBC')
    while position >= 0:
        starts.append(position)
        position = raw.find(b'DXBC', position+4)
    if not starts:
        return hashlib.sha256(raw).hexdigest()
    require(len(starts) == 1, 'UI_SHADER_CONTAINER_AMBIGUOUS')
    start = starts[0]
    require(start + 32 <= len(raw), 'UI_SHADER_CONTAINER_TRUNCATED')
    size, count = struct.unpack_from('<II', raw, start + 24)
    require(32 + count * 4 <= size <= len(raw) - start and count <= 128,
            'UI_SHADER_CONTAINER_INVALID')
    return digest([raw[:start].hex(), strip_shader(raw[start:start+size]).hex(), raw[start+size:].hex()])


def shader_payload(tree):
    """Unity's indexed compressed platform programs; unknown encodings stay exact."""
    import lz4.block
    raw = bytes(tree['compressedBlob'])
    platforms = []
    for offsets, sizes, expanded in zip(tree['offsets'], tree['compressedLengths'], tree['decompressedLengths'], strict=True):
        segments = []
        for offset, size, count in zip(offsets, sizes, expanded, strict=True):
            require(0 <= offset <= len(raw)-size and 0 < count <= 32*1024*1024,
                    'UI_SHADER_SEGMENT_INVALID')
            segments.append(lz4.block.decompress(raw[offset:offset+size], uncompressed_size=count))
        require(segments and len(segments[0]) >= 4, 'UI_SHADER_PROGRAM_INVALID')
        count, = struct.unpack_from('<I', segments[0])
        require(0 < count <= 10000 and 4+12*count <= len(segments[0]), 'UI_SHADER_PROGRAM_INVALID')
        entries, ranges = [], [[] for _ in segments]
        ranges[0].append((0, 4+12*count))
        for i in range(count):
            offset, size, segment = struct.unpack_from('<III', segments[0], 4+12*i)
            require(segment < len(segments) and 0 < size <= len(segments[segment])-offset,
                    'UI_SHADER_PROGRAM_INVALID')
            ranges[segment].append((offset, offset+size))
            entries.append([segment, shader_entry(segments[segment][offset:offset+size])])
        # Preserve all gaps/padding, so no unparsed region can hide a change.
        gaps = []
        for data, spans in zip(segments, ranges):
            end, leftover = 0, []
            for start, stop in sorted(spans):
                require(start >= end, 'UI_SHADER_PROGRAM_OVERLAP')
                leftover.append(data[end:start].hex()); end = stop
            leftover.append(data[end:].hex()); gaps.append(leftover)
        platforms.append({'entries': entries, 'gaps': gaps})
    return platforms


def normalize_payload(kind, tree, file):
    if kind == 'Texture2D' and tree.get('m_StreamData', {}).get('size'):
        from UnityPy.helpers.ResourceReader import get_resource_data
        stream = tree['m_StreamData']
        require(0 < stream['size'] <= 128*1024*1024, 'UI_TEXTURE_TOO_LARGE')
        data = get_resource_data(stream['path'], file, stream['offset'], stream['size'])
        require(len(data) == stream['size'], 'UI_TEXTURE_TRUNCATED')
        tree['m_StreamData'] = {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    if kind == 'Shader' and tree.get('compressedBlob'):
        payload = shader_payload(tree)
        tree = {k: v for k, v in tree.items() if k not in
                {'offsets', 'compressedLengths', 'decompressedLengths', 'compressedBlob'}}
        tree['programs_without_debug'] = payload
    return tree
