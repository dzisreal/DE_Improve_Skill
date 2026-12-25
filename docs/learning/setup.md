# Cài lab cho tuần 2–8

Tuần 1 chỉ cần Python, chưa phải cài gì ở đây. Lệnh giống nhau trên Linux và macOS.
Tất cả chạy local với dữ liệu giả lập; cổng chỉ mở trên `127.0.0.1`.

## Thành phần và thời điểm cần

| Thành phần | Dùng từ | Chạy ở đâu | Bộ nhớ |
|---|---|---|---|
| S3-compatible storage (SeaweedFS 4.59) | Tuần 2 | Docker, cổng 8333 | giới hạn 768 MB |
| ClickHouse 26.8, shard 1 (`ch1`) | Tuần 2 | Docker, cổng 8123 | giới hạn 2 GB |
| ClickHouse shard 2 (`ch2`) | Tuần 3 | Docker, cổng 8124 | giới hạn 2 GB |
| Python 3.13, dbt-core 1.12, dbt-clickhouse 1.10 | Tuần 2 | `uv`, thư mục `labs/.venv` | theo lệnh |
| Spark 4.3 | Tuần 5 | Docker, chạy theo job, UI cổng 4040 | giới hạn 3 GB |
| Airflow 3.4 | Tuần 5 | `uv`, thư mục `labs/airflow/.venv` | đo được khoảng 700 MB |
| OpenMetadata | Tuần 7 | Docker, xem bài tuần 7 | chạy riêng |

dbt v2 đã phát hành nhưng `dbt-clickhouse` 1.10.4 yêu cầu `dbt-core<2.0`, nên lab giữ v1.
Khi tra tài liệu dbt, chọn đúng version.

## Yêu cầu máy

- Docker có Compose v2: Docker Desktop trên macOS, Docker Engine trên Linux. Cấp cho
  Docker khoảng 8 GB RAM.
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/): `brew install uv`
  hoặc bộ cài trên trang chính thức. `uv` tự tải Python 3.13 nếu thiếu.
- Còn trống ít nhất 15 GB: image khoảng 4,5 GB, connector S3 của Spark khoảng 1,3 GB,
  môi trường Python khoảng 0,8 GB, phần còn lại cho dữ liệu.
- Không cần Java trên máy: Spark chạy trong Docker.

**macOS:** không đặt repo trong `Documents` hay `Desktop` nếu iCloud đang đồng bộ hai thư
mục đó. iCloud có thể đẩy file khỏi máy, khiến Docker, Git và dbt báo lỗi khi đọc. Dùng
`~/dev` chẳng hạn.

## Cài và kiểm tra

```sh
mkdir -p ~/dev && cd ~/dev
git clone https://github.com/dzisreal/DE_Improve_Skill.git
cd DE_Improve_Skill/labs
cp .env.example .env
```

Mở `.env`, đổi các giá trị `change-me`. File này đã được gitignore. Rồi chạy:

```sh
uv sync
docker compose up -d s3 ch1
uv run --env-file .env python smoke.py
```

Kết quả mong đợi: hai dòng `OK` cho S3 và ClickHouse, và một dòng nhắc `ch2` chưa chạy.
Từ tuần 3, bật thêm shard 2 rồi chạy lại, dòng cuối phải là `Cụm lab có 2 shard`:

```sh
docker compose up -d ch2
uv run --env-file .env python smoke.py
```

Kiểm tra dbt (tuần 4) và Spark (tuần 5):

```sh
cd dbt && uv run --env-file ../.env dbt debug --profiles-dir . && cd ..
docker compose run --rm spark labs/jobs/smoke.py
```

Lần đầu Spark tải connector S3, mất khoảng một phút; các lần sau dùng lại từ volume.
Airflow (tuần 5) tự cài ở lần chạy đầu. Tài khoản đăng nhập được in trong terminal:

```sh
./airflow/airflow.sh
```

## Tạo dữ liệu và chấm kết quả

```sh
python3 generate.py
uv run python make_media.py
python3 check.py results/week02.json
```

- `generate.py` tạo telemetry, service order, lịch sử dealer và log trong `data/raw/`, có
  cài sẵn bản trùng, bản sửa, dữ liệu đến muộn và dòng hỏng. Cùng seed cho cùng dữ liệu.
- `data/expected.json` là đáp án, tính từ sự kiện gốc chứ không tính ngược từ file raw.
  **Tự làm xong mới mở.** `tests/test_labs.py` cũng chứa một phần lời giải.
- `make_media.py` tạo PDF, ảnh, audio, video cho tuần 6. Chạy lại `generate.py` sẽ xóa
  `data/raw/`, nên cần chạy lại `make_media.py` sau đó.
- Quy mô: `--events 1000000` cho benchmark, `--log-lines 5000000` tạo khoảng 1 GB log.

Cách ghi file kết quả ở [hướng dẫn review](review-guide.md).

## Lệnh hay dùng

```sh
docker compose exec ch1 sh -c 'clickhouse-client --user "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD"'
docker compose ps
docker stats --no-stream
docker compose stop
```

`docker compose stop` giữ dữ liệu. `docker compose --profile jobs down -v` **xóa toàn bộ dữ
liệu lab** trong S3, ClickHouse và cache Spark; chỉ dùng khi muốn làm lại từ đầu. Không dùng
`docker system prune` vì lệnh đó ảnh hưởng cả project khác.

## Cập nhật và gỡ bỏ

Đổi version là một PR riêng: sửa `compose.yaml`, `pyproject.toml` hoặc `airflow.sh`, chạy
`uv lock`, rồi chạy lại các bước kiểm tra ở trên. Để gỡ lab: chạy `docker compose --profile jobs down -v`
trong `labs/`, xóa `labs/.venv` và `labs/airflow/.venv`, rồi xóa ba image có trong
`compose.yaml` bằng `docker image rm`.

## Lỗi thường gặp

| Biểu hiện | Cách xử lý |
|---|---|
| `copy .env.example to .env` | Chưa tạo `.env`, hoặc đang chạy lệnh ngoài thư mục `labs/` |
| `port is already allocated` | Tìm tiến trình đang giữ cổng; đổi số bên trái trong `ports`, và cổng tương ứng trong `.env` |
| `Resource deadlock avoided` trên macOS | File đã bị iCloud đẩy khỏi máy; chuyển repo ra ngoài thư mục đồng bộ |
| Lệnh `ON CLUSTER` treo hoặc timeout | `ch1` giữ Keeper, `ch2` phải đang chạy; xem `docker compose ps` |
| ClickHouse không đọc được `localhost:8333` | Bên trong Docker dùng `http://s3:8333`; `localhost` chỉ dùng từ máy host |
| Container thoát với mã 137 | Thiếu RAM: dừng Airflow hoặc catalog, giảm dữ liệu, rồi mới tăng `mem_limit` |
| Airflow báo lỗi 503 khi cài | GitHub tạm lỗi khi tải constraints; chạy lại lệnh |

## Đã kiểm tra tới đâu

Ngày 25/12/2026, trên MacBook M1 16 GB, macOS, Docker 29.10: cụm 2 shard, S3 versioning, Spark
đọc/ghi S3, dbt chạy `distributed_incremental` trên 2 shard, và Airflow backfill cùng DAG theo asset.
Chưa kiểm tra trên Linux. OpenMetadata chưa được chạy thử cùng lab này.
