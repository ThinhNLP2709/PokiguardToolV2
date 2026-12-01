"""Skip opaque inline trees in serialized-file 26 by their declared byte size.

UnityDataTools documents that size before each blob. We do NOT decode format
33 shared subtrees. Remote proof pins all metadata bytes and reads only native
Transform objects through the same-Unity built-in schema.
"""
from contextlib import contextmanager
from threading import RLock
from .profile import require

_LOCK = RLock()


@contextmanager
def independent_type_tree():
    from UnityPy.helpers.TypeTreeNode import TypeTreeNode
    with _LOCK:
        descriptor = TypeTreeNode.__dict__['parse_blob']
        original = TypeTreeNode.parse_blob

        def read(cls, reader, version):
            if version != 26:
                require(version <= 23, 'UI_SERIALIZED_VERSION_UNKNOWN')
                return original(reader, version)
            position = reader.Position
            reader.Position = position-4
            size = reader.read_int()
            require(16 <= size <= 16*1024*1024 and reader.read_bytes(4) == b'mhtt'
                    and reader.read_int() == 33,
                    'UI_TYPETREE_VERSION_UNKNOWN')
            reader.Position = position+size
            return None

        TypeTreeNode.parse_blob = classmethod(read)
        try:
            yield
        finally:
            TypeTreeNode.parse_blob = descriptor
