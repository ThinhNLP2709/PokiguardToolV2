"""Maintainer compiler: reviewed schemas/install/cache -> shipped UI proof.

Never run on a candidate to bless it. Client migration only reads this proof.
"""
from __future__ import annotations
import argparse
import gzip
import json
from pathlib import Path

from pokiguard_v2.compatibility.exports import dumper_types, dumper_script
from pokiguard_v2.compatibility.native_shape import NativeShapeAudit
from pokiguard_v2.compatibility.profile import (load_contract, canonical, atomic_json,
    contract_path, install_identity, file_hash, require)
from pokiguard_v2.compatibility.semantic import (ALGORITHM, local_snapshot, sidecars,
    serialized_type_keys, managed_serialization_contract)
from pokiguard_v2.compatibility.ui_catalog import Catalog
from pokiguard_v2.compatibility.ui_remote import remote_snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--reverse', type=Path, required=True)
    parser.add_argument('--schemas', type=Path, required=True)
    parser.add_argument('--bundle-cache', type=Path, required=True)
    parser.add_argument('--origin', required=True)
    parser.add_argument('--output', type=Path, default=contract_path())
    args = parser.parse_args()
    contract = load_contract()
    require(file_hash(args.exe.parent/'GameAssembly.dll') == contract['identity']['files']['assembly']['sha256'],
            'BASELINE_BUILD_MISMATCH')
    types = dumper_types(args.reverse)
    schemas = json.loads(args.schemas.read_text('utf-8'))
    keys = serialized_type_keys(types, set(schemas), schemas)
    native = NativeShapeAudit(args.exe.parent/'GameAssembly.dll', dumper_script(args.reverse))
    try:
        methods = {name: native.fingerprint(name) for name in contract['native_methods']}
    finally:
        native.close()
    data = args.exe.parent/(args.exe.stem+'_Data')
    catalog = Catalog((data/'StreamingAssets/aa/catalog.bin').read_bytes()).snapshot()
    cache = {p.parent.name: p for p in args.bundle_cache.rglob('__data')}
    remote = {}
    for key, row in catalog['bundles'].items():
        if row['role'] != 'layout':
            continue
        require(row['url_hash'] in cache, 'BASELINE_BUNDLE_MISSING', key)
        print('Compiling remote', key.rsplit('/', 1)[-1], flush=True)
        remote[key] = remote_snapshot(cache[row['url_hash']])
    proof = {'algorithm': ALGORITHM, 'schemas': schemas, 'ui_type_keys': keys,
        'ui_types': managed_serialization_contract(types, keys), 'native_methods': methods,
        'local': local_snapshot(args.exe, schemas, progress=print), 'remote': remote,
        'catalog': catalog, 'sidecars': sidecars(args.exe), 'origin': args.origin}
    target = args.output.with_name(args.output.stem.replace('compatibility_', 'compatibility_ui_', 1)+'.json.gz')
    target.write_bytes(gzip.compress(canonical(proof), mtime=0))
    contract['identity'] = install_identity(args.exe)
    contract['semantic'] = {'algorithm': ALGORITHM, 'file': target.name, 'sha256': file_hash(target)}
    atomic_json(args.output, contract)
    print('Compiled', len(proof['local']), 'UI objects;', len(remote), 'bundles;', len(keys), 'managed types', flush=True)


if __name__ == '__main__':
    main()
