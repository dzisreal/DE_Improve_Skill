# Tuần 5 — Airflow và Spark

**JD:** thiết kế DAG, lịch, retry, idempotency, không làm việc nặng lúc parse; PySpark với partition, join,
shuffle, dedup, window trên dữ liệu lớn. **Nghiệm thu:** AC04.

Đầu ra: DAG chạy S3 → Spark → ClickHouse → dbt theo ngày. Giết giữa chừng rồi chạy lại vẫn đúng số.

## Cài đặt tuần này

`./airflow/airflow.sh` (Airflow 3.4, cổng 8089) và `docker compose run --rm spark labs/jobs/smoke.py`, xem
[setup](setup.md). Thêm DAG vào `labs/airflow/dags/`, job Spark vào `labs/jobs/`. Nhánh
`learn/week05-airflow-spark`.

## Lý thuyết cốt lõi

**Airflow là bộ điều phối.** Nó quyết định *khi nào* và *theo thứ tự nào*, còn việc nặng thuộc về Spark,
ClickHouse, dbt. File DAG được scheduler đọc lại liên tục, nên code ở cấp module mà gọi API, đọc S3 hay truy
vấn database sẽ chạy hàng nghìn lần mỗi ngày. Đặt việc đó bên trong task.

**Ngày của dữ liệu, không phải ngày chạy.** Task dùng `datetime.now()` thì backfill ra dữ liệu của hôm nay. Mỗi
run phải nhận ngày cần xử lý từ Airflow, ví dụ `{{ ds }}`.

**Airflow 3 khác Airflow 2 ở đâu.** Phần lớn bài trên mạng viết cho bản 2. Những điểm dễ sai, đã kiểm chứng trên
lab này với 3.4.1:

- `schedule="@daily"` dùng `CronTriggerTimetable`: `data_interval_start` **bằng** `data_interval_end`. Ở Airflow 2,
  đó là một khoảng dài một ngày. Muốn hành vi cũ thì khai báo `CronDataIntervalTimetable`.
- `Dataset` đổi tên thành `Asset`. Import từ `airflow.sdk`.
- Run do asset kích hoạt không có `logical_date`, nên không dùng `{{ ds }}` ở đó. Ngày phải được truyền theo cách khác.

**Lịch, catchup, backfill.** *Catchup*: tự chạy bù các kỳ đã lỡ khi bật DAG. *Backfill*: chủ động chạy lại một
khoảng ngày. Cả hai chỉ an toàn khi task idempotent, và cần giới hạn số run song song để không làm nghẽn nguồn.

**Retry.** Retry chữa lỗi tạm thời, không chữa lỗi dữ liệu. Đặt số lần, khoảng chờ và timeout. Retry một task không
idempotent là cách nhanh nhất để nhân đôi dữ liệu.

**Spark thực thi thế nào.** Transformation chỉ dựng kế hoạch; action mới chạy. Job chia thành stage tại mỗi **shuffle**,
tức lúc dữ liệu phải đi sang partition khác để `groupBy`, `join`, `distinct` hay window. Shuffle là phần đắt nhất.
Khi partition không vừa bộ nhớ, Spark ghi tạm ra đĩa, gọi là *spill*.

**Join và skew.** Bảng nhỏ được gửi tới mọi executor (*broadcast*), không cần shuffle. Hai bảng lớn thì shuffle cả hai
rồi *sort-merge*. Skew là khi một khóa chiếm phần lớn dữ liệu: một task chạy mãi trong khi các task khác đã xong. Dấu
hiệu nằm ở chênh lệch giữa median và max trong Spark UI. Adaptive Query Execution tự xử lý một phần, không phải tất cả.

**Dedup.** `dropDuplicates` giữ một dòng *bất kỳ*. Muốn giữ đúng version cao nhất thì dùng window có sắp xếp.

**Ghi ra sink.** Ghi Parquet với `mode("overwrite")` mặc định xóa **mọi** partition đích, không chỉ partition đang ghi.
Cần chế độ ghi đè động để thay đúng một ngày. Nạp vào ClickHouse qua nhiều insert thì không có transaction chung: chết
giữa chừng sẽ để lại một nửa.

## Bài tập theo ngày

### Ngày 1 — DAG đầu tiên (2 giờ)

**Làm:** DAG hằng ngày gọi CLI của tuần 2 cho một `ingest_date`. Đặt retry, timeout, `max_active_runs`. Viết một phiên
bản *sai* có truy vấn ở cấp module, đo thời gian parse, rồi sửa.

**Tự kiểm:** `./airflow/airflow.sh dags list-import-errors` rỗng. In `data_interval_start`, `data_interval_end`, `ds` của một
run và giải thích từng giá trị.

**Nộp:** DAG và số đo thời gian parse trước, sau.

### Ngày 2 — Backfill; đọc kế hoạch Spark (1 + 1 giờ)

**Làm (1 giờ):** backfill ba ngày bằng `backfill create`, chạy hai lần. Tắt mạng hoặc dừng `s3` để xem retry.

**Làm (1 giờ):** viết job Spark đọc telemetry từ `s3a://`. Dùng `explain()` để tìm `Exchange` trước và sau khi thêm
`groupBy`.

**Tự kiểm:** backfill lần hai không đổi `check.py`. Chỉ ra stage nào sinh ra từ shuffle nào.

### Ngày 3 — Dedup, window, partition (2 giờ)

**Làm:** chọn version bằng window. Ghi Parquet partition theo ngày sao cho chạy lại một ngày không đụng ngày khác. Thử
`--events 1000000` với `spark.sql.shuffle.partitions` là 4, 16, 200.

**Tự kiểm:** ghi lại một ngày rồi so checksum hoặc số dòng của các ngày còn lại. So `dropDuplicates` với window: tổng km
lệch bao nhiêu?

**Nộp:** bảng số partition, thời gian, kích thước file output.

### Ngày 4 — Skew và bắt đầu tích hợp (1 + 1 giờ)

**Làm (1 giờ):** join telemetry với lịch sử dealer, tắt broadcast và AQE để thấy skew của `D01`. Bật lại từng cái, đo từng bước.

**Làm (1 giờ):** task nạp Parquet từ S3 vào ClickHouse theo ngày.

**Tự kiểm:** chụp thời gian task median và max. Nói được khi nào salting đáng làm, khi nào không.

### Ngày 5 — Tích hợp trọn luồng (2 giờ)

**Làm:** DAG gồm ingest → Spark → load → dbt build → chấm kết quả. Task Spark dùng
`docker compose run --rm -T spark ...`; task dbt dùng `uv run`. Mật khẩu lấy từ môi trường, không nằm trong DAG.

**Tự kiểm:** chạy trọn 7 ngày, các mục telemetry đạt. dbt test đỏ thì DAG phải dừng, không cho mart xấu đi tiếp.

### Ngày 6 — Giết giữa chừng (2 giờ)

**Làm:** ba lần phá hoại: `docker kill` container Spark khi đang ghi; làm bước nạp ClickHouse lỗi sau khi đã nạp nửa số
file; dừng `ch2` lúc dbt đang chạy.

**Tự kiểm:** với mỗi lần, ghi trạng thái dữ liệu **ngay sau lỗi, trước khi retry**. Người đọc mart lúc đó thấy gì? Sau
retry, `check.py` đạt mà không cần dọn tay.

**Nộp:** bảng: điểm chết, dữ liệu còn lại, cơ chế khôi phục.

### Ngày 7 — Review (2 giờ)

Theo [nhịp review](review-guide.md#buổi-review-ngày-7).

## Cửa kiểm tra

| Cửa | Điều kiện đạt |
|---|---|
| Parse | Không I/O lúc parse; có số đo |
| Idempotent | Chạy lại và backfill một ngày không đổi ngày khác |
| Khôi phục | Ba điểm chết đều hồi phục chỉ bằng retry |
| Spark | Chỉ ra shuffle và skew bằng plan và UI, không bằng cảm giác |
| An toàn | Không có mật khẩu trong DAG hay log của task |

## Bẫy hay gặp

- Chép DAG Airflow 2 và tin rằng `data_interval` vẫn là khoảng một ngày.
- Dấu `{{ }}` trong lệnh shell, ví dụ `docker ... --format`, bị Airflow hiểu là template.
- Backfill 7 ngày song song khiến Spark và ClickHouse hết RAM trên máy 16 GB.

## Câu hỏi ngày 7

1. DAG chạy lúc 01:00, dữ liệu nguồn hôm nay tới lúc 03:00. Bạn sửa bằng cách nào? Nêu hai phương án.
2. Task báo thành công nhưng mart thiếu một ngày. Bạn điều tra theo thứ tự nào?
3. 199 task xong sau 10 giây, task thứ 200 chạy 20 phút. Nguyên nhân có thể và cách xác nhận?
4. Vì sao retry có thể làm sai dữ liệu? Cho ví dụ từ chính lab.
5. Backfill một năm dữ liệu trong khi pipeline hằng ngày vẫn chạy: bạn lên kế hoạch ra sao?

## Đọc thêm

- [Airflow: best practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html),
  [timetables](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/timetable.html)
- [Spark: SQL performance tuning](https://spark.apache.org/docs/latest/sql-performance-tuning.html),
  [web UI](https://spark.apache.org/docs/latest/web-ui.html)
