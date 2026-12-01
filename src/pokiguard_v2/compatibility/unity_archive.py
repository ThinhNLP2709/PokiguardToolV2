"""Bounded read-only UnityFS 9 extraction into memory; never writes game data.

The v9 storage-block offset field is described by UnityDataTools ArchiveDetector.
Unknown flags/versions fail closed instead of feeding v9 data to a v8 parser.
"""
from __future__ import annotations
import io
import struct

from .profile import require

MAX_BYTES = 256 * 1024 * 1024


def unpack_archive(raw: bytes) -> dict[str, bytes]:
    require(0 < len(raw) <= MAX_BYTES, 'UI_ARCHIVE_SIZE_INVALID')
    stream = io.BytesIO(raw)

    def read(fmt):
        size = struct.calcsize(fmt); data = stream.read(size)
        require(len(data) == size, 'UI_ARCHIVE_TRUNCATED')
        return struct.unpack(fmt, data)

    def string():
        data = bytearray()
        for _ in range(512):
            b = stream.read(1)
            require(bool(b), 'UI_ARCHIVE_TRUNCATED')
            if b == b'\0':
                return data.decode('utf-8')
            data.extend(b)
        raise ValueError('UI_ARCHIVE_NAME_TOO_LONG')

    require(string() == 'UnityFS', 'UI_ARCHIVE_SIGNATURE_INVALID')
    version, = read('>I')
    require(version == 9, 'UI_ARCHIVE_VERSION_UNKNOWN')
    string(); string()
    size, compressed, expanded, flags = read('>QIII')
    require(size == len(raw) and flags & ~0x3FF == 0 and flags & 0x40,
            'UI_ARCHIVE_HEADER_INVALID')
    require(0 < compressed <= MAX_BYTES and 0 < expanded <= 16 * 1024 * 1024,
            'UI_ARCHIVE_METADATA_TOO_LARGE')
    start = (stream.tell() + 15) & ~15
    metadata_start = len(raw) - compressed if flags & 0x80 else start
    require(start <= metadata_start <= len(raw)-compressed, 'UI_ARCHIVE_METADATA_INVALID')

    def decompress(data, count, mode):
        require(mode in (0, 2, 3), 'UI_ARCHIVE_COMPRESSION_UNKNOWN')
        if mode:
            import lz4.block
            result = lz4.block.decompress(data, uncompressed_size=count)
        else:
            result = data
        require(len(result) == count, 'UI_ARCHIVE_BLOCK_SIZE_INVALID')
        return result

    table = decompress(raw[metadata_start:metadata_start+compressed], expanded, flags & 0x3F)
    stream = io.BytesIO(table)
    require(len(stream.read(16)) == 16, 'UI_ARCHIVE_TRUNCATED')
    count, = read('>I'); require(0 < count <= 65536, 'UI_ARCHIVE_BLOCK_COUNT_INVALID')
    blocks, previous, total = [], 0, 0
    for _ in range(count):
        uncompressed, compressed_size, block_flags, offset = read('>IIHQ')
        require(0 < uncompressed <= MAX_BYTES and compressed_size > 0 and
                offset >= previous and block_flags & ~0x7F == 0, 'UI_ARCHIVE_BLOCK_INVALID')
        total += uncompressed
        require(total <= MAX_BYTES, 'UI_ARCHIVE_EXPANSION_TOO_LARGE')
        previous = offset + compressed_size
        blocks.append((uncompressed, compressed_size, block_flags, offset))
    count, = read('>I'); require(0 < count <= 4096, 'UI_ARCHIVE_MEMBER_COUNT_INVALID')
    members = []
    for _ in range(count):
        offset, size, member_flags = read('>QQI'); name = string()
        require(name and name not in {n for n, *_ in members} and offset + size <= total,
                'UI_ARCHIVE_MEMBER_INVALID')
        members.append((name, offset, size))
    require(stream.tell() == len(table), 'UI_ARCHIVE_METADATA_TRAILING_DATA')
    data_start = start if flags & 0x80 else start + compressed
    if flags & 0x200:
        data_start = (data_start + 15) & ~15
    data_end = metadata_start if flags & 0x80 else len(raw)
    payload = bytearray()
    for expanded, compressed, flags, offset in blocks:
        require(data_start + offset + compressed <= data_end, 'UI_ARCHIVE_BLOCK_OUT_OF_BOUNDS')
        payload.extend(decompress(raw[data_start+offset:data_start+offset+compressed], expanded, flags & 0x3F))
    return {name: bytes(payload[offset:offset+size]) for name, offset, size in members}
