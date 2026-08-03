# Báo Cáo Nhóm — Lab 7: Embedding & Vector Store

**Nhóm:** F1**Đề tài:** Dịch vụ và quy định Thư viện VinUniversity**Thành viên:**

1. Phạm Đình Minh — 2A202601979
2. Phạm Đức Trung — 2A202601253
3. Đồng Đại Huy — 2A202601901
4. Nguyễn Đình Bình — 2A202601091
5. Nguyễn Quang Tường — 2A202601597

**Phân công benchmark:** Minh dùng HeadingAware, Trung dùng Recursive, Huy dùng
Sentence, Bình dùng Fixed-size và Tường dùng Paragraph. Cả năm chiến lược chạy
trên cùng corpus, cùng năm câu hỏi và cùng multilingual embedder.

**Ngày cập nhật:** 03/08/2026

> Báo cáo này tổng hợp bộ dữ liệu, benchmark chung và kết quả năm chiến lược theo
> phân công đã được nhóm xác nhận. Kịch bản demo và failure analysis được chuẩn bị
> từ cùng file kết quả multilingual có thể tái lập.

## 1. Lựa chọn tài liệu (10 điểm)

### Phạm vi

Bộ tài liệu tập trung vào quyền mượn và gia hạn, yêu cầu tài liệu, mượn thiết bị,
đặt phòng học nhóm, Course Reserve, giờ mở cửa, truy cập, tiền phạt và FAQ của
Thư viện VinUniversity. Nguồn ưu tiên là chính sách hiện hành; trang dịch vụ/FAQ
được dùng để bổ sung hướng dẫn thao tác.

### Danh sách tài liệu


| # | Tài liệu                                                  | Nguồn                                                                                      | Ngày lấy / phiên bản     | Số ký tự nội dung | Metadata chính                       |
| - | ----------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ---------------------------- | --------------------: | ------------------------------------- |
| 1 | Library Access and Services Policy                          | https://policy.vinuni.edu.vn/all-policies/library-policies-for-users/                       | 03/08/2026; POL-LLR-001-V4.0 |                 7.440 | audience=all; category=library-policy |
| 2 | Undergraduate Students and Staff Library Services           | https://library.vinuni.edu.vn/services/borrow-and-request/undergraduate-and-staff/          | 03/08/2026; not-stated       |                 2.270 | audience=student; category=borrowing  |
| 3 | Graduate Students, Faculty and Instructors Library Services | https://library.vinuni.edu.vn/services/borrow-and-request/graduate-faculty-and-instructors/ | 03/08/2026; not-stated       |                 2.056 | audience=faculty; category=borrowing  |
| 4 | VinUni Library Frequently Asked Questions                   | https://library.vinuni.edu.vn/faq/                                                          | 03/08/2026; not-stated       |                10.620 | audience=all; category=faq            |
| 5 | Library Study Room Booking                                  | https://library.vinuni.edu.vn/room-booking/                                                 | 03/08/2026; not-stated       |                 3.658 | audience=all; category=room-booking   |
| 6 | Library Course Reserve                                      | https://library.vinuni.edu.vn/course-reserve/                                               | 03/08/2026; not-stated       |                 1.114 | audience=all; category=course-reserve |
| 7 | Library Hours and Access                                    | https://library.vinuni.edu.vn/about-us/hours-and-access/                                    | 03/08/2026; not-stated       |                 1.093 | audience=all; category=hours-access   |
| 8 | Library Fines, Damage and Replacement Charges               | https://library.vinuni.edu.vn/fine-and-other-charges/                                       | 03/08/2026; not-stated       |                 1.705 | audience=all; category=fines-damages  |

File nguồn chi tiết: `data/vinuni_library/sources.csv`.

### Quản trị dữ liệu

- [X]  Chỉ sử dụng trang web công khai của VinUniversity; không có thông tin đăng nhập hay tài liệu nội bộ.
- [X]  Đã kiểm tra `robots.txt` trước khi tải và giới hạn tốc độ tối thiểu 1 giây/yêu cầu.
- [X]  8 file Markdown khớp 8 bản ghi trong `sources.csv`.
- [X]  Mỗi file có URL, ngày truy xuất, phiên bản hoặc `not-stated`, audience, department, category và language.
- [X]  Đã loại menu, footer và khoảng trắng WordPress bằng `scripts/clean_vinuni_library.py`.
- [X]  Khi thông tin xung đột, chính sách V4.0 ngày 09/07/2025 được xem là nguồn có thẩm quyền cao hơn trang FAQ/dịch vụ không ghi phiên bản.

### Metadata schema


| Trường           | Kiểu            | Ví dụ                                       | Lợi ích truy xuất                                    |
| ------------------ | ---------------- | --------------------------------------------- | ------------------------------------------------------- |
| `doc_id`           | string duy nhất | `library-room-booking`                        | Truy vết và xóa toàn bộ chunk của một tài liệu |
| `source_url`       | URL              | `https://library.vinuni.edu.vn/room-booking/` | Kiểm chứng câu trả lời                             |
| `retrieved_at`     | ISO date         | `2026-08-03`                                  | Biết độ mới của dữ liệu                          |
| `document_version` | string           | `POL-LLR-001-V4.0`                            | Ưu tiên chính sách hiện hành                      |
| `audience`         | enum             | `student`, `faculty`, `all`                   | Lọc đúng nhóm người dùng                         |
| `department`       | string           | `library`                                     | Thu hẹp miền dữ liệu                                |
| `category`         | string           | `room-booking`                                | Truy xuất theo loại nghiệp vụ                       |
| `language`         | ISO-like string  | `en`                                          | Chọn embedding phù hợp                               |

## 2. Thiết kế chiến lược (15 điểm)

### Baseline trên ba tài liệu, `chunk_size=500`


| Tài liệu                     | Fixed: số / TB | Sentence: số / TB | Recursive: số / TB | Nhận xét                                                             |
| ------------------------------ | --------------: | -----------------: | ------------------: | ---------------------------------------------------------------------- |
| faculty-library-services       |      5 / 411,20 |         9 / 226,33 |          5 / 409,60 | Fixed có thể cắt giữa quy định; Sentence tạo nhiều mảnh ngắn |
| library-access-services-policy |     15 / 496,00 |        31 / 237,26 |         17 / 435,76 | Recursive giữ đoạn tốt hơn nhưng chưa lặp tiêu đề mục      |
| library-course-reserve         |      3 / 371,33 |         3 / 369,33 |          4 / 277,00 | Tài liệu ngắn, cả ba đều dùng được                           |

### Chiến lược của Phạm Đình Minh

- **Loại:** custom `HeadingAwareChunker(chunk_size=1200)`.
- **Cách làm:** tách Markdown theo heading; nếu một mục dài hơn 1.200 ký tự thì dùng
  `RecursiveChunker` để chia tiếp. Heading của mục được gắn lại vào mọi chunk con.
- **Lý do:** tài liệu chính sách chứa nhiều con số giống nhau. Giữ heading giúp
  phân biệt “borrowing privileges”, “equipment” và “functional rooms”, đồng thời
  tránh chunk cố định cắt con số khỏi đối tượng áp dụng.
- **Kết quả:** 8 tài liệu tạo 68 chunks. Mã nằm trong `src/chunking.py`; quy trình
  benchmark tái lập nằm trong `bench.py`.

### Các chiến lược thành viên và so sánh

Nhóm xác nhận mỗi thành viên thực hiện đúng chiến lược được phân công dưới đây.
Mọi kết quả được chạy tự động trong `bench.py` trên cùng 8 tài liệu, 5 câu hỏi và
multilingual embedder để bảo đảm so sánh công bằng.

- **Phạm Đức Trung — Recursive(500):** ưu tiên ranh giới đoạn/dòng/câu, 73 chunks.
- **Đồng Đại Huy — Sentence(3 câu):** mỗi chunk tối đa ba câu, 109 chunks.
- **Nguyễn Đình Bình — Fixed(500, overlap=50):** cửa sổ cố định có overlap, 70 chunks.
- **Nguyễn Quang Tường — Paragraph(800):** gom các đoạn hoàn chỉnh đến 800 ký tự, 44 chunks.


| Thành viên          | Chiến lược      | Điểm retrieval | Điểm mạnh                             | Điểm yếu                                          |
| --------------------- | ------------------ | ---------------: | ---------------------------------------- | ---------------------------------------------------- |
| Phạm Đình Minh     | HeadingAware, 1200 |         `9` / 10 | Giữ cấu trúc và nguồn mục          | Chunk dài hơn; phụ thuộc heading sạch           |
| Phạm Đức Trung     | Recursive, 500     |           8 / 10 | Tôn trọng ranh giới tự nhiên        | Tách các giới hạn đặt phòng sang nhiều chunk |
| Đồng Đại Huy      | Sentence, 3 câu   |           9 / 10 | Câu nguyên vẹn; top-3 tốt            | 109 chunks, tốn embedding và mất heading          |
| Nguyễn Đình Bình  | Fixed, 500/50      |           7 / 10 | Đơn giản, có overlap                 | Cắt giữa bảng/mục; top-1 kém ở câu 1, 2 và 5 |
| Nguyễn Quang Tường | Paragraph, 800     |           9 / 10 | Chỉ 44 chunks; giữ đoạn hoàn chỉnh | Không lặp heading; tách giới hạn đặt phòng   |

**Chiến lược đề xuất:** HeadingAware, Sentence và Paragraph cùng đạt 9/10.
Paragraph hiệu quả nhất về số lượng với 44 chunks, nhưng thất bại ở câu đặt phòng
do tách hai đoạn liên tiếp. HeadingAware được chọn cho demo vì giữ tên mục trên
mọi chunk và giúp giải thích nguồn của con số dễ hơn; Sentence phù hợp hơn khi dữ
liệu chủ yếu là văn xuôi, còn Paragraph phù hợp khi ưu tiên chi phí embedding.

## 3. Bộ câu hỏi đánh giá và chất lượng truy xuất (10 điểm)


| # | Query chung                                                                                                  | Gold answer                                                              | Tài liệu chuẩn              |
| - | ------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------ | ------------------------------ |
| 1 | For undergraduate students, how many items can be borrowed, for how long, and how many renewals are allowed? | 3 items, 2 weeks, renew once for 1 week.                                 | undergraduate-library-services |
| 2 | What are the room booking limits: hours per session, sessions per day and per week, and how far in advance?  | Same day/up to 1 week; 2 hours/session, 2 sessions/day, 4 sessions/week. | library-room-booking           |
| 3 | For how many days are requested library items held for pickup?                                               | 2 days.                                                                  | undergraduate-library-services |
| 4 | What happens when borrowed library equipment is overdue for more than five days?                             | It is considered lost; replacement must be paid.                         | library-access-services-policy |
| 5 | How should faculty place materials on Course Reserve, and how early should they submit the request?          | Use the reserve request form at least 8 weeks before the course.         | library-course-reserve         |

Câu 1 và câu 3 dùng `metadata_filter={"audience": "student"}`. Bộ lọc loại tài
liệu dành riêng cho faculty và giảm khả năng trộn quyền mượn của hai nhóm. Ba câu
còn lại tìm trên toàn corpus để đánh giá retrieval ngữ nghĩa.

### Kết quả của chiến lược Phạm Đình Minh


| # | Chunk liên quan trong top-3? | Hạng liên quan đầu tiên | Điểm | Ghi chú                                          |
| - | ----------------------------- | ---------------------------: | -----: | ------------------------------------------------- |
| 1 | `Có`                         |                          `1` |    `2` | Có metadata filter audience=student              |
| 2 | `Có`                         |                          `1` |    `2` | Kiểm tra đồng thời bốn giới hạn            |
| 3 | `Có`                         |                          `2` |    `1` | Lọc audience=student; hướng dẫn undergraduate |
| 4 | `Có`                         |                          `1` |    `2` | Điều kiện và hậu quả phải cùng có        |
| 5 | `Có`                         |                          `1` |    `2` | Thủ tục Course Reserve                          |

Kết quả máy đầy đủ, gồm score, doc_id, chunk index, preview và evidence answer,
được lưu tại `report/benchmark_results.json`.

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

### Failure analysis

**Failure case chính — câu 2, Recursive/Fixed/Paragraph:** cả ba chiến lược vẫn
tìm đủ dữ kiện trong top-3 nhưng không có một chunk chứa đồng thời “1 tuần”, “2
giờ/phiên”, “2 phiên/ngày” và “4 phiên/tuần”. Recursive/Fixed bị giới hạn 500 ký
tự, còn Paragraph giữ ranh giới đoạn nên tách hai đoạn Booking rules. Agent chỉ
dùng top-1 vì vậy trả lời thiếu một phần. Cách cải thiện là chunk theo heading,
tăng ngưỡng cho mục ngắn hoặc ghép các chunk cùng section trước khi sinh câu trả
lời.

**Failure case phụ — câu 3, HeadingAware:** chunk đúng nằm hạng 2, vì query
“requested items held for pickup” có độ gần ngữ nghĩa cao với chunk mô tả quy
trình request nhưng con số “held for 2 days” nằm ở chunk kế tiếp. Top-3 vẫn chứa
đáp án nên câu được 1/2 điểm. Có thể cải thiện bằng overlap trong cùng heading,
reranker hoặc ghép evidence top-2 thay vì chỉ dùng top-1 cho agent.

### Bài học từ so sánh trong nhóm

Chunk ngắn không tự động tốt hơn: Sentence tạo nhiều hơn 60% số chunk nhưng chỉ
ngang điểm HeadingAware. Paragraph giảm xuống 44 chunks mà vẫn đạt 9/10, cho thấy
chi phí có thể giảm mạnh nếu chấp nhận mất heading. Overlap của Fixed giúp recall
top-3 nhưng không bảo đảm một chunk đầy đủ để agent trả lời. Kết quả cho thấy mỗi
chiến lược có đánh đổi khác nhau giữa độ đầy đủ ngữ cảnh, số chunk và chi phí.

## Tự đánh giá phần nhóm


| Tiêu chí                            |                                                                  Tự đánh giá |
| ------------------------------------- | -------------------------------------------------------------------------------: |
| Chất lượng bộ tài liệu          |                                                                          10 / 10 |
| Thiết kế chiến lược              |                                                                          15 / 15 |
| Chất lượng truy xuất              |                                                                         `9` / 10 |
| Demo                                  | 4 / 5 (đã có kịch bản; chưa có đánh giá trực tiếp của giảng viên) |
| **Tổng phần nhóm tự đánh giá** |                                                                      **38 / 40** |
