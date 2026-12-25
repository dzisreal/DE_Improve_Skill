# PR: Lộ trình bám JD, bài học chi tiết 8 tuần và lab chạy được

## Vấn đề

- PR #2 được merge vào `feat/global-de-skills-bootstrap` sau khi nhánh đó đã vào `main`, nên `main` chưa có lộ trình học.
- Lộ trình chưa ghi yêu cầu nào của JD dẫn tới nội dung nào, và còn bốn khoảng trống: file format và partitioning trên object
  storage; dbt chạy trên cụm nhiều shard; unstructured và Spark ở quy mô lớn hơn bộ nhớ; biến yêu cầu thành requirement.
- Chỉ tuần 1 có bài học theo ngày; chưa có lab để thực hành và chưa có cách tự chấm.

## Kết quả

Một checkout từ `main` có đủ lộ trình, bài học từng ngày, lab local và bộ chấm. Tổng thời lượng vẫn là 8 × 14 = 112 giờ.

## Thành phần

| Thành phần | Trách nhiệm |
|---|---|
| `docs/learning/vinfast-8-week-plan.md`, `vinfast-capstone.md` | Bảng yêu cầu JD → tuần → bằng chứng; bốn điều chỉnh nội dung; AC cập nhật |
| `docs/learning/week-01` … `week-08` | Lý thuyết, bài tập theo ngày, tự kiểm, cửa kiểm tra, câu hỏi ôn |
| `docs/learning/setup.md` | Cài đặt, kiểm tra, cập nhật, gỡ bỏ, xử lý lỗi |
| `docs/learning/review-guide.md` | Nhịp học, chấm ba lớp, thang điểm, mẫu evidence |
| `labs/compose.yaml`, `labs/clickhouse/`, `labs/spark/` | S3-compatible storage, ClickHouse 2 shard, Spark theo job |
| `labs/generate.py`, `labs/make_media.py` | Dữ liệu giả lập có seed, cài sẵn lỗi, kèm đáp án độc lập |
| `labs/check.py` | So kết quả người học với đáp án |
| `labs/smoke.py`, `labs/jobs/smoke.py`, `labs/airflow/airflow.sh`, `labs/dbt/` | Kiểm tra cài đặt; chạy Airflow; khung project dbt |
| `tests/test_labs.py` | Đối chiếu đáp án với một lời giải viết riêng; chạy trong CI hiện có |

## Quyết định và đánh đổi

- **Một PR, đi thẳng vào `main`:** tránh lặp lại lỗi merge chồng nhánh. Đổi lại diff lớn; commit được tách theo chủ đề để review.
- **Đáp án tính từ sự kiện gốc,** không tính ngược từ file raw, nên bắt được lỗi logic. Repo không kèm lời giải SQL, dbt, Spark, Airflow.
- **Spark trong Docker, Airflow và dbt qua `uv`:** không cần cài Java, và Airflow tách khỏi dependency của dbt. Đổi lại DAG gọi lệnh trên máy host,
  không giống cách triển khai production.
- **Keeper nhúng trong `ch1`:** tiết kiệm RAM. `ch1` dừng thì lệnh `ON CLUSTER` cũng dừng; lab không minh họa high availability.
- **dbt v1:** adapter ClickHouse hiện yêu cầu `dbt-core<2.0`.
- **ClickHouse 26.8:** nhánh LTS. Tag nhận bản vá, nên số patch có thể thay đổi giữa hai lần pull.

## Cài đặt và sử dụng

Linux và macOS: theo [setup](../learning/setup.md). Tuần 1 chỉ cần Python 3.9+. Bắt đầu từ mục "Học theo lộ trình" trong
[README](../../README.md).

## Kiểm chứng

Trên MacBook M1 16 GB, macOS, Docker 29.10, ngày 25/12/2026:

- `python3 -m unittest discover -s tests`: 13 test qua, gồm 5 test mới cho lab.
- Clone sạch rồi làm đúng theo `setup.md`: `smoke.py` với 1 và 2 shard, `dbt debug`, job Spark đọc S3, tạo dữ liệu và media đều chạy.
- Giải bộ dữ liệu bằng SQL trên 2 shard: tám mục của `check.py` đạt với seed 7 và 21. Lời giải này không được commit.
- dbt `distributed_incremental` với `delete+insert`: chạy lại kèm bản sửa cho đúng số, đọc từ hai shard như nhau.
- Spark với driver 1,5 GB, log khoảng 1 GB: kết quả khớp đáp án, spill 884 MB ra đĩa, 28 giây.
- Airflow 3.4.1 standalone: backfill hai ngày và DAG kích hoạt theo asset đều thành công.
- Các hành vi nêu trong bài (giới hạn của `FINAL`, join phân tán, mất shard, `DateTime` tràn, phân quyền, row policy, `DELETE`) đã chạy thử
  trên ClickHouse 26.8.
- 61 link nội bộ và 45 link ngoài hoạt động; mỗi tuần đủ 14 giờ.

## Giới hạn

- OpenMetadata chưa được cài thử cùng lab. Lab chưa chạy trên Linux; CI chỉ chạy bộ sinh dữ liệu và bộ chấm trên Linux và macOS.
- Bài tập chưa được một người học làm trọn, nên thời lượng từng ngày là ước tính.
- Spill trên một máy không thay cho kinh nghiệm chạy cluster. S3 local không chứng minh AWS IAM.

## Rollback

Revert merge commit của PR. Không có migration hay tài nguyên cloud. Người đã chạy lab gỡ bằng các bước trong
[setup](../learning/setup.md#cập-nhật-và-gỡ-bỏ). Bài làm trên nhánh học không bị ảnh hưởng.
