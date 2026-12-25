# Tuần 4 — dbt, dimensional model và SCD2 trên cụm

**JD:** thiết kế fact và slowly changing dimension bằng dbt trên ClickHouse, có test, tài liệu, grain rõ
ràng; các chiến lược incremental. **Nghiệm thu:** AC03.

Đầu ra: project dbt chạy trên **2 shard**, trong đó full rebuild = incremental = chạy lại = backfill.

## Cài đặt tuần này

Giữ `s3`, `ch1`, `ch2`. Khung project có sẵn ở `labs/dbt`, target `dev` trỏ vào cụm `lab`. Chạy
`dbt debug` như trong [setup](setup.md). Nhánh `learn/week04-dbt`.

## Lý thuyết cốt lõi

**dbt làm gì.** dbt biến file `SELECT` thành bảng và quản lý thứ tự phụ thuộc qua `ref()` và `source()`. dbt
không kéo dữ liệu về, không lập lịch. Phần extract thuộc tuần 2, phần lịch thuộc Airflow.

**Các lớp.** *Staging*: một model cho một nguồn, chỉ đổi tên, ép kiểu, chọn version. *Intermediate*: join và
logic dùng chung. *Mart*: fact và dimension cho người dùng. Mỗi quy tắc nghiệp vụ chỉ nằm ở một nơi.

**Fact và dimension.** Fact ghi sự việc đo được; dimension mô tả ngữ cảnh. Chốt grain của fact *trước* khi
chọn cột. Phân loại measure: cộng được theo mọi chiều (km), hoặc không cộng được (tỷ lệ, trung bình). Với
loại sau, lưu tử số và mẫu số rồi chia ở bước cuối; trung bình của các trung bình là sai.

**SCD2 trong model.** Mỗi phiên bản dimension có surrogate key riêng. Fact tra khóa này **theo event time** lúc
nạp. Khó nhất là thay đổi dimension đến muộn: khoảng hiệu lực cũ bị tách đôi, và fact đã nạp trong khoảng
đó phải tính lại.

**Incremental.** Lần đầu dựng cả bảng, các lần sau chỉ xử lý phần mới. `append` chỉ thêm, nên chạy lại là trùng.
`delete+insert` xóa theo `unique_key` rồi chèn, nên chạy lại vẫn đúng nếu khóa đúng. Câu hỏi quan trọng nhất
không phải strategy mà là **điều kiện lọc**: dòng nào được coi là mới, và dữ liệu đến muộn có lọt lưới không.

**Trên cụm nhiều shard.** Adapter có `distributed_table` và `distributed_incremental`, tự tạo bảng `_local` và bảng
Distributed. Tài liệu ClickHouse vẫn ghi hai loại này là *experimental*, và strategy `insert_overwrite` chưa hoạt động
đầy đủ với chúng. `sharding_key` mặc định là `rand()`, nên phải tự đặt; bài học tuần 3 cho biết vì sao.

**Test.** Generic test: `unique`, `not_null`, `relationships`, `accepted_values`. Singular test: một câu SQL trả về dòng vi
phạm. ClickHouse không ép unique, nên test là hàng rào duy nhất. Test luôn xanh thì chưa chứng minh được gì: phải
thấy nó đỏ khi dữ liệu sai.

## Bài tập theo ngày

### Ngày 1 — Source và staging (2 giờ)

**Làm:** khai báo source trỏ vào bảng raw tuần 2–3. Viết staging cho telemetry, service order và lịch sử dealer.

**Tự kiểm:** số dòng staging khớp `logical_events`. Xem SQL đã biên dịch trong `target/compiled` để biết dbt
thực sự chạy gì.

### Ngày 2 — Mart và grain của fact (1 + 1 giờ)

**Làm (1 giờ):** chuyển `vehicle_daily_km` sang dbt.

**Làm (1 giờ):** thiết kế trên giấy `fact_vehicle_event`, `fact_service_order`, `dim_dealer`,
`bridge_vehicle_dealer` hoặc phương án của bạn. Mỗi bảng một câu grain, khóa, loại measure.

**Tự kiểm:** với order mở lại sau khi đóng, "thời gian xử lý" là gì? Viết quy tắc trước khi viết SQL.

**Nộp:** sơ đồ và bảng grain.

### Ngày 3 — Incremental trên 2 shard (2 giờ)

**Làm:** `fact_vehicle_event` bằng `distributed_incremental`, tự chọn strategy, `unique_key`, `sharding_key` và điều kiện
lọc. Nạp từng `ingest_date` một.

**Tự kiểm:** so ba kết quả: `--full-refresh`; nạp từng ngày; nạp từng ngày rồi chạy lại ngày thứ 3. Cả ba phải bằng
nhau và khớp `check.py`. Đọc từ `ch1` và `ch2` cho cùng kết quả.

**Nếu adapter gây lỗi:** quản lý DDL bảng `_local` và Distributed bằng script có version, để dbt lo phần SQL và test.
Ghi lý do vào ADR.

**Nộp:** output ba cách nạp.

### Ngày 4 — SCD2 (2 giờ)

**Làm:** dimension dealer theo thời gian, join fact theo event time. Sau đó thêm một thay đổi đến muộn: xe `V001`
thực ra đã chuyển sang `D06` từ `2026-11-02T00:00:00Z`.

**Tự kiểm:** `dealer_daily_km` khớp trước khi thêm. Sau khi thêm: những ngày nào đổi số? Tổng km toàn hệ thống phải
giữ nguyên. Event đúng thời điểm chuyển dealer thuộc về ai?

**Nộp:** model và danh sách partition phải tính lại.

### Ngày 5 — Test và tài liệu (2 giờ)

**Làm:** test unique, not null, relationship; singular test cho khoảng SCD2 chồng nhau và khe hở; mô tả grain cho từng
model; `dbt docs generate`.

**Tự kiểm:** với **mỗi** test, chèn dữ liệu xấu để thấy nó đỏ. Test nào không làm đỏ được thì bỏ hoặc sửa.

**Nộp:** output đỏ và xanh; `manifest.json`, `catalog.json` để dùng ở tuần 7.

### Ngày 6 — Đối chiếu và review SQL do AI viết (1 + 1 giờ)

**Làm (1 giờ):** các mục về order: `orders_status`, `orders_closed`, `dealer_opened_orders`. Chú ý ngày nghiệp vụ là UTC+7.

**Làm (1 giờ):** nhờ AI viết model "thời gian xử lý trung bình theo dealer theo tuần", *không* mô tả bẫy nào. Review
như merge request của đồng nghiệp.

**Tự kiểm:** tìm ít nhất hai lỗi hoặc giả định ngầm, mỗi cái kèm dữ liệu làm lộ lỗi. Nếu AI làm đúng hết, chứng
minh bằng test.

### Ngày 7 — Review (2 giờ)

Theo [nhịp review](review-guide.md#buổi-review-ngày-7).

## Cửa kiểm tra

| Cửa | Điều kiện đạt |
|---|---|
| Tương đương | Full = incremental = chạy lại = backfill, trên 2 shard |
| Đúng số | Đạt cả sáu mục telemetry và order của `check.py` |
| SCD2 | Không chồng, không hở; thay đổi đến muộn được xử lý; tổng không đổi |
| Test có giá trị | Mỗi test từng đỏ vì dữ liệu xấu |
| Tài liệu | Mỗi model có grain; docs build được |

## Bẫy hay gặp

- Lọc incremental bằng `max(event_time)`: mất dữ liệu đến muộn. Đây là lỗi của tuần 1 quay lại dưới dạng dbt.
- `unique_key` đúng nhưng `sharding_key` lại là thuộc tính có thể thay đổi.
- Tính lại dimension mà quên fact đã gắn khóa cũ.

## Câu hỏi ngày 7

1. Grain của `fact_service_order` là gì? Vì sao không để mỗi lần đổi trạng thái một dòng? Khi nào nên?
2. `delete+insert` chết sau khi xóa, trước khi chèn. Bảng ở trạng thái nào? Ai nhìn thấy?
3. Dimension thay đổi muộn 5 ngày. Mô tả chính xác những gì phải chạy lại.
4. Khi nào không nên dùng incremental?
5. Hai dashboard ra hai số doanh thu khác nhau. Bạn tìm nguyên nhân theo thứ tự nào?

## Đọc thêm

- [dbt: incremental models](https://docs.getdbt.com/docs/build/incremental-models),
  [data tests](https://docs.getdbt.com/docs/build/data-tests)
- [dbt-clickhouse: materializations](https://clickhouse.com/docs/integrations/dbt/materializations)
- [Kimball: dimensional modeling techniques](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/)
