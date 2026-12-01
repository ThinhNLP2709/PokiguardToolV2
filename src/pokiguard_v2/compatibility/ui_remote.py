"""Conservative remote-scene proof: all bytes exact except typed translations.

This does not guess shared-subtree schemas or remap remote object IDs. A remote
repack that changes metadata/ownership/other objects requires maintainer review.
"""
from pathlib import Path
import hashlib

from .profile import require
from .unity_archive import unpack_archive
from .unity_typetree import independent_type_tree


def remote_snapshot(path: Path):
    import UnityPy
    result = {}
    for name, raw in unpack_archive(path.read_bytes()).items():
        if name.endswith(('.resS', '.resource')):
            result[name] = {'sha256': hashlib.sha256(raw).hexdigest(), 'size': len(raw)}
            continue
        env = UnityPy.Environment()
        with independent_type_tree():
            file = env.load_file(raw, name=name)
        require(hasattr(file, 'objects'), 'UI_REMOTE_FILE_UNKNOWN')
        objects, spans = {}, []
        for obj in file.objects.values():
            if obj.type.name not in {'Transform', 'RectTransform'}:
                continue
            start, size = obj.byte_start, obj.byte_size
            require(0 <= start <= len(raw)-size and size > 0, 'UI_REMOTE_OBJECT_INVALID')
            tree = obj.read_typetree()
            objects[str(obj.path_id)] = {'type': obj.type.name, 'value': tree}
            spans.append((start, start+size))
        end, immutable = 0, hashlib.sha256()
        for start, stop in sorted(spans):
            require(start >= end, 'UI_REMOTE_OBJECT_OVERLAP')
            immutable.update(raw[end:start]); end = stop
        immutable.update(raw[end:])
        result[name] = {'immutable_sha256': immutable.hexdigest(), 'size': len(raw),
                        'spans': [list(span) for span in sorted(spans)], 'transforms': objects}
    return result


def compare_remote(expected, current):
    from .ui_graph import compare_ui
    require(expected.keys() == current.keys(), 'UI_REMOTE_MEMBERS_CHANGED')
    for name, before in expected.items():
        after = current[name]
        require(before.keys() == after.keys(), 'UI_REMOTE_FORMAT_CHANGED', name)
        for key in before:
            if key == 'transforms':
                compare_ui(before[key], after[key])
            else:
                require(before[key] == after[key], 'UI_REMOTE_CONTENT_CHANGED', name+'; '+key)
