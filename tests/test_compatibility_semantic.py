"""Negative proof tests: relocation is allowed, semantic changes stay closed."""
import copy
import ctypes
import os
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tests.reasoning_test_paths import reasoning_temp_root
from pokiguard_v2.compatibility.profile import CompatibilityError, RuntimeProfile, load_contract, digest
from pokiguard_v2.compatibility.ui_graph import compare_ui, UiGraph
from pokiguard_v2.compatibility.ui_catalog import Catalog, compare_catalog, bundle_key
from pokiguard_v2.compatibility.unity_archive import unpack_archive
from pokiguard_v2.compatibility.semantic import serialized_fields, managed_serialization_contract, load_semantics, ALGORITHM
from pokiguard_v2.compatibility.ui_payload import shader_entry, strip_shader
from pokiguard_v2.compatibility.ui_remote import compare_remote
from tests.test_compatibility_migration import baseline_profile


class UiProofTests(unittest.TestCase):
    def setUp(self):
        self.before = {'root#Transform': {'type': 'RectTransform', 'value': {
            'm_LocalPosition': {'x': 12.0, 'y': 10.0}, 'm_LocalScale': {'x': 1.0},
            'm_Father': {'object': 'owner'}, 'm_Children': [{'object': 'child'}],
            'm_OnClick': {'target': {'object': 'manager'}, 'method': 'StartRoom'},
            'm_Interactable': True}}}

    def test_translation_roundoff_allowed(self):
        after = copy.deepcopy(self.before)
        after['root#Transform']['value']['m_LocalPosition']['x'] += 0.00001
        compare_ui(self.before, after)

    def test_geometry_callback_owner_alias_and_activation_changes_rejected(self):
        changes = [('m_LocalPosition', {'x': 12.01, 'y': 10.0}),
                   ('m_LocalScale', {'x': 1.00001}), ('m_Father', {'object': 'other'}),
                   ('m_Children', [{'object': 'child'}, {'object': 'child'}]),
                   ('m_OnClick', {'target': {'object': 'other'}, 'method': 'StartRoom'}),
                   ('m_OnClick', {'target': {'object': 'manager'}, 'method': 'CancelRoom'}),
                   ('m_Interactable', False)]
        for key, value in changes:
            after = copy.deepcopy(self.before); after['root#Transform']['value'][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(CompatibilityError):
                compare_ui(self.before, after)

    def test_translation_tolerance_not_applied_to_other_components(self):
        self.before['root#Transform']['type'] = 'MonoBehaviour:example'
        after = copy.deepcopy(self.before); after['root#Transform']['value']['m_LocalPosition']['x'] += 0.00001
        with self.assertRaises(CompatibilityError): compare_ui(self.before, after)

    def test_missing_object_and_nonfinite_translation_rejected(self):
        with self.assertRaises(CompatibilityError): compare_ui(self.before, {})
        after = copy.deepcopy(self.before); after['root#Transform']['value']['m_LocalPosition']['x'] = float('nan')
        with self.assertRaises(CompatibilityError): compare_ui(self.before, after)

    def test_serialized_fields_include_private_attributes_exclude_runtime_and_static(self):
        row = {'text': '''{
public int visible; // 0x10
[SerializeField]
private RectTransform owner; // 0x18
private int runtime; // 0x20
public static int cache; // 0x0
[NonSerialized]
public int ignored; // 0x24
// Methods
public int later; // 0x28
'''}
        self.assertEqual([['visible', 'int', False, []], ['owner', 'RectTransform', False, []]], serialized_fields(row))

    def test_ui_schema_type_order_attributes_and_inheritance_are_pinned(self):
        row = {'kind': 'class', 'declaration': 'public class Ui : MonoBehaviour',
               'text': 'public int one; // 0x10\n[SerializeReference]\nprivate object two; // 0x18\n// Methods'}
        before = managed_serialization_contract({('Game', 'Ui'): row}, [('Game', 'Ui')])
        for field, value in [('declaration', 'public class Ui : Other'),
                             ('text', row['text'].replace('int one', 'float one')),
                             ('text', row['text'].replace('[SerializeReference]', ''))]:
            changed = dict(row); changed[field] = value
            self.assertNotEqual(before, managed_serialization_contract({('Game', 'Ui'): changed}, [('Game', 'Ui')]))

    def test_opaque_reachable_component_cannot_be_silently_accepted(self):
        graph = UiGraph.__new__(UiGraph)
        graph.objects = {('a', 1): SimpleNamespace(assets_file=None)}
        graph.keys = {('a', 1): 'root'}; graph.kinds = {('a', 1): 'GameObject'}
        graph.trees = {('a', 1): {'opaque_sha256': 'a'*64}}
        with self.assertRaisesRegex(CompatibilityError, 'UI_REACHABLE_SCHEMA_UNKNOWN'): graph.snapshot()

    def graph_fixture(self, delta=0, *, shared=True, owner_changed=False):
        graph = UiGraph.__new__(UiGraph)
        graph.check = lambda: None
        graph.keys = {}
        def ptr(value): return {'m_FileID': 0, 'm_PathID': value+delta if value else 0}
        graph._pointer = lambda file, value: ('assets', value['m_PathID']) if value['m_PathID'] else None
        rows = {
            1: ('GameObject', {'m_Name':'Room','m_Component':[{'component':ptr(2)},{'component':ptr(3)}]}),
            2: ('RectTransform', {'m_GameObject':ptr(1),'m_Father':ptr(0),'m_Children':[ptr(5)],
                'm_LocalPosition':{'x':0.0}}),
            3: ('MonoBehaviour:Game:Room', {'m_GameObject':ptr(4 if owner_changed else 1),
                'startButton':ptr(6),'sprite':ptr(7)}),
            4: ('GameObject', {'m_Name':'Start','m_Component':[{'component':ptr(5)},{'component':ptr(6)}]}),
            5: ('RectTransform', {'m_GameObject':ptr(4),'m_Father':ptr(2),'m_Children':[],
                'm_LocalPosition':{'x':10.0}}),
            6: ('MonoBehaviour:UI:Button', {'m_GameObject':ptr(4),'callback':ptr(3),
                'sprite':ptr(7 if shared else 8)}),
            7: ('Sprite', {'m_Name':'','value':10}),
            8: ('Sprite', {'m_Name':'','value':10}),
        }
        graph.kinds = {('assets', k+delta):v[0] for k,v in rows.items()}
        graph.trees = {('assets', k+delta):v[1] for k,v in rows.items()}
        graph.objects = {k:SimpleNamespace(assets_file=None) for k in graph.trees}
        graph._identities()
        return graph

    def test_generated_ids_move_but_graph_aliases_and_component_owners_remain_pinned(self):
        baseline = self.graph_fixture().snapshot()
        compare_ui(baseline, self.graph_fixture(1000).snapshot())
        for graph in (self.graph_fixture(1000,shared=False), self.graph_fixture(1000,owner_changed=True)):
            with self.assertRaises(CompatibilityError): compare_ui(baseline,graph.snapshot())

    def test_cancel_during_graph_snapshot_stops_before_any_result(self):
        graph = self.graph_fixture()
        def cancelled(): raise CompatibilityError('MIGRATION_CANCELLED')
        graph.check = cancelled
        with self.assertRaisesRegex(CompatibilityError,'MIGRATION_CANCELLED'): graph.snapshot()


class NativeProofTests(unittest.TestCase):
    def audit(self, *, base=0x100, helper=0x200, slot=0x8000, other=None, value=7, constant=None, padding=0xCC):
        from capstone import Cs, CS_ARCH_X86, CS_MODE_64
        from pokiguard_v2.compatibility.native_shape import NativeShapeAudit
        raw = bytearray(0x10000)
        def put(at, data): raw[at:at+len(data)] = data
        put(base, b'\xb8'+struct.pack('<I', value)+b'\xe8'+struct.pack('<i', helper-(base+10))+b'\xc3')
        if constant is not None:
            put(helper, b'\xf3\x0f\x10\x05'+struct.pack('<i', 0x6000-helper-8)+b'\xc3')
            put(0x6000, struct.pack('<f', constant))
        else:
            code = b'\x48\x8b\x05'+struct.pack('<i', slot-helper-7)
            code += b'\x48\x8b\x0d'+struct.pack('<i', (other or slot)-helper-14)+b'\xc3'
            put(helper, code)
        put(base+11, bytes([padding])*10)
        audit = NativeShapeAudit.__new__(NativeShapeAudit)
        audit.script = {'ScriptMethod': [{'Name': 'Root', 'Address': base}]}
        audit.addresses = sorted([base, base+0x30, helper, helper+0x80, 0x5000])
        audit.methods = {base: ['Root']}; audit.metadata = {}; audit.strings = {}; audit.imports = {}
        audit._rows_cache = {}
        audit.raw_fixture = raw
        audit.pe = SimpleNamespace(get_data=lambda rva, count: bytes(raw[rva:rva+count]),
            get_section_by_rva=lambda rva: None if not 0 <= rva < len(raw) else SimpleNamespace(
                Characteristics=0xC0000000 if rva >= 0x8000 else 0x40000000 if rva >= 0x6000 else 0x60000000))
        audit.disassembler = Cs(CS_ARCH_X86, CS_MODE_64); audit.disassembler.detail = True
        return audit

    def test_named_and_helper_and_cache_relocation_allowed(self):
        self.assertEqual(self.audit().fingerprint('Root'),
            self.audit(base=0x1100, helper=0x1200, slot=0x9000).fingerprint('Root'))

    def test_constants_and_writable_alias_relationship_changes_rejected(self):
        original = self.audit().fingerprint('Root')
        self.assertNotEqual(original, self.audit(value=8).fingerprint('Root'))
        self.assertNotEqual(original, self.audit(other=0x8010).fingerprint('Root'))
        self.assertNotEqual(self.audit(constant=1.0).fingerprint('Root'), self.audit(constant=1.01).fingerprint('Root'))

    def test_only_unreachable_padding_is_ignored(self):
        self.assertEqual(self.audit(padding=0x90).fingerprint('Root'), self.audit(padding=0xCC).fingerprint('Root'))

    def test_named_callee_identity_is_not_masked(self):
        a = self.audit(); a.methods[0x200] = ['First']
        b = self.audit(); b.methods[0x200] = ['Second']
        self.assertNotEqual(a.fingerprint('Root'), b.fingerprint('Root'))

    def test_invalid_code_target_fails_closed(self):
        a = self.audit(helper=0x7000)
        with self.assertRaises(CompatibilityError): a.fingerprint('Root')

    def test_bounded_switch_case_mapping_and_targets_are_protected(self):
        def switch(mapping=(0, 1, 0), target=0x290):
            a = self.audit()
            code = b'\x8d\x41\xff\x83\xf8\x02\x77\x78\x8d\x41\xff'
            # image base LEA; signed index; byte remap; RVA table; indirect jump
            code += b'\x48\x8d\x15'+struct.pack('<i', -(0x200+len(code)+7))
            code += b'\x48\x63\xc8\x0f\xb6\x84\x0a'+struct.pack('<I',0x6100)
            code += b'\x8b\x8c\x82'+struct.pack('<I',0x6200)+b'\x48\x03\xca\xff\xe1'
            a.raw_fixture[0x200:0x200+len(code)] = code
            a.raw_fixture[0x6100:0x6103] = bytes(mapping)
            a.raw_fixture[0x6200:0x6208] = struct.pack('<II',0x250,target)
            a.raw_fixture[0x250:0x256] = b'\xb8\x01\0\0\0\xc3'
            a.raw_fixture[0x290:0x296] = b'\xb8\x02\0\0\0\xc3'
            return a
        # Extend the helper's declared bound so both cases remain in its body.
        a=switch(); a.addresses=[0x100,0x130,0x200,0x300,0x5000]
        b=switch((1,0,1)); b.addresses=a.addresses
        self.assertNotEqual(a.fingerprint('Root'),b.fingerprint('Root'))
        invalid=switch(target=0x9000);invalid.addresses=a.addresses
        with self.assertRaisesRegex(CompatibilityError,'NATIVE_SWITCH_TARGET_INVALID'): invalid.fingerprint('Root')


class ArchiveProofTests(unittest.TestCase):
    def bundle(self, payload=b'hello'):
        table = bytes(16)+struct.pack('>I', 1)+struct.pack('>IIHQ', len(payload),len(payload),0,0)
        table += struct.pack('>IQQI', 1,0,len(payload),0)+b'CAB-test\0'
        head = b'UnityFS\0'+struct.pack('>I',9)+b'6.x.x\0test\0'
        size = ((len(head)+20+15)&~15)+len(table)
        size = ((size+15)&~15)+len(payload)
        head += struct.pack('>QIII',size,len(table),len(table),0x240)
        data = head+bytes((-len(head))%16)+table
        return data+bytes((-len(data))%16)+payload

    def test_v9_offset_blocks_unpack_without_writing(self):
        self.assertEqual({'CAB-test': b'hello'}, unpack_archive(self.bundle()))

    def test_truncated_version_and_expansion_errors_fail_closed(self):
        raw = self.bundle()
        for changed in (raw[:-1], raw[:11]+b'\x08'+raw[12:], raw[:30]):
            with self.subTest(size=len(changed)), self.assertRaises((CompatibilityError, ValueError)):
                unpack_archive(changed)


class CatalogProofTests(unittest.TestCase):
    def test_animation_is_not_classified_as_visual_only(self):
        from pokiguard_v2.compatibility.ui_catalog import VISUAL, OPAQUE
        self.assertTrue({'UnityEngine.AnimationClip','UnityEngine.RuntimeAnimatorController'} <= OPAQUE)
        self.assertFalse(VISUAL & OPAQUE)
    def baseline(self):
        return {'roots': {'Start': {'owner':'Room', 'dependencies':['bundle'], 'aliases':['Start']}},
            'bundles': {'bundle': {'role':'layout', 'provider':'asset', 'type':['Unity','Scene'],
                'owned_types':['Scene'], 'url_hash':'a'*32, 'options': {'common':'fixed','bundle_name':'bundle'}}}}

    def test_changed_layout_requires_remote_proof(self):
        old = self.baseline(); now = copy.deepcopy(old); now['bundles']['bundle']['url_hash']='b'*32
        self.assertEqual(['bundle'], compare_catalog(old, now))

    def test_alias_provider_role_and_opaque_changes_rejected(self):
        old = self.baseline()
        for part, key, value in [('roots','Start',{}),('bundles','bundle',dict(old['bundles']['bundle'],role='visual')),
                                ('bundles','bundle',dict(old['bundles']['bundle'],provider='other'))]:
            now=copy.deepcopy(old); now[part][key]=value
            with self.assertRaises(CompatibilityError): compare_catalog(old, now)
        old['bundles']['bundle']['role']='opaque'; now=copy.deepcopy(old);now['bundles']['bundle']['url_hash']='b'*32
        with self.assertRaises(CompatibilityError): compare_catalog(old,now)

    def test_catalog_bounds_and_unknown_urls_rejected(self):
        for raw in (b'', bytes(32), struct.pack('<8I',0x0de38942,3,0xfffffff0,0,0,0,0,0)):
            with self.assertRaises(CompatibilityError): Catalog(raw)
        for url in ('http://other/a.bundle','{PokiContentChannel.Base}/StandaloneWindows64/../a_'+'a'*32+'.bundle'):
            with self.assertRaises(CompatibilityError): bundle_key(url)


class ProfileProofTests(unittest.TestCase):
    def test_v2_proof_is_identity_bound_and_v1_still_rejects_changed_ui(self):
        contract=load_contract(); data=baseline_profile(contract).to_dict()
        asset=next(iter(data['identity']['ui_assets']));data['identity']['ui_assets'][asset]['sha256']='f'*64
        with self.assertRaisesRegex(CompatibilityError,'PROFILE_UI_ASSETS_CHANGED'): RuntimeProfile.from_dict(data,contract)
        data.update(schema=2,proof={'algorithm':ALGORITHM,'identity_sha256':digest(data['identity']),
            'baseline_sha256':contract['semantic']['sha256'],'local_objects':3,'local_sha256':'a'*64,'remote':{}})
        profile=RuntimeProfile.from_dict(data,contract)
        self.assertEqual(data,profile.to_dict())
        for key,value in [('identity_sha256','b'*64),('baseline_sha256','b'*64),('algorithm','unknown'),('local_objects',0)]:
            changed=copy.deepcopy(data);changed['proof'][key]=value
            with self.subTest(key=key),self.assertRaises(CompatibilityError): RuntimeProfile.from_dict(changed,contract)

    def test_corrupt_shipped_baseline_is_not_used(self):
        contract=load_contract(); contract['semantic']['sha256']='f'*64
        with self.assertRaisesRegex(CompatibilityError,'SEMANTIC_CONTRACT_CORRUPT'): load_semantics(contract)


class RemoteProofTests(unittest.TestCase):
    def test_remote_metadata_resource_callback_and_file_changes_rejected(self):
        baseline={'CAB': {'immutable_sha256':'a'*64, 'size':256, 'spans':[[64,128]],
            'transforms': {'7': {'type':'RectTransform','value': {'m_LocalPosition':{'x':3.0},
                'm_Father':{'m_FileID':0,'m_PathID':1}}}}}, 'CAB.resS':{'sha256':'b'*64,'size':100}}
        roundtrip=copy.deepcopy(baseline)
        roundtrip['CAB']['transforms']['7']['value']['m_LocalPosition']['x']+=0.00001
        compare_remote(baseline,roundtrip)
        for member,key,value in [('CAB','immutable_sha256','c'*64),('CAB','spans',[[65,129]]),
                                 ('CAB.resS','sha256','c'*64)]:
            changed=copy.deepcopy(baseline);changed[member][key]=value
            with self.assertRaises(CompatibilityError): compare_remote(baseline,changed)
        changed=copy.deepcopy(baseline);changed['CAB']['transforms']['7']['value']['m_Father']['m_PathID']=2
        with self.assertRaises(CompatibilityError): compare_remote(baseline,changed)


@unittest.skipUnless(os.name == 'nt', 'Windows system shader compiler')
class ShaderDebugProofTests(unittest.TestCase):
    def compile(self, filename, expression='p'):
        compiler=ctypes.WinDLL('d3dcompiler_47.dll',winmode=0x800)
        call=compiler.D3DCompile
        call.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_void_p,
            ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint,ctypes.c_uint,ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_void_p)]
        call.restype=ctypes.c_long
        source=('float4 main(float4 p : POSITION) : SV_POSITION { return '+expression+'; }').encode()
        blob,error=ctypes.c_void_p(),ctypes.c_void_p()
        self.assertEqual(0,call(source,len(source),filename,None,None,b'main',b'vs_5_0',5,0,ctypes.byref(blob),ctypes.byref(error)))
        table=ctypes.cast(blob,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        try:
            ptr=ctypes.WINFUNCTYPE(ctypes.c_void_p,ctypes.c_void_p)(table[3])(blob)
            size=ctypes.WINFUNCTYPE(ctypes.c_size_t,ctypes.c_void_p)(table[4])(blob)
            return ctypes.string_at(ptr,size)
        finally:
            ctypes.WINFUNCTYPE(ctypes.c_ulong,ctypes.c_void_p)(table[2])(blob)

    def test_debug_file_names_can_change_but_program_and_wrapper_cannot(self):
        a,b=self.compile(b'baseline.hlsl'),self.compile(b'candidate.hlsl')
        self.assertNotEqual(a,b)
        self.assertEqual(strip_shader(a),strip_shader(b))
        self.assertEqual(shader_entry(b'prefix'+a+b'suffix'),shader_entry(b'prefix'+b+b'suffix'))
        self.assertNotEqual(shader_entry(a),shader_entry(self.compile(b'baseline.hlsl','p+float4(1,0,0,0)')))
        self.assertNotEqual(shader_entry(b'prefix'+a),shader_entry(b'changed'+a))


if __name__ == '__main__': unittest.main()
