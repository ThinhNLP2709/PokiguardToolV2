# Tự cập nhật tương thích khi game đổi build

01/12/2026: builtin source đã migration thủ công sang **B19** trên `main`.
Contract hiện tại là `compatibility_b19.json`, binding key theo RVA B19; B17
contract giữ làm evidence lịch sử. Ngày02/12 đã tích hợp sửa probe/chẩn đoán
và kiểm tra UI/native từ `codex/migration-validation-fixes`, với semantic proof
compile lại từ B19 đã review. [Report B19](petpuzzle_b19_compatibility_report.md).
[Kiểm chứng tích hợp main](migration_main_integration_20261202.md).

Triển khai trên nhánh `codex/self-service-compatibility`, tách từ checkpoint
`7abb167c0a97f1787d99cb2d415b6df71feea09d`. Nhánh gốc
`codex/phase3a2-board-repair` và các ZIP v1.3.6 trước đó được giữ nguyên.
Đã tích hợp vào `main` cùng checkpoint Demon `72604edf` ngày22/11/2026;
[biên bản tích hợp](main_integration_20261122.md).

## Người dùng thao tác

1. Cập nhật game, thoát tiến trình game cũ rồi mở bản mới.
2. Dừng lượt chạy của tool. Trong **Cài đặt → Cài đặt trò chơi**, chọn đúng
   EXE rồi nhấn **Cập nhật tương thích**.
3. Nếu được yêu cầu, vào phòng boss do mình làm chủ, để hiện nút **Bắt đầu**
   và nhấn lại. Tool không tự vào phòng, bắt đầu trận hay chơi thử.
4. Khi báo thành công, bắt đầu lượt chạy mới. Không chuyển checkpoint hay
   chứng nhận gameplay của build cũ sang build mới.

Build B19 đã được hỗ trợ sẵn nên nút trả về ngay, không tải hoặc thay profile.
Với build mới, app tự tải Il2CppDumper 3.2.1 và .NET 10.0.15 portable đã khóa
checksum. Không cần Python, Git, bộ reverse riêng hoặc quyền administrator.
Lần đầu cần Internet; lần sau dùng cache đã kiểm lại từ archive gốc.

## Phạm vi tự động chấp nhận

Chỉ nhận profile **đổi địa chỉ** trong contract hiện tại đã chứng minh:

- Đúng hash/kích thước launcher, GameAssembly, UnityPlayer, metadata, app.info;
  metadata111, PE x64. UnityPlayer phải giữ nguyên.
- UI được so theo đồ thị typed: hierarchy, component/script owner, callback,
  geometry, dữ liệu và quan hệ tham chiếu. Chỉ Transform/RectTransform position
  có sai số tuyệt đối tối đa `1e-4`; scale/rotation/anchor/callback phải khớp.
  Asset ID và offset đóng gói được chuẩn hóa bằng nội dung thực, không bỏ qua
  dữ liệu. `.resS`/`.resource` cũng thuộc danh tính install khi kích hoạt/attach.
  Schema reachable không đọc được thì từ chối. Không suy UI từ số version.
- Catalog Addressables v3 giữ đúng aliases/provider/dependency/loại resource.
  Bundle layout đổi phải qua proof baseline: metadata và nội dung khác giữ exact,
  chỉ translation typed được áp dụng tolerance. Hiện có baseline36 bundle layout.
  Bundle opaque đổi, format/nguồn CDN mới hoặc baseline thiếu thì từ chối.
- `boot.config` chỉ bỏ build GUID; Addressables settings chỉ bỏ settings hash.
  Shader chỉ bỏ debug qua `D3DStripShader(STRIP_DEBUG_INFO)` của Windows System32;
  mã shader và phần wrapper vẫn được so. Các thay đổi cấu hình khác bị chặn.
- 39 TypeInfo match exact tên/signature; 55 kiểu tiêu thụ giữ nguyên field,
  kiểu, offset, static ownership và constants; enum/closed-container ABI giữ nguyên.
- 69 routine native, gồm các routine HUD/tâm ô, giữ nguyên fingerprint ngữ nghĩa
  bảo thủ. Call có symbol giữ exact identity; helper chưa định danh được decode
  trong prefix48 byte theo biên instruction, giữ branch, literal và quan hệ alias
  của cache. Switch được kiểm cả remap/table target. Không phải chứng minh toàn
  bộ native implementation bắc cầu qua mọi hàm được gọi.
- Component icall cache được decode load/store từ wrapper; unmarshal phải có
  unique signature; getter phải vẫn chứng minh static_fields+0x98.
- Probe tiến trình thật chỉ với QUERY_INFORMATION|VM_READ: executable section
  phải khớp file hiện tại sau chuẩn hóa relocation ASLR; root class đúng owner;
  phòng và Start Button có ownership/Canvas/geometry ổn định.

UI/layout/Unity/decoder đổi hoặc có UNKNOWN thì dừng. Không cộng delta chung,
đoán địa chỉ, sửa game, inject, gọi method hay gửi packet. Đây không phải bộ
migration tự động cho mọi phiên bản game.

## Cách tích hợp mà không đổi gameplay

Profile bất biến gắn với từng `Win32RemoteMemory`/attachment. Resolver dùng
RVA của builtin hiện tại như khóa binding và đọc RVA của profile tương ứng. Native reader dùng
cùng object profile. Không monkeypatch globals hoặc sửa code/EXE khi migration.

Không có external profile thì B19 đi đúng đường built-in hiện tại. Solver, scoring,
policy, drain-resource logic, input backend, pacing, jitter và calibration không
đổi bởi migration. Fixture `tests/fixtures/compatibility/b17_gameplay_manifest.json`
giữ nguyên dấu vết240 module của checkpoint trước tính năng. Khi ghép các nâng
cấp Demon, fixture bổ sung `demon_integration_20261122.json` ghi đúng9 module
đã thay trong checkpoint Demon;231 module còn lại vẫn khớp baseline. Đây là
kiểm tra cô lập source, không phải runtime profile hay quyền migrate game mới.

Migration giữ cùng OS controller lease với FarmRunner. GUI khóa Start/Resume
và sửa đường dẫn trong lúc chạy; đóng cửa sổ sẽ hủy worker và thu hồi child
process trước khi thoát. Sau apply, callback hiện hữu detach provider cũ và
xóa cache pointer/metadata trước lần attach tiếp theo. Checkpoint mới của build
đã migrate có sidecar profile ID/run ID/sequence; checkpoint lịch sử không được
gắn lại profile mới. Khi dùng CLI farm trên build migrate phải cấu hình đúng
game trước, nếu không resume bị từ chối do không xác định được build scope.

## Dữ liệu và transaction

Bản đóng gói dùng `%LOCALAPPDATA%\PokiguardToolV2\compatibility\`:

- `tools/`: archive và tool/runtime portable đã khóa checksum.
- `jobs/<job-id>/`: danh tính input, dump mới, log, probe và kết quả.
- `jobs/<job-id>/static_proof.json`: proof UI/native version2, ràng buộc đúng
  install và SHA baseline đi kèm app; scene CDN chỉ được tải về vùng dữ liệu tool.
- `candidates/<assembly-sha256>.json`: đã audit tĩnh, chưa cấp quyền attach thường.
- `profiles/<assembly-sha256>.json`: chỉ được ghi atomically sau probe PASS.

Mỗi dump có thư mục mới; parser không cache output của job trước. Không ghi
vào thư mục game, không gộp dump cũ. Có kiểm tra lại input sau audit/probe và
chặn storage/junction thoát vùng lưu trữ. Lỗi trước activation giữ nguyên file
profile đang có. File profile là điểm commit cuối cùng; log của job dùng trạng
thái `verified_pending_activation` ngay trước điểm đó. Profile verified là
authority về trạng thái activation.

Không xóa preferences hoặc log lịch sử. Không tự Start/Resume sau apply.

Profile schema1 vẫn đòi hash UI exact. Schema2 dành riêng proof mới; contract
đổi sẽ làm cache/profile cũ mất hiệu lực, yêu cầu audit/probe lại. Proof được
compile từ baseline đã review (B19 trên main), không được tự ghi đè bằng dữ liệu candidate. Xem
[bằng chứng B17→B19 và giới hạn](migration_semantic_validation_20261201.md).
Đọc đúng board hay kiểm Start không thay thế live acceptance move/ACK/result.
Migration không cấp chứng nhận reasoning/timing: các gate hash/source cũ vẫn
giữ nguyên và cần qualification mới khi build hoặc source scope thay đổi.
Gate nhận diện build đã hiểu profile verified để cho phép qualification mới;
không thay hash/source trong calibration hay acceptance lịch sử.

## CLI và catalog tùy chọn

Source developer:

```powershell
$env:PYTHONPATH = "D:\PokiguardToolV2\src;D:\PokiguardToolV2"
python -m tools.migrate_compatibility --game "D:\pc\PetPuzzle-1.7.4.exe"
python -m tools.migrate_compatibility --game "D:\pc\PetPuzzle-1.7.4.exe" --prepare --reverse "D:\PokiguardToolV2\reverse\reverse_1.7.4-b17"
```

EXE dùng `--migrate-compatibility --game <EXE> [--prepare] [--reverse <folder>]`.
GUI và CLI gọi cùng engine. Exit0=builtin/verified, exit3=pending, exit2=lỗi;
EXE windowed ghi chi tiết vào startup/packaged_console.log.

Đã có verifier catalog Ed25519 và công cụ maintainer
`tools/sign_compatibility_catalog.py`. Public key được pin trong resource
`compatibility_catalog.json`; private key luôn ở ngoài bản phát hành. Payload
có thời hạn tối đa31 ngày, ký canonical JSON với domain separator riêng.
Profile tải về vẫn phải match contract/install và qua probe cục bộ.

**Chưa cấu hình endpoint hay public key**, vì dự án chưa có dịch vụ phát profile.
Do đó nút hoạt động đầy đủ bằng local migration; không giả lập catalog đã online.
Khi có HTTPS feed, maintainer điền URL/public key vào resource trước đóng gói
và xuất catalog từ các profile đã verified. Lỗi mạng/chữ ký/catalog hết hạn
chuyển sang audit cục bộ; không chấp nhận profile unsigned.

## Kiểm tra đã thực hiện

### Sửa probe và báo cáo từ chối — 01/12/2026

Đã sửa lỗi unpack kết quả `read_chinh_phuc_room`: API trả `(snapshot, candidates)`,
không phải snapshot đơn lẻ. Probe chỉ yêu cầu ManagerRoom/WsRoomService đã
initialize ở phòng boss. Board/Active/ManagerMatch có thể chưa initialize trước
trận đầu; chỉ chấp nhận trạng thái này khi slot vẫn chứa đúng token TypeInfo
encoded (hoặc zero ban đầu) của file GameAssembly hiện tại. Pointer hỏng, token
khác file hoặc class sai tên/namespace vẫn bị từ chối. Không gọi game để ép initialize.

File UI đổi hash không còn khiến luồng thoát trước khi tạo job. Tool vẫn chặn
activation, nhưng chạy reverse/audit để lưu `preflight.json`, `diagnostics.json`
và `result.json`. Báo cáo tách raw hash khác với kết luận UI thực sự đổi; tương
tự, native fingerprint khác chưa chứng minh code khác ngữ nghĩa. Các kiểm tra
managed, enum, closed ABI, TypeInfo và toàn bộ fingerprint được ghi độc lập.
CLI trả đường dẫn job; GUI ghi đường dẫn vào event `compatibility_migration_failed`.
Lần đầu nhánh chẩn đoán này cũng có thể tải toolchain, dù cuối cùng bị từ chối.

Đây là ghi nhận của checkpoint sửa probe ban đầu, khi UI/native còn UNKNOWN.
Sau đó B17→B19 đã tự migrate thành công bằng proof typed UI/native, không thêm
B19 vào allowlist của nhánh thử. Main giữ B19 builtin theo review thủ công và
đã tích hợp proof mới cho các build tiếp theo; UNKNOWN vẫn chặn activation và
qualification cũ không được chuyển. Xem [kết quả cuối](migration_semantic_validation_20261201.md)
và [tích hợp main](migration_main_integration_20261202.md).

- Reverse B17 từ game thật bằng chính toolchain tải mới: CLI thành công, tạo
  đủ dump.cs/script.json/il2cpp.h; audit lại contract đạt; `--prepare` giữ pending.
- UI offline: nút phản hồi B17 đã hỗ trợ, 0 lỗi render, 0 Start/Resume, worker
  và poller đóng sạch. Không có tiến trình game chạy ở lần kiểm tra này.
- Regression cuối: 271 test PASS; gồm migration, provider/resolver/native UI,
  game location, checkpoint, packaging, policy, input và drain-resource logic.
- Không thực hiện live trận đánh/build kế tiếp. Chưa thể khẳng định một build
  chưa có sẽ được chấp nhận; các kiểm tra trên quyết định khi build đó xuất hiện.

Bản EXE trong ZIP thử nghiệm cũng đã qua compatibility self-check, packaging
self-check và packaged reasoning self-check từ thư mục giải nén ZIP, CWD/data
root riêng, không PYTHONPATH. [Biên bản đóng gói](self_service_compatibility_verification.md).

Nguồn toolchain: [Dumper3.2.1](https://github.com/AndnixSH/Il2CppDumper/releases/tag/3.2.1),
[CLI/build instructions](https://github.com/AndnixSH/Il2CppDumper/tree/3.2.1),
[Microsoft .NET10 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json).
