# Tuần 3 — ClickHouse nhiều shard

**JD:** vận hành cụm ClickHouse nhiều shard; chọn engine, partition key, sharding key; truy vấn và
load đúng, nhanh trên nhiều shard. **Nghiệm thu:** AC02.

Đầu ra: cùng dữ liệu tuần 2 chạy trên 2 shard, ra đúng cùng con số, và bạn chỉ ra được ba cách
làm nó sai mà không có lỗi nào hiện lên.

## Cài đặt tuần này

`docker compose up -d ch2`, chạy lại `smoke.py`, dòng cuối phải báo 2 shard. Tên cụm là `lab`. Tắt
Airflow nếu đang chạy. Nhánh `learn/week03-shards`.

## Lý thuyết cốt lõi

**Họ MergeTree.** `MergeTree` chỉ lưu và gộp. `ReplacingMergeTree(version)` khi gộp sẽ giữ bản có
version cao nhất trong các dòng **cùng `ORDER BY`**. `SummingMergeTree` và `AggregatingMergeTree`
gộp số liệu, nhưng cộng luôn cả bản trùng nên không dùng để sửa duplicate.

**Ba giới hạn của ReplacingMergeTree.** Việc gộp chạy ở nền, không hẹn giờ, nên lúc đọc vẫn có thể
còn bản cũ. Gộp chỉ diễn ra trong cùng một partition. Và chỉ trong cùng một shard. `FINAL` xử lý
được điều thứ nhất, và mặc định cả điều thứ hai, nhưng **không** xử lý được điều thứ ba.

**Shard và bảng Distributed.** Dữ liệu nằm ở bảng `_local` trên từng shard. Bảng `Distributed` không
chứa dữ liệu, chỉ chia insert theo sharding key và gộp kết quả đọc. Mặc định insert qua bảng này
là bất đồng bộ: lệnh trả về khi shard kia có thể chưa có dữ liệu.

**Chọn sharding key.** Ba tiêu chí, thường mâu thuẫn nhau: mọi version của cùng một event phải về
cùng shard; phân bố đều; truy vấn hay join nên nằm gọn trong một shard. Khóa phải **bất biến**: nếu
giá trị có thể đổi giữa các version, bản mới sẽ sang shard khác.

**Sharding key, partition key, ORDER BY.** Sharding key: dòng nằm ở *máy* nào. Partition key: dòng
nằm trong *nhóm part* nào, dùng để xóa hoặc thay cả khối. `ORDER BY`: thứ tự *bên trong* part, quyết
định tốc độ đọc.

**Join phân tán.** Join hai bảng Distributed bị từ chối theo mặc định. Hai lựa chọn: `GLOBAL JOIN` gửi
bảng bên phải tới mọi shard, đúng nhưng tốn bộ nhớ và mạng; join local chỉ đúng khi hai bảng chia
shard theo cùng khóa join. Chọn sai chế độ local thì kết quả **thiếu dòng mà không báo lỗi**.

**Sharding khác replication.** Sharding chia dữ liệu để tăng dung lượng và tốc độ. Replication nhân
bản để chịu lỗi. Lab 2×1 có sharding, không có replication: mất một shard là mất truy cập nửa dữ liệu.

## Bài tập theo ngày

### Ngày 1 — Engine và index thưa (2 giờ)

**Làm:** trên `ch1`, tạo ba bảng cùng dữ liệu 1 triệu event với ba `ORDER BY` khác nhau. Chạy cùng ba
truy vấn: một xe, một ngày, toàn bộ. Dùng `ReplacingMergeTree` và quan sát số dòng trước và sau
`OPTIMIZE`.

**Tự kiểm:** bảng `read_rows` lấy từ `system.query_log`. Dự đoán trước khi chạy, ghi lại chỗ đoán sai.
Đặt hai version vào hai partition khác nhau: `OPTIMIZE` còn mấy dòng, `FINAL` ra mấy dòng?

**Nộp:** bảng số đo và giải thích.

### Ngày 2 — EXPLAIN và bật cụm (1 + 1 giờ)

**Làm (1 giờ):** dùng `EXPLAIN indexes = 1` xem partition và granule bị loại. Viết một truy vấn đánh bại
index dù lọc đúng cột, rồi sửa.

**Làm (1 giờ):** bật `ch2`. Tạo bảng `_local` và `Distributed` bằng `ON CLUSTER lab`. Nạp dữ liệu, đếm
theo shard bằng `shardNum()`.

**Tự kiểm:** tổng hai shard bằng số dòng đã nạp. Đếm ngay sau insert rồi đếm lại: có khác không? Tìm
setting khiến insert chờ đủ shard.

### Ngày 3 — Chọn sharding key (2 giờ)

**Làm:** so sánh ba khóa: `rand()`, hash của xe, hash của dealer. Với mỗi khóa, đo độ lệch giữa hai
shard, và chạy `vehicle_daily_km`.

**Tự kiểm:** khóa nào làm `check.py` báo `SAI` khi dùng `FINAL`? Chỉ ra đúng `event_id` bị đếm hai lần và
nó nằm ở shard nào.

**Nộp:** bảng so sánh ba khóa.

### Ngày 4 — Mất shard và version khác shard (1 + 1 giờ)

**Làm (1 giờ):** `docker compose stop ch2` rồi truy vấn bảng Distributed. Lặp lại với
`skip_unavailable_shards = 1`. Bật lại và kiểm tra dữ liệu.

**Làm (1 giờ):** cố tình ghi version 1 vào `ch1`, version 2 vào `ch2`. Tìm hai cách truy vấn vẫn đúng dù
dữ liệu đã nằm sai chỗ, và nêu chi phí từng cách.

**Tự kiểm:** với `skip_unavailable_shards = 1`, truy vấn có báo lỗi không? Dashboard sẽ hiện gì? Viết một
kiểm tra phát hiện được tình huống này.

**Nộp:** runbook ngắn "mất một shard": dấu hiệu, kiểm tra, xử lý, xác nhận đã hồi phục.

### Ngày 5 — Join phân tán (2 giờ)

**Làm:** nạp `dealer_history.csv`. Join telemetry với lịch sử dealer theo event time. Thử join mặc định,
`GLOBAL JOIN`, join local khi cùng và khác sharding key.

**Tự kiểm:** `dealer_daily_km` khớp đáp án. Với mỗi cách, ghi kết quả là đúng, lỗi rõ ràng, hay **sai âm
thầm**. Xem lại `valid_to` sau khi nạp: năm bao nhiêu? Vì sao?

**Nộp:** bảng bốn cách join.

### Ngày 6 — Benchmark và ADR (2 giờ)

**Làm:** đo cùng bộ truy vấn trên 1 và 2 shard. Viết ADR chọn engine, partition key, sharding key,
`ORDER BY`, gồm phương án bị loại.

**Tự kiểm:** mỗi số đo có kích thước dữ liệu, số lần chạy và cấu hình. ADR có mục "điều gì sẽ khiến
quyết định này sai".

**Lưu ý:** hai container trên cùng một máy không cho thấy tăng tốc thật. Kết luận về *lượng dữ liệu đọc*,
đừng kết luận về tốc độ production.

### Ngày 7 — Review (2 giờ)

Theo [nhịp review](review-guide.md#buổi-review-ngày-7).

## Cửa kiểm tra

| Cửa | Điều kiện đạt |
|---|---|
| Đúng trên cụm | `telemetry`, `vehicle_daily_km`, `dealer_daily_km` đạt trên 2 shard |
| Retry | Insert lại cùng batch, KPI không tăng |
| Hiểu giới hạn | Dựng được ví dụ `FINAL` qua Distributed trả hai dòng cho một event |
| Mất shard | Phân biệt được lỗi rõ ràng với kết quả thiếu; có kiểm tra phát hiện |
| Quyết định | ADR có số đo và phương án bị loại |

## Bẫy hay gặp

- Nghĩ `OPTIMIZE ... FINAL` là bước thường trực trong pipeline. Nó viết lại dữ liệu và rất nặng.
- Đặt ngày vào `ORDER BY` của ReplacingMergeTree trong khi ngày đó có thể bị sửa: khóa đổi thì bản cũ
  không bao giờ bị thay.
- `DateTime` của ClickHouse chỉ tới năm 2106. `9999-12-31` bị đổi giá trị mà không có cảnh báo.

## Câu hỏi ngày 7

1. Vì sao `FINAL` trên bảng Distributed vẫn có thể trả hai version của cùng một event?
2. Chia shard theo dealer, một dealer chiếm 60% dữ liệu. Chuyện gì xảy ra? Đổi sang khóa nào và mất gì?
3. Khi nào join local trả thiếu dòng? Bạn phát hiện bằng cách nào nếu không có lỗi?
4. Cần thêm shard thứ ba cho cụm đang chạy. Dữ liệu cũ thì sao? Nêu một kế hoạch.
5. Partition theo ngày cho bảng 5 năm dữ liệu: ổn không? Dựa vào con số nào?

## Đọc thêm

- [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree),
  [Distributed engine](https://clickhouse.com/docs/engines/table-engines/special/distributed)
- [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier),
  [EXPLAIN](https://clickhouse.com/docs/sql-reference/statements/explain),
  [GLOBAL JOIN và distributed subqueries](https://clickhouse.com/docs/sql-reference/operators/in#distributed-subqueries)
