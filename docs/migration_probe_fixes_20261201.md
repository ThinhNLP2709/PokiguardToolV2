# Sửa lỗi probe trong luồng cập nhật thích ứng — 01/12/2026

Biên bản lịch sử tại checkpoint sửa probe, trước khi hoàn tất UI/native.
Ngày02/12, migration B17→B19 đã chạy thành công cả source/EXE; khi ghép main,
baseline tiếp tục là B19 đã review. Xem [kết quả cuối](migration_semantic_validation_20261201.md)
và [tích hợp main](migration_main_integration_20261202.md).

Nhánh `codex/migration-validation-fixes`, baseline `e7529b4f` (v1.3.8).
Chỉ sửa migration, thông báo và báo cáo; không đổi solver, policy, input,
constants B17, allowlist hoặc contract baseline. Chưa đóng gói/phát hành.

## Những lỗi đã sửa

- Unpack đúng `(ChinhPhucRoomSnapshot, candidates)` trước khi đọc `.clean`.
- Không yêu cầu class combat phải initialize ngay tại phòng boss. Với
  Board/Active/ManagerMatch, chỉ defer khi slot runtime bằng đúng 8 byte trong
  PE đang chọn và là token TypeInfo encoded hợp lệ hoặc zero ban đầu. Các class
  đã initialize vẫn phải khớp exact tên/namespace. ManagerRoom/WsRoomService
  vẫn bắt buộc có trong scene; không làm game initialize class.
- Tạo job trước các gate ABI/UI để giữ nguyên nhân lỗi. Khi audit bị từ chối,
  thu thập thêm các kiểm tra độc lập; lỗi chẩn đoán không thay thế lỗi audit gốc.
- Không khẳng định UI hoặc native semantics đã đổi chỉ vì raw hash/fingerprint
  khác. Báo cáo ghi UNKNOWN, có danh sách file/method cần review.
- Kiểm tra candidate phải thuộc đúng identity trước cả prepare và activation;
  CLI và log GUI có đường dẫn job. Lỗi vẫn giữ nguyên profile trước đó.

## Vì sao B19 chưa tự migrate thành công

GameAssembly SHA-256:
`2b04f6cf842233b8cc62e99a849d680ebe09be008e6aba2fc8315b52158af095`.
Metadata SHA-256:
`a5ef98ddf5b74b1cd020ecb0d87080190b1e8b50517389f26bdf483f722431c2`.

Audit thực tế trên reverse B19: 55 type, 1.722 enum baseline và 2.417 header
declarations đạt; đủ 39 TypeInfo match signature và đều di chuyển. Có 19 file
UI/scene/catalog đổi hash và 40/69 native fingerprint không khớp. Nghiên cứu
trước đó cho thấy raw helper prefixes chứa displacement đổi; đây là lý do
không coi fingerprint mismatch là bằng chứng chắc chắn code đổi chức năng.

Layout/Canvas nhìn giống nhau không chứng minh toàn bộ component, owner,
serialized references và callback giống nhau. Chuẩn hóa native cần xử lý
helper không có symbol, CFG, jump table và reference identity. Bản sửa này
không bỏ qua những phần đó để ép pass. B19 vẫn `UI_ASSETS_CHANGED`, chưa được
ghi vào `profiles/`; full migration/review B19 là mốc riêng người dùng đã để sau.

## Kiểm tra

- `tests.test_compatibility_migration`: 40 test PASS, một nhóm real B17 skip
  vì game cài hiện tại là B19. Các test mới bao phủ tuple, encoded root,
  pointer/token/class sai, thiếu room root, Start không hợp lệ, geometry lệch,
  báo cáo nhiều gate và candidate stale. Fixture cô lập gameplay vẫn đạt.
- Probe chỉ đọc trên B19: bốn root đã initialize đúng class; Active chưa
  initialize và khớp exact token trong PE. Không có lỗi tuple.
- Lần probe đầu ghi nhận WsRoomService không ở trong room/không host,
  dù ButtonStart vẫn interactable; dừng `SCENE_NOT_READY` là đúng. Không dùng
  một nút còn sống để suy ra room/network state.
- Sau khi người dùng vào lại phòng, probe hoàn chỉnh PASS trên PID 1936:
  host boss room, Start ownership/Canvas/geometry ổn định; normalized rect
  `[0.70462963, 0.83055556, 0.92222222, 0.90833333]`. Đây là probe chẩn đoán
  với binding từ exact reverse, không vượt gate để activate profile.
- Chạy engine migration thật với reverse B19 và identity thật: từ chối UI,
  tạo đủ báo cáo; danh sách profile trước/sau và install identity giữ nguyên.
- CLI thật trả exit2/`UI_ASSETS_CHANGED` và đường dẫn job có diagnostics;
  kiểm tra callback GUI hiển thị đúng thông báo hash và ghi đường dẫn job.
- Không gửi input, không ghi file game, không activate profile chẩn đoán.
- Offline gate `python scripts/ci_offline.py`: 759 test PASS, một nhóm real
  B17 skip, 111,347 giây. Chạy với data root riêng và loại các biến
  `GIT_CONFIG_COUNT/KEY_*/VALUE_*` session khỏi môi trường subprocess; không
  thay test hoặc config Git repository.

Bằng chứng kiểm thử ở
`temp/reasoning/game_update_20261201/fixes_validation/`; bản tổng hợp lâu dài
ở `docs/artifacts/game_update_20261201/fixes/`.

Fingerprint source mới (575 file Python):
`51bd3cffa7f8b5375eccca119d29b2567f2970ac8cad15c68ed2eef01203aa91`.
Baseline trước sửa: `a7b346175418fb12f3e7c1019028e2ae731d3346376a106269158b3ed864d005`.
Qualification reasoning cũ không được gắn lại vào source/build mới.
