# Tuần 7 — Catalog, bảo mật, erasure và vận hành

**JD:** access control và quy tắc cho dữ liệu cá nhân; hỗ trợ yêu cầu xóa; data quality, lineage và metadata trong data catalog
(OpenMetadata hoặc tương tự), kể cả cho dữ liệu phi cấu trúc; runbook người khác làm theo được.
**Nghiệm thu:** AC06, AC07, AC08.

Đầu ra: tra được nguồn gốc mọi mart, analyst bị chặn đúng chỗ, và bạn chứng minh được một khách hàng đã bị xóa khỏi mọi lớp.

## Cài đặt tuần này

OpenMetadata cần nhiều RAM: **dừng Airflow và Spark trước**. Cài theo
[hướng dẫn Docker chính thức](https://docs.open-metadata.org/quick-start/local-docker-deployment), ghim đúng version đã tải
vào `labs/openmetadata/`, và chỉ mở cổng trên `127.0.0.1`. Bước này **chưa được chạy thử** cùng lab. Nếu thiếu RAM, dừng `ch2`, nạp
metadata từ `ch1` và artifacts của dbt; vẫn không đủ thì dùng một phiên máy cloud trong hạn mức của lộ trình. Nhánh
`learn/week07-governance`.

## Lý thuyết cốt lõi

**Catalog để trả lời câu hỏi.** Bảng này là gì, ai chịu trách nhiệm, lấy từ đâu, có tin được không, chứa dữ liệu nhạy cảm không.
Catalog không có owner và mô tả thì chỉ là danh sách bảng.

**Lineage.** Lineage tự động lấy từ dbt artifacts và lịch sử truy vấn. Nó thường đứt ở chỗ code tùy biến, ví dụ job Python đọc PDF; những
đoạn đó phải khai báo thủ công hoặc qua API. Ghi rõ đoạn nào tự động, đoạn nào thủ công.

**Phân loại và least privilege.** Gắn nhãn theo mức nhạy cảm, rồi cấp quyền theo vai trò chứ không theo từng người. Bắt đầu từ không có
quyền gì, chỉ thêm đúng thứ cần. Service account của pipeline cũng vậy.

**Phân quyền trên cụm ClickHouse.** Ba điều đã kiểm chứng trên lab (26.8):

- Đọc bảng Distributed cần quyền trên **cả** bảng đó và bảng `_local`. Cấp theo cột thì phải cấp giống nhau ở cả hai.
- Row policy phải đặt trên bảng `_local`. Đặt trên bảng Distributed thì truy vấn báo lỗi.
- Policy không mất theo khi drop database. Quên dọn thì policy cũ áp vào bảng mới cùng tên.

**Soft delete, xóa logic, erasure.** *Soft delete*: thêm cờ, dữ liệu còn nguyên. *Xóa logic*: truy vấn không thấy nữa, nhưng byte vẫn trên đĩa.
*Erasure*: không khôi phục được từ bất kỳ lớp nào. `DELETE` của ClickHouse thuộc loại giữa: lab cho thấy truy vấn trả 0 dòng trong khi part
vẫn giữ nguyên số dòng cho tới khi gộp lại. S3 bật versioning cũng vậy: xóa object chỉ thêm delete marker.

**Restore làm dữ liệu sống lại.** Backup chụp trước lúc xóa vẫn còn người đó. Vì vậy cần **deletion ledger**: danh sách định danh đã xóa, lưu
tách khỏi backup, và áp lại sau mỗi lần restore, trước khi mở cho người dùng.

**SLI, SLO, error budget.** *SLI* là số đo, ví dụ tuổi của dữ liệu mới nhất. *SLO* là mục tiêu cho số đó, ví dụ dưới 30 phút trong 99% thời gian.
*Error budget* là phần được phép lỡ, dùng để quyết định khi nào dừng làm tính năng để sửa độ ổn định.

**Data quality là quyết định, không phải biểu đồ.** Mỗi check cần ngưỡng, owner và hành động: chặn pipeline, quarantine, hay chỉ báo. Check không
ai xử lý thì nên bỏ. Bốn nhóm cơ bản: freshness, volume, schema, giá trị.

**Runbook.** Viết cho người trực lúc 3 giờ sáng chưa từng thấy hệ thống: triệu chứng, cách xác nhận, lệnh cụ thể, cách biết đã xong, khi nào gọi ai.

## Bài tập theo ngày

### Ngày 1 — Dựng catalog (2 giờ)

**Làm:** chạy OpenMetadata, nạp metadata ClickHouse và dbt artifacts của tuần 4.

**Tự kiểm:** tìm được `vehicle_daily_km` bằng thanh tìm kiếm, thấy mô tả grain từ dbt. Ghi RAM thực dùng.

### Ngày 2 — Lineage, gồm cả phi cấu trúc (2 giờ)

**Làm:** kiểm tra lineage tự động. Bổ sung đoạn file gốc → extracted → staging từ bảng mapping tuần 6. Gán owner cho mọi mart.

**Tự kiểm:** chọn ngẫu nhiên một cột mart, lần ngược tới nguồn trong catalog. Ghi rõ đoạn nào thủ công và ai phải cập nhật khi pipeline đổi.

### Ngày 3 — Phân loại và quyền (2 giờ)

**Làm:** phân loại các cột trong service order và media. Tạo role `analyst` và `pipeline`. Analyst không đọc được `customer_phone`, và chỉ
thấy dealer được giao. Rà lại secrets.

**Tự kiểm:** viết test **bị từ chối**: đăng nhập bằng analyst và thử đọc cột cấm qua bảng Distributed, qua bảng `_local`, và trên `ch2`. Nếu có AWS:
thử IAM policy chỉ đọc trên S3 thật với dữ liệu nhỏ, vì S3 local không chứng minh được IAM.

**Nộp:** ma trận vai trò × dữ liệu, kèm output từ chối.

### Ngày 4 — Erasure (2 giờ)

**Làm:** khách `C0042` yêu cầu xóa. Lập inventory mọi nơi có dữ liệu của họ, rồi xóa theo thứ tự hợp lý: S3 gồm mọi version, Parquet đã parse,
raw, staging, mart, quarantine, log.

**Tự kiểm:** truy vấn từng lớp cho 0 dòng. Chứng minh thêm ở mức vật lý: `system.parts`, `system.mutations`, và `list_object_versions` của S3. Các
số tổng hợp thay đổi ra sao, và điều đó có được chấp nhận không?

**Nộp:** biên bản xóa: phạm vi, thời điểm, bằng chứng, phần còn tồn tại và lý do.

### Ngày 5 — Restore, bắt đầu data quality (1 + 1 giờ)

**Làm (1 giờ):** backup **trước** khi xóa, xóa, rồi restore. Áp lại deletion ledger trước khi cấp quyền đọc.

**Làm (1 giờ):** thêm check freshness, volume, schema và giá trị cho luồng telemetry.

**Tự kiểm:** bỏ bước áp ledger thì `C0042` xuất hiện lại, và phải có một kiểm tra bắt được điều đó.

### Ngày 6 — SLO, cảnh báo, runbook (2 giờ)

**Làm:** chọn hai SLO. Lần lượt gây bốn sự cố: dữ liệu trễ, thiếu nửa số dòng, nguồn đổi kiểu cột, km âm hàng loạt. Viết runbook cho sự cố khó nhất.

**Tự kiểm:** mỗi sự cố kích hoạt **đúng** check, không kích hoạt nhầm check khác. Đưa runbook cho người khác, hoặc một phiên AI mới không có ngữ
cảnh, làm theo; họ kẹt ở đâu thì sửa ở đó.

### Ngày 7 — Review (2 giờ)

Theo [nhịp review](review-guide.md#buổi-review-ngày-7).

## Cửa kiểm tra

| Cửa | Điều kiện đạt |
|---|---|
| Catalog | Metadata và lineage nạp thật; owner đầy đủ; đoạn thủ công được ghi rõ |
| Quyền | Có output từ chối ở cả bảng Distributed, `_local` và cả hai shard |
| Erasure | 0 dòng ở mọi lớp, có bằng chứng vật lý |
| Restore | Ledger được áp lại; có kiểm tra bắt lỗi nếu quên |
| Quality | Bốn sự cố đều bị bắt đúng check, có owner và hành động |
| Runbook | Người khác làm theo được |

Lab mô phỏng quy trình kỹ thuật, không phải chứng nhận tuân thủ GDPR hay luật Việt Nam về dữ liệu cá nhân. Phạm vi pháp lý do bộ phận pháp chế quyết định.

## Câu hỏi ngày 7

1. Backup bất biến giữ 90 ngày, khách yêu cầu xóa hôm nay. Bạn trả lời thế nào cho đúng cả kỹ thuật lẫn cam kết?
2. Analyst cần thống kê theo khách nhưng không được biết khách là ai. Các lựa chọn và rủi ro của từng cách?
3. Mart trễ 45 phút, SLO là 30 phút. 15 phút đầu bạn làm gì, báo cho ai, nói gì?
4. Check volume báo giảm 40% vào ngày Tết. Sự cố hay bình thường? Thiết kế ngưỡng ra sao?
5. Lineage tự động thiếu một đoạn. Hậu quả cụ thể khi có người đổi schema nguồn là gì?

## Đọc thêm

- [OpenMetadata: ClickHouse connector](https://docs.open-metadata.org/connectors/database/clickhouse),
  [danh sách connector](https://docs.open-metadata.org/connectors)
- [ClickHouse: access rights](https://clickhouse.com/docs/operations/access-rights),
  [DELETE](https://clickhouse.com/docs/sql-reference/statements/delete),
  [backup và restore](https://clickhouse.com/docs/operations/backup)
- [Google SRE Book: service level objectives](https://sre.google/sre-book/service-level-objectives/),
  [AWS IAM best practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
