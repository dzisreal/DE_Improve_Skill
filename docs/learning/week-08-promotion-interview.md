# Tuần 8 — Promotion, nghiệm thu, demo và phỏng vấn thử

**JD:** đưa pipeline qua dev, staging, production với config riêng, không hard-code, rollback rõ ràng; merge request nhỏ có test và phê
duyệt; biến yêu cầu thành requirement chính xác. **Nghiệm thu:** AC09, AC10, AC11 và toàn bộ capstone.

Đầu ra: một repo người lạ chạy lại được, một buổi demo 15 phút, và danh sách trung thực những gì chưa chứng minh được.

## Cài đặt tuần này

Không cài thêm. Thêm target `staging` và `prod` vào `labs/dbt/profiles.yml`. Trên GitHub, tạo environment `production` có người phê duyệt, theo
[hướng dẫn](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

## Lý thuyết cốt lõi

**Promotion là chuyển cùng một phiên bản.** Thứ chạy ở prod phải đúng là commit đã test ở staging, chỉ khác config. Sửa tay ở prod tạo ra trạng thái
không ai tái tạo được.

**Rollback code khác rollback dữ liệu.** Quay lại commit cũ mất vài phút. Dữ liệu đã ghi sai thì vẫn sai. Kế hoạch rollback phải trả lời cả hai, và
nói rõ điểm nào không quay lại được.

**Expand, migrate, contract.** Đổi schema an toàn theo ba bước tách rời: thêm cột mới, giữ cột cũ; chuyển dần người dùng, chạy song song và đối chiếu;
chỉ xóa cột cũ khi không còn ai dùng. Gộp ba bước vào một lần deploy là mất đường lui.

**Blue-green cho bảng.** Dựng bảng mới bên cạnh, kiểm tra, rồi đổi tên một lần. Người đọc không bao giờ thấy bảng dở dang. Trên cụm, cần kiểm tra việc đổi
tên có diễn ra trên mọi shard.

**Từ câu hỏi tới requirement.** Stakeholder nói giải pháp họ nghĩ tới, không nói vấn đề. Hỏi: quyết định nào sẽ dựa vào số này? Định nghĩa từng danh từ?
Grain, múi giờ, độ trễ chấp nhận được? Sai thì hậu quả gì? Ai xác nhận là đúng?

**Kể chuyện production.** Cấu trúc: bối cảnh và quy mô, vấn đề, các lựa chọn, quyết định và lý do, kết quả đo được, điều sẽ làm khác. Nói "tôi" cho phần
mình làm và "team" cho phần của team.

## Bài tập theo ngày

### Ngày 1 — Promotion và rollback (2 giờ)

**Làm:** chạy cùng commit qua `dev`, `staging`, `prod` (ba schema). Prod cần phê duyệt. Đổi tên một cột mart theo expand, migrate, contract, rồi thử
rollback ở giữa.

**Tự kiểm:** `git diff` giữa ba môi trường chỉ có config. Sau rollback, `check.py` đạt ở prod. Ghi thời gian rollback thật.

### Ngày 2 — Yêu cầu mơ hồ; bắt đầu nghiệm thu (1 + 1 giờ)

**Làm (1 giờ):** chọn một yêu cầu rồi viết requirement một trang, trước khi nghĩ tới SQL:

- "Cho anh số xe hỏng theo dealer mỗi ngày."
- "Dashboard chậm quá, làm realtime đi."
- "Team AI cần toàn bộ dữ liệu dịch vụ để train."

**Tự kiểm:** ít nhất năm câu hỏi làm rõ, định nghĩa thuật ngữ, grain, múi giờ, độ trễ, phạm vi *không* làm, và tiêu chí nghiệm thu đo được. Nhờ AI đóng
vai stakeholder khó tính trả lời.

**Làm (1 giờ):** lập bảng AC01–AC11, mỗi dòng một link evidence.

### Ngày 3 — Fresh checkout (2 giờ)

**Làm:** clone vào thư mục mới, chỉ làm theo tài liệu, tới khi mọi mục `check.py` đạt.

**Tự kiểm:** mỗi lần phải nhớ lại điều không có trong tài liệu là một lỗi tài liệu, sửa ngay. Ghi OS, thời gian, RAM, dung lượng.

### Ngày 4 — Demo và architecture review (2 giờ)

**Làm:** demo 15 phút theo kịch bản trong [capstone](vinfast-capstone.md#kịch-bản-demo-cuối-15-phút), thu âm hoặc quay lại. Sau đó nhờ
`$data-architect` phản biện.

**Tự kiểm:** nghe lại: chỗ nào khẳng định mà không có bằng chứng? Trả lời được "nếu dữ liệu gấp 100 lần thì cái gì hỏng trước?".

### Ngày 5 — Phỏng vấn thử SQL và Python (2 giờ)

**Làm:** bấm giờ, không AI, không chạy thử cho tới khi viết xong.

- SQL, 50 phút: tách chuyến đi của xe khi hai event cách nhau quá 30 phút; dealer giảm order ba ngày liên tiếp; so khớp hai nguồn và phân loại lệch.
- Python, 40 phút: đọc stream event không theo thứ tự, trả tổng theo cửa sổ 5 phút, bộ nhớ có giới hạn, kèm test.
- 30 phút: chạy, chấm theo thang 0–4, viết lại phần sai.

### Ngày 6 — System design và portfolio (1 + 1 giờ)

**Làm (1 giờ):** 45 phút thiết kế: "100 nghìn xe gửi telemetry mỗi 10 giây, cộng tài liệu và ảnh từ 200 dealer. Analyst cần số trong 30 phút; phải hỗ trợ
yêu cầu xóa." Bắt đầu bằng ước lượng số event mỗi ngày và dung lượng. 15 phút tự phản biện.

**Làm (1 giờ):** viết phần giới thiệu dự án bằng tiếng Anh. Chuẩn bị hai câu chuyện production từ công việc thật, đã bỏ thông tin nội bộ.

### Ngày 7 — Tổng kết (2 giờ)

**Làm:** làm lại [bài đánh giá](vinfast-baseline-assessment.md) với tình huống mới, chấm cùng rubric. Quyết định bước tiếp theo.

| Kết quả | Việc tiếp theo |
|---|---|
| Mọi nhóm từ 2, SQL/modelling và ClickHouse từ 3 | Ứng tuyển; làm phần mở rộng song song |
| Một hoặc hai nhóm dưới mức | Vòng bổ sung 2 tuần cho đúng nhóm đó |
| Thiếu cửa bắt buộc | Ghi chưa đạt, không hạ tiêu chí |

Không cần đợi hết tuần 8 nếu tin tuyển dụng đang mở: từ sau tuần 4 đã có đủ phần lõi để nói chuyện. Nói rõ phần nào là lab.

## Cửa kiểm tra

| Cửa | Điều kiện đạt |
|---|---|
| Promotion | Cùng commit qua ba môi trường, có phê duyệt; rollback đã chạy thật |
| Requirement | Một trang, có câu hỏi, định nghĩa và tiêu chí đo được |
| Tái tạo | Fresh checkout đạt mọi mục mà không cần nhớ thêm gì |
| Demo | 15 phút, mọi khẳng định có bằng chứng |
| Trung thực | Danh sách phần chưa kiểm chứng và phần chưa có kinh nghiệm production |

## Thể hiện tầm Senior

JD không ghi cấp Senior. Khác biệt thường nằm ở cách trả lời, không ở số công cụ: nói trade-off trước khi nói công cụ; nêu điều sẽ khiến quyết định sai;
nghĩ tới người vận hành và chi phí; tách điều đã đo với điều đoán; kể được một sự cố từ dấu hiệu tới nguyên nhân gốc và cách ngăn tái diễn.

## Câu hỏi cuối lộ trình

1. Quyết định nào trong capstone bạn sẽ đổi nếu làm lại? Vì sao?
2. Sáu tháng sau, phần nào của hệ thống này sẽ gây phiền nhất cho người vận hành?
3. Được thêm một người và ba tháng, bạn làm gì trước, và *không* làm gì?
4. Merge request của đồng nghiệp chạy đúng nhưng thiếu test và sai grain ở một trường hợp hiếm. Bạn viết nhận xét thế nào?
5. Điều gì trong lab không đúng với production?
