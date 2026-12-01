"""Versioned proof for the reviewed baseline; no candidate build allowlist."""
from __future__ import annotations
import gzip
import hashlib
import json
from pathlib import Path
import re
import threading
import urllib.request

from .profile import require, digest, canonical, file_hash, contract_path, compatibility_root
from .toolchain import check_cancel
from .exports import FIELD

ALGORITHM = 'typed-ui-native-v2'
MAX_PROOF = 128*1024*1024


def load_semantics(contract):
    descriptor = contract['semantic']
    require(descriptor['algorithm'] == ALGORITHM and
            re.fullmatch(r'compatibility_ui_b[0-9]{1,5}\.json\.gz', str(descriptor['file'])) is not None,
            'SEMANTIC_CONTRACT_UNKNOWN')
    path = contract_path().with_name(descriptor['file'])
    require(path.stat().st_size <= 16*1024*1024 and file_hash(path) == descriptor['sha256'],
            'SEMANTIC_CONTRACT_CORRUPT')
    with gzip.open(path, 'rb') as stream:
        raw = stream.read(MAX_PROOF+1)
    require(len(raw) <= MAX_PROOF, 'SEMANTIC_CONTRACT_TOO_LARGE')
    return json.loads(raw)


def serialized_fields(row):
    text = re.split(r'// (?:Properties|Events|Nested|Constructors|Methods)', row['text'])[0]
    result, attributes = [], []
    for line in text.splitlines():
        if line.strip().startswith('['):
            attributes.append(line.strip())
            continue
        match = FIELD.fullmatch(line)
        if match:
            flags = ' '.join(attributes)
            serial = line.strip().startswith('public ') or '[SerializeField]' in flags or '[SerializeReference]' in flags
            if serial and not re.search(r'\b(?:static|readonly|const)\b', match[1]) and '[NonSerialized]' not in flags:
                result.append([match[2], match[1], '[SerializeReference]' in flags,
                    re.findall(r'FormerlySerializedAs\([^\r\n]*?\)', flags)])
            attributes.clear()
        elif line.strip() and not line.strip().startswith('//'):
            attributes.clear()
    return result


def managed_serialization_contract(types, keys):
    """Keep declarations, inheritance, fields and serialization attributes.

    Method bodies/RVAs are not part of a serialized schema. Native consumed
    methods have their own instruction graph proof.
    """
    result = {}
    for image, name in keys:
        row = types.get((image, name))
        require(row is not None, 'UI_MANAGED_TYPE_MISSING', image+':'+name)
        result[image+':'+name] = [row['kind'], row['declaration'], serialized_fields(row)]
    return result


def serialized_type_keys(types, schema_names, schema_nodes):
    """Conservatively include named schema field types and their managed closure."""
    tokens = set(schema_names)
    tokens.update(n['m_Type'].removesuffix('[]') for rows in schema_nodes.values() for n in rows)
    selected = {key for key in types if key[0]+':'+key[1] in schema_names or key[1] in tokens}
    by_token = {}
    for key in types:
        if key[0] in {'mscorlib', 'netstandard'} or key[0].startswith('System'):
            continue  # Closed framework/container ABI is separately pinned.
        for token in (key[1], key[1].split('.')[-1]):
            by_token.setdefault(token, set()).add(key)
    pending = list(selected)
    while pending:
        row = types[pending.pop()]
        parent = row['declaration'].partition(':')[2]
        text = parent + ' ' + ' '.join(v[1] for v in serialized_fields(row))
        for token in re.findall(r'[A-Za-z_][\w.]*', text):
            for key in by_token.get(token, ()):
                if key not in selected:
                    selected.add(key); pending.append(key)
    return sorted(selected)


def local_snapshot(executable, schemas, *, cancel=None, progress=lambda message: None):
    from .ui_graph import UiGraph
    data = executable.parent / (executable.stem+'_Data')
    cancel = cancel or threading.Event()
    graph = UiGraph(schemas, check=lambda: check_cancel(cancel))
    for path in sorted(data.iterdir()):
        check_cancel(cancel)
        if path.is_file() and (path.suffix == '.assets' or re.fullmatch(r'level\d+', path.name)
                               or path.name == 'globalgamemanagers'):
            graph.load(path, path.name)
    progress('Đang đọc cấu trúc UI, component, callback và tài nguyên...')
    graph.parse()
    check_cancel(cancel)
    return graph.snapshot()


def sidecars(executable):
    """Only Unity build IDs are bookkeeping; every other config byte/value is pinned."""
    data = executable.parent / (executable.stem+'_Data')
    boot = (data/'boot.config').read_text('utf-8-sig')
    boot = re.sub(r'(?m)^build-guid=[0-9a-fA-F]{32}$', 'build-guid=<build>', boot)
    settings = json.loads((data/'StreamingAssets/aa/settings.json').read_text('utf-8-sig'))
    value = settings.pop('m_SettingsHash')
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{32}', value), 'UI_SETTINGS_HASH_INVALID')
    return {'boot': boot, 'settings': settings}


def fetch_bundle(row, origin, destination, cancel):
    from .ui_catalog import bundle_key
    key, value = bundle_key(row['internal_id'])
    size = row['options']['size']
    require(type(size) is int and 0 < size <= 64*1024*1024, 'UI_BUNDLE_SIZE_INVALID')
    require(re.fullmatch(r'https://cdn\.pokiguard\.online/addressables/[a-zA-Z0-9_-]+', origin),
            'UI_CONTENT_ORIGIN_UNSUPPORTED')
    suffix = row['internal_id'].removeprefix('{PokiContentChannel.Base}')
    filename = suffix.rsplit('/', 1)[-1]
    require(re.fullmatch(r'[a-zA-Z0-9_.-]+_[0-9a-f]{32}\.bundle', filename), 'UI_BUNDLE_NAME_INVALID')
    url = origin+suffix
    require('?' not in url and '#' not in url and '%' not in url, 'UI_BUNDLE_URL_UNKNOWN')
    destination.mkdir(parents=True, exist_ok=True)
    path = destination/(hashlib.sha256(url.encode()).hexdigest()+'.bundle')
    require(path.resolve().parent == destination.resolve(), 'UI_BUNDLE_STORAGE_LINK_ESCAPE')
    # Cache contents are always re-proved, never trusted by their filename.
    if path.is_file() and path.stat().st_size == size:
        return path
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError('UI_BUNDLE_REDIRECT_REJECTED')
    request = urllib.request.Request(url, headers={'User-Agent': 'PokiguardToolV2-Compatibility/1'})
    payload = bytearray()
    check_cancel(cancel)
    with urllib.request.build_opener(NoRedirect).open(request, timeout=20) as response:
        require(response.geturl() == url, 'UI_BUNDLE_REDIRECT_REJECTED')
        while True:
            check_cancel(cancel)
            block = response.read(min(256*1024, size-len(payload)+1))
            if not block:
                break
            payload.extend(block)
            require(len(payload) <= size, 'UI_BUNDLE_DOWNLOAD_SIZE')
    require(len(payload) == size, 'UI_BUNDLE_DOWNLOAD_TRUNCATED')
    path.write_bytes(payload)
    return path


def audit_ui(executable, types, identity, contract, baseline, *, workspace=None,
             cancel=None, progress=lambda message: None):
    from .ui_graph import compare_ui
    from .ui_catalog import Catalog, compare_catalog
    from .ui_remote import remote_snapshot, compare_remote
    cancel = cancel or threading.Event()
    require(managed_serialization_contract(types, baseline['ui_type_keys']) == baseline['ui_types'],
            'UI_MANAGED_SCHEMA_CHANGED')
    require(sidecars(executable) == baseline['sidecars'], 'UI_CONFIGURATION_CHANGED')
    # New/removed layout files cannot hide outside the typed snapshot.
    require(identity['ui_assets'].keys() == contract['identity']['ui_assets'].keys(), 'UI_FILE_SET_CHANGED')
    for name, row in identity['ui_assets'].items():
        if name.startswith('StreamingAssets/') and name not in {
                'StreamingAssets/aa/catalog.bin', 'StreamingAssets/aa/catalog.hash', 'StreamingAssets/aa/settings.json'}:
            require(row == contract['identity']['ui_assets'][name], 'UI_STREAMING_FILE_CHANGED', name)
    current = local_snapshot(executable, baseline['schemas'], cancel=cancel, progress=progress)
    compare_ui(baseline['local'], current)
    check_cancel(cancel)
    data = executable.parent/(executable.stem+'_Data')
    catalog = Catalog((data/'StreamingAssets/aa/catalog.bin').read_bytes()).snapshot()
    changed = compare_catalog(baseline['catalog'], catalog)
    remote_proofs = {}
    for key in changed:
        check_cancel(cancel)
        require(key in baseline['remote'], 'UI_REMOTE_BASELINE_MISSING', key)
        progress('Đang kiểm tra scene/bundle UI từ CDN: '+key.rsplit('/', 1)[-1])
        base = (workspace or compatibility_root()).resolve()
        destination = (base/'ui_bundles').resolve()
        require(base in destination.parents, 'UI_BUNDLE_STORAGE_LINK_ESCAPE')
        path = fetch_bundle(catalog['bundles'][key], baseline['origin'], destination, cancel)
        snapshot = remote_snapshot(path)
        compare_remote(baseline['remote'][key], snapshot)
        remote_proofs[key] = file_hash(path)
    return {'algorithm': ALGORITHM, 'identity_sha256': digest(identity),
            'baseline_sha256': contract['semantic']['sha256'], 'local_objects': len(current),
            'local_sha256': digest(current), 'remote': remote_proofs}
