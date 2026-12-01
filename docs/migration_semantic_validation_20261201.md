# Kiểm tra tự migration B17 → B19 (01/12/2026)

Nhánh `codex/migration-validation-fixes` giữ source/gameplay B17 để thử migration
thật sang B19. Không merge allowlist B19 từ main, không đổi solver, pacing,
calibration hay input. Main/release v1.3.9 không bị sửa bởi công việc này.

## Hai nguyên nhân từ chối đã xử lý

1. Hash asset thay đổi không đồng nghĩa UI thay đổi: Unity đánh lại object ID,
   stream offset, build GUID, shader debug và float serialization khi build.
   Gate cũ dừng ngay `UI_ASSETS_CHANGED`, chưa kiểm cấu trúc thật.
2. Helper IL2CPP chưa có symbol được pin48 byte raw; RIP-relative displacement,
   call target RVA và literal nằm sát nhau làm fingerprint đổi dù những phần
   được tool tiêu thụ vẫn giữ nguyên.

Không sửa baseline theo candidate để ép pass. Proof được compile riêng từ
install/reverse B17 đã lưu trước cập nhật. Resource nén đi kèm app có SHA-256
trong `compatibility_b17.json`; profile mới ràng buộc digest contract, identity
install và proof. Profile schema1 tiếp tục yêu cầu UI hash exact.

## Phạm vi chứng minh

- Giữ các gate39 TypeInfo,55 managed types tiêu thụ, enum/closed ABI và bridge.
- Native v2 so69 routine: instruction/control-flow reachable của named routine,
  prefix48 byte theo instruction của unnamed helper; giữ tên call/metadata,
  literal, branch, operand width và quan hệ alias của writable slot. Có bounds
  cho helper/instruction và kiểm remap + target table của switch MSVC đã nhận dạng.
  Bỏ dead padding sau return. Không chứng minh toàn bộ native call graph của game.
- Local UI:63.840 đối tượng reachable từ GameObject roots,328 schema đã review;
  pin766 managed serialized type declarations/fields/inheritance. Các field
  runtime private/static không thuộc serialized schema; managed offset tiêu thụ
  vẫn có gate riêng. Mọi reachable object phải parse typed được.
- Stable identities dựa trên hierarchy/component owner và nội dung asset;
  giữ callback target/method, ordered children, active/interactable, Canvas,
  anchor/pivot/scale/rotation và alias tham chiếu. Chỉ position của Transform/
  RectTransform có tolerance tuyệt đối `1e-4`, không áp dụng cho field khác.
- Texture stream được đọc/hash đúng slice thay vì so offset. Shader được so
  sau `D3DStripShader(STRIP_DEBUG_INFO)` từ DLL hệ thống Windows; mã executable,
  reflection/signature và wrapper prefix/suffix vẫn được giữ. Không chạy shader.
- Addressables catalog3:38 root layout, aliases/provider/dependencies/types giữ
  nguyên;36 bundle layout có proof. Visual-only payload không phải layout
  authority. Opaque bundle đổi bị chặn. Match/MatchPVP đổi hash được tải qua
  HTTPS origin đã review, vào job tool; metadata/non-Transform bytes exact,
  native Transform typed được áp dụng tolerance nói trên. Remote object ID hoặc
  metadata repack khác sẽ từ chối, kể cả có thể vô hại.
- UnityFS9 có explicit storage offset; bounds từng block/member và decompression.
  Serialized-file26 có type-tree33 shared subtree: không đoán/decode format này;
  skip inline tree theo byte size, pin metadata exact, chỉ parse native Transform
  bằng schema built-in của UnityPlayer giữ nguyên.
- `boot.config` chỉ bỏ build GUID; settings chỉ bỏ `m_SettingsHash`. Streaming
  file lạ/thêm/xóa bị chặn. Toàn bộ install, gồm `.resS`/`.resource`, được hash
  lại trước/sau audit, probe và lúc attach profile. Không dùng cache hash mtime.

## Baseline và tái tạo

Baseline: `temp/reasoning/game_update_20261201/before/install/`, reverse B17.
Schema được tạo bằng TypeTreeGeneratorAPI0.0.10 từ DummyDll B17, review hai lỗi
generator: `string[]` là vector có string elements; MonoBehaviour `m_Enabled`
phải align theo native header. Parser kiểm ngược m_GameObject/m_Script/m_Name
với header native độc lập. API này chỉ dùng ở bước maintainer, không đi kèm client.

Compiler: `tools/build_ui_compatibility_contract.py --exe <B17-exe> --reverse
<B17-reverse> --schemas <reviewed-schemas.json> --bundle-cache <Unity-cache>
--origin https://cdn.pokiguard.online/addressables/a3`.
Client chỉ cần resource proof + UnityPy1.25.4, không cần DummyDll candidate.
Origin hoặc format mới không tự được cho phép; cần maintainer review.

Evidence: [provenance](artifacts/migration_semantic_20261201/provenance.json),
[static proof](artifacts/migration_semantic_20261201/static_proof.json).
Cold run dùng data root mới, không `--reverse`, không candidate/profile cũ:
tải tool đã pin checksum → fresh dump → static proof PASS → pending live probe.
Ngày02/12, sau khi người dùng vào phòng host, profile đã được kích hoạt thật:
[probe](artifacts/migration_semantic_20261201/probe.json),
[normal attach](artifacts/migration_semantic_20261201/normal_attach.json).
Normal attach (không truyền candidate) nạp đúng profile schema2 và đọc được
Start rect `(0.70462963,0.83055556,0.92222222,0.90833333)`. Access chỉ có
`QUERY_INFORMATION|VM_READ`, `game_inputs=0`. `Active_TypeInfo` chưa initialize
được xác nhận bằng token exact trong binary; bốn root còn lại được đọc đúng.

EXE đóng gói cũng đã chạy cold migration từ data root mới, không có Python/
PYTHONPATH hoặc reverse ngoài bundle: tự tải portable tools, fresh dump,
native/UI audit, live probe và activation đều PASS. Bằng chứng riêng:
[frozen proof](artifacts/migration_semantic_20261201/frozen_static_proof.json),
[frozen probe](artifacts/migration_semantic_20261201/frozen_probe.json).
Đây là bản thử riêng trên nhánh migration, giữ nhãn baseline v1.3.8; không phải
release mới, không thay bản main v1.3.9 đang phát hành.
EXE cuối (cùng source fingerprint dưới đây) đã chạy lại fresh dump/audit/probe
và activation, chỉ tái sử dụng archive tool đã kiểm checksum, không dùng reverse
hay candidate cũ. [Proof cuối](artifacts/migration_semantic_20261201/frozen_final_static_proof.json),
[probe cuối](artifacts/migration_semantic_20261201/frozen_final_probe.json).
GUI smoke của EXE cuối:14 render ticks,0 lỗi UI/thread, poller dừng sạch,
0 Start/Resume/input. [GUI summary](artifacts/migration_semantic_20261201/frozen_gui_summary.json).
Các artifact native này giữ local theo `.gitignore`, không đưa dữ liệu phòng/
account hay địa chỉ process vào source control. Báo cáo này là bản tóm tắt review.

## Kiểm thử

Offline gate cuối: **784 tests, PASS,1 skipped**,106,734s. Skip là nhóm yêu cầu đúng
install B17 trong khi game thật là B19. Dùng data root trống dưới scratch để
không đọc profile của người dùng; bỏ `GIT_CONFIG_COUNT` lỗi của environment
test subprocess. Lượt đầu dùng AppData hiện hữu làm checkpoint tests chạm gate
scope unknown, đồng thời Git subprocess thiếu config value; không sửa gameplay
để bỏ qua hai điều kiện môi trường đó.

Regression gồm relocation native/cache được nhận; đổi literal/callee/cache
alias/switch bị chặn; owner/callback/scale/array/activation/schema đổi bị chặn;
opaque reachable bị chặn; profile v1/v2 stale/corrupt bị chặn; catalog/archive
bounds và URL/remote mutations bị chặn; shader debug filename đổi được nhận
nhưng shader program và wrapper đổi bị chặn. Farm không được tự khởi động.
Regression cuối bổ sung đổi generated ID nhưng giữ graph/alias; đổi component
owner hoặc tách tham chiếu dùng chung bị chặn; animation/controller không được
coi là payload visual-only vì có thể tác động geometry/visibility.

Source fingerprint mới (cũng là fingerprint của bản đóng gói thử cuối):
`f1dd7be8a4bfecf29cbd63c1b543e7e2516611d4062de853dfe6f01ae2af75e0`.
ZIP thử cuối SHA-256:
`786cff09214e0e52540f9d48145479c1fb579040c9b6c95ae1320a1cc27a0bc1`.
Không dùng fingerprint này để sửa qualification gameplay/reasoning lịch sử.

## Nguồn định dạng

- [Unity Addressables BinaryContentCatalogData](https://github.com/needle-mirror/com.unity.addressables/blob/master/Runtime/ResourceLocators/BinaryContentCatalogData.cs)
  và [BinaryStorageBuffer](https://github.com/needle-mirror/com.unity.addressables/blob/master/Runtime/ResourceManager/Util/BinaryStorageBuffer.cs).
- [UnityDataTools ArchiveDetector](https://github.com/Unity-Technologies/UnityDataTools/blob/main/UnityBinaryFormat/ArchiveDetector.cs)
  và [SerializedFileDetector](https://github.com/Unity-Technologies/UnityDataTools/blob/main/UnityBinaryFormat/SerializedFileDetector.cs).
- [Microsoft D3DStripShader](https://learn.microsoft.com/en-us/windows/win32/api/d3dcompiler/nf-d3dcompiler-d3dstripshader)
  và [STRIP_DEBUG_INFO](https://learn.microsoft.com/en-us/windows/win32/api/d3dcompiler/ne-d3dcompiler-d3dcompiler_strip_flags).
