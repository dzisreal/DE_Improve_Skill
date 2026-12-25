# Tuần 6 — Dữ liệu phi cấu trúc

**JD:** parse text, tài liệu, log, ảnh, audio, video ở quy mô lớn; trích metadata và thuộc tính; đưa vào raw, staging,
mart để analyst và AI dùng được. **Nghiệm thu:** AC05.

Đầu ra: hỏi được bằng SQL "xe `V005` có mã lỗi nào, trong log, tài liệu và media nào", truy ngược được tới file gốc.

## Cài đặt tuần này

Thư viện đã có trong `labs/pyproject.toml`: `pypdf`, `pillow`, `av` (kèm sẵn FFmpeg). Tạo file mẫu, gồm cả file hỏng:

```sh
python3 generate.py --log-lines 5000000
uv run python make_media.py
```

Lệnh đầu tạo khoảng 1 GB log, mất chừng 30 giây trên M1. Chạy đúng thứ tự này, vì `generate.py` xóa `data/raw`.
Nhánh `learn/week06-unstructured`.

## Lý thuyết cốt lõi

**Hai loại trích xuất.** *Metadata*: thứ mô tả file, như kích thước, thời lượng, codec. *Nội dung*: thứ nằm bên trong, như
text của PDF, lời nói trong audio. Metadata rẻ và chắc chắn. Nội dung thường đắt, có sai số, và phụ thuộc model.

**Định danh.** Tên file không phải định danh, vì cùng key có thể bị ghi đè nội dung khác. Dùng phiên bản object hoặc checksum.
Kết quả trích xuất có khóa: *phiên bản nguồn × phiên bản extractor × trang hoặc đoạn*. Nhờ vậy, đổi parser tạo kết quả mới
cạnh kết quả cũ, so sánh được và quay lại được.

**Contract cho extractor.** Mỗi file vào phải ra đúng một trong ba: `succeeded`, `failed` kèm mã lỗi, hoặc `pending`. Không có file
biến mất trong im lặng. Một file hỏng không được làm hỏng cả batch.

**Không tin đuôi file.** Xác định loại bằng nội dung, thường là vài byte đầu. File từ bên ngoài là dữ liệu không đáng tin: giới hạn
kích thước, thời gian, số trang; không thực thi nội dung bên trong.

**Log ở quy mô lớn.** Regex trên text là việc CPU, chia song song tốt. Bước bỏ dòng lặp mới cần shuffle và ăn bộ nhớ. File nén
gzip không chia nhỏ được: một file 10 GB chỉ một task đọc. Trích sớm các cột cần dùng rồi ghi Parquet, để lần sau không parse lại.

**Dữ liệu cá nhân ẩn.** EXIF của ảnh có thể chứa tên, vị trí. Log và tài liệu có số điện thoại. Phân loại ngay lúc trích, và không đưa
nội dung thô vào log của pipeline.

**Chuẩn bị cho AI.** Embedding, RAG hay train model đều cần cùng nền: text sạch, chia đoạn có ý nghĩa, metadata để lọc, nguồn
để trích dẫn, và cách xóa khi có yêu cầu. Thiếu nền đó thì demo RAG chạy được nhưng không vận hành được.

## Bài tập theo ngày

### Ngày 1 — Contract và manifest (2 giờ)

**Làm:** thiết kế bảng `asset_manifest` và `extracted_asset`. Bật versioning cho bucket, upload cùng key hai nội dung khác nhau.

**Tự kiểm:** manifest có hai dòng cho hai phiên bản. Upload lại đúng nội dung cũ: thiết kế của bạn coi đó là gì, vì sao?

**Nộp:** contract với grain, khóa, trạng thái, mã lỗi.

### Ngày 2 — Log bằng PySpark (2 giờ)

**Làm:** đọc log từ S3, parse, tách dòng hỏng, bỏ dòng lặp, ghi Parquet theo ngày. Giữ giới hạn bộ nhớ mặc định của lab.

**Tự kiểm:** `logs` và `logs_by_code` khớp. Mở `http://localhost:4040` khi job chạy, tìm cột *Spill*; trên M1, một cách làm thông thường
spill khoảng 0,9 GB. Giảm spill bằng ít nhất một thay đổi *không phải* tăng RAM, và đo lại.

**Nộp:** số đo trước và sau.

### Ngày 3 — PDF, và chạy qua DAG (2 giờ)

**Làm:** trích text từng trang PDF, tìm mã lỗi, gắn số trang. Đưa job log và PDF vào DAG tuần 5.

**Tự kiểm:** backfill một ngày log, các ngày khác giữ nguyên. Thêm một PDF chỉ có ảnh scan: extractor trả gì? Kết quả rỗng có bị coi
là thành công không?

### Ngày 4 — Ảnh, audio, video (2 giờ)

**Làm:** trích MIME thật, kích thước, codec, thời lượng. Gộp về một schema chung cộng phần riêng từng loại.

**Tự kiểm:** `check.py ... --expected data/expected_media.json` đạt. File `png-named-as.jpg` ra MIME gì? Trường nào của ảnh là dữ liệu
cá nhân, và bạn xử lý nó ở lớp nào?

### Ngày 5 — Quarantine và tái xử lý (2 giờ)

**Làm:** bốn file hỏng vào quarantine với mã lỗi. Thêm giới hạn kích thước và thời gian. Nâng extractor lên v2, chỉ chạy lại phần cần.

**Tự kiểm:** chạy v1 hai lần: số dòng không đổi. Sau v2: truy vấn chuẩn trả kết quả v2, vẫn xem lại được v1. Test có fixture hợp lệ và hỏng
cho từng loại file.

### Ngày 6 — Mart và lineage (2 giờ)

**Làm:** mart nối asset với xe và mã lỗi. Viết ba truy vấn nghiệp vụ. Lập bảng mapping file gốc → extracted → staging → mart cho tuần 7.

**Tự kiểm:** từ một dòng mart, tìm lại đúng file, phiên bản và trang. Một truy vấn vừa lọc theo xe vừa trả đoạn text để AI trích dẫn.

### Ngày 7 — Review (2 giờ)

Theo [nhịp review](review-guide.md#buổi-review-ngày-7).

## Cửa kiểm tra

| Cửa | Điều kiện đạt |
|---|---|
| Đúng số | `logs`, `logs_by_code`, media đều đạt |
| Quy mô | Log lớn hơn bộ nhớ Spark chạy xong; có số đo spill trước, sau |
| Không mất file | Tổng `succeeded` + `failed` = số file đầu vào |
| Tái xử lý | Rerun không trùng; v1 và v2 cùng tồn tại, truy vấn chuẩn rõ ràng |
| Truy vết | Mart → file, phiên bản, trang |

## Giới hạn cần nói thẳng khi phỏng vấn

Lab chỉ trích metadata của ảnh, audio, video, không trích nội dung. Spill trên một máy cho hiểu cơ chế, không phải kinh nghiệm vận
hành cluster. Nêu rõ điều này và cách bạn sẽ mở rộng thì tốt hơn là nói quá.

**Mở rộng khi đã đạt mọi cửa:** embedding text đã trích và tìm kiếm theo nghĩa, có lọc theo xe; hoặc chuyển lời nói thành text
cho một clip ngắn, có kiểm tra bằng tay.

## Câu hỏi ngày 7

1. Cùng key S3, nội dung bị thay. Bảng của bạn có gì trước và sau?
2. Đổi parser làm 2% file cho kết quả khác. Bạn quyết định phát hành thế nào?
3. Một triệu file PDF nhỏ: vấn đề nằm ở đâu, và bạn sắp xếp lại ra sao?
4. Khách yêu cầu xóa dữ liệu. Tên họ nằm ở những đâu trong pipeline tuần này?
5. Team AI cần dữ liệu cho RAG. Bạn hỏi họ những gì trước khi làm?

## Đọc thêm

- [Spark: text files](https://spark.apache.org/docs/latest/sql-data-sources-text.html),
  [binary files](https://spark.apache.org/docs/latest/sql-data-sources-binaryFile.html)
- [pypdf: extract text](https://pypdf.readthedocs.io/en/stable/user/extract-text.html),
  [PyAV](https://pyav.org/docs/stable/)
- [S3 versioning](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html)
