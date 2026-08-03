# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Phạm Đình Minh

**MSSV:** 2A202601979

**Nhóm:** F1

**Ngày:** 03/08/2026

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**
> Độ tương tự cosine cao nghĩa là hai vector embedding có hướng gần nhau, vì vậy hai đoạn văn bản thường biểu đạt nội dung hoặc ý nghĩa gần nhau dù không nhất thiết dùng đúng các từ giống nhau.

**Ví dụ có độ tương tự CAO:**
- Câu A: Sinh viên có thể gia hạn thời gian mượn sách tại thư viện.
- Câu B: Người học được phép kéo dài thời hạn mượn tài liệu thư viện.
- Tại sao tương đồng: Hai câu dùng từ khác nhau nhưng cùng nói về việc gia hạn tài liệu đã mượn.

**Ví dụ có độ tương tự THẤP:**
- Câu A: Sinh viên phải đóng học phí trước ngày hết hạn.
- Câu B: Cây xanh cần ánh sáng để quang hợp.
- Tại sao khác: Hai câu thuộc hai chủ đề và miền kiến thức hoàn toàn khác nhau.

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**
> Cosine similarity tập trung vào hướng của vector, tức là mẫu biểu diễn ngữ nghĩa, và ít bị ảnh hưởng bởi độ lớn của vector. Khoảng cách Euclid phụ thuộc nhiều vào độ lớn nên hai embedding cùng hướng nhưng khác norm vẫn có thể bị xem là xa nhau.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> Phép tính: `ceil((10.000 - 50) / (500 - 50)) = ceil(9.950 / 450) = ceil(22,11) = 23`.
>
> Đáp án: **23 chunks**.

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**
> Khi overlap tăng lên 100, số chunk là `ceil((10.000 - 100) / (500 - 100)) = ceil(24,75) = 25`, tức tăng từ 23 lên 25. Overlap lớn hơn giúp bảo toàn ngữ cảnh ở ranh giới giữa hai chunk, nhưng làm tăng dữ liệu lặp, số embedding và chi phí truy xuất.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi lập trình (implement) các phần chính trong gói `src`.

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:
> Tôi dùng regex `(?<=[.!?])(?:[ \t]+|\n+)` để tách tại khoảng trắng hoặc xuống dòng đứng sau dấu kết thúc câu, nhờ đó dấu câu vẫn được giữ trong câu phía trước. Sau khi tách, từng câu được `strip()`, phần rỗng bị loại bỏ và các câu được gom theo `max_sentences_per_chunk`; text rỗng trả về danh sách rỗng.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:
> Thuật toán thử lần lượt các separator từ ranh giới tự nhiên lớn đến nhỏ: đoạn, dòng, câu, từ rồi ký tự. Nếu một phần còn dài, `_split` tiếp tục xử lý bằng separator ưu tiên thấp hơn và đồng thời gom các phần nhỏ tới gần `chunk_size`. Base case là text đã không vượt giới hạn; nếu hết separator hoặc gặp separator rỗng thì cắt cố định theo `chunk_size`, bảo đảm đệ quy luôn kết thúc.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:
> `add_documents` chuyển mỗi `Document` thành một record gồm ID duy nhất, content, bản sao metadata và embedding; `doc_id` được bổ sung nếu metadata chưa có. `search` tạo embedding của query đúng một lần, tính dot product với embedding của từng record, sắp xếp điểm giảm dần và trả tối đa `top_k` kết quả.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:
> `search_with_filter` lọc record trước khi xếp hạng và yêu cầu mọi cặp key/value trong bộ lọc đều khớp metadata. Sau đó hàm dùng chung `_search_records` với search thường. `delete_document` tạo lại danh sách store sau khi loại toàn bộ record có `metadata['doc_id']` tương ứng và trả `True` nếu kích thước store giảm.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:
> `answer` lấy top-k chunk từ store rồi đánh số `[1]`, `[2]`, kèm `doc_id`, nguồn và nội dung để có thể truy vết. Prompt gồm chỉ dẫn chỉ sử dụng context, phần context, câu hỏi và nhãn `Answer:`; nếu store không có kết quả, agent trả thông báo thiếu ngữ cảnh thay vì gọi LLM.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

Vượt qua bộ kiểm thử là điều kiện tính điểm phần này.

### Kết Quả Kiểm Thử (Test Results)

```
$ python -m pytest tests -v
============================= test session starts =============================
platform win32 -- Python 3.11.9, pytest-9.1.1, pluggy-1.6.0
collected 42 items

tests/test_solution.py ..........................................       [100%]

============================= 42 passed in 0.09s ==============================
```

**Số lượng bài test vượt qua (pass):** 42 / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | Sinh viên đăng ký học phần trên cổng học vụ. | Người học chọn môn học qua hệ thống đào tạo. | Cao | 0,529247 | Có |
| 2 | Thư viện cho phép sinh viên gia hạn tài liệu. | Sinh viên có thể kéo dài thời gian mượn sách. | Cao | 0,686346 | Có — cao nhất trong 5 cặp |
| 3 | Học phí phải được thanh toán trước hạn. | Cây xanh cần ánh sáng để quang hợp. | Thấp | -0,024171 | Có — thấp nhất trong 5 cặp |
| 4 | Sinh viên cần kiểm tra môn tiên quyết trước khi đăng ký. | Đăng ký học phần có thể yêu cầu điều kiện tiên quyết. | Cao | 0,533238 | Có |
| 5 | Ký túc xá có giờ đóng cửa. | Thư viện cung cấp không gian học tập. | Thấp | 0,256731 | Có — thấp hơn rõ rệt ba cặp đồng nghĩa |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Cặp 5 bất ngờ nhất vì hai câu khác chủ đề vẫn có cosine dương 0,256731. Tuy
> nhiên điểm này vẫn thấp hơn rõ rệt ba cặp diễn đạt gần nghĩa (0,529–0,686), còn
> cặp học phí–quang hợp thấp nhất và hơi âm. Điều đó cho thấy embedding có thể giữ
> một mức tương đồng nền do cấu trúc câu/ngữ cảnh chung, nên cần đánh giá theo thứ
> hạng và tập benchmark thay vì coi một ngưỡng cosine đơn lẻ là đúng tuyệt đối.
> Các điểm được tính bằng multilingual model local, không dùng MockEmbedder.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Tôi chạy cùng 5 câu hỏi chuẩn ghi trong `REPORT_NHOM.md` bằng
`HeadingAwareChunker(chunk_size=1200)` và mô hình
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Bộ dữ liệu gồm
8 tài liệu VinUni Library đã làm sạch, tạo 68 chunk. Câu 1 và câu 3 dùng bộ lọc
`audience=student`; các câu còn lại tìm trên toàn bộ corpus.

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Undergraduate: số item, thời hạn, số lần gia hạn? | `undergraduate-library-services`, chunk 1 — Borrowing privileges | 0,687499 | Có, top-1 | 3 items, 2 weeks, gia hạn một lần trong 1 tuần |
| 2 | Giới hạn đặt phòng theo tuần/ngày/phiên? | `library-room-booking`, chunk 0 — Booking rules | 0,598840 | Có, top-1 | Cùng ngày/tối đa 1 tuần; 2 giờ/phiên, 2 phiên/ngày, 4 phiên/tuần |
| 3 | Tài liệu được giữ để nhận trong bao lâu? | `undergraduate-library-services`, chunk 2 — Equipment loans | 0,683093 | Không ở top-1; chunk đúng hạng 2 | Top-1 thiếu thời hạn 2 ngày nên agent trả lời chưa đủ |
| 4 | Thiết bị quá hạn hơn 5 ngày thì sao? | `undergraduate-library-services`, chunk 2 — Equipment loans | 0,789779 | Có, top-1 | Được xem là mất và phải trả chi phí thay thế |
| 5 | Faculty đặt Course Reserve thế nào và trước bao lâu? | `library-course-reserve`, chunk 2 — Faculty/Staff/instructors | 0,738828 | Có, top-1 | Gửi reserve request form ít nhất 8 tuần trước khóa học |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** `5` / 5
**Điểm retrieval theo rubric:** `9` / 10.

Kết quả đầy đủ có thể tái lập bằng `python bench.py --provider local` và được
lưu trong `report/benchmark_results.json`. Agent dùng câu trả lời trích xuất
offline: chỉ chọn câu từ context đã retrieve và gắn chỉ số nguồn, không phát
sinh thêm sự kiện khi máy không có API key.

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Từ bốn chiến lược của các thành viên khác, tôi nhận thấy SentenceChunker có thể đạt
> cùng 9/10 như HeadingAware nhưng phải tạo 109 chunk thay vì 68. Fixed-size có
> overlap vẫn chỉ đạt 7/10 vì cắt các giới hạn trong cùng một mục. Paragraph của
> Nguyễn Quang Tường cũng đạt 9/10 với chỉ 44 chunks nhưng thiếu heading ở các
> chunk sau. Vì vậy chất lượng ranh giới và khả năng giữ cấu trúc quan trọng hơn
> việc chỉ tăng số chunk.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 10 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | `9` / 10 |
| **Tổng phần cá nhân** | **`59` / 60** |
