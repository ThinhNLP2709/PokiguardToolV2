# Board instance resolution — Phase 1

## 01/12/2026 — B19 manual migration, room/map read-only

Source `main` dùng exact B19 TypeInfo/native anchors; không đổi công thức
board→pixel, solver, policy, jitter/pacing, calibration/default/fallback.
Paired disassembly SolveBoard/GetCellBaseWorldPosition, HUD constants và
consumed Dot/multiplier layouts giữ nguyên trong phạm vi audit. B19 combat
64 tâm ô/112 swap và ACK thực vẫn UNKNOWN tới B1; dữ liệu B17 không được
ghi thành acceptance B19.

Read-only foreground1280×640: room No.11/pet2321/displayLevel185, Start
ownership/phase0/interactable/Canvas và ba sample geometry ổn định, rect
normalized`[0.70462963,0.83055556,0.92222222,0.90833333]`.
Map Thời gian tìm đúng Button pet2321 theo manager panel/server metadata,
rect`[0.50718468,0.67284835,0.64125803,0.85987672]`, không lấy badge/huntOrder
làm tọa độ. Listener độc lập xác minh exact closure pet/manager/callback.
Production poll ba lần nhận đúng room, ba lần nhận đúng island. Không gửi input.
[Báo cáo và bằng chứng](petpuzzle_b19_compatibility_report.md).

## 21/11/2026 — B17 response context native BASIC1/REASONING1 closure

Source c50977f8 remains483 Python files byte-identical. The exact room is
Coop_517437,pet560,boss1845; UI131 is separate from RoomDTO/properties raw0.
BASIC1 and R1 both WIN/claim/return to the clean room;0 safe stop/recovery.
30 immutable-response contexts,28 typed outcomes,13 exact SWAP/ACK contexts.
28 context/published-state joins at exact match/sequence/owned actor agree
on8 numeric stats; all13 comparable ACK contexts differ from pre-input
stats. No nearest-time or opening-context carry-forward. Response fields
must not become pre-action/effect-time features.

R12 decisions/35 checkpoints match actual inputs or the game-confirmed PASS;
replay12/12,worker reaped,72 events written/flushed. PASS turn17 used native
idle_count1/threshold3 with0 gameplay inputs; no hard-coded pass rule added.
3/16 ACK lack typed effects; normalization lost0 records. Source acceptance
is scoped to these observations,not complete capture/damage/strategy quality.
Cap2/2 closed,cumulative30,remaining0; no training/build or new source edits.

[Complete evidence and remaining limits](phase5/RESPONSE_CONTEXT_NATIVE_20261121.md).

## 21/11/2026 — Same-response player context, no new board/process reads

The optional context projection consumes only the immutable JSON already
used by the transport tap after its match/sequence fence. `players` and
`playersStateDelta` key selection was verified statically at B17
ParsePlayersSnapshot RVA0xBA67F0; full/delta merge semantics are not replayed.
Reader/tap/board admission/owner/PASS/executor source files remain byte-identical
to source28 for this milestone. A fake-tap test preserves all64 cells with
no additional target memory queries; it is not new native acceptance.

Context is bound offline to exact match/sequence/event/raw SHA and, only
where existing typed evidence allows, the original SWAP sent/ACK record.
ActorNumber alone does not establish local ownership. Response context is
neither pre-action context nor proof of state at the moment damage occurred.
Missing fields, null, full/delta source, invalid/omitted optional metadata
remain explicit. No opening snapshot carry-forward or nearest-time join.
Optional context cannot evict validated effect/fullPower evidence or grant
input.130 historical files retain exact normalization; no retrofilled context.
Source c50977f8 has offline proof only; source28 native proof remains scoped
to its original run.0 new matches/inputs/attachments.

[Implementation and verification](phase5/RESPONSE_CONTEXT_BINDING_20261121.md).

## 18/11/2026 — B17 room and independent map callback proof

Board root 0x43F68F0 and Active 0x43F68F8 are exact B17 TypeInfo slots. All
existing board/cell/lifecycle/ACK/transport/card/QTE fields retain B16 layout.
The production profile changes only verified constants and build admission;
solver, policy, calibration, input pacing and ±10% jitter are preserved.

Three production samples identify the host room for Lion Star 1473, display
lv105, Bóng đêm. ManagerRoom/V2 Start is active/interactable at Idle, CanvasGroup
clean, with stable rect `(0.70463,0.83056,0.92222,0.90833)` on the 2:1 root.
The real 1280x640 room fixture shows Bắt Đầu; locator confidence is 0.99.
Invite/reminder are closed. A raw room enemy level of 0 is not promoted to a
server combat level; the displayed 105 is separately confirmed from metadata/UI.

Map target uses pet ID 1473 at cached index 4. Its Button also owns the exact
ManagerChinhPhuc.<>c__DisplayClass41_0 callback with pet ID 1473 and the live
manager. Independent listener method-pointer identity confirms the binding;
badge numbering is not authority. Button center is approximately
`(0.423187,0.399495)`, or `(542,256)` on 1280x640. Map raw level 11 and display
105 remain distinct fields. No agent click was sent.

SolveBoard, GetCellBaseWorldPosition and HUD constants match B16 in the audited
scope. Replay of 64 centers, 112 swaps and four size profiles is offline using
historical combat frames. B17 live board→pixel, ACK, actual card/QTE and result
acceptance remain UNKNOWN until B1/B2; prior timing/live calibration is not
relabeled for B17. Foreground must still pass live preflight at input time.

[Full build identity, evidence, tests and acceptance](petpuzzle_b17_compatibility_report.md).


## 18/11/2026 — Native first-wave outcome observations

Two saved B16 Demon Shield moves have native actor/match/sequence interval
attribution plus exact SWAP ACKs. Existing geometry reconstructs4/6 physical
Sword cells and5/7 effective Sword; all six effective gem totals match their
destroyed tags. POWER precedes DAMAGE and uppercase after.HP/SHIELD reconcile
within those batches. These are scoped observations, not complete effect
coverage, a wire coordinate echo, a power threshold or a damage formula.
No board provider/input authority changed.
[Evidence and exclusions](phase5/COMBAT_NORMALIZATION_20261118.md).

## 17/11/2026 — Optional combat outcome evidence

Outcome diagnostics use the immutable response JSON already obtained by
DispatcherTransportTap. An attached-board record requires the exact accepted
OpeningBoardSnapshot instance, MatchId and srvSeq; reused callback addresses
cannot attach old evidence to a new snapshot. Skill responses without a board
are retained separately and explicitly lack board attestation. They are never
fed into board ownership, action acceptance, ACK or QTE resolution.
Invalid/missing/oversized steps reject evidence only. No target reads, native
bridges or board geometry changed. Live step/after semantics and complete
action damage remain UNKNOWN; no HP-delta fit was activated.
[Audit, bounds and tests](phase5/COMBAT_OUTCOME_EVIDENCE_20261117.md).

## 17/11/2026 — B16 migration and read-only room/map proof

B16 Board TypeInfo is `0x43F5870`, Active `0x43F5878`, ManagerMatch `0x43F5868`.
The existing 8x8 fields, Dot/BoardCellDTO multipliers, BoardWsApplier,
MatchService/ACK and opening `preBoard +0x4C0` / ready `+0x4C8` retain their
verified layout. Added `Board.isGuildWarBattle +0x30C` does not move the
consumed fields; the new mode's behavior is UNKNOWN/unqualified.

Production read-only attachment returns BOSS_LOBBY, Lieyun 1436/lv77,
Thập nhị tinh in three consecutive samples. The exact V2-bound Start Button
is active/interactable at phase Idle, CanvasGroup clean, stable normalized
rect `(0.70463, 0.83056, 0.92222, 0.90833)`, root aspect 2:1. Its label/geometry
matches the captured 1280x640 client with confidence 0.99. Production's bounded
nested-Canvas ownership checks are preserved. Invite/reminder are clean.

Map reads identify Lieyun by pet ID and `ManagerChinhPhuc.OnReceived
panelButtons[pet_index]` ownership, hunt order 5; the badge is not authority.
Three stable reads give center `(0.6839475, 0.4056069)`, about `(875,260)` on
1280x640, matching the live map image. Raw pet level and display/room level
are distinct fields; see the captured metadata in the B16 evidence.

`MatchHudV2.SolveBoard`, `Board.GetCellBaseWorldPosition` and HUD constants
match B15 in the audited scope. The 64-cell/112-swap/four-profile checks remain
offline transformations of historical combat fixtures. B16 combat board→pixel,
move/ACK, actual card/QTE and WIN/LOSS/result/re-entry acceptance are UNKNOWN
until B1/B2. Calibration, ±10% jitter, pacing and solver/policy are preserved;
old live timing authority is not relabeled for B16.

[Build identity, evidence, tests and acceptance checklist](petpuzzle_b16_compatibility_report.md).


## 16/11/2026 — Suy luận nhận pet và chu kỳ G1/G3

Profile Galaxy giờ phân nhánh từ CardUI đã xác minh: `GALAXY_RICKY` → G1,
`GALAXY_2` → G2, `GALAXY_DRAGON_KNIGHT` → G3. G1/G3 đủ tài nguyên vẫn ra
skill ngay; nhánh tích tài nguyên biết G1 có lần thứ tư x2 và G3 có chu kỳ
hồi 250 mana / 150 nộ / 150 mana + 50 nộ. Pha runtime được đọc từ map
`MatchService.Players` của đúng actor/card/session và kiểm lại turn/owner.

Pha không có nguồn vẫn UNKNOWN hoặc được ghi rõ là ước lượng từ lịch sử
tool quan sát từ đầu trận, không tự đặt pha 1 khi resume/đổi pet. Bài ngẫu
nhiên G1, sát thương đã ghi vào ấn G3 và thời gian buff hiện hành không được
suy ra từ HP hay phần hồi dự kiến. Phần hồi chỉ so sánh nút thắt vòng sau,
không bù chi phí còn thiếu để cho phép bấm skill. G2 giữ cách đánh đã có.
[Báo cáo và giới hạn](galaxy_pet_reasoning_20261116.md).

## Nhánh rẽ Suy luận G2 Glank

Log ba lượt Galaxy sau sửa cooldown: G1/G3 thắng sau một skill; G2 thua sau
bốn skill thành công. Cấu hình UI có bật Suy luận nhưng trạng thái thực là
`UI_REASONING_COMMON_CALIBRATION_REQUIRED`, chưa có authority của common
worker. Source mới nối riêng lựa chọn Suy luận Galaxy đến chiến thuật G2
tại các checkpoint policy đang dùng. G1/G3 và chế độ Cơ bản giữ nguyên.

G2 dùng tổng khiên có hệ số nhân, giữ khiên khi tích mana/nộ; đánh sớm để
bảo vệ hoặc khi không có setup giữ khiên an toàn. Setup chỉ chờ tối đa một
lượt local trong chu kỳ skill, không dự đoán refill. Kiếm chỉ được mở khi
nộ bằng đúng 0, kể cả lúc Tự bảo vệ đang ưu tiên. Skill không phá bàn;
hiệu ứng giảm sát thương/giáp hiện hành chưa được decoder xác nhận, giữ
UNKNOWN. Mô tả cũ “Galaxy chỉ gây sát thương” không bao quát các hiệu ứng
bổ sung trong ảnh thẻ G1/G2/G3 người dùng cung cấp ở đợt này.
[Bằng chứng, quy tắc và kiểm thử G2](galaxy_glank_reasoning.md).

## Galaxy tích skill và Tự bảo vệ — 15/11/2026

Log `78a948f88e2747669f1e7d5d2dcad46f`, match `M_ac467ce3`, ghi nhận
9 quyết định Galaxy đều `NO_CAPABILITY`, không có thẻ skill được nhận.
Đọc riêng trận người dùng mở sau đó xác nhận lỗi đọc cooldown nhầm
`CardData.petElement +0x88` thay vì `cooldownTurns +0x94`; xem
[bằng chứng field](il2cpp_symbols.md#galaxy-carddata-cooldown--15112026).

Galaxy hiện dùng chung nhánh tích tài nguyên và ra skill với Mega kết ấn:
giữ kiếm, ưu tiên phần mana/nộ còn thiếu, dùng cùng thứ tự hỗ trợ và PASS
có bằng chứng từ game. Khi chưa nhận được thẻ, không bấm skill hoặc đoán
chi phí; tiếp tục nhánh mana/nộ với chi phí UNKNOWN, không rơi về cơ bản.
Tự bảo vệ dùng cùng lựa chọn Không / Máu dưới 30% / Máu dưới 10% và được
hiện trong UI Galaxy. Đủ chi phí thật và thẻ actionable thì ra skill ngay,
kể cả HP thấp. Suy luận giữ quyết định skill, nhánh bảo vệ và ưu tiên tích
tài nguyên này khi so sánh các nước khác.

Theo xác nhận của người dùng, skill Galaxy ở lối chơi này chỉ gây sát thương;
không gán ấn, điều kiện số viên, tự hồi máu hay mô phỏng phá bàn cho nó.
Sau click vẫn đọc trạng thái mới và cho phép xác nhận dù bàn không đổi.
Lượng sát thương và hiệu quả thắng Jasper 244 chưa được đo trong đợt sửa.
Chi tiết: [báo cáo Galaxy](galaxy_review_20261115.md).

B15 giữ công thức tâm ô của MatchHudV2 và Board. preBoard ở ChatMessageDTO +0x4C0, preBoardReady +0x4C8. Dot.multiplier +0x88 và BoardCellDTO.multiplier +0x20 đã đối chiếu lại. Phòng Lieyun lv77 đọc đúng trên tiến trình B15. Kiểm board và ACK trong trận còn chờ live. [Báo cáo B15](petpuzzle_b15_compatibility_report.md).

## Dữ liệu replay nước boss B15 — 10/11/2026

Trong Demon Farm Solo, dòng `dispatcher_board_snapshot_offered` có thêm `moveReplay` khi bộ thu callback giữ được cùng một `MATCH_MOVE_RES` JSON gốc và bàn 64 ô được provider nhận để kiểm tra. Record giữ `matchId`, `lifecycleEpoch`, `srvSeq`, hash và bàn sau phản hồi. Dữ liệu actor lưu dạng `BOSS`, `OTHER_ACTOR` hoặc `UNKNOWN`. Tọa độ chỉ ghi khi có hai ô kề nhau, là số nguyên trong `[0, 7]` và được chuyển sang hàng màn hình bằng quy ước `7 - runtime_row`. `wire_turn` giữ nguyên trường `turnNumber` nếu có. Thiếu trường vẫn để `null` hoặc `UNKNOWN`.

`accepted` tại dòng này chỉ là kết quả nhận snapshot của provider. Replay cần đối chiếu ACK hoặc bàn thật theo cùng trận và `srvSeq` trước khi dùng làm nhãn. Bàn trước nước boss chỉ dùng khi tìm được phản hồi trước đó đúng nguồn và đủ dữ kiện chứng minh nối tiếp. Dữ liệu này không tham gia bộ chọn nước. Bộ thu dùng lần đọc callback hiện có và giữ nguyên decoder bàn cờ.

## Tiếp tục trận khi nước đi có rủi ro — 12/11/2026

Đối chiếu phản hồi về `GALAXY_SURVIVAL_SWORD` cho thấy bộ thực thi
`_must_pause_for_no_safe_move` dùng danh sách tên nhánh ngoại lệ.
Danh sách thiếu Galaxy nên một đề xuất SWAP của policy bị đổi thành
`POLICY_NO_SAFE_MOVE` khi không còn nước Sword-safe. Chỉ số này xét kiếm
trả lại và refill UNKNOWN, chưa chứng minh nước đó bất hợp lệ hoặc chắc thua.

Bộ thực thi chấp nhận đề xuất SWAP có nước đi từ policy qua các kiểm tra
fresh state, quyền lượt và input hiện có. Khi game chưa cho biết trạng thái
bỏ lượt và còn nước hợp lệ, policy chọn nước ít rủi ro nhất theo thứ tự
hiện có. Bỏ lượt tiếp tục dựa trên dữ liệu game.

Với thẻ click-only, `ACTIVE_QTE_UNREADABLE_OR_AMBIGUOUS` trước khi gửi
input có thể trở về nhánh đọc bàn mới nếu cùng session, lifecycle hợp lệ,
không có QTE hiện hành và quyền chuột đã được thu hồi thành công.
Executor có thể đang IDLE nên chưa có result; trạng thái đó được kiểm riêng.
Skill bị loại khỏi lựa chọn trong chính lượt lỗi trước khi đánh giá lại bàn.

Hai match nêu trong ảnh phản hồi chưa có log gốc trong Downloads/log tại
lúc kiểm tra. Kiểm thử tái hiện dùng bàn có 9 nước hợp lệ, 0 nước Sword-safe
và runtime giả cho lỗi skill trước click. Các ca này nằm tại
`tests/test_gameplay_risk_continuation.py`.

## Nhận thưởng nhiều vật phẩm — 12/11/2026

Log người dùng `8cb2cb5d5aff4ebfa9fcd33d59c9ff37` dừng tại 6/13 trận,
cả sáu trận đều thắng. Trận cuối `M_a2158932` kết thúc lúc 23 giờ 16 phút
ngày 11/11 theo giờ Việt Nam. Sau 47 mẫu trong 30,532 giây, bộ nhận diện
vẫn loại bảng thưởng với `POSTMATCH_UI_AMBIGUOUS`.

Ảnh cuối 1120×560 có nút Đồng ý cùng năm phần thưởng, gồm rương Mega T-Rex.
Vùng xanh liên thông lớn nhất có 49.674 pixel, thấp hơn ngưỡng 50.176 pixel.
Nền trong suốt và các vật phẩm làm phép kiểm diện tích xanh hụt ngưỡng.
Ngưỡng riêng của bảng B14 được điều chỉnh từ 8% xuống 7% diện tích viewport.
Xác nhận tiếp tục cần hình học bảng, bốn góc vàng, tiêu đề kết quả,
một nút có nhãn và ba khung hình ổn định qua FarmRunner.

Hai ảnh gốc cùng số đo lỗi nằm tại
`tests/fixtures/postmatch_many_rewards_20261112/`. Kiểm thử phát lại dùng
input giả, kiểm cả giai đoạn hộp quà và bước vào trận kế tiếp.

## B15 phục hồi khi mất xác nhận nút Bắt đầu — 11/11/2026

Phiên `80c29bb217c945fdb862dc618e078430` đã lưu 77 trận thắng. Lần chuẩn bị
trận 78 giữ đúng phòng Lieyun trong 180 giây nhưng Start không qua đối chiếu
ảnh với vùng nút đọc từ game. Log game ghi thay nóng RoomCoopV2 ngay trước
đó. Ảnh tại thời điểm lỗi chưa có, nguyên nhân cụ thể của sai lệch là UNKNOWN.

Sau một trận Solo đã xác nhận kết quả, nếu Start sai lệch ít nhất 8 giây
và chưa có input vào trận, FarmRunner thử phục hồi một lần. Nút thoát cần
đúng binding của phòng, hai ảnh và một lần xác minh cuối trước click.
Sau khi thoát, router hiện có xác minh lại đúng boss trên bản đồ rồi
quay về bước vào trận. Phiên cũ có thể tiếp tục từ checkpoint sau khi
kiểm log lần vào trận và xác minh phòng mới.

## B14 room overlay handling remains outside combat — 2026-11-04

The run390/96 return failure has no live board/room owner: room DTO and enemy
identity are NULL while the cached island graph is readable. This now enables
only a bounded shell-vs-map visual probe; it cannot alone authorize an exit.
A target click still requires exact current target/owner-free proof, including
foreground's final preflight. Limits on shell exit/second target selection stay.

Serialized `RoomCoopV2Refs.invitePanel +0x258` / `btnInviteClose +0x260` are
read through the existing View.refs root. Close must be a native Button below
the exact designRoot+0x30, never Start+0x38. Health is dismissed before Invite,
then the existing router reads the uncovered surface afresh. No board resolver,
turn read order, QTE or gameplay input path changed. No game methods/network
calls are used. [Evidence and fix](room_return_popup_fix_20261104.md).


## B14: elemental context candidate — 2026-11-03

Static Dumper/PE evidence on exact build SHA256
`33df13da565808a41d8268dafdf5702d736fc8fcb889515e57bda475528d2152`
confirms `Active.PlayerStats.weakness +0x98` through the getter load at
RVA `0x1445729` (`GetWeaknessVsBoss`, RVA `0x14456E0`). The reverse direction
getter RVA `0x1445750` computes a positive-value reciprocal, else `1.0`.
[Verified symbols](il2cpp_symbols.md),
[raw static evidence](phase5/artifacts/strategy_alignment_20261103/weakness_static_evidence.json).

`PLAYER_STATS_READ_SIZE=0xA8` already spans bytes `+0x98..+0x9F`.
Thus decoding this candidate could reuse the existing stats buffer, without
adding a memory read. This is a span observation, not runtime validation.
ParticipantState/current common packet does not publish weakness. No reader,
packet or read order changed in this task. Field values, actual counter effect,
server damage/heal formula and snapshot DTO assignment remain **UNKNOWN**.
Do not infer a universal 100k damage model from HP/ATK or from field names.


## B14: B2 ba trận BASIC PASS — 01/11/2026

Run73391a59…: ba fresh MatchId,3WIN/STRONG và UI audit CONSISTENT;5swap
sent,2ACK riêng trong ledger, không tự gán ACK cho terminal kills.3entry và
3confirm/return đúng target, mọi safety counter0. Sourcea330e839… giữ nguyên
trong phiên. Chỉ chốt vòng BASIC/Solo/Lieyun77/DemonShield4; không suy ra đủ
mọi cửa sổ/64tâm/card/QTE hoặc AI timing acceptance.
[Evidence](artifacts/game_1_7_4_b14_loss_20261101/b2_acceptance.json).


## B14 live B1 — 01/11/2026

Attempt1/M_2ad798d0: entry1click, opening64cells và ít nhất1swap có exact
MatchService last-move/sequence ACK. Terminal WIN/STRONG; không coi một ACK
là kiểm hết64tâm/bốn profile. Confirm/return thất bại do visual layout B14
mới, đã sửa riêng và81tests PASS; còn live kiểm lại.
[Report](petpuzzle_b14_postmatch_fix_20261101.md).


## Current B14 compatibility — 2026-11-01

B14/metadata111 changes both managed field placement and Unity6000.7.0b7 native
anchors. Exact profile replaces B12;39 TypeInfo,51 mapped field moves, three
read spans and native Canvas/Transform bridges updated. Readonly native getters
prove TransformData.localTRS array`+0x18` instead of`+0x20`; TRS stride48,
quaternion`+0x10`, scale`+0x20` unchanged. Class.static_fields still`+0x98`.
Popup Canvas.enabled thunk/getter RVAs updated with cache/vtable/file proof.

Board197fields, Dot and BoardCellDTO layouts unchanged. Dot.multiplier`+0x88`
and DTO.multiplier`+0x20` retained. SolveBoard/GetCellBaseWorldPosition match
52/215 normalized instructions against B12, including float constants; external
call targets are excluded from that comparison. HUD timer/other widgets changed,
so this is not whole-HUD or screen-pixel equivalence. Preserve gem calibration,
random bounds and gameplay/input flow pending an actual8×8 frame and swap ACK.
Historical64centres/112swaps/four-profile fixtures are offline regression only.

27 initialized roots and managed/native ownership passed readonly checks. Normal
provider identifies the visible island map in three samples with no error;
three visible island Buttons have validated native geometry. Start/combat/result/
QTE/re-entry and popup dismissal have not been accepted by live input on B14.
B1 one BASIC match is next after offline review; no game input sent in migration.
[Report and limits](petpuzzle_b14_compatibility_report.md),
[geometry evidence](artifacts/game_1_7_4_b14_20261101/semantic_evidence_v3.json),
[readonly evidence](artifacts/game_1_7_4_b14_20261101/readonly_status_final.json).


## Historical b12 compatibility — 2026-10-26

The b12 profile atomically replaces the b10 fingerprint,39 TypeInfo RVAs and
the Component.gameObject cache/unmarshal anchor.257 production field
candidates, co-op/dispatcher nested layouts,28 library layouts and17 native
UnityPlayer signatures match the previous contract. No solver, controller,
input pacing, QTE, ACK, random settings or gameplay flow was changed.
[Migration evidence](artifacts/game_1_7_4_b12_20261026/constant_migration.json).

Board geometry received a separate native review. Existing MatchHudV2
constants are equal to b10; additions concern affix/team HUD widgets.
MatchHudV2.SolveBoard `0x5FDC80..0x5FDD60` and
Board.GetCellBaseWorldPosition `0x13828B0..0x1382C90` match the preserved
1.7.4.9 instruction sequences after relocation normalization,52/215
instructions respectively, including floating constants/internal branches.
This is narrower than whole MatchHudV2.Layout equivalence: Layout gained
HUD elements, so current pixel mapping still needs an actual b12 combat frame
and an acknowledged swap. Historical64centres/112swaps/four-profile fixtures
are not new live acceptance. Keep calibration and configured centre jitter;
no verified evidence justifies changing gem pitch or random bounds.
[Geometry review](artifacts/game_1_7_4_b12_20261026/geometry_evidence.json).

Readonly desktop status recognized Lieyun77 host room on b12 in3consistent
samples. The exact manager-owned Start button passed native ownership and
active checks; its live normalized rect was
`(0.7162037,0.8351852,0.9106481,0.9037037)`, root aspect2.0,
interactable/groupsAllow true. This rect is evidence only, never a new fixed
click coordinate. No screenshot/input/game method call was performed.
[Readonly evidence](artifacts/game_1_7_4_b12_20261026/readonly_status.json).
Combat board/ACK, card/QTE, result/return, health popup and re-entry remain
NOT_OBSERVED in this migration. [Full report](petpuzzle_b12_compatibility_report.md).

## b10 x2 audit — 2026-10-22

Multiplier field layouts remain Dot+0x88/BoardCellDTO+0x20. Actual logged
M_86c91873/turn7 contains Swordx2; pure replay computes3physical/4effective for
two Health triggers. Source9fa67d8… BASIC filters physical count>=4, explaining
its SETUP choice. This is an eligibility-rule issue, not evidence of a changed
reader field. [Audit and limits](multiplier_b10_review_20261022.md).
User-authorized BASIC fix now uses weighted Sword totals with a2-cell floor;
[159 offline tests PASS](demon_effective_sword_fix_20261022.md). Reader unchanged.

## Current b10 compatibility — 2026-10-22

Source now resolves Board/Active/MatchService and supporting roots through
b10 TypeInfo values; GameAssembly SHA256
`9bedce81bfdeae1d3f749a5244c0288f1891e658f992eb27c31ee874a9b79777`.
256 mapped read-field candidates keep their1.7.4.9 offsets. The native Unity
ownership bridge cache moved to0x3F72288, unmarshal proof to0x191413F;
all15 UnityPlayer layout signatures stay valid. Ordinary provider, solver,
lifecycle,ACK,QTE,Stop and action ordering are byte-exact to the pre-b10 source.

Board input mapping and +-10% centre jitter are unchanged. Existing tests
cover64 centres/112swaps/four size profiles against the original1.7.4.9 frame;
these are historical fixtures, not live b10 board-coordinate evidence.
The b10 ChinhPhucArenaHud changes concern map badge/title/sweep placement;
no board-geometry change is inferred from those field names alone.

Readonly attachment recognized a guest ChinhPhuc room (Pharapo432) and verified
the native bridge without input. Board/swaps/result/return/re-entry still
require bounded B1/B2 live acceptance; unseen skill/QTE paths stay unclaimed.
No E1 request/claim was created and no old timing calibration is rebound.
See [b10 report](petpuzzle_b10_compatibility_report.md).


## 1.7.4.9 board-to-input calibration correction — 2026-10-21

Live B1 `e84738476d4e4b88a15bc5fcfa5d4f89`, match `M_51626dbc`, exposed a
missed compatibility boundary: board **identity/content** resolved correctly,
but normal input still used b6's approximately 50.25 px grid. Policy selected
SWAP `(screen row 0,col 1)->(1,1)`, not PASS. Saved click `(520,96)` landed in
row 1 of the new grid; no response/ACK arrived for that turn. The operator
subsequently stopped with F9. This is not evidence of a solver PASS or crash.

Verified native 1.7.4.9 layout:

- `MatchHudV2.Build` RVA `0x59EFA0` saves `_S0 +0xD0` from board rect width
  times absolute local scale; sets Board frame gap `+0xC8` to 2.
- `MatchHudV2.Layout` RVA `0x5A3590` recomputes size/position; it uses an
  `S0*1.17` cap and available-space constraints. There is no universal literal
  "60 screen pixels" in the reverse metadata.
- `Board.ComputeEvenGridCellLayout` RVA `0x12D96B0` divides the grid **content**
  rectangle width/height by Board width/height (both 8), after frame/padding.
- `Board.GetCellBaseWorldPosition` RVA `0x12DB830`, even-grid branch
  `0x12DBA71..0x12DBAA4`, uses `origin+(col+0.5,row+0.5)*cell`, then transforms
  from local space. Runtime row increases upward; provider still flips once.

The original 1280x640 **client-only** opening capture establishes the pixel
conversion: first screen-cell centre approximately `(430.5,59.5)`, pitch
approximately `59.75 px` in both axes. Independent annotations of all eight
rows/columns have 2 px raster tolerance. These are measured pixel calibration
values, not guessed native offsets or native world-unit sizes. The retired
Board's cached local pitch `40.6529274` is forensic supporting evidence only:
its native object is destroyed, so it cannot authorize current input.

Production calibration/default BoardCalibration now share those values,
normalized by `1279/639` for the existing `(client dimension-1)` input formula.
The production controller fallback refers to the same defaults. Supported
window profiles all preserve 2:1 aspect. No extra memory read, capture, polling,
game call or input gesture was added. Endpoint jitter is independently bounded
to **±10% of each cell width/height**, approximately ±5.975 px at 1280x640.
Actual live acceptance after correction remains pending.

Evidence and test logs:
[mapping correction](artifacts/game_1_7_4_9_20261020/board_mapping_fix_20261021/),
[original frame/annotations](../tests/fixtures/petpuzzle_1_7_4_9/combat_geometry.json).

## 1.7.4.9 build boundary — 2026-10-20/21

Current read-only profile now targets GameAssembly SHA-256
`4A8925CEBBCC9004A4954DAD8F04CADF01CF759FF418F84528053552E0CF156B`.
Board/Active TypeInfo RVAs are `0x03D5E848 / 0x03D5E850`. Native getter
still proves `Il2CppClass.static_fields +0x98`; Board static instance offset
and consumed Board/Active instance fields are unchanged in the new export.

MatchService ownership/ACK fields moved: Players `+0x118`, localSeq `+0x120`,
pending/in-flight/ackedSeqs `+0x210/+0x218/+0x220`, current player `+0x48`,
turn/timer `+0x50/+0x1A0`, matchOver `+0x253`. ChatMessageDTO identity and
preparsed board are now type `+0x40`, MatchId `+0x100`, preBoard/ready
`+0x4A8/+0x4B0`. Dispatcher message closure is now 321_0, not b6's 291_0.

Opening/DTO/native ownership, canonical board validation and ACK requirements
are unchanged; no new heap scan, poll/capture sequence or direct game method
was added. Component icall cache/unmarshal were migrated and passed bounded
readonly native signature verification on PID 14892. No Board instance was
present outside combat, so this is not evidence of a live 64-cell board.

Historical b6 live acceptance and Phase 5 calibration do not grant authority
on this binary. See [compatibility report](petpuzzle_1_7_4_9_compatibility_report.md)
for independent B1/B2 and remaining unknowns.

## First-turn native opening fallback — 2026-10-04

Run `f3e21495f84245b38e8e7d25a9e3a0a9` proved that a clean entry could bind
the new Board session while the short-lived `MATCH_START` Newtonsoft object
was still absent from the bounded transport scan. The provider stayed in
`awaiting_match_start_opening_dto` for more than 20 seconds, emitted zero
gameplay inputs, and therefore let the server consume the first turn. This was
an entry handoff delay, not a BASIC/Demon/Mega policy `PASS` decision.

`MATCH_START` remains the preferred opening source. During the pristine local
opening only, the provider may now fall back to its already verified bounded
`Board.allDots -> GameObject.components -> Dot.PoolTag` reader when all of the
following remain true: current session and local turn 0/1, local move sequence
zero, no previous move, exactly one idle `BoardWsApplier` owner, 64 unique
Dots, no pending/in-flight batch, Board ready with no cascade/UI processing,
and an unchanged `MatchService._ackedSeqs` set across the complete read. The
entry gate requires two stable provider confirmations, a complete valid board,
more than four seconds on the authoritative turn timer, and the exact
ACK-attested native source before gameplay handoff. If any proof is absent,
the provider still returns to the transport sampler and sends no input; broad
ACK heap scanning remains excluded from this opening window.

## B4 board-cell coordinates versus card click pixels — 2026-09-22

`MATCH_MOVE_REQ` carries integer board-cell coordinates (`fromCol/fromRow`,
`toCol/toRow`); it is not evidence of screen-pixel click logging. Ordinary
card-use transport carries `cardId` and optional `cardTarget`. Skill target
hints may contain `row`, `col`, `isOn`, and final skill requests may contain
`selectedRows`/`selectedDots`; these describe gameplay targets. No screen-pixel
click payload was found in the inspected card handlers/builders. Backend
retention and other collection paths remain **UNKNOWN**.

Evidence: [card input/transport audit](card_click_b4_transport.md). This finding
does not alter board ownership, reader behavior, or input execution.

## QTE / Audition V3 b4 input-state boundary — 2026-09-22

Static native audit confirms that direction progress is evaluated in the client
while accepted direction strings are accumulated in the host's `qtePresses`
(`CardUI +0x498`, `CardUIPVP +0x158`, recording cap 64). AuditionStage's
`PressCallback +0x28` is bound to that host recording method. The skill
coroutine later copies the list into `MATCH_SKILL_USE_REQ`; local progress
must therefore not be interpreted as evidence that the server receives no
direction data.

For V3, `TapCallback +0x30` records host timing and conditionally emits a
separate `MATCH_QTE_TAP`. Local grade/progress alone does not prove server
acceptance or the resulting combat state. The reverse proves the outgoing
data path, while backend validation remains **UNKNOWN**. This audit adds no
memory provider, input automation, or new runtime ownership assumption.

Evidence: [QTE input transport report](audition_qte_b4_input_transport.md),
b4 declarations, `il2cpp.h` interface slots, and hash-matched native bodies.

## Pokiguard 1.7.4-b4 default-board addendum — 2026-09-14

The ownership model is unchanged, but every TypeInfo root moved:

```text
GameAssembly.base + 0x33558A0 -> Board Il2CppClass -> static_fields +0x10 -> Board*
GameAssembly.base + 0x3355698 -> Active Il2CppClass -> static_fields +0x00 -> Active* -> board +0x38
GameAssembly.base + 0x3350170 -> ManagerMatch Il2CppClass -> static_fields +0x00 -> ManagerMatch* -> active +0x130 -> board +0x38
```

`Board` and the default combat/transport fields retain their b3 offsets. `Dot`
adds two input fields at `+0xF0/+0xF4`; the stable rendered-board tail is now
`_squashing +0xFC`, `PoolTag +0x100`, and `RenderHidden +0x131`. The earlier
motion fields remain `_isFalling +0xB0` and `isPredictionSwap +0xE0`.
`BoardWsApplier.SpawnDotByTag` RVA `0x00360350` reaches the `PoolTag` setter at
RVA `0x002B4AF0`, whose exact native store is `[Dot+0x100]`.

The native ownership bridge uses the b4 GameAssembly cache at `+0x355F678`;
the resolved Unity function remains `UnityPlayer+0x1067390` because the
UnityPlayer hash did not change. Full evidence is in
[pokiguard_1.7.4_b4_compatibility_report.md](pokiguard_1.7.4_b4_compatibility_report.md).
A zero-input lobby probe resolved the b4 Board/Active/Manager/provider class
roots without read errors. Their instances were correctly null in
`LOBBY_OTHER`. Live match `M_91a4747a` subsequently accepted three complete
Board-owned 64-Dot reads, retained 64 cached Dot objects, and recorded zero
native-board rejection. This confirms the b4 Dot mapping.

That attempt still missed the immutable opening because entry did not start
the 1 ms dispatcher sampler until gameplay handoff. Entry now arms the sampler
immediately before Start in a bounded new-match mode. Only a complete raw
MATCH_START with a nonempty MatchId different from the lobby baseline may be
retained; a compacted raw board may recover only through the same callback's
class-checked `ChatMessageDTO.preBoard`. The snapshot is accepted only after
the real Board session binds to the same MatchId. The first-turn and source
requirements remain unchanged.

Post-repair match `M_64611df6` retained MATCH_START before Board construction,
accepted its exact 64 cells at local sequence 0 with 14 seconds remaining, and
used it for an acknowledged turn-1 SWAP. Across the full winning match, native
`Board.allDots` fallback accepted 18/18 complete reads with zero rejection.
The run returned to `BOSS_LOBBY` with no provider read, DTO, stale, ambiguous or
sequence-desync error. Artifact:
`logs/b4_compatibility/20260914_011130_basic_live_retest/a6d3f398cd0b4cb4bb009ead46d83601/`.

## Cân Đẩu Vân 1.7.4-b3 state authority — 2026-09-13

The mini game's declared state is `CanDauVanPanel._state +0x188` ->
`CanDauVanState.player +0x48` -> `CanDauVanPlayer.pos +0x28` and
`rollSeq +0x2C`. This is a separate declared state model from the match-3
`Board.allDots` model. Live root resolution and instance lifetime remain
**UNKNOWN**; no reader or automation adapter was implemented.

The native roll flow sends the current sequence through
`CanDauVanApi.Roll`, receives `CanDauVanRollResult`, then reads `dice +0x20`,
`toPos +0x30` and `path +0x38` to render movement. `TryPlay` waits for both
`_diceDone +0x1B1` and `_pendingRoll +0x1B8`. `CanDauVanState.ApplyRoll`
copies the returned destination into player position. If the response path is
missing, the UI builds an animation path between the returned endpoints.

Conclusion: **HIGH confidence that the server supplies the effective roll
result**. Client animation completion does not select the result. Backend RNG
and fairness are **UNKNOWN**. Evidence and exact RVAs are recorded in
[can_dau_van_roll_authority.md](can_dau_van_roll_authority.md) and
[the native audit](../reference/can_dau_van_1.7.4_b3_native.txt).

## Current 1.7.4-b2 addendum — 2026-09-07

The ownership strategy is unchanged, but current build anchors must be used:

1. `GameAssembly.base + 0x2DA5890 -> Board Il2CppClass -> static_fields +0x10 -> Board*`;
2. `GameAssembly.base + 0x2D96E60 -> Active Il2CppClass -> static_fields +0x00 -> Active* -> board +0x38`;
3. `GameAssembly.base + 0x2D947D0 -> ManagerMatch Il2CppClass -> static_fields +0x00 -> ManagerMatch* -> active +0x130 -> board +0x38`.

`Il2CppClass.static_fields` remains runtime-verified at `+0x98`. The Board
back-reference/cycle checks remain mandatory, and Board can legitimately be
null in the boss lobby. A live read-only b2 smoke observed exactly that lobby
condition while still resolving MatchService and ChatService and proving the
clean ChinhPhuc room. No absolute runtime pointer is persisted.

Evidence: `reverse/reverse_1.7.4-b2/cs/Assembly-CSharp/Board.cs`,
`Active.cs`, `ManagerMatch.cs`, and exact TypeInfo mappings in
`reverse/reverse_1.7.4-b2/il2cpp.json`. Confidence: **HIGH/CONFIRMED**.

### Phase 2 transport-board repair — 2026-09-11

The dispatcher callback has two independently declared views of one server
message: raw `json` at closure `+0x18` and deserialized `ChatMessageDTO` at
closure `+0x20`. In b2, `ChatService.OnWebSocketMessage` invokes
`MatchPayloadPreparser.Prepare` before enqueue. Its `PrepareBoard` result is a
typed `BoardCellDTO[8][8]` at `ChatMessageDTO.preBoard +0x3C8`, guarded by
`preBoardReady +0x3D0`; the legacy `matchPayload +0xC8` need not retain a
readable `board/srvSeq` pair. The transport tap tries the immutable raw shape,
then the same exact DTO's `preBoard`, and finally the legacy DTO payload. The
b2 path combines raw `type/matchId/matchPayload.srvSeq` authority with a
class-checked 64-cell typed board whose owner fields remain identical before
and after the read.

A generally healthy dispatcher is not proof that every short-lived callback
was sampled. If `MatchService._ackedSeqs` advances but no retained board has
that exact sequence, the controller permits one read-only recovery for that
exact `(matchId, turn, ACK)`. Run
`logs/farm_runs/bef23282eac3461bb6ca629e36f64077` proves why it must remain
strictly bounded: eleven full scans each traversed 1.28--1.31 GiB and took
7.02--7.18 seconds, starving callback capture and creating more gaps. Active
combat now forbids the full escalation and rotates through at most 64 MiB of
lobby-learned regions. It neither fabricates a sequence nor modifies/replays
network data.

Run `logs/farm_runs/c756bbc90fc64366802c7df3ade5f4ba` later proved an exact
sequence-14 callback can evade even a healthy 1 ms dispatcher tap. The tap now
samples two additional typed roots at the same cadence: current-match
`MatchService.PendingCombat +0x1A8` and the already provider-validated
`BoardWsApplier._pendingBatches +0x60`. PendingCombat must keep the same pointer
and MatchId across the batch read. A BoardWs queue capture must keep the same
class, Board owner, bootstrapped MatchId, queue address, version and contents
across the read. Both paths decode the exact `WsCombatBatch` class and complete
64-cell board, and neither becomes publishable before its exact ACK is present.

The b2 ACK itself is not a short-lived callback object. Native `SendAnimAck`
(RVA `0x399300`) inserts every positive unseen sequence into
`MatchService._ackedSeqs +0x1B8`. It clears the set only on new-match
initialization or after the count exceeds 64; the rollover immediately re-adds
the current sequence. `AckStuckGuard.MoveNext` (RVA `0x3A2DF0`) also sends a
still-missing ACK after its server-derived guard interval, or 9 seconds when no
deadline is supplied. The external reader samples the HashSet header twice and
rejects that poll if count, last-index or version changes, so a concurrent
clear/re-add cannot produce a torn accepted snapshot.

ACK is still only a render watermark. A standalone heap-scanned
`WsCombatBatch` contains no MatchId, and a later match can reuse the same
numeric sequence while that old managed object remains allocated. Therefore a
raw RuntimeSequenceMonitor batch is diagnostic unless the exact identity is
also reached through a current Board owner or current-match transport DTO. It
cannot suppress the current 64-Dot fallback merely because its sequence appears
in `_ackedSeqs`.

The same `c756bbc90fc64366802c7df3ade5f4ba` log saw ACK 14 at
`08:56:17.953Z`, again at `08:56:18.107Z`, then ACK 16 from
`08:56:32.833Z` through `08:56:34.858Z`; ACK became unavailable only after
the combat session ended. The missed item in that incident was the transient
sequence-14 board/callback, not its ACK.

Run `logs/farm_runs/4ea0b9f50cd54dc08d3bfdb984fd1f95` exposed the remaining
b2 semantic error. Local turns 9, 11 and 13 produced no `policy_decision` and
no input while durable ACK advanced `21 -> 24 -> 26 -> 28`. The last complete
transport board was sequence 21, and it had been captured on the intervening
boss turn. All four earlier inputs were acknowledged; counters were
`auto_pass_started=0`, `pass_required=0` and `policy_no_safe_move=0`. The three
game timeouts were therefore provider starvation, not policy-selected PASS.

Native b2 `MatchService.HandleResEnvelope` (RVA `0x396A70`) parses and applies
an `ops` list, creates `PendingCombat` when available, and acknowledges the
response after its work renders. `SendAnimAck` does not require the response to
carry a complete replacement board. Consequently, `max(_ackedSeqs)` is a
render watermark; it is not a promise that a `WsCombatBatch.board` with the
same sequence remains discoverable.

The Phase 2 repair keeps exact DTO capture as the preferred path and adds a
bounded current-render fallback:

1. require one exact current `BoardWsApplier`, empty pending queue, render idle,
   null `PendingCombat`, zero in-flight batches and stable Board flags;
2. read the already verified 8x8 `Board.allDots : GameObject[,]` references;
3. for each of the 64 GameObjects, verify native/managed roundtrip, active state,
   component owner and exactly one managed component with the b2 Dot class;
4. read `Dot.column +0x20`, `row +0x24`, `_board +0x48`, `multiplier +0x88`,
   motion flags `+0xB0/+0xE0/+0xF4`, `PoolTag +0xF8`, and `RenderHidden +0x129`;
5. on the b2 build, require 64 unique coordinates, six known tags and
   multipliers 1..4 (the current b5 domain is recorded below), then
   repeat every ownership/identity read and the ACK HashSet read;
6. publish the resulting board at the unchanged highest ACK watermark only
   after the existing whole-provider stability confirmation.

`BoardWsApplier.SpawnDotByTag` (RVA `0x358A30`) is the native link between the
server tag and this rendered representation: it resolves the prefab/component,
writes the tag to `Dot.PoolTag`, and writes current coordinate and multiplier
fields. This path makes no engine call and scans no heap.

Live run `2f9116700bac4331b5830ab438983229` then completed all eight local
turns and won. The direct rendered-board path performed five reads and accepted
all five with zero rejection. The run recorded zero policy PASS, zero provider
read error, zero DTO rejection, zero stale/ambiguous publication and no local
turn starvation. This is the first live acceptance of the b2 fallback; Phase 2
remains unclosed pending user review.

Exact reverse anchors: `ChatService.__c__DisplayClass275_0` TypeInfo
`0x2D97A60`; `ChatMessageDTO` TypeInfo `0x2DAD0B0`; `WsCombatBatch` TypeInfo
`0x2DEB350`, with `srvSeq +0x10` and `board +0x38`. Confidence is
**CONFIRMED** for layouts and **HIGH** for the bounded recovery interpretation;
live validation of the expanded end-to-end capture path is pending.

## Phase 3B.3 addendum (2026-09-04): Board-owned new skill UI

The accepted Board singleton resolution is unchanged. A newly verified child
chain is `Board.cardsInHand -> GameObject -> native components -> even scripting
handle -> managed CardUI`, checked against current Board/Active/CardData/Button.
See [native card evidence](phase3b3_native_card_evidence.md) for exact build,
RVAs, offsets, roundtrip checks and UNKNOWNs. This replaces allocation-neighbor
scanning for the post-evolution skill; it does not assume a fixed card order.

> **Phase 1.5 update (2026-08-11):** The external anchor blocker described in
> this original Phase 1 document is now resolved for the current hashed game
> build. Cpp2IL ISIL proves the Board, Active, and ManagerMatch type-info slot
> RVAs and the `Il2CppClass + 0xB8 -> static_fields` access. Treat the older
> `UNKNOWN`/"no RVA" statements below as historical Phase 1 status. Current
> evidence and live results are in
> [`static_singleton_resolution.md`](static_singleton_resolution.md).

## Kết luận ngắn

`Board` **có singleton**. Cpp2IL xác minh:

```text
Board.<Instance>k__BackingField : Board   static-fields offset 0x10
Board.Instance                 : Board   public static getter/private setter
```

Ngoài ra có hai ownership chain trực tiếp:

```text
Active.Instance -> Active.board (instance offset 0x38) -> Board
ManagerMatch.Instance -> ManagerMatch.active (0x130)
                      -> Active.board (0x38) -> Board
```

`BoardWsApplier` cũng giữ `Board board` ở instance offset `0x20`, nhưng bản thân component
này chưa có source object/singleton để external reader bắt đầu chain.

Không có evidence cho một absolute address hoặc module RVA trỏ trực tiếp tới các singleton.
Các static field offsets dưới đây là offsets bên trong class static-fields storage, không
phải `GameAssemblyBase + offset`.

## Strategy A — Board singleton

- **Source object:** `Il2CppClass` của global type `Board`, assembly `Assembly-CSharp`.
- **Field chain:** `Board Il2CppClass -> static_fields -> +0x10 -> Board*`.
- **Evidence:**
  - `reverse/cpp2il_cs/DiffableCs/Assembly-CSharp/Board.cs:929`
  - property `Board.Instance` ở `Board.cs:1164` (line có thể dịch nhẹ nếu output được tạo lại).
- **Stability:** logic singleton rất ngắn và độc lập scene-owner chain; Board object vẫn có
  thể null ngoài combat hoặc bị thay khi scene load.
- **Khả năng xác minh:** dễ nhất sau khi resolve được `Il2CppClass/static_fields`; hiện external
  reader chưa có anchor đó.
- **Confidence:** HIGH cho ownership; UNKNOWN cho external pointer resolution.
- **Xếp hạng:** 1.

Điều cấm: không đọc `GameAssemblyBase + 0x10`. `0x10` chỉ có nghĩa sau khi đã có đúng
`Board` static-fields storage.

## Strategy B — Active singleton giữ Board

- **Source object:** `Il2CppClass` của global type `Active`.
- **Field chain:** `Active Il2CppClass -> static_fields -> +0x0 -> Active* -> +0x38 -> Board*`.
- **Evidence:**
  - `Active.<Instance>k__BackingField` tại
    `reverse/cpp2il_cs/DiffableCs/Assembly-CSharp/Active.cs:502`
  - `Active.board : Board` tại `Active.cs:514`
  - reverse reference `Board.active : Active` tại `Board.cs:1016`.
- **Stability:** tốt trong combat; thêm một dereference nhưng cho phép cross-check cycle
  `candidateBoard.active == candidateActive`.
- **Khả năng xác minh:** tốt hơn Strategy A về cross-validation, nhưng vẫn cần resolve
  `Active Il2CppClass/static_fields` trước.
- **Confidence:** HIGH cho chain; UNKNOWN cho external static anchor.
- **Xếp hạng:** 2.

## Strategy C — ManagerMatch singleton -> Active -> Board

- **Source object:** `Il2CppClass` của global type `ManagerMatch`.
- **Field chain:** `ManagerMatch static_fields -> +0x0 -> ManagerMatch* -> +0x130 -> Active*
  -> +0x38 -> Board*`.
- **Evidence:**
  - `ManagerMatch.Instance : ManagerMatch` static field tại
    `reverse/cpp2il_cs/DiffableCs/Assembly-CSharp/ManagerMatch.cs:261`
  - `ManagerMatch.active : Active` tại `ManagerMatch.cs:309`
  - `Active.board : Board` tại `Active.cs:514`.
- **Stability:** phụ thuộc lifecycle của ManagerMatch và Active, chain dài hơn Strategy B.
- **Khả năng xác minh:** có thêm `ManagerMatch.isBossBattle` offset `0x138` và cycle
  `Board.active`, nhưng thêm dereference/race khi scene đổi.
- **Confidence:** HIGH cho declared chain; UNKNOWN cho initialization timing và external
  static anchor.
- **Xếp hạng:** 3.

## Candidate phụ — BoardWsApplier component

- **Source object:** một instance `BoardWsApplier` trong scene — hiện UNKNOWN.
- **Field chain:** `BoardWsApplier* -> +0x20 -> Board*`.
- **Evidence:** `reverse/cpp2il_cs/DiffableCs/Assembly-CSharp/BoardWsApplier.cs:759`.
- **Stability:** field chain ngắn sau khi có component, nhưng không có singleton/static owner
  xác minh cho component.
- **Confidence:** HIGH cho field, LOW cho khả năng dùng làm external starting strategy.
- **Xếp hạng:** không xếp vào top 3 vì thiếu source object.

`MatchService` có singleton và match dimensions/turn state, nhưng không có direct `Board`
field trong declaration Cpp2IL. Không suy ra ownership chỉ vì nó xử lý snapshot/resync.

## Validation bắt buộc trước mọi dereference sâu

Một candidate chỉ được coi là Board khi tất cả điều kiện có evidence đều đạt:

1. từng address trong chain nằm trong committed readable memory;
2. `Board.width` tại `+0x88` bằng 8;
3. `Board.height` tại `+0x8C` bằng 8;
4. `Board.allDots` tại `+0x140` non-null và là managed `GameObject[,]` hợp lệ;
5. nếu đọc được Dot component: `0 <= Dot.row < 8`, `0 <= Dot.column < 8`, multiplier hợp
   lệ; đối chiếu đủ 64 tọa độ duy nhất;
6. cross-check `Board.active` (`+0x158`) với owner `Active` nếu dùng Strategy B/C;
7. chỉ publish state khi `isCascadeRunning == false`, `isBoardReady == true`, dimensions và
   tag mapping đều hợp lệ; nếu không thì fail closed/fallback CV.

Phase 1 chưa biết chắc layout native của rectangular IL2CPP array hoặc cách external-only
resolve Unity `GameObject -> Dot component -> tag`, nên chưa implement reader.

## Anchor blocker và ASLR

ASLR làm runtime base thay đổi mỗi launch. Một strategy external hợp lệ cuối cùng phải bắt
đầu từ một anchor được xác minh theo dạng:

```text
GameAssembly runtime base + verified RVA
  -> verified metadata/class structure
  -> Il2CppClass.static_fields
  -> singleton field offset
```

Cpp2IL output hiện không cung cấp verified native RVA cho class metadata registration hoặc
target method. Vì vậy không có `GameAssemblyBase + RVA` nào được ghi/hard-code ở Phase 1.

## Đề xuất bước kế tiếp (chưa triển khai)

1. Offline resolve `Il2CppClass`/metadata registration cho metadata 31.1 bằng artifact
   matching đúng Unity 6000 build, rồi kiểm chứng lại bằng nhiều launch. Đây là đường ngắn
   nhất để dùng Strategy A/B mà vẫn read-only.
2. Nếu static class anchor offline không đủ tin cậy, làm read-only targeted inspection quanh
   verified registration/global references từ disassembly; không scan toàn RAM và không
   nhận candidate nếu thiếu full validation/cross-check A↔B.
3. Nếu external static resolution vẫn không ổn định, dừng Level A và xin review trước khi
   chuyển sang IL2CPP bridge read-only ở phase sau. Bridge có thể resolve class/field theo
   runtime API, nhưng không thuộc Phase 1.

## Pokiguard 1.7.4-b5 board addendum — 2026-09-28

The b5 GameAssembly hash is
`E2A2457128B4F412EAE302AC5314350F0C18529C12716B4EBDB36281D923F9E9`.
The three existing read-only Board owners remain valid with migrated TypeInfo
RVAs:

```text
GameAssembly.base + 0x369C9A0 -> Board Il2CppClass -> static_fields +0x10 -> Board*
GameAssembly.base + 0x369C898 -> Active Il2CppClass -> static_fields +0x00 -> Active* -> board +0x38
GameAssembly.base + 0x3697630 -> ManagerMatch Il2CppClass -> static_fields +0x00 -> ManagerMatch* -> active +0x130 -> board +0x38
```

Board dimensions, `allDots`, `active`, cascade, current state, processing UI,
game-over and result-title offsets are unchanged. Removing `HOTTURN` and
`SUBHOTTURN` shifted only the late readiness block:

| Field | b4 | b5 |
|---|---:|---:|
| `isBoardReady` | `+0x398` | `+0x390` |
| `isUsingLegendCard` | `+0x399` | `+0x391` |
| `isUsingMega` | `+0x3A0` | `+0x398` |
| `isResuming` | `+0x3B8` | `+0x3B0` |
| `isMega1PanelOpen` | `+0x478` | `+0x470` |

The b5 reader applies these offsets together with the exact hash gate. It does
not enable the b4 hash with the b5 layout.

The b5 multiplier domain is `1..7`. This is verified by two independent
sources: immutable `MATCH_MOVE_RES` JSON in FarmRun
`e746727a66bc4f7589e416b1abaacf8e` contains x5, x6 and x7 cells, and native
`DotMultiplierRoll.Roll` at RVA `0x00C6D960` iterates tiers 7 down to 2 while
`PermilleAt` at RVA `0x00C6DB40` accepts tiers 2 through 7. Tiers 5..7 become
eligible only from turn 20, which is why the older x1..x4 validator passed
short matches but rejected every board at local turns 21, 23 and 25 in that
run. Both the transport DTO decoder and rendered-Dot fallback now require
exact integer multipliers in `1..7`; any value outside this range still fails
closed.

Native ownership of the rendered Dot/GameObject graph uses the b5
`Component.get_gameObject` cache at `GameAssembly+0x38AA280` and the b5
managed/native unmarshal signature at `GameAssembly+0x136097F`. The resolved
UnityPlayer function remains `UnityPlayer+0x1067390`.

## PetPuzzle 1.7.4-b6 board addendum — 2026-10-01

The b6 GameAssembly SHA-256 is
`72D10A43FBFDAB705E2DB7CACA1CC2B998B0B8581D56946DC545D87C720EC063`.
The three board owners migrate to these module-relative RVAs:

```text
GameAssembly.base + 0x36C9F88 -> Board Il2CppClass -> static_fields +0x10 -> Board*
GameAssembly.base + 0x36C9E70 -> Active Il2CppClass -> static_fields +0x00 -> Active* -> board +0x38
GameAssembly.base + 0x36C6148 -> ManagerMatch Il2CppClass -> static_fields +0x00 -> ManagerMatch* -> active +0x130 -> board +0x38
```

Exact b5/b6 DiffableCs comparison confirms the Board fields consumed by the
reader are unchanged: dimensions, allDots, Active owner, cascade/current
state, destroyed-this-turn, UI/mega/game-over/readiness flags and result title.
The multiplier domain remains exact integer `1..7`.

Native Dot/GameObject ownership now uses the b6 GameAssembly cache at
`+0x038D7AE8` and unmarshal code at `+0x0138561F`. The installed
`UnityPlayer.dll` is unchanged, and the bridge resolved read-only in the live
b6 process. A lobby-screen probe cannot initialize scene-owned Board/Dot
classes; authoritative 64-cell board publication remains part of bounded B1
live acceptance rather than being inferred from a null lobby singleton.

### b6 main-Mega + Evolution card-strip correction — 2026-10-03

Live run `42ffa806daf043f59e21649f8a95e6a0` had `selectedCards=0`,
`cardsInHand=2`, one validated `MEGA_ICARUS` `CardUI`, and an unused normal-pet
Evolution candidate with runtime cost 120. The previous Fusion heap scan never
resolved the visible Evolution wrapper, so every turn failed closed at shared
policy step 1 despite sufficient Mana.

The provider now follows the already-verified
`Board.cardsInHand -> GameObject -> native components -> managed wrapper`
chain for Evolution as well as Pet Skill. It accepts Evolution only when one
exact current-hand `FusionCardUI` passes class, selected-pet identity,
Button/native owner and stable slot checks. The policy order is unchanged:
Evolution is non-consuming, forces a fresh state read, and a ready Mega skill
may still be used on that same local turn.

### b6 intermittent non-matching SWAP hardening — 2026-10-07

FarmRun `d2db2ce9c6974f2ba5b2003c13fcb397`, attempt 61, proves six legal
policy swaps were physically sent while only one produced the exact
MatchService local-sequence/last-move acknowledgement. The rejected inputs
used valid cell-centre coordinates; their two-click spacing reached
`1.67..2.84s`. Reverse evidence in b6 `Dot.cs` gives the client tap-selection
timeout as `3.5s`, so degraded pacing plus scheduler/render delay can expire
the first selected cell before the second click.

FarmRun `f80dce141b994d20b281a485867c9e3d`, attempt 38, is a distinct policy
case: all eight sent swaps received exact acknowledgements, then Demon Aegis
returned `DEMON_AEGIS_SWORD_ONLY_BLOCKED` on the mandatory turn where the only
legal move consumed Sword. This was not a board-coordinate failure.

The hardened path now:

- caps randomized two-click spacing at `1.85s` and resets degraded pacing at
  each combat boundary;
- does not classify a match-ending pending SWAP as delivery degradation;
- prefers the exact ACK-matched `MATCH_MOVE_RES` board over a conflicting
  presentation-time `Board.allDots` sample, retaining the latter as fallback;
- enters bounded technical recovery on the first physically sent SWAP whose
  local move sequence does not advance before the response/ACK timeout; and
- uses the least-consuming Sword move only as Demon Aegis' mandatory final
  fallback, preventing a third consecutive idle.

### b6 long-run native tag-address reuse correction — 2026-10-08

The later VM evidence narrows the remaining non-matching SWAP to a provider
identity defect rather than solver legality. The visible board showed Health at
screen `(row=5,col=5)` and Shield at `(row=6,col=5)`, while V2 physically sent
that adjacent swap even though it made no match. The downloaded Desktop UI log
does not contain the per-turn board payload, but the same failure class in
FarmRun `d2db2ce9c6974f2ba5b2003c13fcb397` published a native-Dot board and selected
a solver-legal move that the rendered game did not accept. Inter-click times
alone cannot explain this: both accepted and rejected samples overlap the same
timing range.

The native reader had retained a process-lifetime cache keyed only by the
managed `Dot.PoolTag` string address. These tag strings originate in transient
combat DTOs. Once an old string becomes unreachable, IL2CPP may reuse that
address for another tag; a process-lifetime pointer cache then returns the old
gem identity even though the current Dot and screen carry the new one. This is
exactly capable of producing a match on V2's reconstructed board and a
non-match at the same coordinates in the game.

The repair scopes pointer-to-tag caching to one stable 64-Dot ownership walk.
It also independently decodes the exact current
`BoardWsApplier._prefabByTag +0x50` dictionary and requires, for every cell:

```text
normalize(Dot.PoolTag) -> _prefabByTag value == Dot.originalPrefab +0xD8
```

The dictionary and all 64 Dot identity samples are read again before the board
may be published. A recycled tag address is therefore decoded again; a partial
or contradictory rendered identity fails closed before policy or input. The
regression suite explicitly reuses one former tag address for a different tag
between consecutive board reads and verifies that the second board receives
the new identity. Full validation passes 1,734 tests.

### Chinh Phuc display metadata correction — 2026-10-09

Read-only b6 evidence resolves Khế Ước / Liên Minh / Liên Minh II to server
group IDs `18/20/25`, live list indices `16/17/18`, and serialized island
controls `17/18/19`. The server group ID must not be treated as a panel or
Button array index. Existing navigation already uses the verified live
index; only display metadata was corrected.

The current catalog exposes 19 islands and 178 unique bosses. Rivan resolves
to pet `2534`, group `20`, index `17`, order `6`, display level `392`.
The user's reported Rivan room was joined as a guest, so it does not satisfy
the existing local-host lobby/Start guard. That guard and all board reads,
captures, action sequencing and combat policies remain unchanged.

See [the evidence and validation report](chinh_phuc_boss_data_update_20261009.md)
and [the reference catalog](data/chinh_phuc_boss_catalog_b6_20261009.json).
The catalog is reference data and cannot authorize runtime navigation or input.

## Guest boss-room entry for Bú win + Coop — 2026-10-10

The 2026-10-09 Rivan diagnosis above described the then-existing host-only
entry restriction. Guest room support is now explicit for Bú win + Coop.
Boss identity still comes from the exact room DTO or verified current-room
properties; no boss-name whitelist or screen title is used as authority.

Ready and Start share `ManagerRoom.ButtonStart`. Existing native geometry,
visual signature and fresh preflight checks remain in use. An Idle/not-ready
guest may click once and wait for the host's new Match ID/session; readiness
alone never publishes a combat board. The wait adds a read-only room/owner
check and never a second Ready click. See b6 RoomStartState evidence in
`docs/il2cpp_symbols.md` and `docs/bu_win_guest_room_20261010.md`.

FarmRun binds the initial Room ID/owner and requires them again after
postmatch. Coop room ejection/technical failure stops without solo map reentry.
Combat lifecycle remains driven by its existing MatchHost/scene/Board and
MatchService terminal signals, not by local HP. Local death suppresses Bú win
actions while existing terminal/postmatch readers continue. Solo result
classification and memory/capture/input ordering in combat remain unchanged.

## Login state versus board authority — 2026-10-10

B6 login response contains token/sessionKey/rememberToken and the native
successful-login pipeline stores AuthToken for API bearer authentication.
See `docs/login_token_research_20261010.md` and the corresponding symbols
addendum. This finding adds no runtime reader or input behavior. A token's
presence does not establish a current boss room, Match ID, combat ownership
or board freshness; existing room/lifecycle/session evidence remains required.

## Standalone login request example — 2026-10-10

`docs/examples/login_b6.curl.txt` reconstructs the b6 password-login JSON
request from verified reverse/native evidence. It is a manual Postman example,
not part of the automation runtime. No request was sent and no gameplay or
board/lifecycle/input flow was changed. Authentication response fields alone
still do not authorize a combat action or prove a fresh board.

## Device label inspection — 2026-10-10

A one-off read of the running client's LoginDevice._name confirmed its cached
login deviceName. The symbol/root and concatenation evidence are recorded in
`docs/il2cpp_symbols.md`. This read adds no runtime behavior or board authority
and invokes no game code; room/combat/input flows are unchanged.

## Phase 5 timing observation limit — 2026-10-12

The accepted provider `_read_turn_timer` and final `read_match_runtime` read
`MatchService.TurnTimeRemainingSec` as an Int32. Existing reverse proves server
message handlers update it and separately anchor a smooth Unity countdown;
the provider does not reconstruct that smooth countdown. Stable repeated raw
values do not establish tick freshness. Current Unity clock location, transport
age and host alignment remain UNKNOWN. No new game read/capture/pointer path was
added in P3. Timing export measures the existing final read through executor
return upper bound; it cannot produce a native clock uncertainty authority.

## Renamed-product prefs and postmatch room recovery — 2026-10-10

The selected PetPuzzle-1.7.4 installation's `app.info` identifies both Unity
company and product as `Pet Puzzle`. PlayerPrefs therefore comes from
`HKCU\Software\Pet Puzzle\Pet Puzzle`, not the populated legacy Pokiguard key.
The reader now resolves this identity from the attached executable's data
directory and reports missing metadata or keys without mixing products.

Registry selection is advisory for detached-room exit. Exact stale enemy ID,
absent room/combat ownership, current map manager/panel when loaded, and the
existing visual/freshness checks authorize navigation. ACTIVE/UNKNOWN cannot
authorize recovery. After result confirmation, a settled general hub is also
a missing boss room; the existing hub/map route returns to the pinned boss
without counting another match. A direct postmatch hub click additionally
requires a recorded result-confirm click and current hub/control proof.
See `docs/petpuzzle_room_reentry_fix_20261010.md` for the VM fixture, tests and
package acceptance scope. Gameplay board resolution and input stay unchanged.

## Phase 5 P4 — b6 clock boundary correction, 2026-10-12

P4 rebinds timing evidence to current GameAssembly b6 by direct file disassembly.
Current raw timer is `MatchService+0x190`, already used by the accepted provider;
the older Cpp2IL `+0x118` countdown table is historical. Current smooth anchors
are `+0x1C8/+0x1CC`, pause `+0x1BD`, FX hold `+0x1E8`. Anchor can be changed by
local FX as well as server timing. Stable integer or anchor is not a freshness
receipt, and last WebSocket ping RTT does not bound a different timer message.

No board/provider/input/ACK/recovery code, memory reads or captures changed.
Native Unity time/host alignment/transport bounds remain UNKNOWN. A standalone
passive diagnostic contract is proposed in
`docs/phase5/research/5d1_p4_clock_evidence_and_observation.md`, outside production
farm reads, not implemented/activated here. It does not confer deadline/input
authority or enable REASONING. P4 report/ledger bind fields to exact build/files.

## Bú win postmatch presentation boundary — 2026-10-12

Run `810139fceb784f94b033aa37c2e26714`, match `M_956cc760`, proves that
terminal ownership and visible presentation can differ: at 23:15:02.663
Vietnam time the provider reports POSTMATCH with MATCH_GAME_OVER, while the
first saved postmatch frame still shows a teammate's skill announcement. The
last frame at the old 30s timeout shows the victory banner/gift without a
confirm label. Existing result detection correctly rejects both frames.

Current b6 native code sets MatchService._matchOver before checking
IsPresentationBusy and can defer the result event for up to 30 unscaled
seconds. Preserve terminal classification and the gameplay input prohibition;
do not reclassify these retained animation frames as actionable combat.
The FarmRun Bú win/Coop confirmation adapter now has a one-time 30s
presentation allowance in addition to its configured result UI budget.
It revalidates POSTMATCH/session before using the allowance and retains the
three-frame label/position proof and immediate pre-click validation.
The absolute deadline never resets on changing images. Solo timeout remains
unchanged. This is postmatch waiting only; board resolution and gameplay
policy/provider/input order remain unchanged.

See `docs/bu_win_postmatch_animation_20261012.md` and
`docs/artifacts/bu_win_postmatch_animation_20261012/`. Main Phase 5 remains at
its existing milestone; historical P3/P4 source pins are historical evidence,
not acceptance of this newer FarmRun adapter.

## P6 standalone observer validation gap — 2026-10-14

One user-operated native diagnostic window on b6 produced one invalid sample,
0 useful clock samples. All15RPM returned their requested204bytes; root/identity
yielded turn3, duration14, raw remaining14. The first48B clock block was read
successfully, then the standalone decoder rejected INVALID_CLOCK_FLOAT before
reading B. This is not evidence of a board/provider failure or finite timer age.

Read-only current-file bytes prove `_localFxHoldUntilUnscaled +0x1E8` is reset
to float32 -1.0 at ClearLocalFxHold RVA0x417A40 and ApplyTimingFields RVA0x417D51.
P5's diagnostic parser incorrectly excludes this valid sentinel. The actual
native failing field/value were not exported, so a causal attribution to -1
in that sample remains unproven. Preserve the failed ledger and correct the
diagnostic parser/field-level errors offline before considering a new window.

No gameplay source/offset/ownership/scan/capture/input/ACK flow changed; no new
native reads after the single window. `native_U_ms:null`, transport age UNKNOWN,
input_authority false. See `docs/phase5/reports/5d1_p6_report.md` and its artifacts.


## 2026-10-22 — Outside-combat health reminder geometry

New `play_reminder.py` walks the exact PlayReminder-owned `_board` to its only
Button, checks Canvas.enabled (not GameObject active), then uses existing
NativeCardUiReader/Unity UI viewport mapping. Show animates scale, so require
stable native geometry before the visual sanity and fresh input preflight.
No change to board/gem centers, random 10% offsets, scan order, solver or QTE.
After closing, reread the room/map and use the existing immutable-target router.

Moving boss/island/Chinh Phuc controls alone does not require pixel-coordinate
updates: the primary route uses their runtime Button geometry and DTO/ID
association. Changed hierarchy/data association/artwork still needs verification.
See [health reminder report](play_reminder_20261022.md); actual modal click/return
live test remains outstanding, while supplied-image/native-fixture tests pass.

Follow-up from the user's four map screenshots: the conquest island list is
vertically scrollable. Current island selection has no scroll/drag step and
does not prove ScrollRect viewport clipping; off-Canvas target geometry is
rejected, so navigation can time out when the required island is out of view.
The health-reminder patch does not close this gap. Exact content/viewport
ownership must be audited before adding bounded normal-input scrolling and
fresh visible-target proofs. See the follow-up section in the same report.

## Modal/AFK incident — 2026-10-23, investigation only

Farm6b1a3c58… completed95WIN then stopped in match96 before its second SWAP:
legacy image guard reported LEAVE_MODAL_VISIBLE_BEFORE_GAMEPLAY_CLICK.
Game later logged KICKED reason=AFK; UI reached general lobby02:45:30 local.
No terminal/reward or automated leave input belongs to match96. No guard frame
was retained, so real leave modal vs image false positive remains UNKNOWN.
PlayReminder handler had no events in this run; stopped FarmRunner does not
dismiss subsequent modals. b10 reminder scheduling repeats with remote
health.reminderMin override; display370 is total online minutes, not an exact
interval certificate. See [pinned investigation](health_reminder_incident_20261023.md).

Follow-up2026-10-24: [visual guard repair](leave_modal_guard_fix_20261024.md)
requires filled button bodies and interior labels on both orange candidates;
two orange patches alone cannot pause. Existing captures remain in the same
order. A blocking frame now persists as bounded failure evidence even when
routine images are off; no new capture/read/input or automatic SAFE_STOP resume.
Known true modal remains recognized. Original incident's missing frame stays
UNKNOWN; synthetic reconstruction of its static board did not reproduce it.

## 2026-11-06 — B15 window sizing and viewport

V2 uses Win32 `SetWindowPos` when the selected client dimensions differ from
the measured dimensions. All four profiles keep a 2:1 client ratio. The game
can observe the new local `Screen.width` and `Screen.height` and update its
camera viewport. See the [B15 resize symbols and audit limits](il2cpp_symbols.md#2026-11-06--b15-desktop-window-resize).

## 2026-11-07 — B15 Mega Icarus seal coordinate mapping

`MegaIcarusPattern.ToBoardCell` at RVA `0x169F510` maps each pattern `(x, y)`
to `(col, row) = (x + trunc((width - 8) / 2), height - 1 - y)` in game
coordinates. The provider maps the 8×8 runtime row to `screen_row = 7 - row`.
The resulting 30 `(screen_row, col)` pairs match `MEGA_ICARUS_SEAL_CELLS`
exactly, with rows shown top to bottom below. `#` means the cell is in the seal.

```text
....#...
..##.#..
#.#.###.
.#######
..#####.
.#####..
.###.#..
........
```

[B15 seal symbols](il2cpp_symbols.md#2026-11-07--b15-mega-icarus-seal-table),
[binary extraction and source comparison](artifacts/b15_mega_icarus_seal_20261107/evidence.json).

## 2026-11-07 — B15 T-Rex seal and shared geometry contract

On the same B15 binary, MegaTrexPattern..cctor `0x16A0280` initializes 30
unique Vector2Int cells. ToBoardCell `0x169FE80` uses the same column offset
and inverted game row as Icarus. With the existing 8x8 provider conversion,
the screen mask is:

```text
..####..
.######.
##.##.##
.######.
.#.##.#.
..#..#..
...##...
........
```

Icarus and Trex share 19 cells; each has 11 cells absent from the other.
Static initializer decoding checked bounds/uniqueness, each store RVA and
exact Icarus parity with current V2 MEGA_ICARUS_SEAL_CELLS. No gameplay
implementation or native process read was introduced by this audit.

The proposed common geometry must be selected by the current card's exact
build-bound elementTypeCard, MEGA_ICARUS or MEGA_TREX, then passed to every
condition/setup/boss-reply/turnover calculation. This also prevents resource
counting from silently retaining the pre-evolution card's shape. Effective
counts sum known multipliers only inside the selected mask; unknown cells
receive no credit. The current software fire threshold is a strategy setting,
separate from the game's Mana/Power/cooldown/input eligibility.

BoardWsApplier.ApplyMegaTrexMark.MoveNext `0xA68D60` parses operation cells
and compares the set with MegaTrexPattern.BoardCells, analogous to Icarus.
This supplies a post-cast validation path, not observed live agreement.
Initial geometry does not establish cascade/refill/rolled multiplier,
healing or final damage. Unsupported card types must not receive an Icarus
mask by default. Existing QTE/input/read/PASS/farm behavior stays outside
this research change.

[Coordinates and instruction RVAs](artifacts/b15_mega_seal_expansion_20261107/seal_masks.json),
[static verification](artifacts/b15_mega_seal_expansion_20261107/static_checks.json),
[proposed integration and validation](phase5/MEGA_SEAL_RESEARCH_DESIGN_20261107.md).

## 2026-11-08 — Galaxy skill and board decisions

Galaxy uses the current owned CardUI and its Mana and Nộ costs. It has no
seal geometry or configured target gem. The tool waits for the game's fresh
combat state after the click. A resource or turn transition can confirm the
action even when the board is unchanged. BASIC prioritizes safe moves that
fill a skill or evolution deficit and can collect Sword directly. The shared
adviser uses the same observed costs to score swaps. The server damage and
board effect of the skill are UNKNOWN, so the adviser leaves a ready BASIC
skill in place. [Verified B15 card paths](il2cpp_symbols.md#2026-11-08--b15-galaxy-cards).

## 2026-11-18 — B16 operation coordinates are evidence, not boss labels

The B16 static path is `ChatMessageDTO.matchPayload` -> dictionary key
`ops` -> `MatchOpDTO.data` -> `ApplySwap`. ApplyOp dispatches exact type
`SWAP`. ApplySwap reads `fromRow`, `fromCol`, `toRow`, `toCol` as native
board coordinates (call sites read column then row). See
[B16 symbols](il2cpp_symbols.md#2026-11-18--b16-optional-combat-evidence-and-swap-operation-source)
and [pinned disassembly](phase5/artifacts/common_outcomes_20261118/boss_move_static.json).

Optional capture stores these as `swap_operations[].native_swap` in
native from-row/col/to-row/col order, alongside operation index. It does
not overwrite `wire_swap`, select one operation among multiple SWAPs,
invert rows, attest the actor's original decision or supply a pre-board.
Missing fields, bools, non-adjacent or out-of-domain coordinates receive
no inferred values. Missing ops is distinct from an observed empty list.

Existing provider row mapping stays unchanged. Its existence is not proof
of a new boss policy dataset: native/view agreement, action ownership,
pre-board and cascade/refill coverage remain UNKNOWN for this capture
path until observed together. `MatchService.LastMove` stays local evidence;
it is never assigned to the boss because a turn returned. The old137
outcome records were created before ops retention and cannot recover this
missing information. No controller, input, admission or PASS change.

## 2026-11-18 — B17 observed SWAP coordinate agreement

The new Priest131/Demon/Shield cohort confirms all28 locally sent SWAPs
against the single retained SWAP op in their response: native (row,col)
maps to screen (7-row,col), in exact endpoint order.24 are independently
acknowledged,4 are terminal responses. B1 plans use client board rectangle
[400,29,878,507] on1280x640;22 click points are within the configured jitter
and rounding bound. Opening image loading text occludes some cells, so this
does not attest complete all-cell CV/multiplier/card geometry.

21 boss SWAP ops are now retained, but their pre-action board is still not
attested. Do not construct that board from our LastMove or a refill guess,
or label a selected root as optimal from a match WIN. No gameplay mapping,
input pacing or jitter was changed. [Evidence and limits](phase5/B17_PRIEST_OUTCOME_LIVE_20261118.md).
# B17 published before/after boss boards — 18/11/2026

Source `b1b718fb…` copies optional64-cell board evidence from already-read
transport/current-owner snapshots at the controller's existing offer points.
Offer acceptance remains retention/session binding only, never ACK publication.
`PublishedStateRecorder` separately copies stable/latest/ACK provider GameState
with exact Solo actor, epoch, Board, match, seq, turn and participants. Raw
native cell hash and semantic screen-board hash have separate names/encodings.
`ChatMessageDTO.preBoard` means pre-parsed DTO, not an attested before-action board.

Priest131/DemonShield BASIC probe `M_db5ccb58` recorded7 published BOSS→LOCAL
intervals with one captured SWAP each; all7 matched legal swaps on their actual
before board using native row→screen row `7-row`. The normalizer does not assume
consecutive srvSeq values, synthesize refill, use local LastMove for boss input,
or make optimal/training labels. Missing/ambiguous intervals remain unbound.
No new field offsets, process reads, authority gates or input behavior changed.
See [report](phase5/B17_BOSS_BOARD_AND_REASONING_20261118.md) and hash-pinned
[native closure](phase5/artifacts/b17_boss_board_evidence_20261118/live/closure.json).

# B17 reply audit against actual before/after boards — 18/11/2026

13 closed Priest intervals: all observed swaps legal on actual before board;
3 known-Sword opportunities all take known maximum. The6 reasoning-linked
intervals have3 swaps in the partial/no-refill reply set and2 post-local
boards where known cells continued moving after refill/cascade. A partial
known Sword maximum0 can become5 on the actual boss board. This does not
prove coordinate/solver corruption and must not be patched with guessed refill.
The response-policy sensitivity bound is conditional on known cells, not a
guarantee covering unknown refills. Native state and adviser before-state
are kept separate; no actual after board is fed back as a prospective input.
Offline fix450abb97… only adds Rage to shared Drain resource valuation and
its bounded worker summary. [Report](phase5/B17_REPLY_DRAIN_REVIEW_20261118.md).

# Giới hạn tự migration địa chỉ

01/12/2026: sửa probe unpack kết quả reader phòng và phân biệt combat TypeInfo
chưa initialize với pointer lỗi bằng exact token trong candidate PE. Việc
defer này không chứng minh board, geometry hoặc gameplay đã tương thích. UI
hash/native fingerprint khác vẫn chặn activation và có báo cáo riêng, không
được ghi thành semantic change khi chưa chứng minh. Mapping board, pitch,
solver, normal input và qualifications giữ nguyên.
[Kết quả B19 và giới hạn](migration_probe_fixes_20261201.md).

Nhánh self-service giữ nguyên calibration/pitch, pacing và jitter đã có. Nó
chặn thay đổi serialized UI assets/catalog và fingerprint các routine HUD/tâm
ô trước khi thử probe geometry Start chỉ đọc. Probe đó không được ghi thành
bằng chứng một swap/ACK/result trên build mới. Qualification gameplay/timing
vẫn độc lập; xem [hướng dẫn](self_service_compatibility.md).

# B17 raw DESTROY coordinates — 19/11/2026

The matching B17 `BoardWsApplier.<ApplyDestroySequenced>d__106.MoveNext`
consumes `positions[i][0/1]` as native **col,row**, proven by the arguments to
`InBounds(int col,int row)` and the allDots indexing sequence. The existing
screen conversion stays `(screen_row,screen_col)=(7-native_row,native_col)`.
This is diagnostic metadata, never authority to click a coordinate.

New optional outcome evidence preserves operation indices, STAT_CHANGE raw
target/stat/delta/newValue, and valid leading DESTROY coordinates. Unsupported
position shapes are null/UNVERIFIED_FORMAT; trailing fields carry no inferred
tag/multiplier meaning. A position count cannot be relabelled as a Sword count
without a matching board and complete applicable fall/spawn context. The
already accepted board/input path is independent of this optional evidence.
Static hashes/listings: `phase5/artifacts/b17_rage_roles_20261119/`.


## 2026-11-19 — Dispatcher callback identity before board/effect parsing

B17 native producer/callback retains JSON and DTO on the same closure328_0;
Update drains and clears its transient list. A DTO pointer is not a verified
identity for distinct closure-owned JSON witnesses. Reader dedup now uses
(closure address,DTO address,JSON address); identical callbacks in queue/drain
remain one root. No board cells, coordinate transform, seq/ACK publication,
parser eligibility or input authority is inferred from this identity.

Nine differential fake-memory cases preserve root read queries and all prior
container/closure fences; only two distinct-callback collision cases recover
a second root. A tap integration retains separate typed responses9/11 with
independent raw hashes. Native cause/coverage of the missing BASIC12 response
is still UNKNOWN; no old board or combatSteps was reconstructed. No cadence,
scan or capture-limit increase. Existing tap may decode additional callbacks
that the former key suppressed. [Native and replay evidence](phase5/COLLECTOR_ROOT_AUDIT_20261119.md).

## 2026-11-20 — Demon first-wave Health and separate opening evidence

A verified declared Demon first-wave geometry can retain its existing
Health-collection/HP-deficit proxy even when the continuation is unresolved.
This is not a net-HP, damage, survival or refill prediction. Board resolution,
ACK publication, owner checks and game-derived PASS authority do not change.
The opening action of M_1d67187c can be bound exactly through adviser source,
sent snapshot, SWAP ACK and published after-state; it remains a separate tier,
not a replacement for a missing published before-state. Terminal actions and
missing effects are not promoted. [Evidence and tests](phase5/DEMON_HEALTH_AND_POWER_REVIEW_20261120.md).

## Optional fullPower membership does not attest a board

Combat evidence can retain ABSENT/NULL/VALUE key membership from JSON already
read by the tap. It adds no process queries, board candidates, owner checks or
input authority. New metadata is dropped when it cannot fit the existing
capture byte budget; existing effect evidence is retained unchanged. The
file-only normalizer merges nonconflicting optional membership across copies
of the same response; conflicting effects/identity or contradictory known
membership remain excluded. ACK binding and game-owned PASS are unchanged.
[Scope, replay and remaining context](phase5/DEMON_DAMAGE_CONTEXT_20261120.md).

## 2026-11-21 — Native bounded health summary witness verified

Source28 completed BASIC1 +REASONING1 with the existing board/input/PASS path.
Four actual worker summaries retained compact first-wave Health witnesses,
including alternatives omitted from full candidate summaries;all match replay
of the exact pre-action state. One selected full-summary Health-bound candidate
was BASIC retention,not a changed move caused by the new floor. Separate initial
actor/pet context was read outside the provider/preflight and is not a replacement
for source-bound before/after board state or event-time damage evidence.
[Native receipts,scope and cap closeout](phase5/DEMON_CONTEXT_NATIVE_20261121.md).

## 2026-11-21 — Optional raw critical-operation evidence

B17 ApplyBossHp/ApplyStatChange statically read crit in negative HP paths.
The optional projection preserves BOSS_HP/STAT_CHANGE data from the immutable
response JSON already read by the tap, fenced by match/sequence/type/raw SHA.
ABSENT/NULL/BOOL/UNVERIFIED_TYPE remain distinct; no client-default false,
new process read, board candidate or owner/input authority is introduced.
The old projector body, effect/player context and32KiB combined budget are
preserved. Optional metadata alone may be invalid/omitted without rejecting
old valid evidence. Unknown field presence and crit-to-step mapping remain
UNKNOWN until new native data; no old log is backfilled. First-wave/refill
diagnostics and empirical row-flip agreement do not change board admission,
solver transform, ACK publication or game-derived PASS rules.
[Static addresses, tests and data blocker](phase5/DAMAGE_OFFLINE_CLOSEOUT_20261121.md).

Native d699 BASIC1+REASONING1 subsequently retained52 operation contexts,
25 exact-ACK bound, all match/sequence/type/raw SHA checks and byte budgets
passed.230 operation crit memberships were ABSENT; this is not observed false.
Core typed export normalized52/52 identities, with4 of29 ACK successors
still lacking a retained scoped response. Whole-response completeness and
cause of these gaps remain UNKNOWN.14 reasoning decisions replay exactly;
no board admission, input, solver transform or PASS change was made.
[Native case and capped closeout](phase5/DAMAGE_OPERATION_NATIVE_20261121.md).

## 2026-11-21 — Offline damage mechanism descriptor reuses known cascades

The file-only damage descriptor separates first-wave sweep/direct-outside
cells and ordinary known-cascade Sword counts using the existing solver.
It checks cached first-wave features against board/move/configured target.
No target-bearing later cascade is expanded as a new Demon sweep; that case
stops at first-wave and remains unmodeled. Unknown refill is never inserted.
254 existing pre-input actions passed these checks;4 had known cascade
Swords despite zero first-wave Swords. This adds no board/owner/input
authority and does not change the native reader, planner, PASS or executor.
[Offline scope and native fixture evidence](phase5/DAMAGE_MULTITURN_REVIEW_20261121.md).

## 2026-11-21 — Conditional damage model remains offline only

The conditional empirical predictor reuses the pre-input mechanism descriptor
and does not change board resolution, input admission or game-derived PASS.
Its incomplete-context/unsupported-neighbor results are model abstentions,
not controller SAFE_STOP commands. No production importer was added.
Frozen retrospective comparison did not establish better prediction quality;
no model was deployed or rebound to the historical native timing profile.
[Model, support and paired evaluation](phase5/DAMAGE_CONDITIONAL_MODEL_20261121.md).

## 2026-11-22 — G4 per-swap multiplier-weighted combo projection

The separate G4 style reuses `evaluate_all_moves` and the existing known
match/collapse core; board resolution, multipliers and input mapping are unchanged.
The user confirms that trigger thresholds count multiplier units x1..x7,
including known direct/cascade clears in one swap. Physical cells are separate
diagnostics: x7+x1+x1 is three cells and nine trigger units. This supersedes
the initial physical-count assumption, including setup and fallback ranking.
Per-wave sets prevent double-counting T/L intersections. Unknown refills and
previous turns never contribute guessed units. The counting rule is user-confirmed,
not a native G4 measurement; actual activation and damage still need G4 evidence.
No G4 sweep mask, active card or new memory offset is inferred.
[G4 design, tests and live unknowns](galaxy_shadow_sword_20261122.md).

Native G4 BASIC1 follow-up: on source32531478… the logged pre-decision board
at turn21 yields3 physical cells and12 effective units, selected as tier12;
turn17 yields6 cells/12 units including known cascades. Eleven decisions
replay exactly;11 normal SWAPs receive11 ACKs, no PASS/safe stop. This verifies
runtime reading/counting and functional dispatch, not full server effect or
damage attribution. [Bounded native evidence](phase5/G4_BASIC_NATIVE_20261122.md).

After the loss review, G4 filters the minimum known effective Sword-reply pool
before tier/combo selection in both modes; below tier9 it reuses BASIC Sword
ranking. On the same11 pre-action boards the old BASIC/R selections left
avoidable known Sword in6/3 decisions; the correction leaves none in either
mode. No claim is made about unknown refill or counterfactual battle results.
G4 evolution routes use existing Fusion state and the ordinary Step1 action,
with passive credit delayed until confirmed fusion for Normal-to-Galaxy.
[Current strategy and route scope](phase5/G4_DENIAL_AND_EVOLUTION_20261122.md).

2026-11-23 follow-up: G4 now derives an evolution-pending goal from configured
Evolution and confirmed Fusion.used, using existing read-only Fusion fields.
Pending routes prefer Mana progress; after success or with no evolution,
the goal is passive combo without compulsory Sword collection. Known Sword
reply filtering remains in both phases. Missing cost/balance remains unknown;
observed Mana gem units do not certify actual Mana gain or readiness.
No new memory field, address or solver-core change was introduced.
[Route-goal scope and offline checks](phase5/G4_ROUTE_GOALS_20261123.md).

2026-12-01, migration branch: the automatic B17→B19 static audit compares the
typed UI graph (63,840 reachable objects), preserving hierarchy, component
owners, callbacks, transform geometry and reference aliasing. Translation-only
round-off is bounded to1e-4; scale/rotation/anchors stay exact. Remote Match and
MatchPVP keep exact metadata/non-transform bytes and pass the same translation
check. Solver, calibration and input pacing are unchanged; this proof does not
grant move/ACK, result or reasoning acceptance. See
[semantic validation and evidence](migration_semantic_validation_20261201.md).
