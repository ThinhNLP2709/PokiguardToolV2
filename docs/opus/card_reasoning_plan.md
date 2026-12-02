# Plan: Suy luận dùng thẻ bài trong trận (thẻ hỗ trợ, hồi phục, tấn công)

Ngày 02/12/2026. Bản game B19 (`reverse/reverse_1.7.4-b19`). Plan này nối tiếp
[plan nâng cấp Suy luận](opus-reasoning-upgrade-plan.md), dùng lại lõi chung, gói model ký (U7),
tin server (P2) và lab (U9). Chưa sửa code gameplay; mọi phần dưới đây cần user duyệt các quyết định ở §8.

## 1. Mục tiêu và điều kiện user

- Suy luận biết **khi nào dùng thẻ nào** trong số thẻ user đã chọn trước khi farm: hồi máu, hồi Mana/Nộ,
  hồi theo lượt, phản sát thương, khiên, buff chí mạng, phá Mana/chặn hồi của boss, thẻ tấn công, thẻ skill.
- **Điều kiện (user chốt 02/12/2026):** chỉ dùng thẻ user đã chọn sẵn cho trận. Vào trận rồi thì AI được
  phép bấm các thẻ đó. Không mua, không đổi bộ thẻ, không bấm gì ngoài trận.
- **Cơ bản:** chỉ nhận diện thẻ (ghi log, tránh bấm thẻ không dùng được); giữ nguyên cách Cơ bản đang dùng thẻ
  tấn công/skill. Toàn bộ logic dùng thẻ hỗ trợ nằm trong Suy luận và có công tắc thử (mặc định tắt).
- Thẻ lạ chưa có mô tả được duyệt: Suy luận **không dùng** (ghi log để học), trận vẫn chạy bình thường.

## 2. Dữ liệu đã có (bằng chứng)

### 2.1. Game (đọc chỉ-đọc, đã có trong tool)

`CardData` (B19 `dump.cs` TypeDefIndex 2177, tool đọc tại `combat_cards.py`): `cardId`, `name`,
`description`, `elementTypeCard`, `value`, `count`, `level`, `conditionUse` (Mana cần), `power`,
`green/blue/red/yellow/white/purple`, `damageMultiplier`, `skillType`, `manaCost`, `powerCost`,
`cooldownTurns`, các trường sao/đột phá. `CardUI` (TypeDefIndex 2845): `hasUsedThisMatch`,
`hasUsedThisTurn`, `lastTurnUsed`, `isActionPending`, `Button.interactable` (game tính từ `CanUseCard`),
các hàm `IsBuffCard`, `IsAttackCard`, `IsSkillCard`, `ValidateCardUsage`, `MarkAsUsed`, `RevertOptimisticUse`.
`Board.selectedCards`/`cardsInHand` là bộ thẻ của trận (tool đã đọc offset).

Thư viện thẻ do **server** cấp (`/api/library/cards` → `CardLibEntryDTO`: `refId, kind, name, description,
elementTypeCard, value, conditionUse, mana, power, dame`), nên reverse không có danh sách đầy đủ tên/giá trị.
Cách lấy đủ: đọc `CardData` của các thẻ trong trận (đã có sẵn tên + mô tả + số), xem §4 C1.

### 2.2. Nhóm thẻ trong client B19 (string literal `card_lib_view.*`)

hồi Mana, hồi Mana mỗi lượt, hồi Mana toàn đội, hồi máu, hồi máu theo %, hồi máu toàn đội, hồi Nộ,
hồi Nộ mỗi lượt, hồi Nộ toàn đội, hồi sinh tế bào, phản dame toàn phần, sát thương gốc, tấn công,
thẻ chiêu (skill), thẻ hỗ trợ, thẻ tự thân, triển khai lãnh địa.

Hằng số hiệu ứng/loại trong client: `HEAL`, `HEAL_PCT`, `HEAL_TEAM_PCT`, `HEAL_CELL`, `HEAL_CELL_PET`,
`HEAL_CONVERT`, `ABSORB_HEAL`, `MANA`, `MANA_REGEN`, `MANA_TEAM`, `MAX_MANA`, `MANA_BURN`, `POWER`,
`POWER_REGEN`, `POWER_TEAM`, `MAX_POWER`, `SHIELD`, `REFLECT`, `REFLECT_FULL`, `PIERCE_REFLECT`,
`CRIT_UP`, `LUCK_DOT_PCT`, `DOT_CONVERT`, `HEAL_BLOCK`, `BUFF_BLOCK`, `STUN`, `FREEZE`, `ENRAGE`,
`REVIVE_ALLY`, `ANGEL_REVIVE`, `NO_TURN`, `TURN_FULL`. Lý do server/UI từ chối: `CARD_NO_MANA`,
`CARD_NO_POWER`, `CARD_WRONG_TURN`, `CARD_BUFF_ALREADY_USED`, `CARD_DEAD_NO_ATTACK`, `CARD_NO_ALLY_TURN`,
`CARD_REVIVE_NEED_TARGET`, `CARD_REVIVE_BAD_TARGET`, `CARD_REVIVE_PVP`, `CARD_REVIVE_WHILE_DOWN`.
**Ánh xạ hằng số ↔ tên thẻ chưa kiểm** (UNKNOWN) cho tới khi đọc `elementTypeCard` của thẻ thật.

### 2.3. Mẫu user cung cấp (ảnh 02/12/2026)

| Thẻ | Mô tả | Chi phí / giới hạn |
|---|---|---|
| Hồi Sinh Tế Bào (+50%) | Hồi 50% máu tối đa | 1 lần mỗi trận, không tiêu số lượng, **không mất lượt**, giá trị 50 |
| Phản Dame Toàn Phần (100%) | Phản lại 100% sát thương nhận vào trong 2 lượt | 200 Mana, hồi chiêu 1 lượt, không mất lượt, không giới hạn số lần, giá trị 100 |
| Hồi Sinh Đồng Đội (50%) | Hồi sinh đồng đội (Coop) | cần chọn mục tiêu (`CARD_REVIVE_NEED_TARGET`) |

### 2.4. Tin server

`MATCH_CARD_USE_RES` (đã ghi qua `combat_outcome_evidence`, có các bước STAT_CHANGE/HEAL/…) cho biết
hiệu ứng thật của mỗi lần dùng thẻ. `MATCH_TURN_END.playersStateDelta.effects` có danh sách hiệu ứng
đang chạy (buff/debuff, lượt còn lại) — hiện mới ghi cấu trúc (P2), chưa giải mã. Log cũ của máy chỉ có
thẻ `ATTACK`, `ATTACK_LEGEND_` (HT7), `GALAXY_2`: **chưa có mẫu thẻ hỗ trợ nào**, cần live (§6).

## 3. Kiến trúc

```
CardData/CardUI (đã đọc) ─► C1 Catalog trận ─► C2 Mô tả hiệu ứng (gói model ký) ─► C4 Chính sách Suy luận
                                         ▲                                        │
MATCH_CARD_USE_RES / TURN_END.effects ───┴── C5 Lab học hiệu ứng thật ◄──── log ──┘
                                                   C3 Bấm thẻ qua đường CardUI có sẵn + ACK
```

- **Mô tả hiệu ứng (descriptor)** cho mỗi `elementTypeCard`: nhóm (HEAL_PCT, HEAL_CELL, MANA, MANA_REGEN,
  REFLECT_FULL, …), mục tiêu (bản thân/đội/boss), độ lớn (từ `value`: % hay số tuyệt đối), chi phí
  (`conditionUse`/`manaCost`/`powerCost`), hồi chiêu (`cooldownTurns`), số lần/trận, **có mất lượt hay
  không**, thời lượng hiệu ứng, nguồn chứng cứ (USER_DECLARED / EMPIRICAL_VALIDATED / UNKNOWN).
  Nằm trong gói model ký (U7) để thêm thẻ mới không cần sửa code; code chỉ chứa các nhóm đã kiểm.
- **Không mất lượt** (Hồi Sinh Tế Bào, Phản Dame): dùng như tiến hóa — bấm, đọc lại trạng thái, rồi vẫn đi
  nước trong cùng lượt. Thẻ mất lượt: là hành động của lượt, so sánh với swap/skill.

## 4. Các pha

| Pha | Nội dung | Kiểm |
|---|---|---|
| **C0** | User chốt các quyết định §8 | DECISIONS.md |
| **C1** | Catalog trận: mỗi trận ghi `combat_card_catalog` (tên, mô tả, `elementTypeCard`, value, condition, cooldown, count, cờ CardUI) từ dữ liệu đã đọc; không thêm vùng đọc mới nếu offset đã có | Test offline + 1 trận live có thẻ hỗ trợ |
| **C2** | Mô tả hiệu ứng: bảng descriptor + loader từ gói ký; thẻ chưa có descriptor → AI không dùng | Test schema, thẻ lạ, gói sai |
| **C3** | Hành động `USE_SUPPORT_CARD`: preflight (interactable, Mana, cooldown, used flags, đúng lượt, không pending), bấm bằng đường CardUI hiện có, ACK bằng MATCH_CARD_USE_RES hoặc trạng thái đổi; thẻ không mất lượt → đọc lại rồi đi tiếp; lỗi → BASIC tiếp tục | Test executor giả lập, live từng nhóm |
| **C4** | Chính sách Suy luận theo nhóm (§5), qua công tắc thử, Cơ bản không đổi | Test chính sách, parity tắt |
| **C5** | Lab: trích hiệu ứng thật từ MATCH_CARD_USE_RES (lượng hồi, phản, Mana…), tần suất, holdout → mục descriptor EMPIRICAL_VALIDATED, chủ sở hữu ký | Test lab, gói ký |
| **C6** | Nghiệm thu live: mỗi nhóm ≥ 3 lần dùng có ACK, không có lần bấm thẻ bị từ chối ngoài dự kiến; so sánh 5 trận có/không thẻ | Báo cáo |
| **C7** | Phát hành sau C6 | CI + ZIP |

## 5. Chính sách Suy luận theo nhóm (đề xuất, chờ user duyệt §8)

Nguyên tắc chung: chỉ dùng khi lợi ích tính được hoặc là phòng thủ có căn cứ; kill đã chứng nhận luôn ưu
tiên; không tiêu Mana làm mất một skill đã sẵn trừ khi thẻ cứu mạng; không xác suất tự chế.

- **Hồi máu theo % (HEAL_PCT) / Hồi Sinh Tế Bào (HEAL_CELL, 1 lần/trận):** dùng khi máu ≤ ngưỡng, hoặc khi đòn
  boss lượt tới có thể giết (Chưởng U5, Kiếm boss đã quan sát) mà hồi đủ đưa máu lên trên mức đó. HEAL_CELL
  giữ cho tình huống nguy hiểm nhất; không dùng khi máu còn cao (tránh lãng phí 1 lần/trận). Không mất lượt →
  dùng rồi vẫn đi nước.
- **Phản Dame Toàn Phần (REFLECT_FULL):** bật trước lượt boss có đòn lớn (Nộ boss ≥ 100 → FULL_POWER, Chưởng
  sẵn, skill boss sắp sẵn), để biến sát thương thành sát thương lên boss. Cân với Mana cần cho skill pet
  (vd G5/G17 cần 200): chỉ bật khi Mana còn đủ cho skill hoặc skill chưa sẵn trong 1–2 lượt.
- **Hồi Mana / Nộ / theo lượt / toàn đội:** dùng khi giúp bắn skill ngay lượt này hoặc lượt sau, không dùng khi
  sẽ tràn tối đa; thẻ "mỗi lượt" dùng sớm trong trận.
- **Khiên:** khi đòn boss lượt tới lớn hơn máu hiện có hoặc để giữ ngưỡng an toàn.
- **Buff (CRIT_UP, LUCK_DOT_PCT, DOT_CONVERT, HEAL_CONVERT):** dùng ngay trước skill/đòn lớn của ta.
- **Debuff boss (MANA_BURN, HEAL_BLOCK, BUFF_BLOCK, STUN/FREEZE):** MANA_BURN theo lớp chặn §4.3 (đẩy boss
  dưới ngưỡng skill/Chưởng); HEAL_BLOCK trước vùng boss hồi máu (S06); STUN/FREEZE trước lượt boss có thể giết.
- **Tấn công / sát thương gốc / thẻ chiêu:** giữ logic hiện có; Suy luận chỉ thêm kiểm kill đo được.
- **Hồi sinh đồng đội (REVIVE_ALLY):** chỉ Coop, cần chọn mục tiêu → để sau U13.

## 5b. Đã đọc thật (02/12/2026) và thẻ nhiệm vụ

Watcher (`tools/card_library_watcher.py`, chỉ đọc) lấy được `CardData` thật của các tài khoản user:
`ATTACK` (Tấn công, 150–160 Mana), `HEALTH` (Hồi 250/350/500/1000 HP), `MANA` (Hồi 100 Mana), `POWER`
(Hồi 50 Nộ), `HEAL_CELL` (Hồi Sinh Tế Bào), `REFLECT_FULL` (Phản Dame Toàn Phần), `DEATH_WARD` (Thẻ Tử Thần:
lần đầu máu về 0 thì còn 1 máu, 1 lần/trận, không mất lượt, có hạn 30 ngày), `DOMAIN_EXPANSION` (Triển Khai
Lãnh Địa). Danh sách: [card_catalog_observed_20261202.md](card_catalog_observed_20261202.md). Thư viện
(`CardLibEntryDTO`) chưa đọc được trong phiên này.

Chính sách bổ sung:
- **DEATH_WARD:** thụ động phòng chết; nếu cần bấm để kích hoạt thì bấm sớm khi có đe dọa chết người (1 lần/trận).
- **HEALTH/MANA/POWER số tuyệt đối:** dùng khi lượng hồi không tràn tối đa và giúp ngay (Mana/Nộ đủ skill lượt
  này; máu vượt mức đòn lượt tới). Ưu tiên thẻ có `count` lớn (không sợ hết) trước thẻ hiếm.

**C8 — Triển Khai Lãnh Địa (`DOMAIN_EXPANSION`, 300 Mana):** mở lãnh địa 10 lượt của ta, server đưa **3 nhiệm
vụ để chọn 1** (`DomainMissionPanel`, `domain.one_of_three`, `domain.pick_one`, tin `MATCH_DOMAIN_PICK`); hoàn
thành trong hạn thì boss nhận 300.000–2.000.000 sát thương theo độ khó. Cần:
1. **Bằng chứng:** ghi tin server có danh sách nhiệm vụ (loại, yêu cầu, độ khó, thưởng) và tin chọn
   (`MATCH_DOMAIN_PICK`) qua kênh dispatcher sẵn có; giải mã khóa `domain.m.<loại>`.
2. **Mô hình khả thi:** với mỗi nhiệm vụ, ước lượng có hoàn thành được trong số lượt còn lại không từ bàn hiện
   tại (viên mục tiêu đang có, nước tạo combo, tốc độ ăn quan sát trong run); không có xác suất tự chế — chỉ
   xếp hạng theo khoảng (chắc được / có thể / khó) và thưởng.
3. **Chọn:** ưu tiên nhiệm vụ "chắc được" có thưởng lớn nhất; nếu không có, nhiệm vụ "có thể" dễ nhất.
4. **Bấm chọn:** là thao tác giao diện mới (bấm 1 trong 3 dòng) → cần toạ độ có bằng chứng và user duyệt
   (D-C6). Trước khi có, AI **không dùng** thẻ này (user tự dùng).

## 6. Live cần có (khi tới C1/C6)

1. Một trận mỗi bộ thẻ hỗ trợ user có (đã chọn sẵn), chế độ Cơ bản, để C1 ghi `elementTypeCard` + mô tả thật
   (lấp ánh xạ §2.2) và MATCH_CARD_USE_RES khi user/tool dùng.
2. Sau C3–C4: mỗi nhóm thẻ ≥ 3 lần dùng có ACK ở chế độ Suy luận.

## 7. Recovery và lỗi phòng rỗng (bối cảnh user 02/12/2026)

- User thấy game giữ bộ thẻ khi thoát/vào lại phòng. Tool sẽ **đọc lại bộ thẻ mỗi trận** (C1), không dựa vào
  trạng thái trận trước.
- Lỗi "phòng rỗng" chưa tái hiện được: khi vào trận mà bộ thẻ trống hoặc khác catalog đã ghi ở trận trước,
  Suy luận **tắt dùng thẻ cho trận đó** (Cơ bản vẫn đánh), ghi sự kiện `card_deck_missing_or_changed` kèm số
  thẻ, phòng, lượt để lần sau phân tích. Không tự vào/ra phòng để "sửa" bộ thẻ.

## 8. Quyết định (user chốt 03/12/2026, chi tiết trong DECISIONS.md)

D-C1: 1 thẻ hỗ trợ mỗi lượt, không mất lượt (bơm Mana/Nộ rồi skill ngay). D-C2: hồi máu theo sức đánh boss hoặc < 35%, linh hoạt. D-C3: Phản Dame khi bàn nhiều Kiếm mà ta phải ăn Mana/Nộ, hoặc boss đủ Mana ra skill. D-C4: Cơ bản chưa dùng thẻ hỗ trợ. D-C5: thẻ ngoài Thư viện không dùng. D-C6: AI tự chọn nhiệm vụ; thiếu dữ liệu thì watcher riêng thu nhiều trận.

### Câu hỏi ban đầu

- **D-C1 Ngân sách Mana:** khi Mana không đủ cho cả skill pet và thẻ hỗ trợ (vd Phản Dame 200), ưu tiên skill
  pet (đề xuất) hay thẻ?
- **D-C2 Hồi Sinh Tế Bào:** ngưỡng dùng (đề xuất: máu ≤ 35% hoặc đòn lượt tới có thể giết)?
- **D-C3 Phản Dame:** chỉ bật khi đòn boss lượt tới lớn (đề xuất) hay bật mỗi khi hết hồi chiêu và đủ Mana?
- **D-C4 Cơ bản:** giữ chỉ nhận diện (đề xuất) hay cho Cơ bản dùng thẻ hồi máu theo ngưỡng đơn giản?
- **D-C5 Thẻ lạ:** không dùng tới khi có mô tả được duyệt (đề xuất) hay cho dùng theo mô tả chữ đọc được?
- **D-C6 Thẻ nhiệm vụ (Triển Khai Lãnh Địa):** cho AI bấm chọn 1 trong 3 nhiệm vụ trên bảng (thao tác giao diện mới)
  sau khi có bằng chứng toạ độ và log nhiệm vụ (đề xuất), hay để user tự dùng thẻ này?
