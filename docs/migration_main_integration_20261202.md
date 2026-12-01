# Tích hợp migration UI/native vào main — 02/12/2026

Đã hợp nhất `codex/migration-validation-fixes` vào main theo yêu cầu người dùng.
Commit tính năng trên nhánh: `492de2a69e1a92d4b029a39430d870099df3827d`;
[CI của nhánh đã đạt](https://github.com/ThinhNLP2709/PokiguardToolV2/actions/runs/46705408548).
Main trước merge: `b55604aa6348cd039a81ec137483a12ebbf0acf0`, version v1.3.9.

## Cách hợp nhất

Nhánh thử giữ baseline B17 để chứng minh B17→B19 tự migrate thật, cả source và
EXE từ data root mới. [Biên bản thử](migration_semantic_validation_20261201.md).
Main giữ baseline **B19**,39 binding key B19, native bridge B19 và allowlist B19.
Version vẫn v1.3.9. Không đổi các module gameplay, solver, input hay pacing so
với main trước merge; regression manifest B19 vẫn kiểm đủ42 constants đã review.

Semantic proof được compile lại từ install/reverse B19 đã được review thủ công:
63.840 UI objects,328 schema,766 managed serialized types,36 bundle layout và
69 native methods. Không dùng candidate chưa chứng minh để ghi đè baseline.
Schema B17 được tái sử dụng sau đối chiếu serialized field/inheritance và native
MonoBehaviour header; toàn bộ đồ thị B19 đã parse/so khớp lại.

Resource main: `compatibility_ui_b19.json.gz`, SHA-256
`6a0f63be68e9ae5096382632bc4d5563afa4050fe117360d53c60f5d912585d3`.
`compatibility_b19.json` chứa descriptor/proof hash và identity gồm resource streams.
Contract B17 lịch sử trên main giữ nguyên; không đóng gói binary proof B17 thử.
Contract digest mới làm candidate/profile cũ mất hiệu lực, không tự chuyển quyền.

Giữ sửa probe: room roots bắt buộc initialize, combat roots chỉ được defer nếu
đúng token/zero trong binary đang chọn. Pointer/class sai vẫn bị từ chối. Giữ
job/preflight/diagnostics và activation nguyên tử sau probe chỉ đọc. GUI/CLI
dùng cùng engine, không tự bắt đầu trận hoặc tiếp tục checkpoint.

## Kiểm chứng sau hợp nhất

- Gate ổn định `python scripts/ci_offline.py`: **797 tests PASS**,142,401s,
  không skip. Có cả kiểm tra B19 với binary/reverse thực, semantic negative tests
  và fixture bảo vệ logic gameplay. Dùng data root riêng, bỏ config Git lỗi từ
  môi trường khi test subprocess; không chạm preferences/profile người dùng.
- Audit typed UI riêng của main/B19 PASS (không dựa vào đường tắt builtin).
- `migrate(..., audit_builtin=True)` kiểm native/audit rồi live probe đạt
  `verified`, QUERY_INFORMATION|VM_READ,0 input. Đây là audit chủ động cho
  maintainer; luồng người dùng B19 vẫn trả builtin ngay.
- EXE đã giải nén ZIP chạy `--migrate-compatibility` trên B19: exit0/builtin,
  không reverse hoặc activate profile thừa cho build đã hỗ trợ.
- ZIP/EXE được kiểm từ CWD/data root độc lập, không PYTHONPATH: updater,
  compatibility, packaging, packaged reasoning và update-health đều exit0.
  Giữ checkpoint/qualification gameplay và reasoning cũ nguyên trạng.

Fingerprint source sau tích hợp:
`4bd501c75db7aa6060a0e274f04198d5c0701bb50447f3229e9b935522062d32`.
ZIP kiểm thử main v1.3.9/build1 SHA-256:
`ec4b0dfd00a90cd092b0878de30fef0608f03ff2012a5f617b67f1873c6243f3`.
ZIP này chỉ phục vụ kiểm chứng tích hợp; không thay asset/tag release đang có.

Evidence native giữ local dưới `docs/artifacts/migration_main_integration_20261202/`
theo `.gitignore`; không đưa account state hay process addresses vào Git.
Phạm vi tự chấp nhận vẫn bị giới hạn bởi contract; UI/ABI/native thực sự thay
đổi hoặc chưa biết vẫn fail closed, cần maintainer review.
