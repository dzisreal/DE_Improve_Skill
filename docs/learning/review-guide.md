# Tự chấm và review kết quả

Mục tiêu của review là biết mình **làm được gì khi không có trợ giúp**. Có ba lớp, theo thứ
tự: máy chấm con số, bạn tự giải thích, rồi AI hoặc người khác phản biện.

## Nhịp một buổi 120 phút

| Thời gian | Việc | Ghi lại |
|---|---|---|
| 20 phút | Đọc phần lý thuyết của ngày, viết lại ý chính bằng lời của mình | 2–3 câu |
| 70 phút | Tự làm bài, chưa dùng AI viết lời giải | Code, output |
| 20 phút | Chạy phần "Tự kiểm", tạo một ca làm hỏng lời giải của mình | Expected, actual |
| 10 phút | Learning log tiếng Anh | 3–5 câu |

Bí quá 20 phút thì xin **một** gợi ý, rồi thử tiếp. Ghi lại gợi ý nào đã dùng.

## Lớp 1 — Máy chấm con số

Ghi kết quả truy vấn thành JSON rồi so với đáp án của bộ dữ liệu:

```python
import json, pathlib
# rows là kết quả truy vấn của bạn, dạng [(khóa, giá trị), ...]
result = {"telemetry": {"logical_events": 0, "total_km": 0.0}, "vehicle_daily_km": dict(rows)}
pathlib.Path("results").mkdir(exist_ok=True)
pathlib.Path("results/week02.json").write_text(json.dumps(result))
```

```sh
python3 check.py results/week02.json
```

| Mục | Khóa | Ý nghĩa | Dùng ở tuần |
|---|---|---|---|
| `telemetry` | `raw_lines`, `quarantined`, `logical_events`, `total_km` | Đếm và tổng sau khi chọn đúng version | 1, 2, 3, 5 |
| `vehicle_daily_km` | `V000\|2026-11-01` | Km theo xe và ngày UTC của event | 1–5 |
| `dealer_daily_km` | `D01\|2026-11-01` | Km theo dealer **tại thời điểm event** | 4, 5 |
| `orders_status` | `open`, `closed`, `cancelled` | Trạng thái hiện hành của order | 4 |
| `orders_closed` | `count`, `sum_hours` | Order đang đóng và tổng giờ xử lý | 4 |
| `dealer_opened_orders` | `D01\|2026-11-01` | Order mở theo dealer và ngày UTC+7 | 4 |
| `logs`, `logs_by_code` | `raw_lines`, `malformed`; mã lỗi | Log sau khi bỏ dòng lặp | 6 |

Tuần 6 chấm media bằng `--expected data/expected_media.json`. Mục nào chưa làm thì không
đưa vào file. Khi `SAI`, tự tìm nguyên nhân từ một khóa cụ thể trước khi mở đáp án.

Số khớp chưa đủ: chạy lại pipeline lần hai rồi chấm lại, và chấm với seed khác
(`generate.py --seed 11`) để chắc lời giải không vô tình đúng.

## Lớp 2 — Tự giải thích

Trả lời không nhìn tài liệu, nói thành tiếng hoặc viết ra:

1. Grain của từng bảng là gì? Điều gì làm nó sai?
2. Chạy lại bước này lần hai thì sao? Chết ở giữa thì sao?
3. Phương án khác là gì, và khi nào phương án đó tốt hơn?
4. Phần nào tôi suy luận mà chưa chạy thử?

Không trả lời được câu nào thì phần đó chưa đạt, dù con số đã khớp.

## Lớp 3 — Nhờ AI hoặc người khác phản biện

Dùng skill tương ứng trong [bảng của lộ trình](vinfast-8-week-plan.md#dùng-bộ-codex-skills-hiện-có),
hoặc prompt sau với công cụ bất kỳ:

```text
Review diff này theo cửa kiểm tra tuần N trong docs/learning/week-0N-*.md.
Với mỗi lỗi: nêu dữ liệu đầu vào cụ thể làm kết quả sai, và số sai là bao nhiêu.
Tách rõ điều đã chạy với điều suy luận. Chưa sửa code; hỏi tôi nguyên nhân trước.
```

Mỗi tuần ghi ít nhất một nhận định của AI mà bạn đã **kiểm tra và bác bỏ**, kèm bằng chứng.
JD có mục này: dùng AI coding assistant và review output một cách phản biện.

## Buổi review ngày 7

| Thời gian | Việc |
|---|---|
| 30 phút | Trả lời câu hỏi cuối bài của tuần, không mở tài liệu |
| 45 phút | Sửa điểm yếu nhất vừa lộ ra |
| 30 phút | Checkout sạch, chạy lại từ đầu, chấm bằng `check.py` |
| 15 phút | Ghi evidence, chấm điểm, mở PR |

Ôn cách quãng: mỗi ngày 7 lấy thêm một câu của tuần trước và một câu của ba tuần trước.

## Thang điểm

| Điểm | Nghĩa |
|---:|---|
| 0 | Chưa có hướng xử lý |
| 1 | Nhận ra khái niệm, chưa giải được tình huống |
| 2 | Đúng trường hợp thường, nêu được một rủi ro |
| 3 | Đúng cả trường hợp biên, có test và trade-off |
| 4 | Như mức 3, kèm lần chạy làm hỏng rồi khôi phục; nói rõ giới hạn |

**Đạt tuần:** mọi cửa kiểm tra có output thật và điểm từ 3. Có cửa ở mức 2 thì dùng buổi
review để sửa. Dưới 2 thì tuần sau dành ngày 1 học lại phần đó. Không tự hạ tiêu chí.

## Ghi evidence

Tạo `docs/learning/evidence/weekNN.md` trên nhánh học:

```markdown
# Week NN
- Commit, OS, versions:
- Data: seed, events, bytes
- Commands and output of check.py (run 1, run 2, second seed):
- Failure injected, state after failure, state after retry:
- Without AI: / With AI hints: / AI claim I rejected, and why:
- Score per gate: before help / after help
- Not verified yet:
```

Repo đang public. Không ghi điểm yếu cá nhân, tên công ty, dữ liệu thật hay credential
vào đây; giữ phần tự đánh giá riêng tư trong ghi chú ngoài repo.

## Theo dõi tiến độ

Trong learning log riêng, giữ một bảng: tuần, điểm từng cửa, số giờ thật, việc còn nợ. Trễ
hơn một tuần thì bỏ bài mở rộng trước, không bỏ cửa bắt buộc và không dồn hai tuần làm một.
