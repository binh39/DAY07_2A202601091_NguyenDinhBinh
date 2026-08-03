# Báo Cáo Nhóm — Lab 7: Embedding & Vector Store

**Nhóm:** F1  
**Đề tài:** Dịch vụ và quy định Thư viện VinUniversity  
**Thành viên đã xác nhận:** Nguyễn Đình Bình — 2A202601091  
**Các thành viên khác:** Chờ nhóm bổ sung họ tên, MSSV và kết quả chiến lược riêng  
**Ngày cập nhật:** 03/08/2026

> Báo cáo này đã hoàn thành toàn bộ phần dữ liệu, benchmark chung và kết quả cá
> nhân của Nguyễn Đình Bình. Các mục cần kết quả thật của thành viên khác hoặc buổi
> demo được đánh dấu rõ, không dùng dữ liệu giả để thay thế.

## 1. Lựa chọn tài liệu (10 điểm)

### Phạm vi

Bộ tài liệu tập trung vào quyền mượn và gia hạn, yêu cầu tài liệu, mượn thiết bị,
đặt phòng học nhóm, Course Reserve, giờ mở cửa, truy cập, tiền phạt và FAQ của
Thư viện VinUniversity. Nguồn ưu tiên là chính sách hiện hành; trang dịch vụ/FAQ
được dùng để bổ sung hướng dẫn thao tác.

### Danh sách tài liệu

| # | Tài liệu | Nguồn | Ngày lấy / phiên bản | Số ký tự nội dung | Metadata chính |
|---|---|---|---|---:|---|
| 1 | Undergraduate Students and Staff Library Services | https://library.vinuni.edu.vn/services/borrow-and-request/undergraduate-and-staff/ | 03/08/2026; not-stated | 2.270 | audience=student; category=borrowing |
| 2 | Graduate Students, Faculty and Instructors Library Services | https://library.vinuni.edu.vn/services/borrow-and-request/graduate-faculty-and-instructors/ | 03/08/2026; not-stated | 2.056 | audience=faculty; category=borrowing |
| 3 | VinUni Library Frequently Asked Questions | https://library.vinuni.edu.vn/faq/ | 03/08/2026; not-stated | 10.620 | audience=all; category=faq |
| 4 | Library Study Room Booking | https://library.vinuni.edu.vn/room-booking/ | 03/08/2026; not-stated | 3.652 | audience=all; category=room-booking |
| 5 | Library Course Reserve | https://library.vinuni.edu.vn/course-reserve/ | 03/08/2026; not-stated | 1.114 | audience=all; category=course-reserve |
| 6 | Library Hours and Access | https://library.vinuni.edu.vn/about-us/hours-and-access/ | 03/08/2026; not-stated | 1.093 | audience=all; category=hours-access |
| 7 | Library Fines, Damage and Replacement Charges | https://library.vinuni.edu.vn/fine-and-other-charges/ | 03/08/2026; not-stated | 1.705 | audience=all; category=fines-damages |

File nguồn chi tiết: `data/vinuni_library/sources.csv`.

### Quản trị dữ liệu

- [x] Chỉ sử dụng trang web công khai của VinUniversity; không có thông tin đăng nhập hay tài liệu nội bộ.
- [x] Đã kiểm tra `robots.txt` trước khi tải và giới hạn tốc độ tối thiểu 1 giây/yêu cầu.
- [x] 7 file Markdown khớp 7 bản ghi trong `sources.csv`.
- [x] Mỗi file có URL, ngày truy xuất, phiên bản hoặc `not-stated`, audience, department, category và language.
- [x] Đã loại menu, footer và khoảng trắng WordPress bằng `scripts/clean_vinuni_library.py`.
- [x] Khi thông tin xung đột, chính sách V4.0 ngày 09/07/2025 được xem là nguồn có thẩm quyền cao hơn trang FAQ/dịch vụ không ghi phiên bản.

### Metadata schema

| Trường | Kiểu | Ví dụ | Lợi ích truy xuất |
|---|---|---|---|
| `doc_id` | string duy nhất | `library-room-booking` | Truy vết và xóa toàn bộ chunk của một tài liệu |
| `source_url` | URL | `https://library.vinuni.edu.vn/room-booking/` | Kiểm chứng câu trả lời |
| `retrieved_at` | ISO date | `2026-08-03` | Biết độ mới của dữ liệu |
| `document_version` | string | `POL-LLR-001-V4.0` | Ưu tiên chính sách hiện hành |
| `audience` | enum | `student`, `faculty`, `all` | Lọc đúng nhóm người dùng |
| `department` | string | `library` | Thu hẹp miền dữ liệu |
| `category` | string | `room-booking` | Truy xuất theo loại nghiệp vụ |
| `language` | ISO-like string | `en` | Chọn embedding phù hợp |

## 2. Thiết kế chiến lược (15 điểm)

### Baseline trên ba tài liệu, `chunk_size=500`

| Tài liệu | Fixed: số / TB | Sentence: số / TB | Recursive: số / TB | Nhận xét |
|---|---:|---:|---:|---|
| faculty-library-services | 5 / 411,20 | 9 / 226,33 | 5 / 409,60 | Fixed có thể cắt giữa quy định; Sentence tạo nhiều mảnh ngắn |
| library-faq | 22 / 482,73 | 43 / 244,05 | 25 / 422,88 | Recursive giữ đoạn tốt hơn; Sentence tạo nhiều mảnh ngắn |
| library-course-reserve | 3 / 371,33 | 3 / 369,33 | 4 / 277,00 | Tài liệu ngắn, cả ba đều dùng được |

### Chiến lược của Nguyễn Đình Bình

- **Loại:** custom `HeadingAwareChunker(chunk_size=1200)`.
- **Cách làm:** tách Markdown theo heading; nếu một mục dài hơn 700 ký tự thì dùng
  `RecursiveChunker` để chia tiếp. Heading của mục được gắn lại vào mọi chunk con.
- **Lý do:** tài liệu chính sách chứa nhiều con số giống nhau. Giữ heading giúp
  phân biệt “borrowing privileges”, “equipment” và “functional rooms”, đồng thời
  tránh chunk cố định cắt con số khỏi đối tượng áp dụng.
- **Kết quả:** 7 tài liệu tạo 48 chunks. Benchmark local multilingual đạt 5/5 query
  có evidence trong top-3 và 9/10 điểm. Mã nằm trong `src/chunking.py`; quy trình
  benchmark tái lập nằm trong `bench.py`.

### Các thành viên khác và so sánh trong nhóm

Chờ các thành viên F1 bổ sung chiến lược riêng và chạy đúng `bench.py`/5 câu hỏi
chung trên cùng corpus và embedding backend. Không thể kết luận chiến lược tốt
nhất của cả nhóm trước khi có các kết quả này.

| Thành viên | Chiến lược | Điểm retrieval | Điểm mạnh | Điểm yếu |
|---|---|---:|---|---|
| Nguyễn Đình Bình | HeadingAware, 1200 | 9 / 10 (local) | Giữ cấu trúc và nguồn mục | Chunk dài hơn; có thể ưu tiên sai section |
| Thành viên khác | Chờ bổ sung | — | — | — |

## 3. Bộ câu hỏi đánh giá và chất lượng truy xuất (10 điểm)

| # | Query chung | Gold answer | Tài liệu chuẩn |
|---|---|---|---|
| 1 | For undergraduate students, how many items can be borrowed, for how long, and how many renewals are allowed? | 3 items, 2 weeks, renew once for 1 week. | undergraduate-library-services |
| 2 | What are the room booking limits: hours per session, sessions per day and per week, and how far in advance? | Same day/up to 1 week; 2 hours/session, 2 sessions/day, 4 sessions/week. | library-room-booking |
| 3 | For how many days are requested library items held for pickup? | 2 days. | undergraduate-library-services |
| 4 | What happens when borrowed library equipment is overdue for more than five days? | It is considered lost; replacement must be paid. | undergraduate-library-services |
| 5 | How should faculty place materials on Course Reserve, and how early should they submit the request? | Use the reserve request form at least 8 weeks before the course. | library-course-reserve |

Câu 1 bắt buộc dùng `metadata_filter={"audience": "student"}` trong benchmark.
Bộ lọc loại tài liệu dành riêng cho faculty và giảm khả năng trộn quyền mượn của
hai nhóm. Bốn câu còn lại tìm trên toàn corpus để đánh giá retrieval ngữ nghĩa.

### Kết quả của chiến lược Nguyễn Đình Bình

| # | Chunk liên quan trong top-3? | Hạng liên quan đầu tiên | Điểm | Ghi chú |
|---|---|---:|---:|---|
| 1 | Có | 1 | 2 | Có metadata filter audience=student |
| 2 | Có | 1 | 2 | Kiểm tra đồng thời bốn giới hạn |
| 3 | Có | 2 | 1 | Evidence ở hạng 2; agent trích top-1 sai section equipment loans |
| 4 | Có | 1 | 2 | Điều kiện và hậu quả nằm cùng chunk equipment loans |
| 5 | Có | 1 | 2 | Thủ tục Course Reserve |

Kết quả máy đầy đủ, gồm score, doc_id, chunk index, preview và evidence answer,
được lưu tại `report/benchmark_results_local.json`.

**A/B filter:** Với query 1, `audience=student` đưa
`undergraduate-library-services` lên top-1 (0,687499). Khi bỏ filter, top-1 là
`faculty-library-services` (0,706078), dẫn tới nguy cơ trả lời sai đối tượng.
Filter vì vậy tăng precision cho query này. Failure case thật của strategy là
query 3: evidence “held for two days” có ở hạng 2 (0,605447), còn top-1 là chunk
equipment loans (0,683093). Agent trích top-1 nên không trả lời đúng, dù evidence
vẫn có trong top-3. Hướng cải thiện là giảm kích thước chunk, thêm overlap hoặc
tổng hợp nhiều chunk trước khi trả lời.

## 4. Demo và bài học nhóm (5 điểm)

### Nội dung đã chuẩn bị để demo

1. Chạy `python bench.py --provider local` và mở kết quả JSON.
2. Minh họa câu 1 trước/sau bộ lọc `audience=student`.
3. So sánh một chunk fixed-size với chunk heading-aware để chỉ ra tác dụng của heading.
4. Mở `sources.csv` và URL nguồn để chứng minh khả năng truy vết.

### Insight có thể trình bày

- Làm sạch dữ liệu tác động trực tiếp đến retrieval: menu/footer tạo từ khóa nhiễu và nhiều chunk vô ích.
- `document_version` quan trọng vì FAQ/trang dịch vụ không ghi phiên bản có thể mâu thuẫn với chính sách V4.0.
- Metadata filtering hữu ích khi cùng một nghiệp vụ có quy định khác nhau theo audience.

### Mục chưa thể hoàn tất trước hoạt động nhóm

- So sánh định lượng với chiến lược của các thành viên F1 khác.
- Bài học thực tế từ nhóm khác sau buổi demo.
- Đánh giá phần thuyết trình của giảng viên.

## Tự đánh giá phần nhóm

| Tiêu chí | Tự đánh giá |
|---|---:|
| Chất lượng bộ tài liệu | 10 / 10 |
| Thiết kế chiến lược | Chờ so sánh với thành viên khác |
| Chất lượng truy xuất | 9 / 10 cho chiến lược Bình (local); chờ tổng hợp nhóm |
| Demo | Chưa diễn ra |
| **Tổng phần nhóm** | **Chưa chốt — cần dữ liệu và hoạt động của cả nhóm** |
