"""Typed serialized UI graph, independent of Unity's generated object IDs.

Use stable hierarchy/component ownership, exact script identities and named
asset identities. Unresolved or ambiguous reachable references fail closed.
Unknown reachable schemas fail closed; never scan opaque bytes for pointers.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import math
import struct
from pathlib import Path

from .profile import digest, require, CompatibilityError


def script_identity(tree):
    assembly = tree['m_AssemblyName'].removesuffix('.dll')
    name = (tree['m_Namespace'] + '.' if tree['m_Namespace'] else '') + tree['m_ClassName']
    return assembly + ':' + name


def scalar(value):
    if isinstance(value, dict):
        if set(value) == {'m_FileID', 'm_PathID'}:
            return {'reference': True}
        return {k: scalar(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scalar(v) for v in value]
    if isinstance(value, (bytes, bytearray)):
        return {'bytes': len(value), 'sha256': hashlib.sha256(value).hexdigest()}
    if isinstance(value, float):
        if not math.isfinite(value):
            # Particle/material metadata can legitimately contain infinity.
            # Preserve its exact parsed bits; geometry is independently finite-
            # checked by the runtime reader and never inferred from this value.
            return {'ieee754': struct.pack('>d', value).hex()}
    require(value is None or type(value) in (str, int, float, bool), 'UI_VALUE_TYPE_UNKNOWN')
    return value


class UiGraph:
    MAX_OBJECTS = 200000
    NATIVE_EXTERNALS = {'library/unity default resources', 'library/unitydefaultresources',
                        'resources/unity_builtin_extra', 'resources/unity_builtin_extra.assets'}

    def __init__(self, schemas, *, check=lambda: None):
        import UnityPy
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode
        self.env = UnityPy.Environment()
        self.schemas = {k: TypeTreeNode.from_list(v) for k, v in schemas.items()}
        self.labels, self.objects, self.trees, self.kinds, self.keys = {}, {}, {}, {}, {}
        self.errors, self.managed = {}, set()
        self.check = check

    def load(self, path: Path, label: str):
        from .unity_archive import unpack_archive
        raw = path.read_bytes()
        if raw.startswith(b'UnityFS\0'):
            members = unpack_archive(raw)
            for index, (name, content) in enumerate(members.items()):
                from .unity_typetree import independent_type_tree
                with independent_type_tree():
                    loaded = self.env.load_file(content, name=name)
                if hasattr(loaded, 'objects'):
                    self.labels[id(loaded)] = label + ':' + str(index)
        else:
            self.env.path = str(path.parent)
            loaded = self.env.load_file(str(path))
            self.labels[id(loaded)] = label
            # Preload resource streams without SerializedFile.load_dependencies,
            # which reloads already labeled externals and replaces their owners.
            for resource in path.parent.glob('*.resS'):
                if self.env.get_cab(resource.name) is None:
                    self.env.load_file(str(resource))

    def _file_label(self, file):
        require(id(file) in self.labels, 'UI_DEPENDENCY_NOT_LOADED', str(file.name))
        return self.labels[id(file)]

    def _pointer(self, file, pointer):
        from UnityPy.classes.PPtr import PPtr
        file_id, path_id = pointer['m_FileID'], pointer['m_PathID']
        require(type(file_id) is int and type(path_id) is int and file_id >= 0, 'UI_POINTER_INVALID')
        if path_id == 0:
            require(file_id == 0, 'UI_NULL_POINTER_INVALID')
            return None
        if file_id:
            require(file_id <= len(file.externals), 'UI_EXTERNAL_INDEX_INVALID')
            external = file.externals[file_id - 1]
            if external.path.lower() in self.NATIVE_EXTERNALS:
                return ('builtin', external.path.lower(), path_id, external.guid.hex())
        try:
            target = PPtr(m_FileID=file_id, m_PathID=path_id, assetsfile=file).deref()
        except (FileNotFoundError, ValueError, KeyError, AttributeError) as exc:
            raise CompatibilityError('UI_REFERENCE_UNRESOLVED', str(exc)) from exc
        return self._file_label(target.assets_file), target.path_id

    def parse(self):
        files = [f for f in self.env.files.values() if id(f) in self.labels]
        for file in files:
            for obj in file.objects.values():
                key = self._file_label(file), obj.path_id
                self.objects[key] = obj
        require(len(self.objects) <= self.MAX_OBJECTS, 'UI_OBJECT_LIMIT')
        for key, obj in self.objects.items():
            self.check()
            kind = obj.type.name
            try:
                if kind == 'MonoBehaviour':
                    head = obj.parse_monobehaviour_head()
                    script = head.m_Script.deref_parse_as_dict()
                    kind += ':' + script_identity(script)
                    schema = self.schemas.get(script_identity(script))
                    if schema is not None:
                        tree = obj.read_typetree(nodes=schema)
                        require(tree['m_GameObject'] == {'m_FileID': head.m_GameObject.m_FileID,
                                'm_PathID': head.m_GameObject.m_PathID} and
                                tree['m_Script'] == {'m_FileID': head.m_Script.m_FileID,
                                'm_PathID': head.m_Script.m_PathID} and tree['m_Name'] == head.m_Name,
                                'UI_MONOBEHAVIOUR_HEADER_MISMATCH')
                        self.managed.add(script_identity(script))
                    else:
                        # Only the verified native MonoBehaviour header is
                        # interpreted. No guessed pointer positions in payload.
                        raise ValueError('serialized MonoBehaviour schema unavailable')
                else:
                    tree = obj.read_typetree()
                from .ui_payload import normalize_payload
                tree = normalize_payload(kind, tree, obj.assets_file)
                self.trees[key] = tree
            except Exception as exc:
                self.errors[key] = str(exc)
                # Keep an error marker for unused objects. Any reachable
                # object with this marker fails closed during snapshot().
                self.trees[key] = {'opaque_sha256': hashlib.sha256(obj.get_raw_data()).hexdigest(),
                                   'bytes': obj.byte_size}
            self.kinds[key] = kind
        self._identities()

    def _identities(self):
        gameobjects = {k: t for k, t in self.trees.items() if self.kinds[k] == 'GameObject'}
        transforms, by_go = {}, {}
        for key, tree in self.trees.items():
            if self.kinds[key] not in {'Transform', 'RectTransform'}:
                continue
            go = self._pointer(self.objects[key].assets_file, tree['m_GameObject'])
            require(go in gameobjects and go not in by_go, 'UI_TRANSFORM_OWNER_INVALID')
            transforms[key] = tree; by_go[go] = key
        roots = Counter()
        for key, tree in transforms.items():
            if tree['m_Father']['m_PathID'] == 0:
                go = self._pointer(self.objects[key].assets_file, tree['m_GameObject'])
                roots[(key[0], gameobjects[go]['m_Name'])] += 1
        paths = {}

        def path(key, seen):
            if key in paths:
                return paths[key]
            require(key not in seen and len(seen) < 256, 'UI_HIERARCHY_CYCLE')
            tree = transforms[key]; file = self.objects[key].assets_file
            go = self._pointer(file, tree['m_GameObject']); name = gameobjects[go]['m_Name']
            parent = self._pointer(file, tree['m_Father'])
            if parent is None:
                require(roots[key[0], name] == 1, 'UI_ROOT_AMBIGUOUS', name)
                value = key[0] + ':/' + name
            else:
                require(parent in transforms, 'UI_PARENT_UNRESOLVED')
                children = [self._pointer(self.objects[parent].assets_file, p) for p in transforms[parent]['m_Children']]
                require(children.count(key) == 1, 'UI_CHILD_OWNERSHIP_INVALID')
                value = path(parent, seen | {key}) + '/' + str(children.index(key)) + ':' + name
            paths[key] = value
            return value

        for go, tree in gameobjects.items():
            require(go in by_go, 'UI_GAMEOBJECT_WITHOUT_TRANSFORM')
            value = path(by_go[go], set())
            self.keys[go] = value + '#GameObject'
            components = tree['m_Component']
            for index, entry in enumerate(components):
                pointer = entry.get('component', entry)
                component = self._pointer(self.objects[go].assets_file, pointer)
                require(component in self.objects and component not in self.keys, 'UI_COMPONENT_OWNER_INVALID')
                self.keys[component] = value + '#' + str(index) + ':' + self.kinds[component]
        buckets = defaultdict(list)
        for key, tree in self.trees.items():
            if key in self.keys:
                continue
            if self.kinds[key] == 'MonoScript':
                identity = 'MonoScript:' + script_identity(tree)
            else:
                identity = self.kinds[key] + ':' + str(tree.get('m_Name', '')) + ':' + digest(scalar(tree))
            buckets[(key[0], identity)].append(key)
        for (label, identity), keys in buckets.items():
            if len(keys) == 1:
                self.keys[keys[0]] = label + ':asset:' + identity

    def snapshot(self):
        roots = [key for key in self.objects if self.kinds[key] == 'GameObject']
        records, pending, visited = {}, sorted(roots, key=lambda k: self.keys[k], reverse=True), set()

        def normalize(file, value, owner, path=''):
            if isinstance(value, dict):
                if set(value) == {'m_FileID', 'm_PathID'}:
                    key = self._pointer(file, value)
                    if key is None:
                        return None
                    if key[0] == 'builtin':
                        return {'native_asset': list(key[1:])}
                    if key not in self.keys:
                        # Symmetric unnamed assets get the first deterministic
                        # incoming property path from the rooted graph. Later
                        # references reuse that identity, retaining aliasing.
                        require(key in self.objects, 'UI_REFERENCE_UNRESOLVED', str(key))
                        self.keys[key] = owner + '::' + path + ':' + self.kinds[key]
                    pending.append(key)
                    return {'object': self.keys[key]}
                return {k: normalize(file, value[k], owner, path + '.' + k) for k in sorted(value)}
            if isinstance(value, (tuple, list)):
                return [normalize(file, v, owner, path + '[' + str(i) + ']') for i, v in enumerate(value)]
            return scalar(value)

        while pending:
            getattr(self, 'check', lambda: None)()
            key = pending.pop()
            if key in visited:
                continue
            visited.add(key)
            require(key in self.keys, 'UI_OBJECT_IDENTITY_UNKNOWN')
            identity = self.keys[key]
            require(identity not in records, 'UI_OBJECT_IDENTITY_COLLISION')
            tree = self.trees[key]
            require('opaque_sha256' not in tree, 'UI_REACHABLE_SCHEMA_UNKNOWN', self.kinds[key])
            try:
                records[identity] = {'type': self.kinds[key], 'value': normalize(self.objects[key].assets_file, tree, identity)}
            except CompatibilityError as exc:
                raise CompatibilityError(exc.reason, identity + '; ' + str(exc)) from exc
        return records


def compare_ui(expected, current):
    """Only translation float round-off has a small absolute tolerance."""
    require(expected.keys() == current.keys(), 'UI_OBJECT_SET_CHANGED')

    def compare(a, b, path, translation=False, transform=False):
        require(type(a) is type(b), 'UI_VALUE_TYPE_CHANGED', path)
        if isinstance(a, dict):
            require(a.keys() == b.keys(), 'UI_FIELDS_CHANGED', path)
            for key in a:
                compare(a[key], b[key], path + '.' + key,
                        translation or transform and key in {'m_AnchoredPosition', 'm_LocalPosition'}, transform)
        elif isinstance(a, list):
            require(len(a) == len(b), 'UI_ARRAY_CHANGED', path)
            for i, (x, y) in enumerate(zip(a, b)):
                compare(x, y, path + '[' + str(i) + ']', translation, transform)
        elif type(a) is float and translation:
            require(math.isfinite(a) and math.isfinite(b) and abs(a - b) <= 0.0001,
                    'UI_TRANSLATION_CHANGED', path)
        else:
            require(a == b, 'UI_VALUE_CHANGED', path)

    for key in expected:
        compare(expected[key], current[key], key, transform=expected[key].get('type') in {'Transform', 'RectTransform'})
