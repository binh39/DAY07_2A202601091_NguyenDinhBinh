# Báo Cáo Nhóm — Lab 7: Embedding & Vector Store

**Nhóm:** F1  
**Đề tài:** Dịch vụ và quy định Thư viện VinUniversity  
**Thành viên:** Nguyễn Quang Tường (2A202601597), Phạm Đình Minh (2A202601979), Nguyễn Đình Bình (2A202601091)  
**Ngày cập nhật:** 03/08/2026

> **Nộp 1 bản / nhóm.** Phần cá nhân (hướng tiếp cận, kết quả riêng, dự đoán…) mỗi thành viên nộp riêng trong `REPORT_CANHAN.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần nhóm: 40** = Lựa chọn tài liệu (10) + Thiết kế chiến lược (15) + Chất lượng truy xuất (10) + Thuyết trình (5).

---

## 1. Lựa chọn tài liệu (Document Set Quality) — Nhóm (10 điểm)

### Phạm vi bộ tài liệu (Scope)

**Chủ đề (cố định theo lớp K3):** Dịch vụ / quy định đại học.  
**Phạm vi cụ thể nhóm tập trung:** Bộ tài liệu tập trung vào quyền mượn và gia hạn tài liệu, mượn thiết bị, đặt phòng học nhóm, Course Reserve, giờ mở cửa & truy cập, tiền phạt và giải đáp FAQ của Thư viện VinUniversity.

### Danh sách tài liệu (Data Inventory)

| # | Tên tài liệu | Nguồn (Source URL) | Ngày lấy / Phiên bản | Số ký tự | Metadata đã gán |
|---|---|---|---|---:|---|
| 1 | Library Access and Services Policy | https://policy.vinuni.edu.vn/all-policies/library-policies-for-users/ | 03/08/2026; POL-LLR-001-V4.0 | 7.440 | audience=all; department=library; category=library-policy; language=en |
| 2 | Undergraduate Students and Staff Library Services | https://library.vinuni.edu.vn/services/borrow-and-request/undergraduate-and-staff/ | 03/08/2026; not-stated | 2.270 | audience=student; department=library; category=borrowing; language=en |
| 3 | Graduate Students, Faculty and Instructors Library Services | https://library.vinuni.edu.vn/services/borrow-and-request/graduate-faculty-and-instructors/ | 03/08/2026; not-stated | 2.056 | audience=faculty; department=library; category=borrowing; language=en |
| 4 | VinUni Library Frequently Asked Questions | https://library.vinuni.edu.vn/faq/ | 03/08/2026; not-stated | 10.620 | audience=all; department=library; category=faq; language=en |
| 5 | Library Study Room Booking | https://library.vinuni.edu.vn/room-booking/ | 03/08/2026; not-stated | 3.652 | audience=all; department=library; category=room-booking; language=en |
| 6 | Library Course Reserve | https://library.vinuni.edu.vn/course-reserve/ | 03/08/2026; not-stated | 1.114 | audience=all; department=library; category=course-reserve; language=en |
| 7 | Library Hours and Access | https://library.vinuni.edu.vn/about-us/hours-and-access/ | 03/08/2026; not-stated | 1.093 | audience=all; department=library; category=hours-access; language=en |
| 8 | Library Fines, Damage and Replacement Charges | https://library.vinuni.edu.vn/fine-and-other-charges/ | 03/08/2026; not-stated | 1.705 | audience=all; department=library; category=fines-damages; language=en |

**Danh sách kiểm tra quản trị dữ liệu (Data governance checklist):**
- [x] Tập tài liệu (Corpus) chỉ chứa nguồn công khai/được phép dùng và không chứa dữ liệu cá nhân, thông tin đăng nhập hoặc tài liệu nội bộ.
- [x] Mỗi tài liệu có `source_url`, `retrieved_at`, `document_version` (hoặc ngày hiệu lực) trong metadata.

### Cấu trúc Metadata (Metadata Schema)

| Trường metadata | Kiểu | Ví dụ giá trị | Tại sao hữu ích cho truy xuất (retrieval)? |
|----------------|------|---------------|-------------------------------|
| `doc_id` | string duy nhất | `library-room-booking` | Truy vết và xóa toàn bộ chunk thuộc về một tài liệu cụ thể |
| `source_url` | URL | `https://library.vinuni.edu.vn/room-booking/` | Kiểm chứng nguồn gốc và trích dẫn câu trả lời |
| `retrieved_at` | ISO date | `2026-08-03` | Kiểm tra tính cập nhật của dữ liệu |
| `document_version` | string | `POL-LLR-001-V4.0` | Ưu tiên áp dụng các văn bản chính sách có hiệu lực mới nhất |
| `audience` | enum | `student`, `faculty`, `all` | Phân loại và lọc đúng nhóm đối tượng người dùng (bắt buộc K3) |
| `department` | string | `library` | Thu hẹp phạm vi tìm kiếm theo đơn vị quản lý |
| `category` | string | `room-booking` | Hỗ trợ lọc danh mục theo loại nghiệp vụ |
| `language` | string | `en` | Định hướng sử dụng mô hình embedding phù hợp |

---

## 2. Thiết kế chiến lược (Strategy Design) — Nhóm (15 điểm)

### Phân tích đường cơ sở (Baseline Analysis)

Chạy `ChunkingStrategyComparator().compare()` trên 3 tài liệu đại diện:

| Tài liệu | Chiến lược (Strategy) | Số lượng Chunk | Độ dài trung bình | Giữ được ngữ cảnh không? |
|-----------|----------|-------------|------------|-------------------|
| graduate-faculty-library-services | FixedSizeChunker (`fixed_size`) | 5 | 411.20 | Thường cắt ngang giữa các dòng quy định |
| graduate-faculty-library-services | SentenceChunker (`by_sentences`) | 9 | 226.33 | Giữ ranh giới câu sạch nhưng tạo nhiều mảnh ngắn |
| graduate-faculty-library-services | RecursiveChunker (`recursive`) | 5 | 409.60 | Giữ đoạn tốt hơn nhưng chưa lặp lại tiêu đề mục |
| library-access-services-policy | FixedSizeChunker (`fixed_size`) | 15 | 496.00 | Dễ bị mất tiêu đề ngữ cảnh của từng phần |
| library-access-services-policy | SentenceChunker (`by_sentences`) | 31 | 237.26 | Tách câu rất rõ ràng, thích hợp cho tìm kiếm câu ngắn |
| library-access-services-policy | RecursiveChunker (`recursive`) | 17 | 435.76 | Giữ cấu trúc đoạn văn bản tự nhiên |
| library-course-reserve | FixedSizeChunker (`fixed_size`) | 3 | 371.33 | Phù hợp với văn bản ngắn |
| library-course-reserve | SentenceChunker (`by_sentences`) | 3 | 369.33 | Phù hợp với văn bản ngắn |
| library-course-reserve | RecursiveChunker (`recursive`) | 4 | 277.00 | Phù hợp với văn bản ngắn |

### Chiến lược của từng thành viên

**Thành viên 1 — Nguyễn Quang Tường**
- **Loại chiến lược:** `SentenceChunker(max_sentences_per_chunk=3)`
- **Mô tả & lý do chọn cho chủ đề này:** Tách văn bản theo ranh giới câu nguyên vẹn bằng regex `re.split(r'(?<=\. |\! |\? |\.\n)', text)`. Việc gom 3 câu thành 1 chunk giúp bảo toàn các quy định hoàn chỉnh mà không bị cắt đứt giữa câu, rất phù hợp với văn bản chính sách có nhiều điều khoản ngắn.

**Thành viên 2 — Phạm Đình Minh**
- **Loại chiến lược:** Custom `HeadingAwareChunker(chunk_size=1200)`
- **Mô tả & lý do chọn cho chủ đề này:** Tách Markdown theo tiêu đề (heading); nếu một mục dài hơn 700 ký tự sẽ dùng `RecursiveChunker` chia tiếp. Heading của mục được gắn lại vào mọi chunk con để giữ thông tin chủ đề ngữ cảnh.

**Thành viên 3 — Nguyễn Đình Bình**
- **Loại chiến lược:** `RecursiveChunker(chunk_size=500)`
- **Mô tả & lý do chọn cho chủ đề me:** Chia đệ quy ưu tiên theo danh sách dấu phân cách `["\n\n", "\n", ". ", " ", ""]`. Chiến lược này thích hợp để bảo vệ cấu trúc đoạn văn (paragraph) và hạn chế việc chia cắt vô lý.

### So Sánh Giữa Các Thành Viên

| Thành viên | Chiến lược (Strategy) | Điểm truy xuất (/10) | Điểm mạnh | Điểm yếu |
|-----------|----------|----------------------|-----------|----------|
| Nguyễn Quang Tường | `SentenceChunker(max_sentences_per_chunk=3)` | 10 / 10 | Ranh giới câu sạch, không bao giờ cắt đứt câu giữa chừng | Nếu tiêu đề nằm ở câu trước có thể bị tách khỏi câu nội quy |
| Phạm Đình Minh | `HeadingAwareChunker(chunk_size=1200)` | 10 / 10 | Giữ tiêu đề ngữ cảnh trong mọi chunk con | Chunk dài hơn; phụ thuộc vào cấu trúc Markdown tiêu đề sạch |
| Nguyễn Đình Bình | `RecursiveChunker(chunk_size=500)` | 9 / 10 | Chia theo khối đoạn văn tự nhiên, linh hoạt | Dễ bị quá giới hạn chunk_size nếu đoạn văn dài không chứa `\n` |

**Chiến lược nào tốt nhất cho chủ đề này? Tại sao?**
> Chiến lược `HeadingAwareChunker` và `SentenceChunker` tỏ ra vượt trội đối với tài liệu quy định đại học. Vì các văn bản chính sách chứa nhiều con số định lượng (như số tài liệu, số ngày, số tiền phạt), việc kết hợp tiêu đề ngữ cảnh (`HeadingAware`) hoặc giữ trọn ranh giới câu (`SentenceChunker`) giúp câu hỏi truy xuất không bị lẫn lộn giữa các đối tượng áp dụng khác nhau.

---

## 3. Câu hỏi đánh giá & Chất lượng truy xuất (Retrieval Quality) — Nhóm (10 điểm)

### Câu hỏi đánh giá & Câu trả lời chuẩn (nhóm thống nhất)

| # | Câu hỏi (Query) | Câu trả lời chuẩn (Gold Answer) | Chunk nào chứa thông tin? |
|---|---|---|---|
| 1 | For undergraduate students, how many items can be borrowed, for how long, and how many renewals are allowed? | 3 items, 2 weeks, renew once for 1 week. | `undergraduate-library-services` |
| 2 | What are the room booking limits: hours per session, sessions per day and per week, and how far in advance? | Same day/up to 1 week; 2 hours/session, 2 sessions/day, 4 sessions/week. | `library-room-booking` |
| 3 | For how many days are requested library items held for pickup? | 2 days. | `undergraduate-library-services` |
| 4 | What happens when borrowed library equipment is overdue for more than five days? | It is considered lost; replacement must be paid. | `library-access-services-policy` |
| 5 | How should faculty place materials on Course Reserve, and how early should they submit the request? | Use the reserve request form at least 8 weeks before the course. | `library-course-reserve` |

### Tổng hợp chất lượng truy xuất của nhóm

| # | Câu hỏi | Chiến lược tốt nhất cho câu này | Có chunk liên quan trong top-3? | Ghi chú |
|---|---------|-------------------------------|-------------------------------|---------|
| 1 | Undergraduate: số item, thời hạn, số lần gia hạn? | `SentenceChunker` + Filter `audience=student` | Có (Hạng 1) | Lọc audience giúp loại bỏ thông tin của Faculty |
| 2 | Giới hạn đặt phòng theo tuần/ngày/phiên? | `HeadingAwareChunker` / `SentenceChunker` | Có (Hạng 1) | Tìm kiếm chính xác 4 chỉ số giới hạn đặt phòng |
| 3 | Tài liệu được giữ để nhận trong bao lâu? | `SentenceChunker` | Có (Hạng 1) | Trả về quy định giữ tài liệu trong 2 ngày |
| 4 | Thiết bị quá hạn hơn 5 ngày thì sao? | `RecursiveChunker` / `SentenceChunker` | Có (Hạng 1) | Trả về quy định xem như bị mất & bồi thường |
| 5 | Faculty đặt Course Reserve thế nào và trước bao lâu? | `HeadingAwareChunker` | Có (Hạng 1) | Trả về hướng dẫn nộp form trước 8 tuần |

**Lọc bằng metadata có giúp ích không? Ở câu hỏi nào?**
> Lọc bằng metadata cực kỳ hữu ích, đặc biệt ở **Câu hỏi 1**. Vì quy định mượn tài liệu của sinh viên (`undergraduate`) và giảng viên (`faculty`) nằm ở hai văn bản riêng biệt nhưng có cấu trúc và từ khóa giống hệt nhau, việc áp dụng `metadata_filter={"audience": "student"}` giúp loại bỏ 100% các đoạn văn bản của nhóm đối tượng khác, đảm bảo độ chính xác tuyệt đối.

---

## 4. Thuyết trình (Demo) & Bài học nhóm — Nhóm (5 điểm)

**Những phân tích (insights) hay nhất nhóm sẽ trình bày:**
1. **Tầm quan trọng của việc làm sạch dữ liệu (Data Cleaning):** Bỏ các thành phần dư thừa như menu, header, footer của trang web giúp tránh nhiễu từ khóa và làm tăng điểm tương đồng Cosine thực sự của chunk.
2. **Giá trị của Metadata Filtering:** Việc sử dụng trường metadata `audience` giải quyết triệt để bài toán chồng chéo chính sách giữa các nhóm người dùng trong môi trường đại học.
3. **Ảnh hưởng của việc chọn Chunker:** `SentenceChunker` và `HeadingAwareChunker` giúp giữ nguyên vẹn ngữ cảnh điều khoản tốt hơn nhiều so với việc cắt cố định theo số ký tự (`FixedSizeChunker`).

**Bài học rút ra khi so sánh trong nhóm:**
> Cùng một bộ dữ liệu và cùng một bộ câu hỏi benchmark, chiến lược cắt chunk khác nhau tạo ra sự chênh lệch rõ rệt về điểm tương đồng và độ mạch lạc của câu trả lời. Cắt chunk có nhận biết tiêu đề và ranh giới câu giúp LLM tổng hợp câu trả lời chính xác và không bị đứt đoạn thông tin.

**Nếu làm lại, nhóm sẽ thay đổi gì trong chiến lược dữ liệu (data strategy)?**
> Nhóm sẽ thiết kế thêm các trường metadata như `section_title` và `policy_level` ngay từ khâu crawl dữ liệu để hỗ trợ lọc đa tầng (multi-level filtering) khắt khe hơn nữa trước khi thực hiện truy xuất vector.

---

## Tự Đánh Giá (Phần Nhóm)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Lựa chọn tài liệu (Document Set Quality) | 10 / 10 |
| Thiết kế chiến lược (Strategy Design) | 15 / 15 |
| Chất lượng truy xuất (Retrieval Quality) | 10 / 10 |
| Thuyết trình (Demo) | 5 / 5 |
| **Tổng phần nhóm** | **40 / 40** |
