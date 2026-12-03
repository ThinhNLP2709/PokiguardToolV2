# PokiguardToolV2 Product and Gameplay Decisions

This is the canonical list of gameplay/product decisions defined or approved
by the user. Agents must not silently rewrite these rules.

Technical implementation and acceptance status are in
[CURRENT_STATE.md](CURRENT_STATE.md). Workspace/safety precedence begins with
[AGENTS.md](../AGENTS.md).

## Suy luận Opus — người dùng chốt 23/11/2026

Chỉ áp cho nhánh **Suy luận** theo [plan canonical](opus/opus-reasoning-upgrade-plan.md).
BASIC giữ nguyên và vẫn là mặc định. Đây là chỉ đạo sản phẩm, chưa là năng lực đã triển khai.

- **Trạng thái:** mỗi quyết định chỉ dùng trạng thái hiện tại và tri thức offline đã đóng băng;
  không nhớ diễn biến trong trận. Context BASIC sẵn có giữ hành vi cũ.
- **Hút:** giá trị chặn là chênh lệch khả năng boss đủ ngưỡng skill giữa có Hút và không Hút,
  gồm tự bơm, sàn 0, trần tài nguyên và viên boss ăn thêm. Hút có giới hạn và có thể ra Mana hoặc
  Nộ; khi boss đã nhiều Mana sau một lần skill, Hút ra Nộ vẫn có thể làm boss không đủ ra skill,
  nên boss đang trên ngưỡng **không** mặc định Hút vô ích. Thiếu dữ kiện → UNKNOWN; không tự gán
  xác suất. Luật Hút của BASIC (boss Mana>160 và Nộ>100) giữ nguyên.
- **Khiên boss và Hút (quan sát U2, user chốt ghi vào kiến thức chung 24/11/2026):** boss còn Khiên
  thì Hút không lấy được tài nguyên, trừ khi trong cùng nước boss đã bị đánh trước. Đây là kết quả
  quan sát trên 176 log (0 lần lấy được khi chưa bị đánh trước; 16/16 lần lấy được đều sau đòn vào
  boss), chưa phải công thức; lượng Khiên bị phá và thứ tự xử lý vẫn UNKNOWN. Xem
  [báo cáo U2](opus/reports/U2_report.md).
- **Kết liễu (S01):** mô hình chắc chắn kết liễu được thì kết liễu ngay, kể cả khi lối chơi đang
  cấm ăn Kiếm hoặc đang setup. "Chắc" nghĩa là biên dưới sát thương ≥ HP boss hiệu dụng; chưa có
  mô hình sát thương thì không kích hoạt.
- **Phòng thủ (S02):** máu ta quá thấp và sát thương boss cao thì ưu tiên phòng thủ, trừ khi kết
  liễu được trước. Sát thương boss ước lượng từ tri thức offline học qua nhiều trận và chỉ số hiện
  tại; dùng sát thương quan sát trong chính trận đó là ngoại lệ của luật không nhớ, chưa chốt.
- **Vùng hồi máu (S06):** khi có dữ liệu ngưỡng hồi của boss, tránh đánh lẻ đẩy boss vào vùng hồi
  nếu chưa đủ sát thương kết liễu.
- **Bảo toàn tài nguyên (S11):** lối chơi cần Mana/Nộ cho skill và boss có nước Hút thì ưu tiên
  phá nước Hút của boss; ta tự ăn Hút cũng là một cách phá. Chỉ bỏ khi có nước tốt hơn rõ ràng.
- **Khiên boss (S20):** chỉ tính sát thương bị Khiên hấp thụ khi dữ liệu cho thấy rõ.
- **Không dừng:** thiếu model hoặc không có nước an toàn → BASIC hoặc nước hợp lệ rủi ro thấp
  nhất; không tạo lý do dừng tool mới. Fail-closed sẵn có của state/BASIC giữ nguyên.
- **Model:** phát hành cùng bản tool, có chữ ký; owner duyệt trước khi phát hành; mỗi phiên pin
  một phiên bản; máy khách không tự học; runtime không import trainer.
- **Dữ liệu đóng góp:** người chơi tự xuất file .zip ẩn danh, có xác nhận đồng ý; upload tự động
  làm sau.
- **UI:** tab chính chọn Lối chơi và Cơ bản/Suy luận; tab AI chỉ chứa ngân sách, chẩn đoán,
  phiên bản model (chỉ đọc) và nút xuất dữ liệu.
- **Coop/Bú win:** mục tiêu đội, không đổi thành sống sót của riêng mình; nghiệm thu riêng.
- **Sau trận:** `POSTMATCH_UI_AMBIGUOUS` không là blocker của plan này; ảnh thua đã được EXE 1.3.7
  nhận đúng. Giữ nguyên cơ chế kiểm tra sau trận trong code.
- **Chưa chốt:** hoãn tiến hóa/giữ skill (D-U6), đọc bộ nhớ mới (D-U2), văn bản đồng ý gửi dữ
  liệu (D-U3), S02 dùng sát thương quan sát trong trận.

### Thẻ boss "Diệt Thế Ấn" (từ Đảo Cổ Đại) — người dùng cung cấp 04/12/2026

- Mọi boss từ Đảo Cổ Đại trở đi dùng chung thẻ **Diệt Thế Ấn**, kèm 1 thẻ **+100 Mana** và 1 thẻ **+50 Nộ**.
- Diệt Thế Ấn: ăn sạch mọi viên **Kiếm, Nộ, Hút** trên bàn; mỗi viên Kiếm gây **2x công** như khi ăn Kiếm
  thường; 35% gây **Đóng băng 1 lượt**; hồi chiêu 2 lượt; cần **200 Mana + 100 Nộ**; boss tung khi đủ điều kiện.
- Áp dụng (Suy luận Galaxy): khi boss đủ (hoặc có thể đủ nhờ thẻ +100/+50) để tung, chọn nước để lại ít Kiếm
  trên bàn nhất, tính sát thương này cho quyết định hồi máu và bật Phản Dame. 35% không dùng như xác suất.

### Boss bản đồ Chinh Phục tiến hóa — người dùng nhắc 04/12/2026

- Mọi boss trong bản đồ Chinh Phục: khi bị đánh còn **30–35% máu** thì tiến hóa, **hồi về 80% máu** và tăng
  sát thương nhẹ. Đây là kiến thức đã biết, không cần "đo ngưỡng" từng boss.
- Áp dụng: trước khi thấy boss tiến hóa, không có đòn nào được coi là kết liễu (G2 killshot, G4 kill-trigger,
  G5/G17 measured kill), và G2 không giữ skill chờ kết liễu.
- Chiến thuật trận (user 04/12): giành Mana và chặn boss ăn Mana/Hút để ra skill đầu trước boss; boss Hút sẽ
  lấy mất Nộ của ta.

### Thẻ bài trong trận — người dùng chốt 02/12/2026

- Suy luận được phép dùng các thẻ (hỗ trợ, hồi phục, tấn công, skill) **user đã chọn sẵn trước khi farm**, sau
  khi đã vào trận. Không mua, không đổi bộ thẻ, không thao tác thẻ ngoài trận. Plan:
  [card_reasoning_plan.md](opus/card_reasoning_plan.md). Các quyết định D-C1..D-C5 trong plan chờ user chốt.
- Bối cảnh recovery (user quan sát): game giữ bộ thẻ khi thoát/vào lại phòng; lỗi phòng rỗng chưa tái hiện được.
- **D-C1 (03/12/2026):** mỗi lượt được dùng **1 thẻ hỗ trợ** mà không mất lượt. Ví dụ thiếu Mana/Nộ thì dùng thẻ
  bơm cho đủ rồi bấm skill ngay trong lượt đó.
- **D-C2:** Hồi Sinh Tế Bào (và thẻ hồi máu) dùng khi máu thấp so với sức đánh của boss (vd skill boss có thể rút
  nửa cây máu) hoặc máu < 35%; ngưỡng linh hoạt theo tình huống.
- **D-C3:** Phản Dame bật khi bàn có nhiều Kiếm mà ta phải ăn Mana/Nộ để ra skill (không chặn được Kiếm cho boss),
  hoặc khi boss đủ Mana để ra skill gây sát thương.
- **D-C4:** Cơ bản tạm thời không dùng thẻ hỗ trợ; đang dạy Suy luận nhận diện thẻ mang theo, dùng thẻ hỗ trợ và ra
  skill phù hợp.
- **D-C5:** thẻ không có trong Thư viện (`card_library_b19_20261203.json`) hoặc chưa biết thì không dùng.
- **D-C6:** AI tự chọn nhiệm vụ của Triển Khai Lãnh Địa: đọc nhiệm vụ và chọn đúng; nếu chưa đủ dữ liệu thì làm
  watcher riêng chạy nhiều trận dùng thẻ đó để thu dữ liệu nhiệm vụ, rồi dạy thêm.

### G5 Galaxy Aquar và G17 Galaxy Hollyfrost Fox — người dùng chốt 01/12/2026

- **Tên gọi:** Galaxy Aquar = **G5** (thẻ `GALAXY_AQUAR`); Galaxy Hollyfrost Fox = **G17** (thẻ
  `GALAXY_FROSTFOX`; bản cũ tối đa G16). Cùng nhóm thẻ bấm như G1/G2/G3.
- **Thẻ (user cung cấp ảnh):** cả hai tốn 200 Mana + 150 Nộ, phá sạch mọi viên của hai loại trên bàn, mỗi viên
  một đòn; không còn viên nào của hai loại thì chưa dùng được thẻ. G5: Mana + Hút, đòn mạnh hơn khi Mana càng
  đầy (tối đa ×2), 3 ấn thì nổ 2% máu tối đa (boss tối đa 20 × công) và hồi 10% lượng đó, cứ 3 lượt có giáp
  2 lượt. G17: Máu + Hút, hồi 8% máu tối đa sau đòn; 12 viên Máu ăn bằng nước kéo mọc 1 đuôi (tối đa 9,
  +8% sát thương mỗi đuôi, từ 5 đuôi giảm 10% sát thương nhận); dùng thẻ khi đủ 9 đuôi thì đóng băng đối thủ
  1 lượt rồi đuôi về 0.
- **Cơ bản:** chỉ nhận thẻ và không bấm khi bàn không có viên mục tiêu.
- **Suy luận:** dưới 5 viên mỗi loại mục tiêu là ít, ≤ 3 là siêu ít. Khi skill đã sẵn mà bàn ít viên, được giữ
  skill (đi nước không phá viên mục tiêu, không ăn Kiếm, hoặc PASS) nhưng phải bảo đảm vẫn ra được skill ở các
  nước sau; quá giới hạn chờ thì bắn.

### Rà soát Suy luận — người dùng chốt 29/11/2026

- **D-U6 (giữ skill / hoãn tiến hóa): cho phép cả hai, chỉ trong Suy luận.** Giữ skill đã sẵn khi mô hình
  đo được cho thấy bắn sau tối đa vài lượt sẽ giết hoặc đánh mạnh hơn, và không có đe dọa chết người.
  Hoãn tiến hóa khi giết được boss ngay hoặc lượt sau mà không cần tiến hóa. BASIC giữ nguyên.
- **G4, tier combo:** không coi tier cao hơn luôn gây sát thương ≥ tier thấp hơn. Kill chỉ được chứng
  nhận bằng số đo của đúng tier đó.
- **Bản EXE (U8):** mở Suy luận lõi chung cho bản đóng gói bằng admission tự đo thời gian trong phiên (E4):
  đạt ngưỡng mới cho Suy luận chọn nước, không đạt thì dùng Cơ bản.
- **Thu tin server:** cho phép thu thêm `MATCH_BOSS_ACTION` / `MATCH_SKILL_CAST` / `MATCH_TURN_END` nếu chúng
  đi qua cùng kênh dispatcher đang đọc; không đọc thêm vùng nhớ. Nếu cần đọc thêm thì dừng và hỏi lại.
- **Thẻ Chưởng của boss (user khai báo, log khớp 7/7 lần):** tốn 160 Mana, đánh người chơi máu thấp nhất
  4 × công; đủ 100 Nộ thì ×1,3 và trừ 100 Nộ. Boss tung khi đủ điều kiện; là thẻ mặc định, không thêm vào
  cấu hình.
- **Kill đo được (S01) — cách hiểu khi cài đặt:** cận dưới là mẫu nhỏ nhất của cả run (không phải cửa sổ
  gần nhất); HP hiệu dụng = HP + Khiên boss (log ghi BLOCK trước DAMAGE); G4 cần ít nhất 2 mẫu của tier;
  kill chứng nhận được đi trước tiến hóa, bảo vệ và setup, xét mọi nước hợp lệ.
- **Rơi về chiến thuật riêng:** Galaxy/G4 khi lõi chung lỗi hoặc hồ sơ không dùng được thì vẫn chạy chiến
  thuật riêng từng pet (như khi không có hồ sơ), không rơi về Cơ bản. Lối chơi khác vẫn rơi về Cơ bản.

### D-U4c — G4 và Galaxy chạy trên lõi Suy luận chung (người dùng chốt 26/11/2026)

- G4 (`galaxy_shadow_sword`) và Galaxy G1–G3 chuyển sang lõi chung giống Mega, cho đồng nhất. Lõi chung
  của G4 dùng chính chiến thuật G4 (`plan_g4`, chế độ Suy luận) trên dữ kiện đóng băng, rồi lớp luật D-U1
  (K4) lọc; G1–G3 dùng mục tiêu `galaxy` của lõi chung với luật D-U1/D-U4.
- Mỗi lối chơi cần hiệu chuẩn riêng: 1 trận BASIC theo giao thức `COMMON_GALAXY_BASIC_SWAP_CONTROL_V1`.
  Profile ghi `play_style`; Galaxy/G4 chỉ dùng lõi chung khi có profile đúng lối chơi đó, không thì giữ cách
  chạy cũ (chiến thuật từng pet trong BASIC).
- G4 sau khi tiến hóa thành công chỉ bảo vệ theo ngưỡng máu như BASIC (K7).

### D-U3 — xuất dữ liệu đóng góp (người dùng chốt 26/11/2026)

- Người dùng là nhóm nhỏ của chủ tool: **xuất trực tiếp, không cần văn bản đồng ý**.
- Gói chỉ chứa log trận đấu (bàn cờ, nước đi, kết quả, bằng chứng server đã ghi). Tên tài khoản chỉ ở dạng
  hash một chiều; không có mật khẩu, IP hay dữ liệu cá nhân khác.
- Nơi nhận: một thư mục Google Drive do chủ tool tạo và chia sẻ riêng (có thể gắn link vào tool). Tool chỉ
  tạo file và mở thư mục/link; không tự tải lên, không lưu thông tin đăng nhập Drive trong tool.

### S02 — sát thương quan sát trong trận (người dùng chốt 26/11/2026)

Suy luận **được phép** dùng sát thương quan sát được trong chính trận đang đánh, lấy từ phản hồi server
đã ghi. Chỉ dùng trong trận đó; không suy ra công thức sát thương chung; trường thiếu vẫn là UNKNOWN.
Cấu hình cá nhân của người dùng giữ nguyên như hiện tại (không trả về 400/600).

### D-U4 — giai đoạn trước tiến hóa (người dùng chốt 26/11/2026)

Áp cho mọi lối chơi có cài Tiến hóa, trừ Demon (giữ checkpoint), khi chưa tiến hóa thành công và
Mana hiện tại còn thấp hơn Mana game yêu cầu để tiến hóa. Chỉ trong lõi Suy luận, sau công tắc chạy
thử; BASIC giữ nguyên. Sau khi tiến hóa thành công thì quay về luật D-U1.

- **Mục tiêu:** gom Mana để tiến hóa, từ viên Mana và Hút của boss.
- **Khiên:** giữ Mana của ta khỏi bị boss Hút; chỉ có ích khi ta có từ 100 Mana trở lên. Dưới 100
  Mana thì Khiên là nước vô nghĩa.
- **Thứ tự:** có nước ăn Mana thì ăn Mana trước. Không có thì Hút nếu boss có Mana > 0; Hút tốt hơn
  Khiên vô nghĩa, Kiếm, Máu và tốt hơn bỏ lượt. Boss đang có Khiên thì Hút coi là vô nghĩa, trừ khi
  trong cùng nước có đòn đánh trúng boss trước (quan sát U2).
- **Nộ:** chưa cần giữ Nộ, nên không áp K6 trong giai đoạn này. Không còn nước Mana, Khiên có ích hay
  Hút mà chỉ còn nước Kiếm thì ăn Kiếm để làm mới bàn thay vì bỏ lượt.
- **Mega Kết Ấn:** giữ Kiếm trong vùng ấn vì skill cần chúng; khi phải ăn Kiếm thì ăn Kiếm ngoài vùng
  ấn trước. Khi test Mega, điều kiện ra skill là 6 Kiếm trong vùng ấn, đếm theo luật điều kiện ra skill
  hiện có (cộng hệ số nhân).
- **K4** (không chừa Kiếm cho boss nhiều hơn BASIC) vẫn giữ trong giai đoạn này.

### D-U2 — thu dữ liệu v2 (người dùng chốt 24/11/2026)

- Cho chạy L0: tối đa 2 trận BASIC, một boss thường và một boss từ Đảo Cổ Đại trở đi.
- Không đọc thêm bộ nhớ game; chỉ dùng dữ liệu đang đọc sẵn.
- Đảo và level boss: log UI đã ghi sẵn `targetLevel`/`targetIsland` từ lần đọc ở sảnh, nên không sửa
  thêm file ghim; phân tích offline ghép theo log UI.
- Ghi quan sát Khiên boss và Hút vào kiến thức chung (mục trên).

### D-U1 — gate, KPI và ngân sách (người dùng chốt 24/11/2026)

Bằng chứng: [báo cáo U1](opus/reports/U1_report.md). Mọi thay đổi lõi Suy luận từ U4 phải chạy lại
corpus U1 và dữ liệu mới. Không đạt gate thì không đưa lên live, không bật cho lối chơi đó. BASIC
vẫn là mặc định; không tự nới gate. Các gate dưới đây bổ sung cho phần "settings là tham chiếu" của
5A.1 ở nhánh Suy luận Opus.

- **K1 Tái lập:** hai process, hai hash seed cho cùng digest.
- **K2 Tắt tính năng mới:** quyết định từng case trùng mốc U1 (digest `f35e6991…`).
- **K3 Replay:** chạy lại input thật cùng source ra đúng nước đã gửi.
- **K4 Kiếm chừa cho boss:** Demon, Chịu đấm ăn xôi và Bú win được phép chừa Kiếm cho boss để đạt
  mục tiêu lối chơi. Các lối chơi còn lại không được chừa; nếu mọi nước đều chừa thì chừa ít nhất có
  thể, và không chừa nhiều hơn BASIC trên cùng bàn. Ngoại lệ S01 (kết liễu chắc). Chừa Kiếm cho boss
  là việc khác với việc ta ăn Kiếm (K6).
- **K5 Hazard refill 1 ô:** số ca tăng so với BASIC không vượt mức U1, liệt kê từng ca.
- **K6 Không ăn Kiếm khi Nộ từ 100:** áp cho pet có skill cần Nộ (Galaxy G1/G2/G3, Mega
  Icarus/T-Rex). Lý do: ăn Kiếm khi Nộ ≥ 100 thì game trừ 100 Nộ cho đòn đánh (`FULL_POWER`, đã thấy
  trong log U1). Ngưỡng tính cả đúng 100 và cả Nộ chắc chắn ăn được trong cùng nước.
  - Ngoại lệ: Nộ đầy 250 và bất lợi. Bất lợi là mọi nước không ăn Kiếm đều để boss ăn được trên 6
    Kiếm hiệu dụng, hoặc máu ta đang dưới ngưỡng Tự bảo vệ đã bật. Nhánh "không ăn thì boss đánh
    chết" chỉ dùng khi đã có mô hình sát thương. Ăn xong còn 150 Nộ thì gom lại cho skill sau.
  - Dưới 250 Nộ, K6 đứng trên K4: chọn nước chừa ít Kiếm nhất trong các nước không ăn Kiếm.
  - S01 đứng trên K6. Nếu mọi nước hợp lệ đều phải ăn Kiếm thì PASS khi game cho phép, không thì đi
    nước ít hại nhất; không tạo lý do dừng tool mới.
  - Không áp cho Demon, G4, Đơn giản, Cẩn thận, Khủng long, Bú win. Chịu đấm ăn xôi giữ luật chặt
    hơn đã duyệt (không ăn Kiếm trước skill đầu ở mọi mức Nộ).
- **K7 G4 và bảo vệ theo cài đặt:**
  - G4 giữ schema riêng, không alias thành Galaxy hay Đơn giản. Replay `plan_g4` phải khớp nước đã
    gửi. Giữ tách ACK với terminal không ACK.
  - Suy luận chỉ được bảo vệ, và nhờ đó chọn mốc combo thấp hơn BASIC, khi cài đặt Tự bảo vệ cho
    phép.
  - Quy tắc bảo vệ này áp cho mọi lối chơi có cài đặt Tự bảo vệ. "Không" thì Suy luận không chọn nước
    vì mục đích bảo vệ, và S02 tắt. "Dưới 30%"/"dưới 10%" thì chỉ bảo vệ khi máu dưới đúng ngưỡng đó.
  - Ngoại lệ G4 (user chốt 24/11/2026): G4 được bảo vệ sớm, tức bảo vệ trước ngưỡng khi có cảnh
    báo boss, trong hai trường hợp:
    - Galaxy không tiến hóa (`main_pet=galaxy`, `evolution=none`).
    - Galaxy tiến hóa pet thường (`evolution=normal`) nhưng chưa tiến hóa thành công.
    - Sau khi tiến hóa thành công, G4 theo đúng quy tắc bảo vệ ở trên.
- **K8:** số ca "chịu chi phí mà không thấy lợi" không tăng so với U1; mỗi ca có ghi chú rà.
- **K9:** thời gian nằm trong envelope bên dưới; 0 kết quả dở do hết giờ hoặc hết node trên corpus.
- **Không phải gate** (chỉ báo cáo theo nhóm): tỷ lệ đổi nước, phân loại đánh đổi, chênh lệch viên,
  Mana/Nộ thu khi thiếu, Khiên còn, combo, độ phủ Suy luận. WIN và số lượt chỉ là KPI theo nhóm.
- **Envelope ngân sách:** giữ công thức deadline/reserve và gate read span 100 ms hiện có.
  - E1: mỗi lần `plan_common` offline trên host tham chiếu có p95 ≤ 500 ms, p99 ≤ 750 ms,
    max ≤ 1000 ms; giữ cap 18000 node.
  - E2: khi live, chờ worker p95 ≤ 1500 ms, max ≤ 3000 ms, 0 fallback do DEADLINE.
  - E3: `plan_g4` p99 ≤ 150 ms.
  - E4 (tự kiểm trong phiên cho bản đóng gói) để D-U8.
- Nhánh Suy luận không có độ trễ phản ứng và khoảng ngẫu nhiên giữa hai click: giữ nguyên, rà lại ở
  U8. Đo máy thứ hai không bắt buộc; khi chưa đo, U8 phải có bước tự kiểm trong phiên.

## Demon Farm: cơ chế chung cho 5 viên — người dùng chốt 01/11/2026

- Khiên, Máu, Mana, Hút và Nộ dùng cùng phép quét: ghép ngang phá các cột,
  ghép dọc phá các hàng; chỉ khác viên kích hoạt. Người dùng trả lời trực tiếp:
  “Cùng cơ chế quét, chỉ đổi viên kích hoạt”.
- Người dùng có **Demon Sagui ăn Máu**, chọn làm cấu hình kiểm tiếp theo ngoài
  Demon Aegis ăn Khiên. Chưa có ID runtime của Sagui trong phép thử mới.
- Đây là xác nhận cơ chế từ người dùng; không đổi thành chứng cứ reverse/native,
  công thức damage, thứ tự cộng Nộ trong cùng đợt hoặc nghiệm thu input timing.
  BASIC, flow farm, input và QTE vẫn giữ chuẩn hiện có.

## Khủng long: rule người dùng chốt ngày26/10/2026

- Người dùng tự vào trận Khủng long, rồi Start trong tool; không yêu cầu boss lobby.
- Mọi lượt chưa gửi nước mà không đủ thời gian phải chờ lượt sau, đọc lại bàn
  và tiếp tục. Không giới hạn ở lượt đầu, không tự Stop chỉ vì hết giờ hoặc vì
  đã có các nước đi/lượt bỏ qua trước đó. Không tạo input/PASS/ACK giả.
- Tiếp tục chơi trong đúng trận đã ghim. Khi có bằng chứng WIN đáng tin cậy của
  trận đó thì dừng ngay; không đợi unload scene, bảng thưởng, xác nhận hoặc lobby.
- Không áp hạn mức200thao tác hay timeout35giây chờ board riêng cho Khủng long.
  Stop của người dùng, kiểm tra phiên/process và input/ACK chưa rõ vẫn có hiệu lực.
- Không áp ngoại lệ này cho các lối chơi boss farm khác.

Implementation/verification: [Dinosaur rule26/10](dinosaur_rule_20261026.md).

## Product Goal

PokiguardToolV2 automates Pokiguard gameplay through:

- external, read-only game-state acquisition;
- the project's own deterministic simulator/solver/policy;
- normal foreground Windows UI input.

The product is not designed around editing game state or invoking hidden game
actions directly. CV remains available as fallback/audit capability, not the
primary production board source.

## Safety and Technical Boundaries

Allowed scope includes external process reading with the minimum read/query
rights required by the project.

The following are prohibited unless the user explicitly changes scope in a
future task:

- `WriteProcessMemory` or any other process-memory write;
- DLL injection, hooks, or remote-thread execution;
- game binary/data patching or file replacement;
- direct gameplay IL2CPP method calls;
- direct `RequestSwap`;
- direct `MatchService.SendMove`;
- direct use of the game's `enableAutoMove` behavior;
- packet/network manipulation, replay, repair, or sequence forging;
- HP, damage, reward, or other game-state modification;
- anti-cheat bypass.

Gameplay input is normal Windows user input only. `PokiguardAuto` is reference
only, and `pc` is strictly read only, as defined in `AGENTS.md`.

## Phase 5A.1 REASONING product contract (user direction 2026-10-09)

**Technical status 31/10/2026:** [Phase5 closeout](phase5/FINAL_REPORT.md)
completes the declared R1 roadmap; product requirements below are preserved.
Guarded source pilots and an exact Demon/Shield lab package now exist. Ordinary
UI REASONING remains disabled, BASIC stays default, and efficacy is INCONCLUSIVE.
The v1.2.4/spec-only statements below describe that historical baseline.
The user's later decision-budget clarification permits bounded waiting within
the existing decision step, without extra game reads/captures; see
[EXECUTION_CONTRACT section3](phase5/EXECUTION_CONTRACT.md#3-flow-không-đổi).

REASONING is now defined as product/spec intent. It remains **unimplemented**
in the v1.2.4 runtime. This documentation step does not enable the existing
placeholder or implement its future fallback.

REASONING supplements the selected PlayStyle: retain its objective and BASIC
baseline while comparing actions using the current situation, supported boss
reply analysis and explicitly labelled uncertainty. Tactical settings are
references, not universal action locks. Setup/fire thresholds, Sword retention,
resource priorities and tactical HP/emergency order may be reconsidered with
evidence. The override must explain why it serves the profile, and must not
rewrite operator preferences or silently select another PlayStyle/loadout.

Actual action legality, runtime costs/cooldowns/actionability, exact skill/card
source, authoritative turn/PASS restrictions, state freshness/ownership,
input authority, deadlines and execution/transition contracts remain hard.
The configured Evolution/loadout intent and accepted shared Evolution path are
preserved. An unmet seal target must not alone force Mega Icarus to keep setup
when another legal action has better supported protection value. A survival
proxy is not proof of lethal damage, and local survival is not a universal
objective for Coop Bú win.

Keep v1.2.4 BASIC decisions/hotfixes and operational flow unchanged: memory
read/poll/capture order, provider ownership, lifecycle/navigation, action/QTE/
click-only executors, input mode/leases, ACK/retries, accounting and Stop.
The planner consumes immutable state already supplied by this flow, with no
provider/process/capture/input authority or extra reread/wait loop.

For future integration, prepare the BASIC incumbent before using a proposal.
Planner/worker/logging failure or timeout falls back to that baseline only
before dispatch and only while valid under the existing preflight. Invalid
state retains the existing fail-closed gate. Once physical input is sent,
pending/ACK/recovery ownership remains unchanged; no replacement BASIC input.
AI errors must not create a PASS, idle reset or technical game recovery.

Diagnostics must be bounded and must not block action/Stop. A separate sink is
preferred only after proving that it does not slow action compared with shared
events; otherwise use the common event namespace with filtering/export.
BASIC stays the default. REASONING acceptance is scoped opt-in, not automatic
promotion of existing users. Coop Bú win still requires its own baseline live
evidence. No global-optimum or no-loss guarantee is implied.

Technical contract: [REASONING policy](reasoning_gameplay_policy.md) and
[5A.1](phase5/specs/5a1_baseline_reasoning_contract.md).
Implementation/acceptance pointer: [Phase 5 STATUS](phase5/STATUS.md).
The BASIC tactical rules below keep their accepted semantics; this section
defines the separate future REASONING decision branch.

## Phase 5A.2 adaptive resource and opponent planning (2026-10-09)

The user's Demon Farm example defines a general REASONING requirement across
PlayStyles. Tactical counts are references. For the user's account/context,
three physical Swords can be sufficient with enough Rage despite a personal
setting of four; the joint example is three Swords plus five plain Rage gems.
Plain Rage=20 points and Mana=30 points are user-provided calibration inputs,
with units/scope/provenance. They do not change BASIC defaults or prove a
universal damage formula, multiplier rule or same-burst effect ordering.

Evaluate our root action, the boss reply and our accessible continuation.
Creating a Shield match is not retained setup if the boss consumes it. The
nominal boss model is Sword-first/max-Sword, with all maximum ties retained;
secondary priorities and refill/effect coverage remain explicit uncertainties.
Sword bait may preserve Shield, but boss threat and adverse alternatives must
be considered. Do not convert the example into a rigid three-plus-five rule.

Specification: [5A.2 features/utility](phase5/specs/5a2_features_utility_and_profiles.md)
and [scenario matrix](phase5/specs/5a2_scenario_matrix.md). Utility constants are
PROPOSED; no runtime implementation or acceptance is implied. The Phase5A.1
flow, hard gates, valid BASIC fallback and default remain unchanged.

## Phase 3C.1 BASIC Pet Skill policy (approved scope 2026-09-12)

The first runnable backend profile is exactly
`LEGENDARY / NONE / PET_SKILL / BASIC`. It requires one unambiguous current
main-pet skill capability and the supported Huyền Thoại 7 automatic-dot QTE
family. Other skill families, evolution-target skill sources and multiple
skill sources remain fail-closed.

For this profile:

- EVOLVE is prohibited for the whole match;
- the ordinary Attack card is neither prepared before entry nor proposed as a
  fallback, including at low boss HP;
- when current runtime Mana/Rage requirements and CardUI actionability are
  ready, policy proposes the distinct `PET_SKILL` action;
- when requirements are missing, Sword remains the highest board objective;
  otherwise the resource branch considers only safe deterministic gains toward
  current missing Mana/Rage;
- a candidate completing a missing requirement ranks before partial normalized
  readiness progress; resources already sufficient and UNKNOWN refill receive
  no readiness credit;
- existing Health, Drain, Shield, PASS and mandatory-action behavior remains in
  its accepted order after the resource branch.

The Huyền Thoại 7 fixture is 200 Mana / 200 Rage and Huyền Thoại 2 is
200 Mana / 150 Rage. These are card fixtures, not rarity rules. Readiness always
uses the current `PetSkillCapability.effective_*` values. Gross cost is not
inferred from the net post-skill balance because skill destruction/cascades can
refill resources.

The currently proven Huyền Thoại 7 action consumes its source local turn.
After any physical Pet Skill input, FarmRunner closes that source turn and may
not send SWAP, CAST, PASS or another Pet Skill there. It waits for an
authoritative boss turn, terminal state or fresh later local turn. Zero-input
preflight failure may release the input permit but must reread state before a
new decision. After-input uncertainty never falls back or blindly retries.
Server-owned PASS/idle state is reread later and is never reset locally.

Phase 3C.2 exposes this exact profile through normal Desktop Start/Resume using
the same immutable controller, FarmRunner policy and PetSkillAction ownership.
Unsupported and ambiguous Pet Skill profiles remain gated.

## Phase 3C.3 `Chịu đấm ăn xôi` Pet-Skill rush (approved scope 2026-09-16)

`Chịu đấm ăn xôi` is an optional PlayStyle with stable serialized identity
`skill_rush`. It is not the default. Its initial FarmRunner scope is exactly
`LEGENDARY / NONE / PET_SKILL / BASIC` with the already accepted Huyền Thoại 7
automatic-board-effect family. Other loadouts, skill families and ambiguous
multi-skill sources remain blocked.

For this PlayStyle only:

- the policy derives four stages from the current authoritative state:
  `EARLY_BOSS_PREP`, `RESOURCE_AND_BOARD_SETUP`, `PET_SKILL`, and
  `POST_SKILL_FINISHER`;
- one ordinary early 3-Sword clear is normally sufficient boss preparation.
  `boss_hp / boss_max_hp < 0.50` completes HP preparation. About 35% is a lower
  preparation safety margin, not a target, and the approximately 30% evolution
  danger is gameplay knowledge rather than an exact reverse-proven boundary;
- when a resource is missing, current missing Mana/Rage remains primary. Known
  gains are clamped to the current deficits, a completed requirement ranks
  before partial normalized progress, and a resource already sufficient
  receives zero readiness credit. Effective requirements come only from the
  current `PetSkillCapability`;
- UNKNOWN refill receives zero favorable credit;
- count only authoritative known `GemType.SWORD` cells. The accepted
  high-Sword-density condition is `known_sword_count > 10`, meaning at least 11
  known Sword. A ready/actionable skill fires when boss HP is below 50% or that
  density condition is true; if the boss is already at or below approximately
  30%, fire as soon as resources are ready;
- after HP preparation, preserve known Sword for HT7 and prefer deterministic
  turnover of known non-Sword cells in zero/low-Sword rows or columns. Once
  resources are ready, first restrict setup to direct clears whose known
  non-Sword cells are at Manhattan distance at least 2 from every known Sword;
  this avoids clearing directly beside the prepared Sword region. These are
  soft setup preferences. If no such legal clear exists, `SETUP_BLOCKED`
  records that fact but does not authorize Pet Skill. Policy progressively
  considers a useful ordinary 3-Sword HP-preparation move, distance-one setup,
  minimum Sword consumption, then deterministic board turnover before reading
  a fresh state. This assigns no predicted Sword-spawn credit;
- direct and indirect boss Sword replies are recorded as strategic risk rather
  than hard rejections. This relaxation does not apply to other PlayStyles;
- EVOLVE remains prohibited. Ordinary Attack is prohibited before the first
  successful current-match Pet Skill and outside the narrow low-HP finisher;
- after a current-match `SUCCESS_PERFECT`, close the source turn and reread
  fresh authoritative boss HP. On a later local turn, boss HP `< 30,000` or
  ratio `< 20%` enables ordinary Attack or Sword as a finisher. If the boss is
  above both thresholds, normal setup resumes and a second Pet Skill remains
  possible;
- successful-skill history is owned by the exact `CombatSessionKey`, is not
  serialized to checkpoints, and cannot unlock the next match;
- lifecycle, timer, foreground, stale/duplicate-input, source-turn, PASS and
  QTE safety contracts remain unchanged.

The current board simulator has no authoritative damage-to-HP model that can
prove an immediate lethal reply. Candidate telemetry therefore records
`UNKNOWN_NO_LETHALITY_MODEL`; it does not claim that a risky move is non-lethal.
Existing SIMPLE and CAREFUL policies retain their Sword-first and Sword-safe
semantics unchanged.

### Phase 3D.1-R1 Sword-only clarification (historical, approved 2026-09-17)

Before the first successful current-match Pet Skill, `skill_rush` has only two
objectives: obtain the current runtime Mana/Rage requirements and preserve/setup
the current board until known Sword is strictly greater than the user setting.
Normal Pet Skill authorization is exactly resources ready **and**
`known_sword_count > skill_rush_sword_threshold`, plus the existing technical
gates. The setting is shown as `Số lượng kiếm cần để ra skill`, accepts ASCII
decimal digits, has range `0..63`, defaults/migrates to `10`, persists through
Preferences/checkpoint, and is immutable for an active FarmRun.

Boss HP is not a normal first-skill condition or shortcut. Active policy has no
HP-preparation, very-low-HP first-skill reason, or strategic pre-first-skill
Sword attack. `SETUP_BLOCKED` is diagnostic setup state only and may relax soft
spacing/shape preferences toward a legal non-Sword turnover. If any legal
non-Sword action exists, it is chosen over intentional Sword consumption.
Sword may be consumed only when every legal action consumes Sword, with the
explicit reason `FORCED_PRE_SKILL_SWORD_CONSUMPTION`; it never authorizes the
skill. UNKNOWN contributes zero Sword and no predicted refill credit.

The exact historical `69,276 / 84,180` boss HP and four-Sword state chooses its
legal relaxed non-Sword SWAP. After a successful current-match skill, the
accepted later-turn finisher at boss HP `<30,000` or ratio `<20%` remains. A
second Pet Skill uses the same strict configured Sword threshold. Lifecycle,
actionability, timer, source-turn, input, QTE, dead-board and mandatory-action
gates remain unchanged.

### Phase 3D.1-R1 generic fire condition (approved 2026-09-19)

The current UI and immutable config use `Điều kiện ra skill`, machine enum
`PetSkillFireCondition`, `pet_skill_fire_condition`, and optional
`pet_skill_fire_value`. The exact display choices are `Đủ mana skill`, `Kiếm
đủ`, `Mana Đủ`, `Nộ đủ`, `Hút đủ`, and `Khiên đủ`. Display strings are never
machine identities.

`Đủ mana skill` uses authoritative current Pet Skill resource readiness and no
numeric value. The other choices count current known `SWORD`, `MANA`, `RAGE`,
`DRAIN`, or `SHIELD` cells on the accepted board and use one common inclusive
comparison: `known_count >= configured_value`. UNKNOWN contributes zero. The
label `Kiếm đủ / 10` therefore fires at exactly ten known Sword.
Regardless of condition, actual runtime skill costs and all normal actionability
and safety gates remain mandatory. The setting changes fire timing only; it
does not create a different move-scoring strategy per GemType.

Default is `Kiếm đủ / 10`. Old `skill_rush_sword_threshold = N` migrates to
`sword_count / N`; older configs migrate to `sword_count / 10`. Count values
accept ASCII digits in `0..63`. Preferences, checkpoint/resume and active-run
immutability preserve the pair; `skill_cost_ready` stores no active number.

If no Sword-safe move exists during resource collection or board setup, rank
the complete legal move set by deterministic boss Sword-reply risk. Do not
exclude a move merely because it consumes known Sword ourselves. If that move
best removes the boss opportunity, select it and record
`FORCED_PRE_SKILL_SWORD_CONSUMPTION`; otherwise record `MANDATORY_FALLBACK`.

The condition row, Audition and its help appear only for `PET_SKILL`; hidden
values have zero effect for `DEFAULT_ATTACK`. This revision does not change the
R1 prohibition on boss-HP first-skill shortcuts, `SETUP_BLOCKED` skill fire or
pre-skill strategic Sword damage. The post-skill finisher and second-skill
behavior remain, with a later normal skill using the selected generic condition.

### Skill Rush Sword-safety correction (approved 2026-09-19)

The stopped Mode B run `26fbc39c62ca469e89c779ee5d2e7f2b` proved that the
older strategic-risk relaxation was wrong. On turns 13 and 15 the selected
distance-two setup left respectively three and two deterministic boss Sword
replies. The following rules supersede the conflicting historical statements
above:

- `SwordRisk.safe` is a hard candidate boundary for both Mana/Rage progress and
  board setup whenever at least one safe action exists. Manhattan distance two
  is a setup preference inside the safe pool; it is never safety proof by
  itself.
- Missing Mana/Rage progress is the first objective inside that safe pool. If
  neither missing resource has safe progress, prefer safe Drain, then safe
  Shield, then deterministic safe turnover. Drain is retained because it can
  remove opponent Mana/Rage and must not be left as free value for the boss;
  Shield preserves the player's resources.
- If no safe non-Sword action exists but a safe Sword-consuming action does,
  consume the minimum Sword ourselves and record
  `FORCED_PRE_SKILL_SWORD_CONSUMPTION`. This is preferable to handing a proven
  Sword reply to the boss and never authorizes Pet Skill.
- A move with a direct, indirect or UNKNOWN Sword reply may be selected only
  when no Sword-safe action exists. The fallback minimizes proven reply value
  and count, then recomputes from fresh authoritative state.

### Skill Rush tactical-Rage Sword lock (approved 2026-09-21)

FarmRun `e4dbca0f44ea46cca5afac3984766dda` supersedes the preceding forced-Sword
fallback whenever current Rage is at least 100. The inclusive fire comparison
was correct: the skill fired on the first state that had both runtime resources
and exactly ten known Sword. The delay came from two earlier moves that consumed
known Sword while the board was being prepared.

Before the first successful Pet Skill, current Rage `>= 100` imposes an absolute
`known_sword_consumed == 0` filter in both resource collection and board setup.
The current-board fire condition remains mandatory, so having resources ready
does not permit a premature skill and having enough board gems does not bypass
missing Mana/Rage.

Selection order is safe missing Mana/Rage progress, safe Drain, safe Shield,
then safe non-Sword turnover. If no safe non-Sword action exists, use PASS only
when the authoritative game-owned idle state allows it. When PASS is forbidden
after the allowed budget, select the lowest-risk non-Sword move inside the same
resource order; this is the narrow mandatory-turn relaxation of Sword-reply
safety. If every legal move consumes known Sword, fail closed with
`SKILL_RUSH_ONLY_SWORD_MOVES` rather than destroy the prepared threshold.

This keeps the shared SIMPLE invariant whenever a non-Sword SWAP can satisfy
it: a normal selected move may not leave a known direct, indirect or disallowed
UNKNOWN Sword completion for the boss. If no such SWAP exists, an allowed PASS
preserves our Sword/Rage but does not claim to remove the unavoidable board
conflict. Only the game-required consuming action after the PASS budget is
exhausted may relax that reply rule, and it still may not consume our known
Sword. Below 100 Rage, the prior minimum-Sword forced fallback remains
available.

### Canonical three-stage Skill Rush strategy (approved 2026-09-21)

This decision supersedes the tactical-Rage Sword lock and every earlier
pre-skill forced-Sword fallback. `Chịu đấm ăn xôi` is a farm strategy whose
goal is to acquire the live Pet Skill costs, preserve/setup the configured
board gems and end the match with a Perfect skill before boss evolution.

Before the first successful skill, known Sword consumption is forbidden at
every Rage value. Resource collection ranks safe missing Mana/Rage, safe Drain,
safe Shield and safe non-Sword turnover. If no safe move exists and player HP
is above 30%, the policy accepts the lowest-risk non-Sword resource move before
PASS. At or below 30% HP, or with unknown HP, it prefers non-Sword Shield then
Health. PASS is last, remains game-authoritative and cannot occur three times
consecutively. A mandatory consuming turn still cannot consume known Sword.

`skill_cost_ready` skips board setup. A gem-count condition uses inclusive
`known_count >= configured_value` and setup preserves both Sword and the
selected condition GemType. Safe clears at Manhattan distance at least two
from known Sword are preferred only after direct, indirect and UNKNOWN boss
Sword-reply safety. No safe preserving setup uses an allowed PASS; a mandatory
turn uses the lowest-risk preserving non-Sword move. If every legal move
consumes Sword or the selected setup gem, policy fails closed.

Setup safety also treats an UNKNOWN refill that could immediately complete a
known Sword pair as a preservation hazard. This is a soft setup preference,
not a global ban: collect Drain/Shield and break remaining Sword opportunities
when a hazard-free preserving action exists; otherwise use an allowed PASS. If
PASS is prohibited, take the lowest-risk preserving non-Sword action even when
the refill hazard cannot be eliminated.

Normal skill authorization requires current runtime resources, the selected
fire condition and every existing actionability/session/QTE gate. After a
current-match `SUCCESS_PERFECT`, boss HP ratio `> 30%` restarts the same
resource/setup cycle for a second skill. Ratio `<= 30%` enables a later-turn
finisher: affordable ordinary Attack first, otherwise Sword. Mega remains a
future profile until its runtime capability is verified; the proven active
profile remains `LEGENDARY / NONE / PET_SKILL / BASIC` with Audition V3.

### Multiplier-weighted generic fire value (approved 2026-09-21)

Every board-gem fire condition uses the sum of proven cell multipliers, not the
number of physical cells. On current b5, a known x1 through x7 cell contributes
its exact multiplier value. UNKNOWN
contributes zero. `Kiếm đủ / 10` therefore accepts 9 Sword cells worth 12 and
must fire immediately when runtime resources and all actionability gates are
also ready. This rule applies equally to Mana, Nộ, Hút and Khiên conditions.

Telemetry records physical cell count and effective value separately. The
configuration range is `0..448`, matching the maximum 64 known cells at x7.
FarmRun `03ceea93d6254ed1a4f4dac54562e85a` is the canonical regression: turn
15 had 9 Sword cells worth 12, but the old physical count selected Shield and
spent one extra energy before firing at turn 17.

### Healthy resource collection precedes protection (approved 2026-09-21)

FarmRun `420227ce72734e28a0fa4a89e0827f7f` showed that the safe-pool ordering
could choose Shield while Mana was still missing, despite the player having
more than 30% HP and a Sword-preserving Mana move being available. This did not
match the farm strategy's first stage and supersedes only the resource-order
part of the canonical three-stage decision above.

During resource collection, safe missing Mana/Rage progress remains best. If
none is safe and player HP is known above 30%, any Sword-preserving move that
advances the missing runtime resource ranks before Drain, Shield and turnover,
even when it may leave a Sword reply for the boss. The move must still satisfy
`known_sword_consumed == 0`. At or below 30% HP, or when HP is unknown, the
survival/protection ordering remains in force. The hard Sword-safe boundary for
count-based board setup is unchanged.

### Phase 3D.2 reliability acceptance (validated 2026-09-22)

Phase 3D.2 changes no gameplay policy. The canonical production soak remains
Starburst `1289`, `skill_rush / BASIC / LEGENDARY / NONE / PET_SKILL`,
`sword_count / 10` with multiplier-weighted inclusive `>= 10`, Audition V3 and
Two Click.

FarmRun `cdc37e234ec54b8f9c54bc718b92c636` is the accepted long-run evidence:
25/25 authoritative WIN in 25 attempts, 180/180 SWAP ACK, 25/25 runtime
PERFECT Pet Skills and 25/25 immediate first-skill kills. PASS, EVOLVE,
pre-skill Attack, intentional/forced pre-skill Sword consumption, stale
QTE/card use and every critical input-safety violation were zero. The run
stopped exactly at target with no attempt 26.

Server timing echo and natural technical recovery were `NOT_OBSERVED`; this
does not replace the authoritative runtime PERFECT evidence or deterministic
recovery tests. The empty-room/general-hub re-entry route also did not occur,
so Phase 3D.2 does not claim live coverage for that separate repair.

## Phase 2 b2 compatibility repair (user correction 2026-09-11)

Default settings with a normal pet, normal-pet Evolution and the default Attack
card remain Phase 2 scope. Phase 3 gameplay is not being accepted or closed by
this repair. The work remains uncommitted and awaits the user's live test.

For Pokiguard 1.7.4-b2:

- Evolution eligibility uses the current positive runtime Fusion cost; current
  live evidence is **120 Mana**. The tool must not retain the older 160 value.
- PASS remains a last resort after exhaustive safe-move evaluation. A broad
  collapse/support overlap may rank a move as more dangerous, but it cannot
  veto a candidate after exact direct, indirect and UNKNOWN Sword checks prove
  zero Sword reply.
- Missing the board snapshot for a newer ACK is a technical capture gap, not a
  policy PASS. Recovery may be bounded per exact `(match, turn, ACK)` and may
  not forge, replay or modify network state. Once combat has started it may
  never escalate to a full managed-heap scan: the callback tap is primary and
  the fallback is one rotating, lobby-learned window capped at 64 MiB.
- For b2 callbacks, the primary typed board is the exact
  `ChatMessageDTO.preBoard` prepared by the game before dispatcher enqueue.
  Its event, MatchId and sequence must remain bound to the same immutable raw
  callback and exact game ACK; this does not relax currentness or stability.
- Board capture and card discovery are separate work. A board ACK gap must not
  trigger CardUI/FusionCardUI discovery. Reuse the lobby card expectation and
  cached validated owners; defer optional live card discovery until after the
  opening action (the following boss turn / turn 2 boundary).
- The new game-owned turn announcement delay must come from the verified
  `TurnAnnouncer` runtime blocker. The tool must not guess a sleep duration.
- Three consecutive idle turns remain forbidden. At authoritative idle 2/3,
  the next consuming action must be SWAP or CAST under the existing Phase 2
  policy.

## B3 manual-consumable test exclusion (user correction 2026-09-10)

The tool must not use functional consumables to inject Mana or Rage. B3
attempt 11 overlapped the operator's accidental manual Mana-card use; the user
explicitly excludes this out-of-protocol sample from acceptance scoring. Keep
its raw `CARD_CLICK_SENT_QTE_UNCONFIRMED` log, but label the test
`EXCLUDED_OPERATOR_INTERFERENCE`: neither PASS nor FAIL, and no reset of the
six-Perfect streak from attempts 5-10. This specific exclusion does not excuse
ordinary automation failures or authorize automatic consumable use. No code or
timing changes were requested. Subsequent tests use normally accumulated
resources and the existing one-shot skill authority.

## Pet Skill QTE Completion Contract (final correction 2026-09-09, v1.0.41)

For the external automation boundary, `MATCH_SKILL_USE_RES` is **not** a
mandatory success acknowledgement. The game still consumes its own server
response internally to apply authoritative combat state/effects, but the tool
must not fail a visibly completed current action merely because that short-lived
callback was not captured from RAM.

The accepted automation chain is:

1. bind the current server-issued QTE challenge and exact action/session;
2. send every direction closed-loop and require runtime progression to `7/7`;
3. send exactly one Space inside the current runtime Perfect interval;
4. require the same current CardUI generation to report runtime `PERFECT`;
5. immediately finish the action as `SUCCESS_PERFECT` with reason
   `CURRENT_GENERATION_RUNTIME_PERFECT`; send no more input for that action.

The tool does not wait for or collect the post-Space callback, resource delta,
board cascade, terminal result, or later settled board to accept this primitive.
The v1.0.40 requirement to wait for a fresh post-skill GameState was an incomplete
implementation of the user's correction and is superseded. A later callback
cannot reopen or revoke an already completed QTE action.

This completion does not declare the board playable. A future gameplay
integration must acquire its normal fresh, stable, ready, non-cascading,
actionable GameState before its next board/card action. GameState failure may
delay or recover that future gameplay operation; it must not relabel the
completed QTE as failed. Phase 3B.3 remains a one-action harness without
BASIC/FarmRunner integration.

Response decoders remain available for read-only diagnostics, but the production
one-shot starts no dispatcher tap or response heap scan. If a caller already
supplies an exactly correlated explicit reject before runtime completion, the
unfinished action still fails closed. Stale responses never reject a new action.

This decision supersedes the Phase 3B.3 prompt/report wording that required
external callback correlation or post-effect GameState for action success. It
does not remove the mandatory server challenge before input and does not
authorize direct server/game calls.

## Gameplay Configuration

The exact user-facing dimensions are:

```text
PlayStyle:
- SIMPLE
- CAREFUL

Pet của tôi / MainPetType:
- NORMAL (Pet thường)
- LEGENDARY (Huyền thoại)
- MEGA (Mega; visible but disabled)

Tiến hóa / EvolutionTarget:
- NONE (Không tiến hóa)
- NORMAL (Tiến hóa pet thường)
- LEGENDARY (Tiến hóa pet huyền thoại)
- MEGA (Tiến hóa pet Mega; visible but disabled)

Thẻ sát thương / DamageCardMode:
- DEFAULT_ATTACK (Thẻ chưởng mặc định)
- PET_SKILL (Thẻ skill của pet; current compatibility value for a profile with
  exactly one unambiguous skill source)

Intelligence:
- BASIC
- REASONING
```

The default is `NORMAL / NORMAL / DEFAULT_ATTACK`. `ManaPriority` is no longer
a product or Desktop setting. Every supported single-source profile uses the
same FarmRunner policy boundary. A Legendary main pet permits only `NONE` or
`NORMAL`; a normal main pet permits `NONE`, `NORMAL`, or `LEGENDARY`.

`LEGENDARY / NONE / PET_SKILL`, `LEGENDARY / NORMAL / PET_SKILL`, and
`NORMAL / LEGENDARY / PET_SKILL` reach the normal Desktop/FarmRunner Pet Skill
policy without translating it to ordinary Attack. The last profile begins with
no skill CardUI; it evolves first and discovers the evolution-target source on
the mandatory fresh read. `LEGENDARY / LEGENDARY` exposes two sources and is
invalid; no implementation may choose one implicitly.

User clarification on 2026-09-14 supersedes the assumption that the final
Damage selector will always contain only two choices. When a future supported
loadout can expose both skill cards, **Thẻ sát thương** must distinguish the
main-pet skill card from the evolution-pet skill card in that same field. Do
not add a separate source field and do not reduce both cards to one ambiguous
`PET_SKILL` option. Exact source-specific modes and labels belong to the phase
that adds the two-source profile. Phase 3C.2 remains limited to the unique
main-pet source `LEGENDARY / NONE`; multi-source gameplay stays blocked.

These fields describe operator intent. They do not equip a pet, choose an
inventory item, navigate the Pet UI, prove current resources, or replace the
runtime `PetSkillCapability` that validates the current CardUI and QTE.

`BASIC` is defined and implemented. REASONING product intent is defined by
Phase 5A.1 above and [REASONING policy](reasoning_gameplay_policy.md); runtime
implementation and acceptance remain pending. Do not invent features/effects
outside that contract or treat documentation as implemented capability.

## Gem Definitions

- `SWORD` — damage/offensive gem and highest gameplay objective.
- `MANA` — mana resource used by Evolution and card actions.
- `RAGE` — Rage/Power resource with a tactical breakpoint and hard maximum.
- `SHIELD` — defensive Shield resource.
- `HEALTH` — HP recovery resource; keep the canonical name `HEALTH`, not
  `HEAL`.
- `DRAIN` — opponent-resource drain objective governed by the boss-resource
  rules below.

Each cell also carries its gameplay multiplier: `x1`, `x2`, `x3`, or `x4`.
Multiplier follows the gem through deterministic swaps/gravity and contributes
to effective collected value.

## Evolution

- Current accepted/observed Evolution cost in 1.7.4-b2 is 120 Mana.
- Production input must still read an actual positive runtime Fusion cost; it
  must not guess 120 when runtime cost is unavailable.
- In every profile whose Evolution is not `NONE`, if Fusion has not succeeded,
  the live action is safely actionable, and Mana is sufficient, EVOLVE is the
  first policy branch under the response/lock/fresh-state safety contract.
- Production Step 1 uses the same inclusive one-second action floor as normal
  input. The former ten-second EVOLVE follow-up floor is not a gameplay rule
  and must not postpone an otherwise actionable evolution.
- A failed attempt may retry only after the current-turn lock clears and fresh
  actionable state permits it; no tight loop.
- In every profile whose Evolution is `NONE`, do not evolve during that match.
- Opening-turn, low-boss-HP and mandatory-consuming/PASS state do not suppress
  an otherwise authorized Evolution. The fresh same-turn decision still must
  choose a consuming action afterward.
- EVOLVE is a functional action and does not consume the gameplay turn.
- After successful EVOLVE, reread full `GameState`; a consuming SWAP or CAST
  may still occur in the same turn.
- Do not claim that EVOLVE resets idle/PASS. Its reset semantics remain
  UNKNOWN until authoritative evidence changes that classification.
- `Board.cardsInHand` may select the bounded allocation regions used to
  discover the current `FusionCardUI`: reverse evidence proves that
  `FusionCardUI.Spawn` returns a GameObject which `Board.LoadSelectedCards`
  appends to this current Board-owned list. This anchor does not itself make a
  card actionable. The exact Fusion class, native object, Button pointer and
  `Button.interactable` state must still validate; zero or ambiguous validated
  candidates fail closed and board gameplay continues.
- `FusionCardUI._boundPetId` must match the strongest current MatchService pet
  identity (`selectedPetId`, falling back to `selectedUserPetId`). Cache only a
  unique match; ambiguous or prior-combat wrappers must not suppress later
  bounded discovery retries.

## CAST / Chưởng

- CAST consumes one gameplay turn.
- After an accepted CAST, no board SWAP may occur in the same turn.
- Resolve the current owned/interactable ATTACK card dynamically. Card ID `4`
  is observed data, not a product rule.
- The cost must come from current runtime card data; observed accepted cost is
  160 Mana.
- The normal BASIC CAST branch requires player Mana strictly greater than 480,
  preserving the accepted 320-Mana reserve after the observed 160 cost.
- Low-boss-HP mode is the explicit exception: after Sword priority, when boss
  current HP is at or below the enabled configurable threshold, CAST as soon as
  a proven current Attack card is affordable. If it is not yet affordable,
  prefer safe Mana before safe Rage. Threshold `0` disables this mode.
- A rejected or unproven CAST is not a successful consuming reset.
- CAST idle-reset semantics remain UNKNOWN for production PASS decisions
  unless a separately audited capability proves them.

## PASS

- The game permits bounded consecutive idle/PASS behavior.
- PASS is a gameplay decision that sends **zero gameplay input**.
- The source of truth must be game/server-owned state. Never use a local
  gameplay counter as authoritative and never synthesize numeric zero.
- The first local turn cannot PASS.
- The authoritative threshold comes from server payload; runtime acceptance
  observed `1/3` and `2/3`.
- At the state equivalent to `2/3`, the next action must consume the turn. A
  third PASS is prohibited.
- Any exact current-session authoritative 2/3 payload latches this mandatory
  requirement, including when it follows an unconfirmed/missed SWAP rather
  than a tool-coordinated PASS.
- SWAP or accepted CAST may satisfy the mandatory consuming action. EVOLVE
  alone does not.
- A rejected/unproven action does not count as a successful reset.
- `ACTION_RESPONSE_TIMEOUT` alone proves neither rejection nor acceptance and
  never authorizes a local idle increment. The controller may retry read-only
  response observation once while the exact source turn still has safe time;
  it must not resend the uncertain physical input. If still unresolved, record
  `ACTION_OUTCOME_UNCONFIRMED`, suppress more input for that source turn, and
  wait for authoritative turn/AFK evidence.
- A sequence-desync rejected action definitely must not be treated as reset.
- UNKNOWN, stale, missing, or uncorrelated authoritative PASS state fails
  closed.
- SWAP reset is production-proven. CAST and EVOLVE reset semantics remain
  UNKNOWN and must not be promoted by inference.

## Sword Strategy

- Sword is the highest gameplay priority.
- Do not evaluate only the immediate/direct match. Evaluate deterministic
  related moves and cascades that collect Sword.
- A non-Sword immediate match may be the preferred Sword path when a known
  cascade collects the better Sword outcome. The accepted regression is a
  Mana direct clear followed by a deterministic Sword cascade; see
  [Phase 2C.2A.1 runtime audit](phase2c2a1_runtime_audit.md#sword-audit).
- If several Sword paths exist, prefer the path that avoids leaving known Sword
  match potential for the boss.
- When no clean path exists, collect as much/useful Sword as possible while
  minimizing deterministic danger and UNKNOWN exposure.
- Simulate deterministic consequences available from the known 64-cell board;
  do not award credit for unknown off-board spawns.
- "Leaving Sword for the boss" includes both an immediate Sword match and a
  known opponent move whose non-Sword direct clear deterministically cascades
  into Sword. Every legal opponent reply on the settled known-board result is
  audited for direct + cascade Sword before a move can be called safe.
- If exactly one current move collects Sword but its settled result gives the
  boss a deterministic Sword reply worth more effective Sword than we collect,
  defer that unique Sword move. Continue the normal safe-resource policy first,
  or PASS only when authoritative game-owned idle state permits it. If PASS is
  unavailable, an off-region Sword-hold move is a narrow tactical exception:
  every known boss Sword reply must deterministically leave a strictly larger
  effective Sword follow-up for us. A Sword-hold is not labelled safe, UNKNOWN
  earns no favorable credit, and mandatory-action rules still prohibit PASS.

## Sword Danger and Safe Moves

Strategy concepts:

- A Sword-danger region is a known aligned Sword structure that can become a
  boss Sword match through a gap/support change.
- A potential Sword match is a deterministic known-board opportunity left
  after the simulated move.
- A safe resource move is calculable (its direct clear starts at screen row 3
  or lower), has no known Sword swap left, no hypothetical Sword completion
  through exposed UNKNOWN cells, and no known Sword adjacent to an exposed
  UNKNOWN slot that could be swapped into that slot to complete Sword
  match-3. It also has no concentrated collapse through a known Sword
  danger/support region and no opponent non-Sword match whose deterministic
  cascade collects Sword.
- A dangerous move violates one or more of those safety conditions. Danger is
  ranked; it is not one undifferentiated boolean.
- A proven Sword-hold remains dangerous by this definition. It may be selected
  only for the unique-adverse-Sword exception above, never by an ordinary safe
  resource branch.
- Horizontal moves are generally more predictable because they do not create
  vertical refill depth merely by orientation.
- Vertical collapse can expose unknown top-board spawn.
- Lower-board moves can have more deterministic known collapse before an
  unknown refill affects the result.

These are strategy/ranking concepts. No rule says every horizontal move is
safe or every vertical move is dangerous.

## Rage

- Maximum Rage is 250.
- The tactical breakpoint is 100.
- Below 100, safe Rage has high priority when the higher Sword/Evolution rules
  do not win.
- For `100 <= Rage < 250`, Rage is not necessarily above Mana, but it remains a
  valid safe-resource fallback.
- At max Rage, do not collect Rage solely for Rage value. A move may still win
  because of Sword, deterministic cascade/combo, another resource, safety, or
  a mandatory consuming-action requirement.

## Mana

- Under `NORMAL / NORMAL / DEFAULT_ATTACK`, Mana supports repeated safe
  Evolution attempts until success when the runtime action is eligible.
- Under `NORMAL / NONE / DEFAULT_ATTACK`, Evolution is disabled for that match
  and Mana is retained for the dynamic ATTACK-card rule.
- Outside a higher Sword/Rage branch, safe Mana is the normal resource choice
  before the health/card/boss-resource branches.
- In low-boss-HP mode, safe Mana moves ahead of safe Rage after Sword and an
  immediately affordable CAST have both failed.
- CAST requires the dynamic runtime card cost. The strict `Mana > 480` reserve
  rule applies outside the explicitly approved low-boss-HP finisher mode.
- A full resource must not be chosen solely to add more of that same resource;
  another accepted objective must justify the move.

## Health

Health is low at:

```text
SIMPLE:  current HP < 30% max HP
CAREFUL: current HP < 50% max HP
```

The normal Health branch also requires boss HP >50% and a safe Health move.
If all remaining safe resource results are Health-only, select the most
predictable/calculable safe Health move rather than PASS solely because the
normal low-HP branch is false.

## Drain and Shield

- If boss Mana >160 **and** boss Rage >100, prefer a safe Drain move.
- If boss Mana <50 **and** boss Rage <50, prefer a safe Shield move.
- For intermediate known boss-resource states, prefer safe Shield over Drain
  when safe Shield is available.
- Drain may be selected outside its high-resource branch when it is literally
  the only Sword-safe move.
- If required boss resource state is UNKNOWN, do not manufacture threshold
  facts. Continue only through another already-defined branch or fail closed.
- If an intermediate case has no safe Shield, the general safe-resource
  fallback below applies; it does not create a new Drain priority.

## Safe Resource Fallback

After all higher strategic/resource branches fail, safe resource candidates
may still be used so that PASS remains reserved for a board with no Sword-safe
move.

Rules:

- safe candidates only;
- never relabel a dangerous move as safe to force progress;
- do not select a resource at max solely for its own value;
- safe Rage remains a valid fallback while below max 250, including when Rage
  is already >=100;
- select deterministically by the accepted least-risk model: lower Sword
  danger/potential first, then Shield benefit, lower UNKNOWN exposure, useful
  total result, predictability/orientation, and stable coordinate tie-breaks;
- do not randomize.

The current branch order is detailed in
[BASIC gameplay policy](basic_gameplay_policy.md) and the current implementation
[basic_policy.py](../src/pokiguard_v2/basic_policy.py). Older report statements
that all intermediate-resource states return `NONE` are superseded.

## Mandatory Action

PASS is prohibited in these canonical cases:

- first local turn;
- authoritative PASS threshold reached (`2/3` in accepted runtime evidence).

Use a normal safe consuming SWAP/CAST when available. If no normal safe action
exists, select the least-dangerous legal consuming action using the accepted
Sword-risk/Shield/UNKNOWN/determinism ranking. EVOLVE may occur first but does
not satisfy the consuming lock. Do not randomize.

## No-Legal-Move Bug

The current game version may fail to refresh when the board has zero legal
match-producing adjacent swaps. The only technical definition is the
exhaustive simulator result on an ACTIVE/current/stable 64-cell board:

```text
legalMatchProducingMoves == 0
```

Do not confuse `legal=0` with `safe=0 but legal>0`. Policy `NONE`, PASS, or all
moves being dangerous does not prove the no-legal-move bug.

## Sequence Desync

If a server/client sequence desync is detected:

- stop gameplay input for the current session;
- discard pending proposals and do not retry the rejected action;
- do not repair memory, ACKs, packets, or sequence numbers;
- do not treat the rejected action as a PASS reset;
- recover only through the approved normal UI/lifecycle flow.

## Farm Target and Product Loop

The current Phase 2D acceptance fixture is:

```text
Starburst
ID = 1289
```

Starburst 1289 is not the product's fixed farm target. It is the currently
known exact identity used to validate entry and one bounded farm cycle.

The intended product behavior is:

```text
user enters/selects the pet boss to farm in BOSS_LOBBY
-> user presses Start in the tool
-> tool resolves that exact current/configured target
-> entry -> autonomous BASIC combat -> return to BOSS_LOBBY
-> repeat until the user stops or a safety condition safe-stops the controller
```

Target resolution must remain exact and runtime-validated. Do not click the
first boss, fuzzy-match loosely, assume the previous selection, or hard-code a
screen coordinate. CLI/configuration is an acceptable intermediate target
source; the final tool should obtain/confirm the user's current target choice
at Start.

For the Desktop UI, the user is not required to know or enter a pet ID. An
explicit Start/Resume made while the exact `CHINH_PHUC_ROOM` is proven pins
that room's positive numeric runtime `enemyPetId` and name into the immutable
FarmRun config. `WORLD_BOSS_LIST`, a missing/invalid pet ID, or ambiguous room
identity keeps Start/Resume disabled and is revalidated again by the backend.
Preferences never provide target authority and do not persist a pet ID.

The exact game-executable path is a separate operator setting, not target or
gameplay authority. The UI persists the operator-selected versioned launcher
(`Pokiguard-<version>.exe`) beside `GameAssembly.dll`. When the filename changes
after an update, the operator selects the new EXE. Attach must
match the configured executable's full path, not merely a process-name prefix.
Changing this setting is allowed only while the controller is idle and never
modifies any game-installation file.

Desktop Start/Resume also owns the game-window calibration boundary. Before
FarmRunner binds an HWND or sends any normal UI/gameplay input, it must restore
only the verified game PID's window and normalize the client to canonical
`1280x720`. This is the accepted reference size for the current V1-derived
board click calibration. The result must be reread as exact PID, foreground and
exact client dimensions; otherwise Start fails closed. A user-resized game is
therefore supported by normalization at Start, not by trusting stale normalized
tile coordinates. Any later mid-run size change invalidates the window binding
and blocks input.

A SWAP is accepted only from exact durable runtime evidence: the same combat
session, the expected local move-sequence advance, and MatchService LastMove
from/to coordinates equal to the solver's intended cells. A bare `_ackedSeqs`
or general server-sequence advance is diagnostic only because timeout, AFK and
boss activity can advance it after unregistered clicks. It must not complete a
pending SWAP or locally establish an authoritative idle reset.

The pinned pet ID is valid only for that one farm session. If the session loses
the selected Chinh Phuc room and read-only evidence proves settled
`WORLD_BOSS_LIST` with no combat owner, the controller may use the accepted
bounded exact-ID map resolver to select that same pet. The resolver must again
cross-check Button closure identity, cached Group/Pet DTOs, PlayerPrefs panel
selection and two stable visual frames before one normal target-selection
click. It may never choose the first pet, fuzzy-match, or fall back to a saved
preference. A room ejection is a technical abort, never a completed UNKNOWN,
and consumes one bounded technical-recovery slot before normal farming resumes.

When the target count, graceful stop, emergency stop, safety stop, or error ends
the farm session, the live Desktop config clears the pinned pet ID/name. The
completed artifact/checkpoint may retain it only as immutable audit history.
A later Start/Resume again requires the user to be inside an exact boss room and
pins the ID afresh. One narrow exception now exists during that already-running
farm session: after a proven detached empty-room shell is closed and the game
returns to the general QuangTruong lobby, two stable read-only samples must
prove the exact `ManagerQuangTruong.btnChinhPhuc`, inactive Chinh Phuc panel,
live/interactable Button and native RectTransform geometry before one normal
foreground click may reopen Chinh Phuc. The existing cached Group/Pet DTO,
PlayerPrefs group/panel and hunt-order proof must then resolve the same pinned
pet before one target click. This does not permit starting a farm from the
general lobby, fuzzy target search, arbitrary island clicks, or reuse in a
later farm session.

Technical recovery is distinct from map re-entry. While the farm controller
still owns the exact ACTIVE combat session, a proven technical failure may use
the existing bounded normal-UI recovery path to leave combat, return to that
same Chinh Phuc boss room, and start a fresh session before later idle turns can
eject the player. A local-turn controller deadline qualifies only when the same
current snapshot passes the complete production actionability gate: exact
session and turn, local turn, stable/current board, no pending action, no
authoritative PASS/Fusion wait, no animation/modal/end state, connection ready,
valid foreground window, and no sequence-desync overlap. A normal PASS, boss
turn, short lag/reconnect, presentation/cascade wait, foreground loss, or an
unproven/stale state does not qualify. If recovery itself observes that the
room has already been lost to the world boss map, the same exact session-pinned
ID fallback may run only when no recovery re-entry input was already sent;
otherwise it fails closed to prevent duplicate/ambiguous entry.

If recovery has already sent its single normal `Exit + Confirm` pair and then
fails before sending any re-entry/target-selection input, the outer FarmRunner
may continue from the exact pinned Chinh Phuc room instead of stopping. This
requires independent proof of the same positive numeric pet ID, the exact
`CHINH_PHUC_ROOM` branch, and no live combat owner. The failed recovery's old
session, opening, ACK epoch, proposal, and action state are never reused; the
next combat uses the ordinary fresh-entry path and consumes one bounded
technical-recovery slot.

Production uses the user-confirmed **one-second inclusive** action floor. A
SWAP/CAST may still be sent while the authoritative display shows `1`, but only
after the ordinary fresh reread proves the same ACTIVE session, exact local
turn, current board, valid foreground and complete actionability. At `0` the
controller sends no new gameplay input and may dispatch bounded technical
recovery when the exact farm-owned evidence is available.

Run `0d465c3f5d4b40aa94abf62bb0b00b13` recorded two late SWAP inputs at one/two
ticks without ACK before ownership disappeared. This is lag/unconfirmed-action
evidence, not evidence that a displayed `1` is inherently unclickable: the user
has separately confirmed that the game accepts and animates such moves. The
controller must therefore account for a missing ACK as a possible skipped turn
and rely on authoritative idle/reset state, while retaining the one-second
floor. The same floor applies after authoritative idle `2/3`; this is not a new
PASS counter and does not apply to boss turns or unproven/stale state.

An active-run desktop close chooser is presentation only. Opening that modal
must immediately return foreground to the verified game PID while leaving the
chooser visible, because merely asking the operator for Cancel, graceful close,
or emergency close must not consume a local turn. This focus handoff sends no
gameplay input and does not latch either stop edge. Selecting graceful close
then latches the existing stop-after-current-match edge and repeats the game
focus handoff; selecting emergency close keeps the accepted immediate authority
revocation semantics.

Continuous looping is the approved product goal, but it must not be enabled by
silently widening a bounded acceptance phase. First prove the Phase 2D.2
two-entry/one-combat boundary; introduce continuous farming as a separately
reviewed phase with the same lifecycle, session, foreground, and safe-stop
invariants.

## Pre-entry Card Loadout vs Live Combat Cards

Before each `Bắt đầu` input, read and cross-check both persistent lobby-owned
loadout sources:

- `ManagerRoom.selectedCards` (`List<CardData>` at `+0x108`);
- `RoomDTO.cards` (`List<CardData>` at `+0x50`).

Record their exact identities, total count and Attack-card count as the
expected loadout for the next session. This avoids interpreting a later
`cardCount=0` as "the account owns no cards" when the lobby already proves an
equipped card.

The pre-entry loadout is diagnostic/expectation evidence only. A playable card
still requires a newly created `CardUI` whose class, `Board`, `Active`, live
Unity object and `Button` all validate against the current combat. Stale
`CardUI` objects from an earlier match must never become actionable merely
because their `CardData` matches the lobby loadout.

Lobby card lists may be refreshed asynchronously between READY and the final
entry preflight. Re-read and log the latest value, but do not make loadout
identity an entry gate: exact target, room, ButtonStart, foreground and visual
button proof remain the entry invariants. A loadout change never makes a card
actionable and never bypasses the post-entry live-CardUI validation.

`CardUI` heap regions are also session-scoped. Learned regions from a prior
combat are hints only: reset the UI discovery cadence for every new session and
force one full scan of the normal `<=8 MiB` region envelope on the first
observed opponent turn after the mandatory opening action. Only then use
learned-region and bounded extended-band retries.
Live evidence on 2026-08-18 found the missing current cards in newly allocated
118,784-byte and 86,016-byte regions; increasing the 16 MiB ceiling would not
have addressed that miss.

Optional-card discovery is not gated by current Mana. Preserve the mandatory
opening window for authoritative board publication and its first SWAP, then on
the first observed boss turn (`turn >= 2`) perform one current-session warm-up
for all equipped `CardUI` plus the selected pet's `FusionCardUI`. Cache only
exactly validated live wrappers. Current Mana, low-boss-HP mode, cooldown,
game-owned `FusionEnabled`, per-turn lock and Button interactability remain
action gates for CAST/EVOLVE; they must never postpone initial UI discovery.
If the user did not equip an
Attack card or did not select a valid evolution pet/skill card, that action is
simply unavailable and normal board gameplay continues.

When a new/re-entered Chinh Phuc room has cleared
`ManagerRoom.selectedCards`, but `RoomDTO.cards` exposes exactly one owned
ordinary `ATTACK` card and its runtime-indexed room Toggle is proven in two
stable UI frames, FarmRunner must select that Attack card before `Bắt đầu`.
This is one bounded normal lobby click, separately recorded from entry and
gameplay. `RoomDTO.cards` supplies only the exact identity/order used to locate
the Toggle; selection is not accepted until a fresh read proves the same card
inside authoritative `ManagerRoom.selectedCards`. Zero or multiple available
Attack candidates, a changed room/pet/session, unstable pixels, lost
foreground, or failed memory confirmation sends no Start click and fails
closed. Support/function cards do not need to be restored in this milestone.
If no owned Attack card is available at all, card use remains optional and the
existing board-only gameplay fallback applies.

## Agent Non-Invention Rule

When a gameplay situation is not defined by this file or an accepted policy:

```text
DO NOT INVENT A STRATEGY
```

Instead:

- return `UNDEFINED`/`NONE` as the relevant contract requires;
- fail closed or pause the controller;
- capture the current `GameState` and `DecisionTrace`/diagnostic evidence;
- ask the user to define the intended behavior.

Technical evidence alone does not authorize a new gameplay preference.
Update this file only when the user changes a product/gameplay rule or
explicitly approves new policy behavior.

## Pre-MVP Desktop Version Label

The Desktop title and visible product heading use
`Pokiguard Tool V2 - v1.0.0+N`. The current first tracked build is
`v1.0.0+1`; the current local-actor/late-SWAP revision is `v1.0.0+13`. Before MVP completion,
each shipped tool-code revision increments only the build suffix (`+12`, `+13`,
...). The semantic `v1.0.0` component changes
only after the MVP is declared complete and normal release versioning begins.

Preference layout is cluster-based: two sibling clusters share their row 50/50,
while a row with only one cluster spans the full width. A cluster's label keeps
its natural width directly beside its expanding control.

## Technical Recovery Has No Farm-Lifetime Budget

Technical recovery is mandatory operational plumbing, not a consumable
gameplay resource. Every independently proven technical incident must be
offered the existing recovery path, regardless of how many earlier recoveries
completed during the same farm session. This includes sequence desync, dead
board, controller stall, active-combat actionability loss, late mandatory
reset, entry-opening timeout, room ejection, and a validated local actor in
`Board._leftActorNumbers` while combat ownership is still active.

There is no operator-facing `Max recoveries` setting and no lifetime recovery
cap. The cumulative recovery count remains telemetry only. Safety remains
incident-local: one coordinator may arm only one trigger and authorize only
one bounded Exit/Confirm/exact-target re-entry sequence; failed or ambiguous
identity/lifecycle proof still stops fail-closed. Recovery never restores old
board, action, ACK, pointer, card UI, or gameplay state.

An exact active combat that makes no authoritative progress for 45 seconds is
a technical recovery condition regardless of whether MatchService still names
the local player or boss as current owner. Progress means any change in the
exact session, turn, current owner, displayed server timer, local/last move
sequence, or highest acknowledged server sequence. The proof requires at least
four valid read-only samples, a production-ready ACTIVE board, prior accepted
gameplay, valid foreground/window ownership, and no pending action, PASS,
Fusion or sequence-desync flow. Missing or ambiguous evidence resets the proof;
this watchdog never authorizes a gameplay input.

Normal board input is an immutable per-run operator preference. `two_click`
keeps the established 0.35-second pair and may use evidence-backed adaptive
pacing. `drag` uses the game-supported OnMouseDown/swipe/OnMouseUp path as a
fixed quick flick: 0.10 seconds over three cursor moves, releasing 0.35 cell
beyond the second centre while remaining within the target cell/Board. Drag is
not lengthened by two-click recovery/lag pacing. This is based on live run
`1e9097b2276948a7bdf7c78cc77281fa`, where the old slow 0.35-second/six-step
drag was unconfirmed and left the first gem selected, plus a successful manual
fast-flick comparison. Input mode, duration, steps and overshoot remain logged
per SWAP. Cards and UI controls are never dragged. Failure to read the
unverified visual Ping/FPS overlay is not a reason to guess or add a blind OCR
dependency.

## Pokiguard 1.7.4 Native Viewport Mapping

The prepared 1280x640 game client has two evidenced layout spaces. Card,
lobby, recovery and postmatch controls remain on a height-scaled, left-anchored
16:9 UI canvas. The combat Board `DotsArea` separately preserves full-client
normalized coordinates. Never apply the narrower card/UI canvas transform to
board-cell input. A legacy 1280x720 capture may contain a centered 1280x640
viewport with black bars; capture-based UI locators also apply its proven
vertical offset.

Evidence is FarmRun `d103ea509fb740b188df524283e61224`: a solver-legal
rightmost-column Shield swap was incorrectly emitted at client `x=732`, while
the saved opening frame places column 7 near `x=815`. FarmRun
`2c55da2623874fda9f95b3eea0e6b742` additionally proves that the V1-era vertical
calibration misses lower rows: intended `(row 6,col 5)<->(row 7,col 5)` was
emitted at `(638,371)<->(638,417)`, while the frame places those centres near
`(714,406)<->(714,456)`. The accepted 1.7.4 Board-only calibration is
`first=(.3620,.1625)`, `step=(.0393,.0787)`. This incident is an input-layout
fault, not a board-read, solver, or proven pacing fault.

## Local actor ownership and final SWAP preflight

Do not infer the local user by requiring exactly one non-boss PlayerStats.
Fusion can publish an additional non-boss pet actor. Resolve the local actor
read-only through the exact chain implemented by Active itself:
`ChatService.Username -> MatchService.Players[username] ->
MatchPlayerSnapshotDTO.actorNumber`. Missing, changing or ambiguous mapping
remains UNKNOWN; actor `1` is never hard-coded.

The stable provider/policy reread is not the final SWAP authorization. Modal
capture and coordinate preparation can consume a late turn. Immediately before
the ordinary two-click input, reread MatchService and require the same MatchId,
turn, local owner and local move sequence, with timer strictly above the
configured one-second floor. A failure cancels the unsent permit and proposal;
it is not a server rejection and must not pause the whole farm.

## Standard-card action authority after the opening turn

Do not delay a known standard card strip solely to discover its managed UI
wrapper. After the mandatory opening board action, an exact current
`Board.selectedCards` list, matching `Board.cardsInHand` cardinality/order,
absence of a pet-specific skill layout, immutable `CardData`, and current
MatchService/PlayerStats state are sufficient to propose the known Fusion or
zero-cooldown Attack slot. A live CardUI/FusionCardUI remains preferred and a
negative live Button state wins. Every direct-owner proposal still requires a
fresh foreground capture proving the expected tile immediately before normal
input. Non-zero cooldown cards without live UI state fail closed.

Count energy from distinct game-owned local TurnNumbers, never from polls or
physical actions. This makes EVOLVE+SWAP on one local turn cost one energy and
keeps per-match accounting aligned with the game's turn model. The Control UI
may project this existing counter during combat and must show the current match
separately from completed-match totals; it must not trigger an additional
memory scan or capture.

For the exact standard direct-card authority
`BOARD_SELECTED_CARDDATA_CARD_STRIP`, a nonterminal CAST is accepted when the
current player mana decreases by exactly the runtime `CardData.conditionUse`
cost and the immediately following authoritative turn belongs to the opponent.
Both signals are mandatory. This substitutes only for unavailable dynamic
`CardUI.lastTurnUsed/hasUsedThisTurn` fields on that direct path; one signal
alone, another authority, a cost mismatch, or an ambiguous turn remains
unconfirmed and cannot be fabricated as acceptance.

## Pet Skill strip order and future pet preferences (user clarification 2026-09-04)

The user specifies these expected left-to-right combat layouts:

1. Main pet already has a skill: **main-pet Skill -> Evolution -> user-selected cards**.
2. Main pet has no skill; evolution pet has a skill: **Evolution -> user-selected
   cards -> evolution-pet Skill**, with the last card appearing only AFTER
   successful evolution. It does not replace Evolution's slot.

The number of user-selected cards is variable. Never infer a universal slot
index from the historical four/five-card loadout. Reuse existing card-data,
resource, window mapping, visual sanity and foreground click primitives;
extend the strip resolver instead of duplicating normal card input.

These orders are user-confirmed gameplay/UI expectations. Case 2 also matches
the Phase 3B.3 current native-hand evidence (five active cards, skill last).
Case 1 has not had live acceptance in this test series. Configuration/order
alone does not prove the current CardUI, Button, identity, resources or
actionability; those still come from the current match. Do not silently use
the old standard-card direct-owner shortcut as Pet Skill authorization.

In a LATER phase, Preferences must let the user select the main pet/type and
the evolution pet/type. Those required selections describe the intended
loadout, not static absolute coordinates or authority to use a missing card.
Do not add that UI, BASIC Pet Skill policy or resource planning in Phase 3B.3.
The layout when BOTH pets supply skills after evolution is not fully specified
or live-validated here; do not invent replacement/coexistence semantics.

### Phase 3B.3 QTE timing correction (2026-09-04)

User reported the automatic card click now works but directions are too slow
to complete 7/7 and confirm Perfect. Preserve the accepted fast closed-loop
3B.2 direction primitive. Remove full board/card scans from its critical poll
path, not the per-key authoritative ACK. Confirm with one Space in the current
runtime-derived Perfect window only after all directions are correct. No blind
retry or early/late Space to compensate for game lag. This remains a one-shot
acceptance harness; it does not authorize Pet Skill gameplay policy/farming.
Evidence and pending live revalidation: `phase3b3_qte_timing_evidence.md`.

The one-shot's second Pet Skill card preflight occurs before any input and must
stay on the exact current-session native-hand/control-only read path. It must
not depend on a full playable-board publication that can transiently disappear
during the turn. This does not relax the final card identity, geometry,
foreground, local-turn, resource, lifecycle or inactive-QTE gates and does not
authorize retrying any emitted input.

While a Pet Skill one-shot can still emit input, a synchronous observation or
geometry stage must not be allowed to resume after an unbounded stall and send
late input. A two-second stage watchdog revokes that one-shot's authority and
records the exact stalled stage. It does not classify the game/server result,
retry an input, or apply to the bounded read-only result/post-state wait after
Space.

### Phase 3B.3 B4 bounded same-match authorization (2026-09-10)

Following B3's accepted ten-action streak, the user explicitly requested testing
multiple QTEs in one combat and authorized B4 from the boss lobby. The B4-only
harness may execute at most TWO full Pet Skills in the SAME retained session,
using a fresh per-action executor and current QTE identity for each. It may not
auto-play the board, evolve, use resource consumables, enter another match or
integrate Pet Skill into BASIC/FarmRunner. The operator plays/prepares resources.

Runtime PERFECT completes each action immediately under the existing revised
contract. Readiness for action 2 is independent: current inactive QTE, later
ready local turn, current resources/card/geometry, fresh generation/challenge.
Reaching terminal before action 2 is incomplete same-match evidence, not a
failure of an already accepted Perfect or permission to force a recovery.
Stop after two successes or any post-input failure/session exit/operator abort.

### Phase 3C.0 Legend latch and turn semantics (2026-09-12)

Live retries 4 and 5 prove that Huyền Thoại 7 Pet Skill consumes the source
turn. Policy must not attempt a board swap after its accepted Perfect in that
same turn.

Retry 5 also proves `Board.isUsingLegendCard` is a durable telemetry latch: it
remained true through the boss turn and into the next settled local turn while
`isUsingMega` and both Mega panels were false and all other actionability checks
passed. It must not, by itself, block ordinary board play. The production modal
aggregate keeps Mega execution and both Mega panels as blockers; the exact
Legend flag remains available to the dedicated Pet Skill/QTE path and logs.

Phase 3C.0 does not authorize Pet Skill selection in BASIC or FarmRunner. That
policy/resource integration is a separate Phase 3C.1 change.

### Empty-room return is pet-derived across islands (2026-09-21)

The route after a detached empty Chinh Phuc room must accept both observed
server/UI outcomes: return directly to the current island map, or return to the
owner-free general hub. The hub outcome may send one exact normal click on
`ManagerQuangTruong.btnChinhPhuc`, after two stable runtime samples and visual
sanity. b4's permanent hub-button idle bob may move only TRS translation by at
most 1 px during a read; any owner, rotation, scale, active-state or larger
geometry change still fails closed.

The farm session's immutable `pet_id` selects the route. Resolve its
`GroupDTO.group_index/group_name` and `PetEnemyDTO` entry from current cached
data, require the saved active/selected panel to match that group, then locate
the exact pet Button closure and hunt-order badge. Never encode an island name
or Starburst/Dragon group as navigation authority. A panel mismatch remains a
safe stop until a separately proven island-switch route exists.
