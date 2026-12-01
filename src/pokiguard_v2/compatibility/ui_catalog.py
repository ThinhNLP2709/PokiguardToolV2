"""Read-only Unity Addressables binary catalog v3 layout dependency proof.

Offsets/layouts follow BinaryContentCatalogData/BinaryStorageBuffer, checked
against the reviewed Dumper declarations. Never call Addressables or the game.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import re
import struct

from .profile import require

MAX_BYTES = 32 * 1024 * 1024
NONE = 0xFFFFFFFF
BUNDLE = 'UnityEngine.ResourceManagement.ResourceProviders.IAssetBundleResource'
VISUAL = {'UnityEngine.Sprite', 'UnityEngine.Texture2D',
          'UnityEngine.Video.VideoClip', 'UnityEngine.U2D.SpriteAtlas'}
# Animations can drive RectTransform, visibility or interactability. They are
# not visual-only payloads: any change in a used animation bundle stays closed.
OPAQUE = {'UnityEngine.AnimationClip', 'UnityEngine.RuntimeAnimatorController'}
LAYOUT = {'UnityEngine.GameObject', 'UnityEngine.ResourceManagement.ResourceProviders.SceneInstance',
          'UnityEngine.Material', 'UnityEngine.Shader', 'UnityEngine.TextAsset'}


def bundle_key(internal_id):
    normalized = internal_id.replace('\\', '/')
    match = re.fullmatch(r'(\{PokiContentChannel.Base\}/StandaloneWindows64/.+)_([0-9a-f]{32})\.bundle', normalized)
    require(match is not None and '..' not in normalized.split('/'), 'UI_BUNDLE_URL_UNKNOWN')
    return match[1], match[2]


class Catalog:
    def __init__(self, raw):
        require(32 <= len(raw) <= MAX_BYTES, 'UI_CATALOG_SIZE_INVALID')
        self.raw, self.strings, self.arrays, self.types = raw, {}, {}, {}
        self.active_strings = set()
        header = self.ints(0, 8)
        require(header[:2] == (0x0DE38942, 3), 'UI_CATALOG_FORMAT_UNKNOWN')
        self.keys = self.array(header[2], 2)

    def ints(self, offset, count):
        require(type(offset) is int and type(count) is int and 0 <= count <= 1000000 and
                0 <= offset <= len(self.raw) - count * 4, 'UI_CATALOG_OFFSET_INVALID')
        return struct.unpack_from('<' + 'I' * count, self.raw, offset)

    def array(self, offset, width=1):
        if offset == NONE:
            return ()
        if (offset, width) not in self.arrays:
            length, = self.ints(offset - 4, 1)
            require(length % (width * 4) == 0 and length <= MAX_BYTES, 'UI_CATALOG_ARRAY_INVALID')
            values = self.ints(offset, length // 4)
            self.arrays[offset, width] = (values if width == 1 else
                tuple(values[i:i+width] for i in range(0, len(values), width)))
        return self.arrays[offset, width]

    def string(self, identifier, separator=''):
        if identifier == NONE:
            return None
        key = identifier, separator
        if key in self.strings:
            return self.strings[key]
        require(key not in self.active_strings and len(self.active_strings) < 128, 'UI_CATALOG_STRING_CYCLE')
        self.active_strings.add(key)
        if identifier & 0x40000000:
            parts, seen = [], set()
            while identifier != NONE:
                require(identifier not in seen and len(seen) < 256, 'UI_CATALOG_STRING_CYCLE')
                seen.add(identifier)
                string_id, identifier = self.ints(identifier & 0x3FFFFFFF, 2)
                parts.append(self.string(string_id))
            value = separator.join(reversed(parts))
        else:
            offset = identifier & 0x3FFFFFFF
            length, = self.ints(offset - 4, 1)
            require(length <= 16384 and offset + length <= len(self.raw), 'UI_CATALOG_STRING_INVALID')
            value = self.raw[offset:offset+length].decode('utf-16-le' if identifier & 0x80000000 else 'ascii')
        self.strings[key] = value
        self.active_strings.remove(key)
        return value

    def type(self, identifier):
        if identifier not in self.types:
            assembly, classname = self.ints(identifier, 2)
            self.types[identifier] = [self.string(assembly, '.'), self.string(classname, '.')]
        return self.types[identifier]

    def key(self, identifier):
        kind, value = self.ints(identifier, 2)
        require(self.type(kind)[1] == 'System.String', 'UI_CATALOG_KEY_TYPE_UNKNOWN')
        string_id, separator = self.ints(value, 2)
        require(separator <= 0xFFFF, 'UI_CATALOG_SEPARATOR_INVALID')
        return self.string(string_id, chr(separator) if separator else '')

    def options(self, identifier):
        require(identifier != NONE, 'UI_BUNDLE_OPTIONS_MISSING')
        kind, value = self.ints(identifier, 2)
        require(self.type(kind)[1] == 'UnityEngine.ResourceManagement.ResourceProviders.AssetBundleRequestOptions',
                'UI_BUNDLE_OPTIONS_UNKNOWN')
        hash_id, name_id, crc, size, common = self.ints(value, 5)
        require(hash_id + 16 <= len(self.raw) and common + 8 <= len(self.raw), 'UI_BUNDLE_OPTIONS_INVALID')
        return {'hash_bytes': self.raw[hash_id:hash_id+16].hex(), 'bundle_name': self.string(name_id, '_'),
                'crc': crc, 'size': size, 'common': self.raw[common:common+8].hex()}

    def snapshot(self):
        ids = set()
        for _, locations in self.keys:
            ids.update(self.array(locations))
        require(len(ids) <= 150000, 'UI_CATALOG_LOCATION_LIMIT')
        locations, primary_types = {}, defaultdict(set)
        for identifier in sorted(ids):
            key, internal, provider, dependencies, _, extra, kind = self.ints(identifier, 7)
            resource_type = self.type(kind)
            require(resource_type[1] in VISUAL | LAYOUT | OPAQUE | {BUNDLE}, 'UI_CATALOG_RESOURCE_TYPE_UNKNOWN', resource_type[1])
            locations[identifier] = {'key': self.string(key, '/'), 'internal_id': self.string(internal, '/'),
                'provider': self.string(provider, '.'), 'dependencies': self.array(dependencies),
                'type': resource_type, 'extra': extra}
        roots, used, aliases = {}, set(), defaultdict(set)
        protected_ids = {i for i, r in locations.items() if r['type'][1] in LAYOUT}
        for key_id, set_id in self.keys:
            selected = protected_ids.intersection(self.array(set_id))
            if selected:
                value = self.key(key_id)
                for identifier in selected:
                    aliases[identifier].add(value)
        for identifier, row in locations.items():
            if row['type'][1] == BUNDLE:
                continue
            require(row['dependencies'], 'UI_CATALOG_PRIMARY_BUNDLE_MISSING', row['key'])
            primary = row['dependencies'][0]
            require(primary in locations and locations[primary]['type'][1] == BUNDLE,
                    'UI_CATALOG_PRIMARY_BUNDLE_INVALID')
            primary_types[primary].add(row['type'][1])
            if identifier not in protected_ids:
                continue
            require(row['extra'] == NONE, 'UI_CATALOG_LAYOUT_OPTIONS_UNKNOWN', row['key'])
            require(row['key'] not in roots, 'UI_CATALOG_LAYOUT_KEY_AMBIGUOUS')
            dependencies = []
            for dependency in row['dependencies']:
                require(dependency in locations and locations[dependency]['type'][1] == BUNDLE,
                        'UI_CATALOG_DEPENDENCY_UNKNOWN')
                dependencies.append(bundle_key(locations[dependency]['internal_id'])[0]); used.add(dependency)
            roots[row['key']] = {'type': row['type'], 'internal_id': row['internal_id'],
                'provider': row['provider'], 'aliases': sorted(aliases[identifier]), 'dependencies': dependencies}
        bundles = {}
        for identifier in sorted(used):
            row = locations[identifier]; key, url_hash = bundle_key(row['internal_id'])
            require(key not in bundles, 'UI_BUNDLE_IDENTITY_AMBIGUOUS')
            owned_types = primary_types[identifier]
            role = 'layout' if owned_types & LAYOUT else 'visual' if owned_types and owned_types <= VISUAL else 'opaque'
            bundles[key] = {'role': role, 'internal_id': row['internal_id'].replace('\\', '/'),
                'provider': row['provider'], 'type': row['type'], 'url_hash': url_hash,
                'owned_types': sorted(owned_types), 'options': self.options(row['extra'])}
        return {'roots': roots, 'bundles': bundles}


def compare_catalog(expected, current):
    require(expected['roots'] == current['roots'], 'UI_REMOTE_LAYOUT_BINDINGS_CHANGED')
    require(expected['bundles'].keys() == current['bundles'].keys(), 'UI_REMOTE_BUNDLE_SET_CHANGED')
    changed = []
    for key, old in expected['bundles'].items():
        new = current['bundles'][key]
        require(all(old[k] == new[k] for k in ('role', 'provider', 'type', 'owned_types')),
                'UI_REMOTE_BUNDLE_ROLE_CHANGED', key)
        require(old['options']['common'] == new['options']['common'] and
                old['options']['bundle_name'] == new['options']['bundle_name'], 'UI_REMOTE_BUNDLE_OPTIONS_CHANGED', key)
        if old != new:
            require(old['role'] != 'opaque', 'UI_REMOTE_OPAQUE_BUNDLE_CHANGED', key)
            if old['role'] == 'layout':
                changed.append(key)
    return changed
