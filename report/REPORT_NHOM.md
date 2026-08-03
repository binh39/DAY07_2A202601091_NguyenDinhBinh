# Báo Cáo Nhóm — Lab 7: Embedding & Vector Store

**Nhóm:** F1  
**Đề tài:** Dịch vụ và quy định Thư viện VinUniversity  
**Thành viên đã xác nhận:** Phạm Đình Minh — 2A202601979; Đổng Đại Huy — 2A202601901

**Các thành viên khác:** Chờ nhóm bổ sung họ tên, MSSV và kết quả chiến lược riêng  
**Ngày cập nhật:** 03/08/2026

> Báo cáo này đã hoàn thành phần dữ liệu, benchmark chung và kết quả offline của
> Phạm Đình Minh, Đổng Đại Huy. Các mục cần kết quả thật của thành viên khác hoặc buổi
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
| 1 | Library Access and Services Policy | https://policy.vinuni.edu.vn/all-policies/library-policies-for-users/ | 03/08/2026; POL-LLR-001-V4.0 | 7.440 | audience=all; category=library-policy |
| 2 | Undergraduate Students and Staff Library Services | https://library.vinuni.edu.vn/services/borrow-and-request/undergraduate-and-staff/ | 03/08/2026; not-stated | 2.270 | audience=student; category=borrowing |
| 3 | Graduate Students, Faculty and Instructors Library Services | https://library.vinuni.edu.vn/services/borrow-and-request/graduate-faculty-and-instructors/ | 03/08/2026; not-stated | 2.056 | audience=faculty; category=borrowing |
| 4 | VinUni Library Frequently Asked Questions | https://library.vinuni.edu.vn/faq/ | 03/08/2026; not-stated | 10.620 | audience=all; category=faq |
| 5 | Library Study Room Booking | https://library.vinuni.edu.vn/room-booking/ | 03/08/2026; not-stated | 3.652 | audience=all; category=room-booking |
| 6 | Library Course Reserve | https://library.vinuni.edu.vn/course-reserve/ | 03/08/2026; not-stated | 1.114 | audience=all; category=course-reserve |
| 7 | Library Hours and Access | https://library.vinuni.edu.vn/about-us/hours-and-access/ | 03/08/2026; not-stated | 1.093 | audience=all; category=hours-access |
| 8 | Library Fines, Damage and Replacement Charges | https://library.vinuni.edu.vn/fine-and-other-charges/ | 03/08/2026; not-stated | 1.705 | audience=all; category=fines-damages |

File nguồn chi tiết: `data/vinuni_library/sources.csv`.

### Quản trị dữ liệu

- [x] Chỉ sử dụng trang web công khai của VinUniversity; không có thông tin đăng nhập hay tài liệu nội bộ.
- [x] Đã kiểm tra `robots.txt` trước khi tải và giới hạn tốc độ tối thiểu 1 giây/yêu cầu.
- [x] 8 file Markdown khớp 8 bản ghi trong `sources.csv`.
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
| library-access-services-policy | 15 / 496,00 | 31 / 237,26 | 17 / 435,76 | Recursive giữ đoạn tốt hơn nhưng chưa lặp tiêu đề mục |
| library-course-reserve | 3 / 371,33 | 3 / 369,33 | 4 / 277,00 | Tài liệu ngắn, cả ba đều dùng được |

### Chiến lược của Phạm Đình Minh

- **Loại:** custom `HeadingAwareChunker(chunk_size=1200)`.
- **Cách làm:** tách Markdown theo heading; nếu một mục dài hơn 700 ký tự thì dùng
  `RecursiveChunker` để chia tiếp. Heading của mục được gắn lại vào mọi chunk con.
- **Lý do:** tài liệu chính sách chứa nhiều con số giống nhau. Giữ heading giúp
  phân biệt “borrowing privileges”, “equipment” và “functional rooms”, đồng thời
  tránh chunk cố định cắt con số khỏi đối tượng áp dụng.
- **Kết quả:** 8 tài liệu tạo 68 chunks. Mã nằm trong `src/chunking.py`; quy trình
  benchmark tái lập nằm trong `bench.py`.

### Chiến lược của Đổng Đại Huy

- **Loại:** `RecursiveChunker(chunk_size=1200)`.
- **Cách làm:** thử lần lượt ranh giới đoạn, dòng, câu, từ và cuối cùng là ký tự;
  các phần nhỏ được ghép tới gần giới hạn 1200 ký tự.
- **Lý do:** tạo đối chứng không phụ thuộc Markdown heading, giảm số vector cần
  lưu và kiểm tra xem ranh giới tự nhiên có đủ giữ thông tin chính sách hay không.
- **Kết quả offline:** 8 tài liệu tạo 29 chunks; 5/5 query có evidence ở top-1
  và đạt 10/10 với cùng `LexicalHashEmbedder` dùng để so sánh công bằng.

### Các thành viên khác và so sánh trong nhóm

Chờ các thành viên F1 bổ sung chiến lược riêng và chạy đúng `bench.py`/5 câu hỏi
chung trên cùng corpus và embedding backend. Không thể kết luận chiến lược tốt
nhất của cả nhóm trước khi có các kết quả này.

| Thành viên | Chiến lược | Điểm retrieval | Điểm mạnh | Điểm yếu |
|---|---|---:|---|---|
| Phạm Đình Minh | HeadingAware, 1200 | 10 / 10 (lexical) | Giữ heading trong mọi chunk con; câu hỏi nhiều điều kiện vẫn trọn nghĩa | 68 chunks; phụ thuộc heading sạch |
| Đổng Đại Huy | Recursive, 1200 | 10 / 10 (lexical) | Chỉ 29 chunks; dùng được cả văn bản không có heading | Không lặp heading nên ít ngữ cảnh cấu trúc hơn |
| Thành viên khác | Chờ bổ sung | — | — | — |

Trên cùng backend lexical, hai chiến lược cùng đạt 10/10. Recursive cần ít hơn
39 chunks, cho thấy corpus sạch có thể truy xuất tốt mà không cần lặp heading;
HeadingAware vẫn có ưu thế về khả năng tự giải thích và giữ tên mục khi section
dài bị chia nhỏ.

## 3. Bộ câu hỏi đánh giá và chất lượng truy xuất (10 điểm)

| # | Query chung | Gold answer | Tài liệu chuẩn |
|---|---|---|---|
| 1 | For undergraduate students, how many items can be borrowed, for how long, and how many renewals are allowed? | 3 items, 2 weeks, renew once for 1 week. | undergraduate-library-services |
| 2 | What are the room booking limits: hours per session, sessions per day and per week, and how far in advance? | Same day/up to 1 week; 2 hours/session, 2 sessions/day, 4 sessions/week. | library-room-booking |
| 3 | For how many days are requested library items held for pickup? | 2 days. | undergraduate-library-services |
| 4 | What happens when borrowed library equipment is overdue for more than five days? | It is considered lost; replacement must be paid. | library-access-services-policy |
| 5 | How should faculty place materials on Course Reserve, and how early should they submit the request? | Use the reserve request form at least 8 weeks before the course. | library-course-reserve |

Câu 1 bắt buộc dùng `metadata_filter={"audience": "student"}` trong benchmark;
câu 3 dùng cùng bộ lọc vì gold answer nằm trong hướng dẫn undergraduate. Bộ lọc
loại tài liệu dành riêng cho faculty và giảm khả năng trộn quyền mượn của hai
nhóm. Ba câu còn lại tìm trên toàn corpus để đánh giá retrieval ngữ nghĩa.

### Kết quả của chiến lược Phạm Đình Minh

| # | Chunk liên quan trong top-3? | Hạng liên quan đầu tiên | Điểm | Ghi chú |
|---|---|---:|---:|---|
| 1 | Có | 1 | 2 | Có metadata filter audience=student |
| 2 | Có | 1 | 2 | Kiểm tra đồng thời bốn giới hạn |
| 3 | Có | 1 | 2 | Lọc audience=student; hướng dẫn undergraduate |
| 4 | Có | 1 | 2 | Điều kiện và hậu quả cùng có trong top-1 |
| 5 | Có | 1 | 2 | Thủ tục Course Reserve |

Kết quả máy offline đầy đủ của Minh và Huy lần lượt nằm tại
`report/benchmark_results_lexical.json` và
`report/benchmark_results_huy_lexical.json`. Các file gồm score, doc_id, chunk
index, preview và evidence answer. Kết quả multilingual local cần chạy lại khi
môi trường tải được mô hình.

## 4. Demo và bài học nhóm (5 điểm)

### Phân tích lỗi (Bài tập 3.5)

**Câu hỏi gây lỗi:** "If a graduate student borrows a piece of equipment and
it becomes seriously broken and unrepairable, how many overdue days before it
counts as lost, and does the borrower pay a replacement fee?" — một câu hỏi
ghép (compound) diễn đạt lại (paraphrase) hai sự kiện nằm ở hai tài liệu khác
nhau: ngưỡng số ngày quá hạn (`undergraduate-library-services`,
`library-access-services-policy`) và việc có phải trả phí thay thế hay không
(`library-fines-damages`).

**Kỳ vọng:** chunk chứa câu "Items overdue for more than 5 days are
considered lost; users must pay for replacements." (hoặc bản tương đương
trong `undergraduate-library-services`) phải nằm trong top-3.

**Kết quả thực đo** (tái lập bằng `scripts/failure_case_equipment_loss.py`,
`LexicalHashEmbedder`, `chunk_size=1200`, toàn bộ 8 tài liệu):

| Chiến lược | Top-1 | Top-2 | Top-3 | Hạng thực của chunk đúng |
|---|---|---|---:|---:|
| HeadingAware (Minh) | `library-fines-damages#1` (Minor damage) | `library-access-services-policy#19` (bảng phí hư hỏng) | `library-faq#10` (trùng lặp Minor damage) | #4 (ngoài top-3) |
| Recursive (Huy) | `library-faq#2` (phạt trả sách trễ) | `library-fines-damages#0` (đoạn mở đầu phí) | `library-access-services-policy#6` (bảng mô tả hư hỏng) | #5 (ngoài top-3) |

Cả hai chiến lược đều **thất bại**: agent (`KnowledgeBaseAgent.answer`, trả
lời trích xuất từ top-1) trả về đoạn nói về phân loại phí hư hỏng nhẹ/nặng
hoặc phạt trả sách trễ — không câu nào nêu con số "5 ngày" mà câu hỏi cần.

**Nguyên nhân:**
- **Câu hỏi ghép, thông tin nằm rải ở 2 tài liệu khác nhau** ("bao nhiêu ngày
  quá hạn" ở `library-access-services-policy`/`undergraduate-library-services`,
  "có phải trả phí không" ở `library-fines-damages`) nên không chunk đơn lẻ
  nào trả lời trọn vẹn, và top-3 không đủ đa dạng để phủ cả hai tài liệu.
- **Nhiễu từ vựng (lexical noise):** `LexicalHashEmbedder` cho điểm theo trùng
  từ; các từ "broken", "unrepairable", "replacement fee" trong câu hỏi trùng
  mạnh với đoạn phân loại hư hỏng nhẹ/nặng hơn là với đoạn nêu ngưỡng "5 ngày"
  (đoạn này dùng từ "equipment loans", "due time", "overdue for more than 5
  days" — ít trùng từ với câu hỏi hơn dù mới là bằng chứng đúng).
- **Nội dung trùng lặp giữa tài liệu** (`library-faq` lặp lại gần như nguyên
  văn đoạn phí hư hỏng của `library-fines-damages`) chiếm thêm 1 vị trí trong
  top-3, đẩy chunk đúng ra ngoài.

**Đề xuất cải thiện:**
1. Thêm bước rerank hoặc mở rộng `top_k` rồi lọc theo `category` (`fines-damages`
   *và* `borrowing`) khi câu hỏi nhắc tới cả hai loại thông tin.
2. Khử trùng lặp nội dung FAQ với trang chính sách trước khi ingest (giữ một
   bản duy nhất hoặc gắn `metadata` `canonical=false` để hạ ưu tiên).
3. Với câu hỏi ghép, cân nhắc truy vấn nhiều lần (query decomposition) — tách
   "ngưỡng ngày quá hạn" và "có phải trả phí" thành hai truy vấn con rồi gộp
   ngữ cảnh, thay vì một lần tìm kiếm `top_k=3`.

Script tái lập: `scripts/failure_case_equipment_loss.py`.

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
| Thiết kế chiến lược | Đã so sánh Minh và Huy; chờ thành viên còn lại nếu có |
| Chất lượng truy xuất | Minh 10/10, Huy 10/10 trên lexical; local đang chờ môi trường |
| Demo | Phân tích lỗi (3.5) và kịch bản demo đã chuẩn bị; buổi demo thực tế chưa diễn ra |
| **Tổng phần nhóm** | **Chưa chốt — cần dữ liệu và hoạt động của cả nhóm** |
