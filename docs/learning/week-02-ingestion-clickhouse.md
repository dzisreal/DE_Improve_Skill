# Tuần 2 — Ingestion, file format và ClickHouse một node

**JD:** đưa dữ liệu từ S3 qua raw, staging, mart; Python có type, test, đóng gói; chọn file
format và partitioning trên object storage. **Nghiệm thu:** AC01, một phần AC10.

Đầu ra: một lệnh đưa trọn dữ liệu từ `labs/data/raw` lên S3, qua ClickHouse, tới mart
`vehicle_daily_km`; chạy lại lần hai cho cùng kết quả.

## Cài đặt tuần này

Làm theo [setup](setup.md) tới bước bật `s3` và `ch1`, rồi tạo dữ liệu bằng
`python3 generate.py`. Tạo nhánh `learn/week02-ingestion`.

## Lý thuyết cốt lõi

**Object storage không phải filesystem.** Không có thư mục, chỉ có key; `ingest_date=2026-11-01/`
là quy ước trong tên. Không có rename nguyên tử: "ghi tạm rồi đổi tên" thực chất là copy và
xóa. Một object thì được ghi trọn hoặc không có gì, nhưng *một batch nhiều object* thì
không. Vì vậy cần **manifest** hoặc dấu hoàn tất để người đọc biết batch nào đã đủ.

**Raw bất biến.** Giữ nguyên file gốc để sửa được lỗi parser về sau. Kèm provenance cho mỗi
dòng: file nguồn, số dòng, batch, thời điểm nạp. Thiếu provenance thì không trả lời được "số
này từ đâu ra".

**Data contract.** Thỏa thuận với chủ nguồn, tối thiểu gồm: grain, khóa, cột nào cho biết bản
ghi đã đổi, lịch gửi, độ trễ tối đa, cách báo khi đổi schema, người chịu trách nhiệm.

**JSON Lines và Parquet.** JSON Lines đọc từng dòng, dễ gỡ lỗi, không có schema. Parquet lưu
theo cột, nén tốt, có schema và thống kê min/max cho từng row group nên bỏ qua được phần
không cần. Đổi lại, Parquet không ghi nối từng dòng và khó đọc bằng mắt. Mẫu thường gặp: raw
giữ định dạng nguồn, lớp đã parse dùng Parquet.

**Partition và file nhỏ.** Partition giúp bỏ qua dữ liệu khi truy vấn lọc đúng cột đó. Chia
quá mịn sinh hàng nghìn file nhỏ: chi phí liệt kê, mở file và đọc metadata lớn hơn chi phí
đọc dữ liệu. Chọn cột theo cách *truy vấn và chạy lại*, không theo cột có sẵn. Partition theo
ngày nhận thì chạy lại một batch rất gọn; theo ngày event thì truy vấn nghiệp vụ gọn nhưng dữ
liệu muộn sẽ sửa partition cũ.

**MergeTree.** Mỗi lần insert tạo một *part* đã sắp xếp theo `ORDER BY`; ClickHouse gộp part ở
nền. Primary index là index thưa: mặc định một mốc cho mỗi 8192 dòng, nên `ORDER BY` quyết
định đọc bao nhiêu dữ liệu, còn **không bảo đảm duy nhất**. Insert từng dòng tạo quá nhiều
part và sẽ bị từ chối; hãy insert theo lô.

**Config tách khỏi code.** Cùng một code chạy ở dev và prod, khác nhau ở biến môi trường. Mật
khẩu không bao giờ nằm trong Git, kể cả mật khẩu lab.

## Bài tập theo ngày

### Ngày 1 — Contract và raw trên S3 (2 giờ)

**Làm:** viết contract cho telemetry và service order, tự suy ra từ dữ liệu trong `data/raw`.
Viết script upload lên bucket `lake`, key giữ `ingest_date`, kèm manifest (tên file, số byte,
checksum, số dòng).

**Tự kiểm:** chạy hai lần không tạo object thừa. Ngắt giữa chừng: người đọc phân biệt được
batch chưa đủ bằng cách nào? Sửa một byte trong file nguồn: manifest phát hiện không?

**Nộp:** hai file contract, script, ví dụ manifest.

### Ngày 2 — So sánh file format, bắt đầu package (1 + 1 giờ)

**Làm (1 giờ):** tạo dữ liệu lớn hơn bằng `--events 1000000`, rồi so sánh JSON Lines, Parquet
partition theo ngày, và Parquet partition theo ngày *và* xe. Đo số file, tổng dung lượng, thời
gian đọc một xe trong một ngày.

**Làm (1 giờ):** dựng package `src/de_lab/` với `parse`, `io`, `cli`; chuyển
`normalize_line` của tuần 1 vào.

**Tự kiểm:** bảng số đo có ba cách và một câu kết luận có điều kiện áp dụng. Đo ba lần, vì lần
đầu thường chậm do cache.

**Nộp:** ADR ngắn về file format và partition layout.

### Ngày 3 — Package có type và test (2 giờ)

**Làm:** transform thuần, không chạm S3; I/O truyền từ ngoài vào. Type hint đầy đủ. Viết ra
hai output: bản ghi hợp lệ dạng Parquet, quarantine kèm `error_code` và vị trí.

**Tự kiểm:** `uv run mypy` và `uv run pytest` qua. Test transform chạy được khi Docker tắt. Số
dòng: hợp lệ + quarantine = raw.

**Nộp:** package và test, gồm test cho từng loại lỗi có trong dữ liệu.

### Ngày 4 — Bảng raw và staging trong ClickHouse (2 giờ)

**Làm:** tạo bảng raw có provenance; nạp Parquet bằng table function `s3()`. Thiết kế `ORDER BY`
cho truy vấn theo xe và khoảng ngày. Viết staging chọn đúng một version cho mỗi event.

**Tự kiểm:** `raw_lines`, `quarantined`, `logical_events` khớp `check.py`. Thử chọn bản mới nhất
theo `ingested_at` thay vì `version`: tổng km lệch bao nhiêu, vì sao?

**Nộp:** DDL kèm lý do chọn từng khóa.

### Ngày 5 — Mart, đối chiếu và replay (2 giờ)

**Làm:** mart theo xe/ngày. Thiết kế cách nạp để chạy lại một `ingest_date` không nhân đôi. Gom
thành một lệnh chạy cả luồng.

**Tự kiểm:** `check.py` đạt cho `telemetry` và `vehicle_daily_km` ở lần chạy 1 và lần chạy 2. Nạp
các ngày theo thứ tự đảo ngược vẫn đúng.

**Nộp:** output của hai lần chạy và sơ đồ luồng.

### Ngày 6 — Config và CI (2 giờ)

**Làm:** đưa mọi host, bucket, database ra biến môi trường. Thêm job CI chạy lint, type check và
test không cần Docker.

**Tự kiểm:** `git grep` không thấy mật khẩu hay `localhost` trong `src/`. Mở PR có test cố tình hỏng:
CI phải đỏ. Thiếu một biến môi trường: chương trình dừng ngay với tên biến, không chạy nửa chừng.

**Nộp:** workflow CI và link lần chạy đỏ, lần chạy xanh.

### Ngày 7 — Review (2 giờ)

Theo [nhịp review](review-guide.md#buổi-review-ngày-7).

## Cửa kiểm tra

| Cửa | Điều kiện đạt |
|---|---|
| Đúng số | `check.py` đạt với hai seed khác nhau |
| Replay | Chạy lại toàn bộ, hoặc một ngày bất kỳ: kết quả không đổi |
| Provenance | Từ một dòng mart lần ngược được tới file và dòng gốc |
| File format | Quyết định có số đo, nêu khi nào nên chọn khác |
| Engineering | Type check, test, CI chạy; không có giá trị hard-code |

## Bẫy hay gặp

- Coi `ORDER BY` là unique constraint. Insert hai lần sẽ có hai dòng.
- Gọi ClickHouse từ máy host bằng `localhost:8123`, nhưng để ClickHouse đọc S3 thì phải dùng
  `http://s3:8333`, vì lệnh đó chạy bên trong Docker.
- Kết luận từ benchmark 10 nghìn dòng. Kích thước nhỏ che hết khác biệt giữa các format.

## Câu hỏi ngày 7

1. Batch gồm 10 file, chết sau file thứ 6. Người đọc thấy gì, và bạn ngăn điều đó thế nào?
2. Vì sao Parquet đọc nhanh hơn khi chỉ lấy 2 trên 30 cột? Khi nào lợi thế này biến mất?
3. Nguồn thêm một cột mới mà không báo. Pipeline của bạn làm gì? Nên làm gì?
4. `ORDER BY (vehicle_id, event_time)` và `ORDER BY (event_time, vehicle_id)`: mỗi cách tốt
   cho truy vấn nào?
5. Partition theo ngày nhận hay ngày event? Bảo vệ lựa chọn khi có 3% dữ liệu đến muộn 2 ngày.

## Đọc thêm

- [ClickHouse: MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree),
  [s3 table function](https://clickhouse.com/docs/sql-reference/table-functions/s3)
- [Apache Parquet: file format](https://parquet.apache.org/docs/file-format/)
- [uv: projects](https://docs.astral.sh/uv/guides/projects/), [mypy: getting started](https://mypy.readthedocs.io/en/stable/getting_started.html)
