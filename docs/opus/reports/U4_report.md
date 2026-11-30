# U4 — Lõi chung v2 (offline, mặc định tắt) — phần U4a + U4b

```text
ROADMAP: Opus canonical plan — U4 (sau U2; user cho làm tiếp tự động 25/11/2026)
RESULT: PARTIAL_PASS — U4a, U4b (luật D-U1) và D-U4 xong; chạy thử thật 10 trận Mega (26/11) đạt;
        U4c (schema common_problem v2, G4 vào lõi chung) còn làm
EFFICACY VERDICT: NOT_APPLICABLE (bật luật chỉ đo offline trên corpus U1, chưa live)
RUNTIME MẶC ĐỊNH: không đổi — CommonLimits.rules=False; digest quyết định U1 giữ nguyên f35e6991… (447/447)
```

## 1. Đã làm

| Phần | File | Nội dung |
|---|---|---|
| U4a | `src/pokiguard_v2/boss_knowledge.py` | Kiến thức boss chỉ từ khai báo user/quan sát: đảo → tầng (Đảo Liên Minh/II trước Cổ Đại; Đảo Cổ Đại; Đảo Sấm Sét do user chọn làm boss mạnh ở L0), Khiên chặn Hút (U2). Không có số sát thương/ngưỡng tự bịa; đảo không có khai báo → UNKNOWN |
| U4a | `src/pokiguard_v2/reasoning_situations.py` | Nhãn S01–S23 + K6 với lý do tiếng Việt; nhãn cần mô hình (S01, S02, S03, S04, S06, S08, S11, S13, S14) để UNKNOWN; chỉ mô tả, không chọn nước |
| U4b | `src/pokiguard_v2/reasoning_common_planner.py` (ghim; review `tests/fixtures/compatibility/u4_core_20261125.json`) | `CommonLimits(rules=True)` bật luật D-U1: K6 (không ăn Kiếm khi Nộ ≥ 100, gồm Nộ ăn trong cùng nước; ngoại lệ Nộ đầy + mọi nước không ăn Kiếm để boss trên 6 Kiếm hoặc máu dưới ngưỡng), K4 (không chừa Kiếm cho boss nhiều hơn BASIC), K7 (chỉ chấm điểm bảo vệ khi cài đặt Tự bảo vệ bật và máu dưới ngưỡng). Áp cho Đơn giản, Cẩn thận, Khủng long, Mega, Galaxy; **Demon không áp** (giữ checkpoint). K7 chỉ chấm lại khi incumbent là SWAP, nên thời điểm skill vẫn thuộc BASIC |
| Test | `tests/test_u4_knowledge_situations.py` (6), `tests/test_u4_rules.py` (3) | Thêm vào `scripts/ci_offline.py` |

## 2. Kiểm chứng

- `scripts/ci_offline.py`: **641/641 PASS**.
- Luật tắt (mặc định): bench U1 trên corpus đóng băng → digest `f35e69911dd8…`, 447/447, 0 case lệch.
- Luật bật, cùng corpus (`temp/reasoning/u1_bench_20261124/u4b_effect.py`):

| Nhóm | Nước đổi so với luật tắt | Trùng BASIC khi bật | Vi phạm K6: tắt → bật | Vi phạm K4: tắt → bật |
|---|---:|---:|---|---|
| Icarus (88 cặp) | 47 | 41 | 14 → **0** | 0 → 0 |
| Icarus skill (14) | 1 (quay lại skill) | 14 | 1 → **0** | 0 → 0 |
| T-Rex (10) | 5 | 7 | 2 → **0** | 0 → 0 |
| G1 (21, lõi chung chạy thử) | 10 | 7 | 3 → **0** | 0 → 0 |
| G2 (16, chạy thử) | 12 | 9 | 3 → **0** | 0 → 0 |
| G3 (22, chạy thử) | 7 | 15 | 0 → 0 | 0 → 0 |
| Mega local (24) | 0 | 22 | 0 → 0 | 0 → 0 |

Nước đổi khi bật luật không được coi là tốt hơn; đây là phép kiểm luật, không phải phép đo hiệu quả.

Gate còn lại khi bật luật (`temp/reasoning/u1_bench_20261124/u4b_gates.py`, 207 bàn không phải Demon,
mỗi bàn một lần chạy, nên chưa phải phép đo E1 chuẩn 3 lần/bàn):

| Gate | Luật tắt | Luật bật |
|---|---|---|
| K5 — nước làm tăng hazard refill so với BASIC | Icarus 1, G1 1 | Icarus 0, G1 1 (không vượt mức U1) |
| K4 — nước chừa Kiếm cho boss nhiều hơn BASIC | 0 | 0 |
| K8 — ca REVIEW của lõi chung | 0 | 0 |
| K9 — thời gian `plan_common` | p50 76,4 / p95 297,6 / max 738,1 ms | p50 79,3 / p95 347,9 / max 780,8 ms (trong E1: p95 ≤ 500, max ≤ 1000) |

K1 (tái lập hai process) cho chế độ bật luật chưa chạy riêng; p99 theo đúng cách đo E1 cũng chưa đo.

## 3a. Đọc chậm khi chạy thật — nguyên nhân và sửa (25–26/11/2026)

- Trận BASIC hiệu chuẩn nhiều lần bị loại vì có lần đọc trạng thái > 100 ms (gate hiệu chuẩn bắt buộc mọi
  mẫu ≤ 100 ms). Hiện tượng có từ trước U2 (5/6 trận Suy luận Mega ngày 24/11 có lần đọc > 100 ms).
- Bộ đo `POKIGUARD_V2_PROVIDER_PROFILE=1` (opt-in, chỉ bật trong phiên test) chỉ ra nguyên nhân: mỗi lần đọc
  chậm, `_retain_validated_learned_regions` rà lại toàn bộ vùng nhớ (~90–100 ms) vì đối tượng nằm ngoài mọi
  vùng nhớ hợp lệ, và lặp lại ở mọi lần đọc.
- Sửa: cùng một tập địa chỉ không tìm thấy vùng thì chỉ rà lại sau 120 s (`memory_board_provider.py`); tap
  dùng lại capture đã chiếu của cùng JSON (`dispatcher_qte_result_tap.py`). Lần đọc > 100 ms: 78/810 →
  14/593 → 4/443; hai trận hiệu chuẩn cuối đạt 12/12 và 15/15.

## 3b. Chạy thử thật (No. 11 lv185, Mega Icarus, phiên cấu hình riêng)

| | 24/11 (trước sửa) | 26/11 luật D-U1 | 26/11 luật D-U1 + D-U4, skill 6 Kiếm trong vùng ấn |
|---|---|---|---|
| Kết quả | 4/5 WIN (Icarus) | 5/5 WIN | 5/5 WIN |
| Số lượt mỗi trận | — | 97, 51, 55, 89, 41 (TB 67) | 37, 55, 43, 63, 75 (TB 55) |
| SWAP do Suy luận quyết | 76% Icarus, 44% T-Rex | 109/109 | 101/101 |
| Đọc > 100 ms làm rơi về BASIC | 27 + 13 | 0 | 0 |
| Quyết định trước tiến hóa | — | 144 | 69 |
| Trước tiến hóa: Mana / Hút / Khiên / Kiếm / khác | — | 19% / 16% / 9% / 7% / 49% | 35% / 17% / 12% / 12% / 25% |

- Chạy lại lõi offline trên đúng các bàn của phiên D-U4 cho cùng 69/69 lựa chọn (tái lập).
- Với điều kiện ra skill theo số Kiếm, lookahead của Mega lần đầu hoàn tất (COMMON_BOUNDED_IMPROVEMENT 37,
  COMMON_COMPLETED_RETENTION 23 trên 160 quyết định).
- Ván 4 phiên D-U1: trong 18 lượt boss có ≥ 160 Mana, 12 lượt không có nước Hút trên bàn, 5 lượt có Hút,
  1 lượt (85) ăn 5 Kiếm ở Nộ 250 để boss hết Kiếm thay vì Hút 6 (boss khi đó có 3250 Khiên).
- 10 trận trên một boss chỉ cho thấy luật chạy đúng hướng; chưa đủ để nói Suy luận mạnh hơn BASIC.

## 3c. Hai điểm rà sau chạy thử (đã xử lý 26/11/2026)

- **K4:** 2 đề xuất "chừa Kiếm nhiều hơn BASIC" đều là **PASS** (để boss 9 và 11 Kiếm so với 7). Thước đo
  của lõi và công cụ là một (`_replies`); lỗi là K4 chỉ xét nước SWAP. Đã sửa: K4 xét mọi đề xuất khác
  BASIC, kể cả PASS (`tests/test_u4_k4_pass.py`). Luật tắt: digest U1 vẫn `f35e6991…`.
- **K6:** cả 5 nước ăn Kiếm ở Nộ ≥ 100 đều đúng ngoại lệ: Nộ đầy 250 và mọi nước không ăn Kiếm đều để boss
  ăn được 7–11 Kiếm (> 6).

## 3d. U4c — G4 và Galaxy lên lõi chung (offline, 26–27/11/2026)

- `reasoning_common_problem.PROFILES` nhận `galaxy_shadow_sword`; planner G4 gọi `plan_g4(reasoning=True)` trên
  dữ kiện đóng băng (`_g4_choice`), K4 vẫn lọc; dữ kiện có `evolution.evolved` chỉ khi đã tiến hóa.
- G4 bảo vệ sớm theo đe dọa boss chỉ trước khi tiến hóa thành công (`plan_g4(evolved=...)`); BASIC và G4
  trước tiến hóa giữ nguyên quyết định và facts (9/9 bàn G4 U1).
- Giao thức `COMMON_GALAXY_BASIC_SWAP_CONTROL_V1` (`reasoning_galaxy_control.py`), bản chiếu AST + ghim file
  calibration đã duyệt; export/review dùng chiếu witness như Mega. Chạy thử khô: request G4 tạo đúng,
  qualification 14/14 gate.
- Định tuyến: Galaxy/G4 dùng lõi chung chỉ khi `common.json` có `play_style` đúng lối chơi.
- U3: nút "Xuất dữ liệu đóng góp" (tab Cài đặt, ô farm_runs): zip log JSON, hash tên tài khoản, che đường dẫn
  home, mở thư mục và link Drive; không tự tải lên. Chạy khô trên log thật: 31 tệp, 4,7 MB.
- `ci_offline` 662/662; luật tắt: digest U1 `f35e6991…` không đổi.
- Còn cần live: G4 (boss Argilpus lv170, id 2233) và G1–G3 (Genbu lv161 id 1752 / Argilpus) — mỗi lối chơi
  1 trận BASIC hiệu chuẩn rồi tối đa 5 trận Suy luận.

## 3e. G4 trên lõi chung — chạy thật (27/11/2026, Lienor lv324 id 2217, Khế Ước)

- Lần chạy đầu (Argilpus) mọi quyết định G4 bị bước kiểm phía host loại (nhãn giai đoạn/lý do riêng); đã sửa
  để G4 dùng `ONE_STEP_COMPLETE` và lý do chuẩn, ngân sách G4 không dùng đồng hồ thật nên host tính lại khớp.
- Lỗi khác đã sửa: witness Galaxy không tiến hóa có fusion `[0, 0]`; Start khi cửa sổ game bị thu nhỏ làm mất
  lượt hiệu chuẩn (không phải lỗi code, phải tạo phiên mới).
- Kết quả 5 trận Suy luận G4: 5/5 WIN, 21/27/31/43/23 lượt, 75 SWAP đều do Suy luận quyết (0 lần đọc > 100 ms,
  0 lỗi), 6 nước khác BASIC, K4 gạt 242 ứng viên. Bước G4: BEST_AVAILABLE 43, TRIGGER 17, PROTECT 10,
  HEALING_COMBO 3, PROTECTING_TRIGGER 2. Một trận BASIC G4 cùng boss: WIN, 31 lượt.

## 3f. Galaxy (G1) trên lõi chung — chạy thật (27/11/2026, Voltlynx lv498 id 153, Đảo Sấm Sét)

- Pet thường → tiến hóa G1, thẻ skill, ra skill khi đủ cost, Tự bảo vệ: Không. Hiệu chuẩn 50/50 mẫu sau khi
  nâng giới hạn rà lại vùng nhớ lên 3600 s (lần trước 39/40, một lần rà trùng lúc đọc: 133 ms).
- 5 trận Suy luận: 5/5 WIN, 115/85/65/145/83 lượt, 179 SWAP; Suy luận quyết 104 (58%). 75 nước còn lại theo
  thiết kế: bộ chặn chiến thuật Galaxy của BASIC (`galaxy_strategy_allows`, 78 lần kiểm) và chưa có đề xuất
  hoàn tất (42 lần: 30 nước BASIC lõi không biểu diễn được, 12 nước do skill/tiến hóa sở hữu).
- Lookahead hoàn tất ở 89 quyết định (COMMON_BOUNDED_IMPROVEMENT); 22 nước khác BASIC; 0 lần đọc > 100 ms; 0 lỗi.
- Luật: K6 gạt 98 nước ăn Kiếm ở Nộ ≥ 100, K4 gạt 591; không có vi phạm K6 thật (1 ca bị công cụ đánh dấu là
  trước tiến hóa, Mana 60 < 120, D-U4 cho phép).
- Trước tiến hóa (27 quyết định): Mana 18, Hút 4, Kiếm 3, khác 2; chạy lại offline cho cùng lựa chọn.

## 3g. Đánh giá offline: nước Suy luận khác BASIC trên chính các bàn live (27/11/2026)

Chỉ so phần đã biết của nước đi (trước refill, không có mô hình sát thương); không chứng minh nước nào hay hơn.
Chênh lệch trung bình mỗi nước (Suy luận − BASIC), chỉ các nước đã thực sự gửi:

| | Số nước | Kiếm boss ăn được (đã biết) | Mana | Nộ | Kiếm ta ăn | Khiên | Máu | Tổng tài nguyên |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Mega (D-U1 + D-U4) | 48 | −1,6; ít hơn ở 18, bằng ở 30, nhiều hơn 0 | −0,58 | +0,38 | +1,79 | −0,38 | −0,35 | +1,17 |
| G4 | 6 | bằng ở 6 | 0 | −5,33 | 0 | +0,67 | +0,17 | −3,17 (Hút +1,33) |
| Galaxy G1 | 22 | −0,05; ít hơn ở 1, bằng ở 21 | −2,27 | −0,18 | 0 | −0,64 | −1,18 | −4,27 |

- Mega: nước khác BASIC chặn Kiếm boss và ăn nhiều Kiếm hơn; 9 lần ăn Kiếm ở Nộ ≥ 100 đều hợp lệ (7 trước tiến
  hóa theo D-U4, 2 ngoại lệ Nộ đầy 250).
- G4: đổi Nộ (G4 không dùng) lấy Hút/Khiên/Máu khi boss đe dọa, đúng thiết kế bảo vệ sớm.
- **Galaxy: 22 nước đều do nhìn trước lượt sau (18 lookahead hoàn tất, 4 chạm trần node)**, mất trung bình 2,27 Mana
  và 4,27 tài nguyên ở lượt hiện tại mà gần như không giảm Kiếm boss. Đây đúng là dạng "trả giá mà chưa đo được lợi"
  của gate K8; cần kiểm lợi ích ở lượt sau có thật không trước khi dùng Galaxy Suy luận rộng hơn.
- **Kiểm lượt sau (cùng log, so theo nhóm, không phải phản thực tế):** lượt kế tiếp của ta sau 14 nước Galaxy
  Suy luận thu trung bình 12,0 tài nguyên (Mana 4,07), sau nước BASIC là 7,67 (Mana 2,52): +4,3 tổng, +1,5 Mana,
  gần bằng phần đã bỏ ra (−4,27, Mana −2,27). Tính hai lượt gần như hòa (tổng ≈ 0, Mana ≈ −0,7). Mẫu nhỏ, có nhiễu;
  chưa sửa cách chấm điểm Galaxy, cần thêm trận Galaxy (G2/G3) để kết luận.

## 3h. G2 (Galaxy Glank), G3 (Dragon Knight) và G1 (Ricky) trên lõi chung — chạy thật (28/11/2026, Argilpus lv170 id 2233, Thần thoại)

- Hiệu chuẩn: 1 trận BASIC (pet thường → G2) trên Argilpus, 25/25 mẫu chấp nhận, 0 lỗi; trước đó 1 lần
  trượt vì file control vượt 32 MiB (đã nâng bound 64 MiB) và 1 trận Mumu 52/52 không dùng được.
- Cùng phiên Suy luận Galaxy: **G2 chạy 2 đợt × 5 trận, G3 và G1 mỗi loại 1 đợt × 5 trận**, tất cả trên
  lõi chung với incumbent từng pet (`GALAXY_G1_*`/`GALAXY_G2_*`/`GALAXY_G3_*`) và gate Khiên riêng của G2.
- **Kết quả: 20/20 WIN.** G2 lượt 79/35/59/25/51 và 37/53/49/35/31; G3 lượt 57/37/39/29/11; G1 lượt
  33/39/19/21/23. Suy luận quyết 195/341 SWAP (57%), 1 lần đọc > 100 ms/341, 0 lỗi; K4 gạt 889,
  K6 gạt 74; `GALAXY_STRATEGY_RETAIN_BASIC` 149 lần giữ incumbent. Một run 0-trận do F9 (e02111bf) —
  không trận nào chạy, không ảnh hưởng dữ liệu.
- G1 và G3 đều kết trận nhanh: mỗi trận đúng 1 lần skill (`FIRE_RANDOM_CARD`/`FIRE_STAGE_1`) và đều
  giết boss ngay từ 51–71% máu; chưa có trận BASIC G1/G3 cùng boss để so trực tiếp.
- **Sát thương skill G2 đo được = 36.000 × Khiên hiệu dụng trên bàn** (B15 sum max(1, mult)), khớp cả 8
  lần không kết thúc (lệch tối đa 0,4%) — thực tế gấp ~1,2 lần con số 30.000 trên thẻ. Điểm Khiên lúc
  skill: G2 trung bình ~20,1/18 casts; BASIC 16,7/3 casts (mẫu nhỏ).
- Khiên bị ăn sau khi tiến hóa thành công: G2 13/89 nước (trong đó phần lớn không có nước an toàn nào
  không-kiếm không-khiên; 2 nước M1 đổi lấy Mana đang thiếu, đúng ưu tiên thiết kế), G3 6/28 và G1 4/21
  (SUPPORT_CYCLE; G1/G3 không phụ thuộc Khiên nên không tính vi phạm). Không nước nào ăn Kiếm khi Nộ > 0.
  Danh sách ứng viên trong trace đúng bằng `legalMoveCount` nên phân loại "bắt buộc" là chính xác.
- Tiến hóa (xác suất của game, 120 Mana/lần trượt): G2 40 lần thử/10 thành, G3 18/5, G1 16/5. G2 trận 1
  và 5 tiến hóa rất muộn (lượt 49, 45) nên phần lớn trận chạy chiến thuật chung trước-G2.
- **Boss knowledge mới — Argilpus hồi máu một lần mỗi trận về đúng 80%** (970.053/1.212.567) ở lượt boss
  ngay sau khi skill đầu để boss dưới ~35% máu; sau đó chỉ tăng ~5k/lượt. Quan sát ở 5 trận
  (M_6ec1bcec, M_cab17d1e, M_95b93283, M_eeb23fd2, M_099d4aee); các trận one-shot bằng skill đầu
  (≥24 Khiên, ≥850k dmg) thì không thấy hồi. Ngưỡng kích hoạt chính xác: UNKNOWN.
- Trận M_cab17d1e cho thấy lỗ hổng chiến thuật: Nộ đầy 250 nhưng Mana bị boss hút còn 12 → G2 cấm ăn
  Kiếm khi Nộ > 0 nên không gây sát thương 11 lượt cuối, đồng thời vẫn ăn Nộ vô ích. Đã báo user.
- **Đã sửa (user duyệt, code + fixture ghim):** `CastMeasure` đo sát thương skill trong chính run —
  trận/cast đầu "nhử" đo drop HP boss → hệ số thật (G2: per Khiên; G1/G3: per cast, chỉ ghi evidence);
  mẫu là cận dưới (regen chỉ làm drop nhỏ đi), ghim theo `boss.max_hp`, sống qua các trận của cùng
  run, không mang qua boss khác. Phát hiện boss tiến hóa 1 lần bằng cú nhảy HP ≥15% max (log Argilpus
  khớp: hồi ~55% max). Hai luật mới: (a) `SWORD_RAGE_CAPPED` — ăn Kiếm chỉ khi Nộ đạt `max_power` +
  chỉ thiếu Mana + boss đã tiến hóa trong trận; (b) giữ/skill theo số đo —
  `FIRE_MEASURED_KILLSHOT` khi hệ số đo × Khiên ≥ HP boss, `SETUP_KILLSHOT` giới hạn 8 lượt,
  `FIRE_KILLSHOT_HOLD_LIMIT`/`FIRE_KILLSHOT_NO_SAFE_SETUP` khi hết giữ; bảo vệ và
  khiên-bị-đe-dọa vẫn ưu tiên trước. Không dùng số trận cấu hình làm điều kiện. Fixture
  `u4_core_20261125.json` cập nhật after_sha256 cho 2 file; 674/674 test đạt (+8 test
  `test_u4_g2_measured`). Chưa verify live: source đổi → fingerprint cũ hết hạn, cần hiệu chuẩn +
  chạy lại khi user sẵn sàng. G4/g4 (mega/Shadow Sword) chưa đo dmg tương tự — để sau.
- Phân tích: `temp/reasoning/u1_bench_20261124/g2_trial_analysis.py` (+ `.json`), artifacts
  `docs/phase5/artifacts/u4c_galaxy_20261128_014240/`.

## 3i. Verify live bản G2 đo-sát-thương (29/11/2026, run `b722447b`, Argilpus lv170)

- Hiệu chuẩn mới (sau khi source đổi): 1 trận BASIC, 13 lượt, 12 mẫu timing, 0 lỗi, file lớn nhất 7,3 MB.
- Profile Suy luận: `READY_FOR_REASONING_TRIAL`, fingerprint source `58684aba`, `d_u1_rules` bật,
  routing lõi chung cho galaxy = true. User tự bấm Start; tool tự đánh 5 trận rồi dừng.
- **Kết quả: 5/5 WIN** (lượt 25/47/49/83/47), 0 lỗi đọc/input/recovery. `pet_skill_attempts` 3/3
  perfect ở trận có đo.
- **Cơ chế đo chạy đúng live:** `measured_damage_per_shield` = 35.423–38.021 (4 trận đo được) —
  khớp cận dưới ~36.000; `predicted_skill_damage` dùng hệ số đo × Khiên hiệu dụng.
- **`GALAXY_G2_FIRE_MEASURED_KILLSHOT` xuất hiện thật** ở trận 3 (`M_7ffc15a6`, lượt 49): 16 điểm
  Khiên hiệu dụng → dự đoán 566.769 ≥ HP boss → skill giết luôn (`pet_skill_immediate_kills: 1`).
- Hai lỗi phát hiện từ run và đã sửa:
  1. **Detector tiến hóa bỏ sót:** cả 5 trận boss đều tiến hóa (hồi về đúng 80% max: 970.053/974.741)
     nhưng `boss_evolve_observed` luôn false vì cú nhảy quan sát chỉ ~8–9,5% max (sát thương cast bị
     heal nuốt, dưới ngưỡng 15%). Sửa: nhận diện bằng dấu hiệu "HP nhảy về gần đầy" (≥70% max và
     rise ≥ max(25.000, 5% max)) hoặc nhảy ≥30% max; regen ~5–10k vẫn dưới ngưỡng.
  2. **Số đo không qua được các trận:** farm controller tạo engine/planner mới mỗi attempt
     (`farm_run_tool.run` per attempt) nên `measured_casts` về 0 mỗi trận — vi phạm mục tiêu
     "trận đầu nhử → trận sau dùng". Sửa: `CastMeasure.shared(key)`/`shared_store()` registry
     trong process, key theo element pet, vẫn ghim `boss.max_hp`; bật qua
     `BasicPolicyEngine(shared_measures=True)` chỉ trên đường live (`basic_auto_bot.run`) —
     test và engine mặc định giữ measure riêng, không rò rỉ.
- `SWORD_RAGE_CAPPED` chưa xuất hiện: rage capped nhiều lần nhưng Mana không phải tài nguyên thiếu
  duy nhất (đúng điều kiện), đồng thời `evolved` chưa được detect trước bản sửa.
- Sau sửa: +3 test (`test_u4_g2_measured` → 11 test: heal-bị-nuốt, regen/heal-thường không phải
  tiến hóa, shared-store giữ số đo qua planner mới); fixture u4 cập nhật after_sha256 cho
  galaxy_glank/galaxy_cycle/basic_policy + record mới cho basic_auto_bot (kèm cặp
  `skill_isolation_*_ast_sha256`). **677/677 test đạt.**

## 3j. Verify live sau sửa detector + shared measures (29/11/2026, run `3589e51e`, Argilpus lv170)

- Phiên `u4c_galaxy_20261129_1206`, fingerprint source `9cb6b085`: hiệu chuẩn WIN 0 lỗi 15 mẫu,
  qualification 14/14 gates, profile `d_u1_rules` bật, cap 5 trận, user bấm Start.
- **Kết quả: 5/5 WIN**, lượt local 18/18/7/25/21 (trung bình ~18 vs ~50 ở run trước),
  `pet_skill_immediate_kills: 1` ở **cả 5 trận**, 0 lỗi đọc/input/recovery (`read_errors: 0`).
- **Shared measure xuyên trận — hoạt động:** trận 1 đo `measured_damage_per_shield = 36.000`
  (`measured_casts: 1`); trận 2–5 có sẵn `measured_casts: 1` ngay từ quyết định đầu — số đo
  trận nhử sống qua các trận sau đúng mục tiêu (không đo lại mỗi trận).
- **Detector tiến hóa — hoạt động:** `boss_evolve_observed` → true ở trận 1 lượt 25 (boss tiến
  hóa từ đòn đánh thường trước cast đầu).
- **Kill-shot — hoạt động:** `GALAXY_G2_FIRE_MEASURED_KILLSHOT` ×3 (trận 1, 4, 5). Trận 4:
  dự đoán 1.224.000 (34 Khiên) vs boss ~835k → giết luôn; trận 5: 936.000 (26 Khiên) vs ~850k.
  Trận 4 và 5 boss **chết ngay từ ~69–70% máu — không kịp tiến hóa** (`boss_evolve_observed`
  giữ false cả trận), đúng ý "oneshot để boss không tiến hóa": vì vậy trận ngắn hơn hẳn —
  mất hẳn phần đánh lại sau khi boss hồi 80%.
- `SWORD_RAGE_CAPPED` không xuất hiện — đúng: trận 2 rage chạm 250 nhưng `boss_evolve_observed`
  false cả trận (boss chết trước khi tiến hóa) → điều kiện "chỉ sau khi boss đã tiến hóa" chặn đúng.
- `killshot_holds` giữ 0 — không cần giữ nhịp: chiến thuật giữ-Khiên sẵn có tự tích Khiên tới
  ngưỡng giết, killshot bắn ngay khi dự đoán ≥ HP.
- Branch coverage gộp: REASONING_COMMON_SWAP 15, EVOLVE 19, GALAXY_LEGAL_FALLBACK 19,
  GALAXY_*_RISK_ACCEPTED 20, SHIELD 13, FIRE_PROTECTION 2, FIRE_MEASURED_KILLSHOT 3.
- Kết luận: hai sửa đổi (detector + shared measures) **verify xong trên live**; cơ chế
  "trận đầu nhử → trận sau dùng số đo để oneshot trước khi boss tiến hóa" chạy đúng.

## 3k. G4 đo sát thương passive theo tier — offline xong, chờ live (29/11/2026, commit `f71469cf`)

- G4 trigger damage trước chỉ là bảng khai báo (`DECLARED_TIERS` 9→500k … 13→2M), chưa chứng thực.
  `CastMeasure` giờ ghi **mẫu theo tier** từ HP-drop boss sau mỗi swap đạt mốc — không nội suy giữa
  các mốc vì tier là flat damage.
- **Chống nhiễm:** mẫu chỉ hợp lệ khi nước trigger **không ăn Kiếm** (`sword=0`); có Kiếm → đếm
  `contaminated`, bỏ mẫu (HP-drop trộn sát thương Kiếm chưa biết). Boss hồi máu/tiến hóa (HP nhảy
  theo detector) → xóa pending đang bay để HP hồi không bị tính là sát thương.
- **Persist xuyên trận:** registry dùng chung trong process (`G4_MEASURE_KEY`), chỉ bật qua
  `shared_measures=True` trên đường live; test/engine mặc định giữ measure riêng.
- **`MEASURED_KILLTRIGGER`:** khi mẫu đo của đúng tier ≥ HP boss hiện tại → ưu tiên nước trigger
  đó (ít rủi ro nhất → tier cao nhất). Bảo vệ/tiến hóa vẫn ghi đè sau — an toàn trước.
- **Kênh evidence:** engine ghi pending cho nước đề xuất; common bridge `_g4_sent` ghi lại nước
  THỰC gửi (non-trigger xóa pending, tránh sample từ nước bị thay). `build_problem` đưa
  `g4_measured` vào facts (per_tier key string → normalize về int) nên worker và host revalidation
  dùng cùng một evidence; không có measured → facts cũ giữ nguyên (parity bench 9/9 G4 giữ).
- **Test:** `tests/test_u4_g4_measured.py` 12 test — tier riêng, contaminated, evolve xóa pending,
  non-trigger xóa pending, signature đổi xóa mẫu, shared store qua trận, killtrigger đúng/sai tier,
  JSON string-key determinism, engine wiring, facts chỉ có ở G4. **689/689** ci_offline đạt.
- **Chờ live:** fingerprint đổi → cần hiệu chuẩn lại. Đề xuất pet GALAXY+NONE (Shadow Sword sẵn
  Galaxy, passive mở từ lượt 1 → nhiều trigger để đo); boss gần Argilpus để mẫu tier cao có thể
  chạm kill. Match 1 "nhử" tích mẫu, từ match 2 có thể `MEASURED_KILLTRIGGER` khi đủ chứng cứ.

## 3l. G4 đo-sát-thương chạy thật và rà soát Suy luận (29–30/11/2026)

- **Run `e9bfeef2` (Mumu lv350, id 2526, Đảo Liên Minh; lõi chung, fingerprint `0cb744e7`): 5/5 WIN.**
  `galaxyReasoningEnabled` đúng cả 5 trận sau 2 bản sửa: `2a38fb7c` (G4 qua lõi chung không bật đo) và
  `c0769375` (hook G4 trong `observe()` gặp `state=None` ở poll ngoài trận → `COMMON_OBSERVATION_EXCEPTION` →
  cả phiên rơi về BASIC; trận thua trước đó do vậy). 12 lần đo theo tier; `MEASURED_KILLTRIGGER` ở trận 2 và 5.
- **Rà soát tìm 4 lỗ hổng kill-trigger, đã sửa (`3c6ed80d`):** cận dưới là min 4 mẫu gần nhất (tier 9 dao động
  870k → 1,09M) → nay min cả run; bỏ qua Khiên boss → nay HP + Khiên (log BLOCK trước DAMAGE); bảo vệ/hồi máu ghi
  đè kill (trận 3 lượt 27) → kill chứng nhận được đi trước; chỉ xét nhóm ít Kiếm nhất → xét mọi nước. G4 cần ≥ 2
  mẫu của đúng tier (user chốt: không suy tier cao ≥ tier thấp). G2 killshot cũng so HP + Khiên.
- **Độ bền:** Galaxy/G4 khi lõi chung lỗi hoặc hồ sơ không dùng được thì chạy chiến thuật riêng từng pet thay vì
  BASIC; lỗi `COMMON_*`/`SELECTOR_EXCEPTION` ghi tên exception và frame.
- **Run `fb597d8a` (cùng boss, hồ sơ cũ cố ý lệch fingerprint → đường dự phòng): 5/5 WIN**, lượt 13/13/24/18/8,
  trạng thái `UI_REASONING_G4_PER_PET_FALLBACK`, `MEASURED_KILLTRIGGER` ×3 (trận 5: HP 954.851 + Khiên 6.435).
- **Thu tin server (`1388d2db`, user cho phép, không đọc thêm bộ nhớ):** `MATCH_TURN_END` mỗi lượt có trạng
  thái server (HP/Mana/Nộ/Khiên boss, chỉ số người chơi, `critRate` 8); `MATCH_BOSS_ACTION`
  (`CARD_ATTACK`, `enraged`) đến đầu lượt boss, trước MOVE_RES của boss.
- **Thẻ Chưởng (user khai báo):** sát thương đúng 4 × công (10.096) và ×1,3 khi Nộ ≥ 100 (13.125), 7/7 lần;
  không bao giờ tung khi Mana < 160 (41/41 lượt boss), nhưng đủ 160 cũng chỉ tung 7/17 lượt → mối đe dọa
  "có thể", không chắc chắn. Cú 154.440 làm thua trước đó là Kiếm (12 Kiếm, FULL_POWER), không phải Chưởng.
- **U5 (`0fbbd28d`, mặc định tắt, công tắc `u5_rules` trong hồ sơ):** `reasoning_effects.py` (khoảng §4.3, lớp
  chặn của Hút, mối đe dọa Chưởng); G4 trên lõi chung tăng áp lực bảo vệ khi Chưởng có thể giết, kill vẫn trước.
- **U6 (`360f9595`, D-U6):** G2 chỉ giữ skill khi không có Chưởng có thể giết; G4 hoãn tiến hóa khi có kill
  chứng nhận trong lượt (chỉ Suy luận).
- **U8 E4 (`784ccc0a`):** không có hồ sơ (luôn vậy ở bản EXE) → trận 1 BASIC tự đo thời gian, đủ ≥ 8 nước sạch thì
  các trận sau dùng lõi chung với authority chỉ cho run đó; áp cho Đơn giản/Cẩn thận/Mega, solo. Chờ live.
- **Công cụ:** `tools/reasoning_session.py` (calibrate/install/launch). Gate 742/742; 23 module ngoài gate vẫn
  đúng 104 lỗi cũ có từ trước 23/11.

- **E4 chạy thật (30/11, run `b80d0e01`, Mega Icarus pet thường → Mega, No. 11 lv185, không có hồ sơ):** trận 1
  BASIC tự đo: 8/8 nước sạch, 0 nước thiếu số đo → ACCEPTED (tail 171 ms, input 2.720 ms). Trận 2–3 lõi chung chọn
  nước (188 lần kiểm hợp lệ, 10 cải thiện nhìn trước, 0 lỗi). 3/3 WIN; trận 4 dừng an toàn vì máy chủ bảo trì.
  Lưu ý: 8 mẫu vừa đúng ngưỡng; trận 1 quá ngắn thì run giữ Cơ bản.

- **G2 chạy thật sau các sửa đổi (30/11, run `fc632a21`, Argilpus lv170, chiến thuật riêng, không hồ sơ):**
  5/5 WIN, lượt 23/26/52/16/21; `galaxyReasoningEnabled` mọi trận. Cận dưới sát thương mỗi Khiên giữ nguyên
  35.766 qua cả run (min cả run); 3 lần đo; không kill đo được (HP hiệu dụng boss còn cao). Kiểm Chưởng D-U6
  chạy mỗi lượt: luôn `NOT_LETHAL`, nên không chặn giữ skill. Tin mới `MATCH_SKILL_CAST`
  (`skillType: GALAXY_2`, `skillCardId: 21`, không có sát thương) báo skill của ta; chưa thấy skill boss.

## 3. Còn lại / cần user

- **U4c (offline, làm tiếp):** schema `common_problem.v2` đọc được v1; đưa G4 (`galaxy_shadow_sword`) vào lõi chung
  bằng schema riêng; sửa G4 bảo vệ sớm sau khi tiến hóa thành công theo K7.
- **Bật luật khi chạy thật** (Mega, Galaxy) cần một phase live riêng (nghiệm thu U10/U11) và user chạy trận.
- Luật K7 cho Demon: chưa áp để giữ checkpoint Demon; muốn áp phải user chốt riêng.
