# PokiguardToolV2

01/12/2026: source `main` đã migration thủ công sang game **Pet Puzzle
1.7.4.19 (B19)**. Reverse,762 offline tests và probe room/map chỉ đọc đã đạt;
chưa chạy B1/B2. Solver/policy/input giữ nguyên.
[Báo cáo B19](docs/petpuzzle_b19_compatibility_report.md).

## Bản phát hành v1.3.11 — thẻ hỗ trợ, thẻ boss Diệt Thế Ấn, sửa cập nhật tự mở lại

Suy luận Galaxy dùng thẻ hỗ trợ mang theo (bơm Mana/Nộ rồi skill, hồi máu, Phản Dame), giành Mana đầu trận, chặn
boss ăn Mana/Hút, tính thẻ Diệt Thế Ấn của boss từ Đảo Cổ Đại. Cập nhật lỗi vẫn tự mở lại tool.
[Chi tiết](docs/v1.3.11_release_report.md).

## Bản phát hành v1.3.10 — G5 Galaxy Aquar, G17 Galaxy Hollyfrost Fox

Cập nhật trong app từ v1.3.9. Nhận thẻ Galaxy mới của B19 (G5/G17); Suy luận giữ skill khi bàn ít viên
mục tiêu nhưng luôn bảo đảm còn bắn được, dùng số đuôi/ấn từ server. [Nội dung và kiểm chứng](docs/v1.3.10_release_report.md).

## Bản phát hành v1.3.9 — B19

Hỗ trợ Pet Puzzle1.7.4.19 với profile builtin được migration thủ công; giữ
gameplay/Suy luận của v1.3.8. Cập nhật qua **Cài đặt → Cập nhật tool** hoặc
tải ZIP từ [GitHub Releases](https://github.com/ThinhNLP2709/PokiguardToolV2/releases).
Chưa nghiệm thu trận B1/B2 trên B19.
[Nội dung và phạm vi](docs/v1.3.9_release_report.md).

Source làm việc bổ sung **G4 Combo (Shadow Sword)**: nội tại theo tổng viên
hiệu dụng sau nhân x2…x7 trong một nước, gồm cascade; có Cơ bản/Suy luận và
setup có giới hạn. Đã thêm hai route tiến hóa, giảm Kiếm chừa cho boss và ẩn
điều kiện nội tại. User đã kiểm/chốt: hai route tiến hóa WIN; không tiến hóa
LOSS và có lỗi nhận diện sau trận còn mở. Chưa build lại ZIP.
[Checkpoint](docs/phase5/G4_CHECKPOINT_20261123.md),
[nghiên cứu và cách dùng](docs/galaxy_shadow_sword_20261122.md).

G4 ngày23/11 chọn mục tiêu theo cấu hình: không tiến hóa thì combo nội tại;
có route tiến hóa thì ưu tiên Mana/tiến hóa trước. Không bắt buộc ăn Kiếm,
vẫn giảm Kiếm chừa cho boss. [Chi tiết](docs/phase5/G4_ROUTE_GOALS_20261123.md).

Kiến thức boss tự tăng Mana/Nộ, dùng skill và có thể hồi HP đã được đưa vào
lớp đánh giá chung của các lối Suy luận, gồm cả G1/G2/G3/G4. Không coi ít tài
nguyên hoặc không có nước Kiếm là bảo đảm an toàn.
[Cơ chế và giới hạn](docs/boss_skill_knowledge.md).

Mốc source 22/11/2026 trên `main`: đã chốt Demon adviser, tích hợp updater qua
GitHub Releases và migration tương thích tự phục vụ. Checkpoint Demon:
`72604edf`. Các gói ZIP dưới đây là bản đã đóng gói trước mốc này, không phải
bản build lại từ source mới. [Biên bản tích hợp](docs/main_integration_20261122.md).

## Bản phát hành v1.3.8 — Suy luận nâng cấp

Cập nhật trong app từ v1.3.7. Suy luận cho bản EXE tự đo thời gian ở trận đầu (Đơn giản/Cẩn thận/Mega),
G4/G2 kết liễu theo sát thương đo được trong run, Galaxy/G4 không rơi về Cơ bản khi lõi chung lỗi.
[Nội dung và kiểm chứng](docs/v1.3.8_release_report.md).

## Bản phát hành v1.3.7 — B17

Tag `v1.3.7` tạo gói Windows qua CI và Draft Release có manifest cập nhật ký
số. Khách dùng ZIP1.3.6 cũ cần tải/giải nén1.3.7 một lần để có nút
**Cài đặt → Cập nhật tool**. Các lần sau có thể cập nhật trong app khi có bản
stable mới. [GitHub Releases](https://github.com/ThinhNLP2709/PokiguardToolV2/releases),
[nội dung và phạm vi](docs/v1.3.7_release_report.md).

Gói mới gồm updater, migration và checkpoint G4/Demon đã chốt. Lỗi nhận diện
màn sau trận `POSTMATCH_UI_AMBIGUOUS` ghi trong checkpoint G4 vẫn còn mở.

## Bản portable trước: v1.3.6 — B17

[Tải ZIP Windows x64 v1.3.6 / B17](build/v1.3.6-b17/PokiguardToolV2-v1.3.6-b17-win-x64.zip)
· [SHA-256](build/v1.3.6-b17/PokiguardToolV2-v1.3.6-b17-win-x64.zip.sha256)
· [Báo cáo phát hành](docs/v1.3.6_b17_release_report.md).

Gói 18/11/2026 chứa profile game B17 và sửa adviser Hút Mana/Nộ mới nhất.
Đã kiểm source/bytecode, ZIP và hai frozen self-check. **Chưa live test gói mới**;
6 trận B17 đã ghi trước đó thuộc source cũ. Xem [review và giới hạn](docs/phase5/B17_REPLY_DRAIN_REVIEW_20261118.md).
Giải nén toàn bộ rồi chạy `PokiguardToolV2.exe`, giữ `_internal` đi cùng.

[Gói v1.3.6 trước đó](build/v1.3.6/PokiguardToolV2-v1.3.6-win-x64.zip) và
[báo cáo cũ](docs/v1.3.6_release_report.md) vẫn được giữ nguyên.
Các mốc Phase 5 và bản đóng gói bên dưới là lịch sử theo thời điểm ghi nhận.

Mốc nghiên cứu trước đó: đã hoàn thành bước chuẩn hóa outcome chung
và giữ thêm bằng chứng ops/stealType B16,186 test liên quan PASS. Phần học
model đã ghi vào backlog sau các việc cũ còn thiếu dữ liệu; chưa build hoặc
live projection mới. [Tiến độ hiện tại](docs/phase5/RESEARCH_BACKLOG_20261118.md)
· [Kết quả offline](docs/phase5/COMMON_ACTION_OUTCOMES_20261118.md).

Source nghiên cứu mới trên `main` đã sửa điểm tích Nộ/bonus skill sau nước
kiếm thành khoảng có điều kiện.219 kiểm tra PASS,619 replay/20 đổi hợp lệ;
chưa live hoặc build source mới này. Hai trận BASIC/Suy luận đã thắng trước
đó thuộc source666 cũ. [Bằng chứng và giới hạn](docs/phase5/B17_RESOURCE_BALANCE_REVIEW_20261119.md).

Bổ sung tiếp theo: source `e48e94d3…` giữ scorer trên, thêm ordered
STAT_CHANGE/DESTROY. 87 test PASS và một trận BASIC sau sửa thắng,
không safe stop; collector giữ 66 stat update/21 destroy. Bản đầu capture
lỗi đã ghi riêng; đã đóng đủ hai trận kiểm tra. Chưa kiểm REASONING hoặc build source mới.
[Bằng chứng Nộ theo vai trò và native trace](docs/phase5/B17_RAGE_ROLES_AND_TRACE_20261119.md).

Kiểm tiếp trên cùng source: một trận Suy luận thắng sau 14 nước, 42 receipt
hợp lệ, 11 nước khác BASIC; log đủ và không safe stop. Tool đã dừng 1/1.
Đây là kiểm chức năng có giới hạn, chưa là so sánh hiệu quả hoặc live ZIP.
[Báo cáo live Suy luận](docs/phase5/B17_RAGE_REASONING_LIVE_20261119.md).

Source nghiên cứu mới `17c35c7e…` bổ sung rủi ro kiếm sau lấp bàn cho common
adviser và sửa ngân sách tóm tắt log. 112 kiểm tra đạt; paired 633 trạng thái,
95 đổi SWAP hợp lệ, không tăng node cap. Đã kiểm lại toàn bộ 633 trên source
chốt; chưa live/build source này. [Báo cáo](docs/phase5/ADVISER_REFILL_RISK_20261119.md).

Kiểm native tiếp theo trên source `17c35c7e…`: 1 BASIC + 1 Suy luận, hai
WIN và về đúng phòng; R có 10 quyết định/30 receipt hợp lệ, nhánh refill đã
thực thi. Có một khoảng trống capture BASIC được ghi riêng, không safe stop.
Chưa build source này. [Báo cáo live](docs/phase5/REFILL_RISK_NATIVE_20261119.md).

## Phase 5 closeout — 2026-10-31

Checkpoint **v1.3.0** (01/11/2026) includes the completed scoped UI opt-in.
[Release report](docs/v1.3.0_release_report.md) ·
[Next requested scope: common reasoning across styles/target gems](docs/phase5/NEXT_REASONING_SCOPE.md).
The F1 package described below is historical evidence, not the current release.

**ROADMAP COMPLETE — STOP** within the declared scope in
[Final report](docs/phase5/FINAL_REPORT.md). BASIC remains the default; efficacy
is INCONCLUSIVE. The exact F1 test package passed bounded Demon/Shield/Solo/
Lieyun77 lab acceptance. Ordinary UI reasoning selection remains disabled;
other profile pilots retain their historical source/build scopes.

[User guide](docs/phase5/USER_GUIDE.md) · [Rollback](docs/phase5/ROLLBACK.md).
This docs-only closeout does not replace the portable release linked below,
publish a new binary, or authorize more live matches.

## Mở tool trên Windows

### Checkpoint portable v1.3.0 (lịch sử)

[Tải ZIP Windows x64 v1.3.0](build/v1.3.0/PokiguardToolV2-v1.3.0-win-x64.zip)
— checkpoint Phase5, có bật/tắt suy luận trong AI cho Demon Farm ăn Khiên
trong cohort đã kiểm. BASIC vẫn mặc định/fallback; profile riêng không nằm
trong ZIP. Chưa là AI chung cho mọi lối chơi hoặc mọi viên mục tiêu.
Giữ gameplay/reader/input/QTE/ACK của bản UI đã live; game phải đúng b12.
Đóng tool cũ, giải nén toàn bộ ZIP và chạy `PokiguardToolV2.exe`; giữ `_internal`
đi cùng EXE. Xem [phạm vi và kiểm chứng phát hành](docs/v1.3.0_release_report.md).

### Bản portable Release Candidate Phase 2F.2 (lịch sử)

Build chuẩn tạo một bundle Windows x64 không cần cài Python:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build_windows.ps1
```

Artifact build mặc định:

```text
%LOCALAPPDATA%\PokiguardToolV2\package-builds\v1.0.0+15\
PokiguardToolV2-v1.0.0+15-win-x64.zip
```

Giải nén toàn bộ ZIP rồi chạy `PokiguardToolV2.exe`. Không tách riêng EXE ra
khỏi thư mục `_internal`. Runtime data được ghi dưới
`%LOCALAPPDATA%\PokiguardToolV2`, không ghi cạnh EXE, vào source repository hay
thư mục game. Release Candidate đã được clean-build và live-validate từ commit
`1dd53340e20ca405c0bf446682b3fcbf823afe62`. SHA-256 của RC được chấp nhận:

```text
e077a74827478d78bea99200c247f14ba787179352db59a0148bf58d08594a69
```

The source compatibility version at that historical checkpoint was `v1.0.49`.
The accepted Phase 2F.2 artifact above remains `v1.0.0+15`; the current
maintenance release and package are linked separately above.

The historical Pokiguard 1.7.4-b4 build uses Unity IL2CPP metadata 110. Its
verified symbols, exact binary hashes, implemented default paths, and remaining
live-combat boundary are recorded in
[docs/pokiguard_1.7.4_b4_compatibility_report.md](docs/pokiguard_1.7.4_b4_compatibility_report.md).
Unknown future `GameAssembly.dll` hashes fail closed even when their versioned
launcher path is valid.

### Chạy source/developer

Chạy [run_tool.bat](run_tool.bat) từ thư mục gốc project. Launcher sẽ:

- chạy đúng từ thư mục `PokiguardToolV2`;
- ưu tiên Python x64 trong `.venv`, sau đó dùng Python đã cài trên máy;
- chặn mở hai Desktop UI/controller cùng lúc;
- tạo artifact riêng theo thời gian cho mỗi lần mở;
- chỉ mở UI, không tự động Start hoặc Resume farm.

Game phải được mở sẵn. Để Start một farm session mới, user vẫn phải ở đúng
boss lobby; UI sẽ tự xác minh lại lifecycle và target trước khi cho phép Start.
Riêng **Khủng long**: tự vào trận rồi bấm Start, hết giờ chưa đi thì chờ lượt mới;
xác nhận WIN thì dừng ngay, không chờ thưởng/lobby và không tự vào trận tiếp theo.
Trong tab **Settings**, ô **Game executable** lưu full path chính xác, ví dụ
`D:\pc\Pokiguard-1.7.4.exe`. Khi game đổi phiên bản và tên EXE thay đổi, dùng
nút **File...** để chọn launcher mới. `GameAssembly.dll` phải nằm cùng folder.

Source mới có **Cài đặt → Random đi bàn cờ**: Min/Max trước nước đi, Min/Max
random thêm giữa hai click và độ lệch tọa độ 0–10% kích thước ô. Max = 0 tắt
random thời gian của mục đó; tọa độ 0% dùng tâm viên. Xem
[cách dùng và phạm vi kiểm chứng](docs/input_randomization_settings_20261024.md).
Tính năng này đã có trong ZIP v1.2.9.

PokiguardToolV2 is the second-generation automation research project for the
Windows x64 Unity IL2CPP game Pokiguard.

The current architecture reads client state externally and read-only, adapts it
to the established V1 solver, and uses normal foreground Windows input. The V1
computer-vision path remains available as a fallback.

## Safety boundary

- no game-file modification or binary patching;
- no `WriteProcessMemory`, injection, remote thread, or hook;
- no direct Unity gameplay-method invocation;
- no packet or network manipulation;
- no HP, damage, reward, or server-authoritative state modification.

See [AGENTS.md](AGENTS.md) for workspace rules, the
[Phase 3D.1-R1 report](docs/phase3d1_r1_report.md),
[Phase 3D.1-R1 runbook](docs/phase3d1_r1_runbook.md),
[Phase 3C.3 report](docs/phase3c3_report.md),
[Phase 3C.3 runbook](docs/phase3c3_runbook.md),
[Phase 3C.2 report](docs/phase3c2_report.md),
[Phase 3C.2 runbook](docs/phase3c2_runbook.md),
[Phase 3A.2 report](docs/phase3a2_report.md),
[Phase 3A.2 runbook](docs/phase3a2_runbook.md),
[Phase 3A.0 report](docs/phase3a0_report.md),
[Phase 3A.0 runbook](docs/phase3a0_runbook.md),
[Phase 2F.2 report](docs/phase2f2_report.md),
[Phase 2F.2 runbook](docs/phase2f2_runbook.md), and
[release manifest](release/phase2f2_manifest.json) for final RC evidence.

## Current status

The active work is Phase 3D.1-R1 at source version `v1.0.49`. The optional
`Chịu đấm ăn xôi` policy now uses the generic `Điều kiện ra skill` preference:
runtime skill-resource readiness, or inclusive current-board counts for Sword,
Mana, Rage, Drain or Shield. Count values accept `0..256`; the default is
`Kiếm đủ / 10`, meaning current known effective Sword value, including x2–x4,
is `>= 10`. Actual runtime
skill resources remain mandatory for every condition. Boss HP cannot shortcut
the first skill. Distance-two,
Sword-preserving setup remains preferred; `SETUP_BLOCKED` only relaxes soft
setup constraints, and intentional pre-skill Sword damage is removed. The
match-scoped post-skill finisher uses fresh boss HP ratio `<=30%`.
Phase 3C.3 remains accepted as **PASS STRONG** at `v1.0.48`. Phase 3D.1-R1 is
now **PASS STRONG**: refreshed Mode A and Mode B each passed 10/10; Mode B
recorded 10/10 PERFECT immediate first-skill kills, zero PASS/EVOLVE and zero
critical safety violation. Against Mode A it reduced mean combat duration by
36.129% and mean primary gameplay actions by 41.045%. Earlier Phase 3D.1
evidence remains historical because it used the superseded `SETUP_BLOCKED`
fire path.
The exact b4 hash, all moved TypeInfo roots, GameAssembly native bindings, and
shifted Dot tail fields are implemented. Managed Board/turn/ACK/card/Fusion/
pet/lifecycle fields used by default mode remain stable from b3. Offline
verification and the bounded default live run are complete: the repaired b4
path finished a strong 1/1 win with 18/18 native board reads and zero PASS.

The normal Desktop UI now supports the exact
`LEGENDARY/NONE/PET_SKILL/BASIC` profile through the existing immutable
controller and FarmRunner path. V3 two-direction `LR` is the default, while V2
four-direction remains an explicit compatibility option. Unsupported and
ambiguous multi-source profiles remain blocked. User-operated live acceptance
completed exactly 5/5 Pet Skill-profile wins, with four runtime Perfects,
28/28 confirmed directions, four valid Space presses, no extra attempt and no
QTE/gameplay safety violation. Graceful stop completed the current match and
prevented the next entry. The default
`NORMAL/NORMAL/DEFAULT_ATTACK/BASIC` regression completed 1/1 win with
PetSkillAction zero. The final Desktop UI closed cleanly with its poller and
workers stopped while the game remained running.

Phase 3A.2 introduced the typed Desktop pet model. It replaced the Desktop
`ManaPriority` setting with typed **Pet của tôi**, **Tiến hóa**, and **Thẻ sát
thương** fields. `NORMAL/NORMAL/DEFAULT_ATTACK` and
`NORMAL/NONE/DEFAULT_ATTACK` retain the two old BASIC behaviors through a
temporary internal adapter. Other Pet Skill profiles remain fail-closed until
their source selection and gameplay behavior are implemented.
See the [Phase 3A.2 report](docs/phase3a2_report.md) and
[runbook](docs/phase3a2_runbook.md).

The Phase 3A.2 live UI, migration, gate, input audit, and clean shutdown passed.
Its single default-profile match exercised the existing BASIC branches without
Pet Skill, then failed closed as `COMBAT_TERMINAL_UNPROVEN` after the game moved
directly to the main lobby before a terminal result was observable. The report
keeps this B3 limitation explicit; no second match was launched.

Phase 2F.2 remains the latest accepted packaged RC
(**PASS STRONG / BASIC COMPLETE**) and passed all packaged-live stages B1-B6,
including:

```text
read-only attach smoke
-> bounded 10-WIN farm with evidence-backed technical recovery
-> graceful stop
-> checkpoint resume
-> immediate Emergency stop with zero post-ACK input
-> clean shutdown and unchanged game/package hashes
```

Phase 2F.2 has reached **PASS STRONG** and the finite BASIC scope is complete.
The previously untracked QTE reverse report was preserved byte-for-byte in a
separate documentation commit with explicit user authorization before the
release boundary; it was not mixed into the RC artifact or runtime graph.
Canonical release tag: `v1.0.0+15`.

Supported scope remains finite BASIC farming, exact-room session pinning,
read-only state acquisition, normal foreground input, bounded technical
recovery, graceful checkpoint resume, and Emergency stop. General/public
REASONING remains unsupported; bounded Phase5 lab acceptance is documented in
the current final report above. Unbounded farming, automatic game launch/restart or login, target rotation,
memory writes, and network manipulation remain unsupported.

Runtime logs and screenshots under `logs/` are intentionally excluded from Git
because they are large, machine/session-specific diagnostic artifacts.

## Tests

From the project root:

```powershell
python -m unittest discover -s tests -v
```

The accepted Phase 2F.2 RC baseline passes 740 tests. The `v1.0.47` accepted
source baseline passes **1236 tests**; the `v1.0.48` Phase 3C.3 Final Revision
passes **1281 tests**. The current `v1.0.49` Phase 3D.1-R1 generic-condition
revision with the final benchmark analyzer passes **1,354 tests** and adds focused
Pet-Skill-rush coverage, including all six fire conditions, plus regression coverage
for the Pet configuration/capability matrix, preference and checkpoint
migrations, UI visibility/locking, safe future-profile gates, and the unchanged
Phase 3B.3 Pet Skill primitive. Exact stopped-run boards verify that an unsafe
Mana/Rage collection remains first while HP is above 30%, even when the best
Sword-preserving resource move leaves a boss Sword opportunity; Drain and
Shield follow only after no missing-resource move exists. Setup keeps its hard
Sword-safe boundary. It also
retains coverage for the raised card click point, faster fail-closed result confirmation,
direct/indirect opponent Sword replies, the unique-adverse-Sword policy, and
versioned game-location resolution, build-fingerprint gating, the corrected
independent board/lobby/combat-card mappings for the 1.7.4 2:1 viewport, and
both legacy and current 1.7.4 postmatch layouts. It also retains
`VirtualQueryEx.AllocationBase` so live combat-card discovery can cover split
regions of the exact `Board.cardsInHand` allocation under a strict 16 MiB cap.
The standard card strip now uses direct `Board.selectedCards/cardsInHand` plus
`MatchService` ownership after the opening turn; live `CardUI` remains preferred
when available, while a current visual tile proof is still mandatory before a
normal click. This removes late heap-wrapper discovery from the common card
path. The Control tab reports distinct local turns per completed match, the
live current-match count, and total energy on separate lines; EVOLVE plus SWAP
on one local turn counts once. This projection reuses already-deduplicated
TurnNumber observations and performs no extra memory scan or capture.
The Preferences tab now selects `two_click` or the short overshooting `drag`
flick for board SWAPs; cards and UI controls remain ordinary clicks. Exact
Redux 1.7.4 Board ownership now keeps the opening turn board-only, discovers
cards from `selectedCards/cardsInHand` during the first boss turn, and caches
immutable CardData plus validated CardUI addresses for later turns. Periodic
transport maintenance is allocator-neighbour bounded instead of a timer-only
full heap scan; exact unresolved ACK evidence still retains the fail-closed
broad fallback.

Current source reproduction steps are in the
[Phase 3D.1-R1 runbook](docs/phase3d1_r1_runbook.md). Build and acceptance steps for
the accepted RC are in the
[Phase 2F.2 runbook](docs/phase2f2_runbook.md).
# Nhánh thử nghiệm tự cập nhật tương thích

`codex/self-service-compatibility` bổ sung nút **Cài đặt → Cập nhật tương thích**
cho build chỉ đổi địa chỉ. Nhánh/phát hành gốc được giữ tại checkpoint
`7abb167c`; thay đổi không sửa solver, policy hoặc input. Hướng dẫn, điều kiện
chấp nhận và giới hạn: [self-service compatibility](docs/self_service_compatibility.md).
Catalog từ xa chưa cấu hình; luồng local tải toolchain đã khóa checksum và
audit/probe trước khi kích hoạt profile mới.

Trên cùng nhánh đã có **Cài đặt → Cập nhật tool**, xác minh gói có chữ ký,
helper thay cả bundle và khôi phục bản cũ khi health-check thất bại. Pipeline
GitHub Actions đã tạo Draft Release preview, chưa Publish stable.
[Hướng dẫn phát hành](docs/tool_update_release.md) ·
[Biên bản kiểm tra](docs/tool_update_verification_20261119.md).
