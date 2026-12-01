# Pet Puzzle 1.7.4.19 — migration thủ công, 01/12/2026

**Source trên `main` đã chuyển B17 → B19**, từ checkpoint `e7529b4f`
(v1.3.8). Reverse đầy đủ, offline gate và probe phòng/map chỉ đọc đã đạt.
Chưa chạy trận B1/B2, chưa tự mở desktop tool, chưa đóng gói/phát hành EXE.
Không nhập các sửa đổi tính năng self-service từ nhánh
`codex/migration-validation-fixes`; đây là cập nhật builtin thủ công.

## Danh tính và reverse

Game thật `D:\pc` chỉ đọc. Launcher/process `PetPuzzle-1.7.4.exe`, window
`Pet Puzzle`, data directory `PetPuzzle-1.7.4_Data`. Exported VERSION là
`1.7.4.19`. `app.info` vẫn company/product `Pet Puzzle` / `Pet Puzzle`, owner
PlayerPrefs là `HKCU\Software\Pet Puzzle\Pet Puzzle`; không ghi registry.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| GameAssembly.dll | 77684736 | `2b04f6cf842233b8cc62e99a849d680ebe09be008e6aba2fc8315b52158af095` |
| global-metadata.dat | 15109712 | `a5ef98ddf5b74b1cd020ecb0d87080190b1e8b50517389f26bdf483f722431c2` |
| UnityPlayer.dll | 39913384 | `2584be0698de516d555042c682d11a266fa3c143fa5e1194976e7608833eba90` |
| PetPuzzle-1.7.4.exe | 575488 | `a2cbff9327ac828b79c9f971af6b487755ef9697cc1885e8eaebea7957b8caba` |

PE AMD64, GameAssembly preferred base `0x180000000`, SizeOfImage `0x4CD7000`,
timestamp1796104825. Metadata `0xFAB11BAF` /111. Launcher và UnityPlayer giữ
nguyên so B17; GameAssembly/metadata đổi.

Chạy lại pinned Il2CppDumper3.2.1 với .NET10.0.15 portable trực tiếp trên input
hiện tại, vào output mới, sau đó copy tới `reverse/reverse_1.7.4-b19/`.
Có dump.cs/script.json/il2cpp.h, 94 DummyDLLs và analysis scripts. Ba file
reverse chính khớp byte với B19 đã có trước đó. README/provenance/log đặt
ngay trong thư mục reverse; input hash trước/sau không đổi. Không dùng
`D:\poki_reverse`, không tải hoặc thay game.

## Delta đã áp dụng

**42 constant trong 7 runtime module:** hash, 39 TypeInfo, Component cache và
Unmarshal signature. Mỗi RVA join theo exact export/signature, có35 delta khác
nhau; không cộng delta chung. B19 là builtin hash duy nhất; B17 không còn được
attach qua builtin. Các profile external cũ không được đổi contract/hash để tái dùng.

- 289 consumed field bindings và43 selected layouts giữ nguyên tên/kiểu/offset/
  static ownership. 55 type trong contract self-service hiện tại vẫn khớp B17.
- 1.722 enum baseline giữ nguyên; B19 có1.724 enum. 2.414 closed container/
  nullable/value-tuple baseline contracts, tám ABI và sáu JSON layouts giữ nguyên.
- WebSocket closure vẫn `ChatService.<>c__DisplayClass328_0`, `json+0x18` và
  `message+0x20`. Co-op `Active.PlayerStats` RVA`0x4458408` tách khỏi
  PVP RVA`0x4401760`.
- Board/lifecycle, ACK/transport, dispatcher, Dot/multiplier, card/Fusion/pet,
  Audition/QTE và room/map đều trong inventory. Không đổi solver, policy,
  pacing, jitter, default/calibration hoặc logic input.
- Có27 type chung đổi field trong phần settings/rename, event/gacha,
  presentation/effects và compiler closures; có thêm/xóa type và coroutine đổi
  số. Không suy cùng một type từ short name/số closure. Các root/layout tiêu
  thụ nêu trên không thay; các tính năng game mới ngoài phạm vi vẫn UNKNOWN.

AST của bảy module runtime, sau khi bỏ docstring và đúng42 assignment đã
review, khớp snapshot trước migration. 181 module source khác giữ nguyên bytes.
Hai module compatibility chỉ đổi tên resource contract/docstring; compiler,
packaging và tests được cập nhật đồng bộ. Fixture migration mới nối tiếp chuỗi
hash gameplay lịch sử, không ghi đè baseline hoặc cấp quyền runtime.

## Native và tọa độ

Cache `Component.get_gameObject` mới `0x46C61C0`, xác minh cả load/store wrapper
trỏ cùng slot và literal đúng; runtime cache join tới UnityPlayer`0x1197500`.
Unmarshal tag mới RVA`0x1CF60FC`, signature24byte unique:
`f6c301740d488bcbe8276155fe488bd8eb03488b1b4885db`.
Native getters vẫn chứng minh Il2CppClass.static_fields+0x98. Cả16 UnityPlayer
byte signatures giữ nguyên; managed/native roundtrip phòng và map đã đọc được.

Review paired disassembly96 routine:69 routine của contract và các routine
card, skill-phase, room state, map binding, seal Icarus/Trex được chọn từ report
B17. Reachable direct CFG, instruction operands, named method/metadata/string
references và literals khớp; không đọc lẫn dead padding sau HUD `.cctor`.
41 cặp unnamed-helper prefix48byte giữ cùng cấu trúc sau phân biệt displacement.
Đây là manual review có giới hạn; không chứng minh toàn bộ transitive helper,
indirect dispatch hoặc toàn bộ gameplay. Không biến normalization này thành gate
tự động chấp nhận build sau. Fingerprint strict69 routine được biên dịch lại
và pin vào contract **B19** đã review.

SolveBoard/GetCellBaseWorldPosition và HUD constants giữ nguyên trong phạm vi
so; map callback được kiểm độc lập. Mapping64 tâm/112 swap, jitter/pitch của
tool giữ nguyên. B19 combat board→pixel thực, card/QTE, ACK và WIN/LOSS/result
chưa được quan sát trong phiên này, không gắn lại acceptance từ build trước.

## Probe chỉ đọc trên game thật

PID1936, exact EXE/module path. Toàn bộ executable sections của GameAssembly
và UnityPlayer loaded khớp file hiện tại sau relocation ASLR; không chỉ kiểm
header hoặc một prefix. 28 initialized roots đúng class name/namespace;
11 root còn encoded/null khớp exact bytes PE, không ép initialize.

**Phòng:** No.11 pet2321, đảo Thời gian, raw room enemyLevel0, metadata
bossLevel12, displayLevel185. Host, RoomCoopV2Refs/ManagerRoom Start owner,
interactable/groups, Canvas và ba geometry sample đều đạt. Rect normalized
`[0.70462963,0.83055556,0.92222222,0.90833333]`, root aspect2.0. Ảnh foreground
client1280×640 nhận nút Start; ba poll production trả
`BOSS_LOBBY / CHINH_PHUC_ROOM`.

**Bản đồ:** foreground Thời gian, target pet2321/huntOrder1, production
`panel_button_index` proof theo cached server metadata và owner hierarchy,
không heap scan. Rect normalized
`[0.50718468,0.67284835,0.64125803,0.85987672]`, aspect2.0. Kiểm thêm listener
của đúng Button độc lập: closure pet2321, manager đúng, method pointer trỏ
`ManagerChinhPhuc.<>c__DisplayClass41_0.<OnReceived>b__0` RVA`0x1514A50`.
Ba poll production trả `LOBBY_OTHER / CHINH_PHUC_ISLAND`.

Không gửi input, click Start, gọi game method, inject, ghi process/file game
hoặc PlayerPrefs. Ảnh room/map có provenance trong artifacts cục bộ; main hub,
combat và WIN/LOSS/aborted fixture B19 vẫn UNKNOWN.

## Verification và phạm vi còn lại

- Focused binding/native/compatibility:105 test PASS.
- Lifecycle/opening/dispatcher/QTE/card/room/map/postmatch và captured fixtures
  B16/B17:168 test PASS. Fixture lịch sử giữ đúng build scope, không coi là
  live B19.
- `python scripts/ci_offline.py`: **762 test PASS**,119,820 giây. Dùng data root
  riêng và môi trường subprocess không mang session GIT_CONFIG_COUNT/KEY_*/VALUE_*.
- Compile toàn bộ src/tools, import các module liên quan PASS. Identity game
  giữ nguyên sau reverse/audit/probes. Contract B19 tự audit tái tạo đúng profile
  và builtin migration trả `builtin`, không tải/apply profile external.

Source fingerprint mới (575 Python files):
`f0b11a68f2e1409e78e1adff0a579d862c2390efcdbde8189e858ba4308cb914`.
Baseline `a7b346175418fb12f3e7c1019028e2ae731d3346376a106269158b3ed864d005`.
Không rebind qualification reasoning/timing lịch sử sang source/build mới.

**Tiếp theo là B1 do người dùng thực hiện:** một entry, opening8×8 và64 tâm ô
đúng ảnh thật, một swap có ACK, card/QTE nếu xuất hiện, result/return room hoặc
map. Sau B1 mới B2 ba trận với fresh MatchId, không duplicate input, Pass policy
và re-entry đúng. Chỉ sau PASS STRONG mới tăng soak. Đây chưa phải chứng nhận
gameplay mọi pet hoặc release EXE mới.

Bằng chứng cục bộ: `docs/artifacts/game_1_7_4_b19_20261201/` gồm
`static_audit.json`, `native_review.json/.asm`, `root_class_verification.json`,
`readonly_candidates.json`, `readonly_room.json`, `readonly_map.json`,
`map_listener_verification.json`, `constant_migration.json`, `source_verification.json`,
`offline_gate.log`, ảnh room/map và `reverse_provenance.json`.
