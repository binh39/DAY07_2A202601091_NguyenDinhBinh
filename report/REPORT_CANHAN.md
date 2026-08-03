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
| 1 | Sinh viên đăng ký học phần trên cổng học vụ. | Người học chọn môn học qua hệ thống đào tạo. | Cao | 0,155293 | Có — cao nhất trong 5 cặp |
| 2 | Thư viện cho phép sinh viên gia hạn tài liệu. | Sinh viên có thể kéo dài thời gian mượn sách. | Cao | -0,060855 | Không |
| 3 | Học phí phải được thanh toán trước hạn. | Cây xanh cần ánh sáng để quang hợp. | Thấp | -0,052795 | Có |
| 4 | Sinh viên cần kiểm tra môn tiên quyết trước khi đăng ký. | Đăng ký học phần có thể yêu cầu điều kiện tiên quyết. | Cao | -0,004012 | Không |
| 5 | Ký túc xá có giờ đóng cửa. | Thư viện cung cấp không gian học tập. | Thấp | -0,006825 | Có |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Cặp 2 và cặp 4 bất ngờ nhất vì hai câu gần như đồng nghĩa nhưng điểm lại xấp xỉ 0 hoặc âm. Các điểm trên được tính bằng `MockEmbedder`, vốn tạo vector xác định từ toàn bộ chuỗi nhưng không học ngữ nghĩa; vì vậy nó phù hợp để kiểm tra luồng code chứ không phù hợp để kết luận chất lượng biểu diễn tiếng Việt. Khi benchmark chính thức, nhóm nên dùng cùng một local multilingual embedder để so sánh có ý nghĩa.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Tôi chạy cùng 5 câu hỏi chuẩn ghi trong `REPORT_NHOM.md` bằng
`HeadingAwareChunker(chunk_size=1200)` và mô hình
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Bộ dữ liệu gồm
8 tài liệu VinUni Library đã làm sạch, tạo 68 chunk. Câu 1 dùng bộ lọc
`audience=student`; các câu còn lại tìm trên toàn bộ corpus.

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Undergraduate: số item, thời hạn, số lần gia hạn? | `_Q1_TOP1_` | `_Q1_SCORE_` | `_Q1_RELEVANT_` | 3 items, 2 weeks, gia hạn một lần trong 1 tuần |
| 2 | Giới hạn đặt phòng theo tuần/ngày/phiên? | `_Q2_TOP1_` | `_Q2_SCORE_` | `_Q2_RELEVANT_` | Đặt cùng ngày hoặc trước tối đa 1 tuần; 2 giờ/phiên, 2 phiên/ngày, 4 phiên/tuần |
| 3 | Tài liệu được giữ để nhận trong bao lâu? | `_Q3_TOP1_` | `_Q3_SCORE_` | `_Q3_RELEVANT_` | Giữ 2 ngày, sau đó yêu cầu bị hủy |
| 4 | Thiết bị quá hạn hơn 5 ngày thì sao? | `_Q4_TOP1_` | `_Q4_SCORE_` | `_Q4_RELEVANT_` | Được xem là mất và phải trả chi phí thay thế |
| 5 | Faculty đặt Course Reserve thế nào và trước bao lâu? | `_Q5_TOP1_` | `_Q5_SCORE_` | `_Q5_RELEVANT_` | Gửi reserve request form ít nhất 8 tuần trước khóa học |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** `_TOP3_SUCCESSES_` / 5  
**Điểm retrieval theo rubric:** `_BENCHMARK_SCORE_` / 10.

Kết quả đầy đủ có thể tái lập bằng `python bench.py --provider local` và được
lưu trong `report/benchmark_results.json`. Agent dùng câu trả lời trích xuất
offline: chỉ chọn câu từ context đã retrieve và gắn chỉ số nguồn, không phát
sinh thêm sự kiện khi máy không có API key.

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Chưa thể điền trung thực vì buổi demo chưa diễn ra và chưa nhận kết quả từ các
> thành viên khác. Sau buổi demo, tôi sẽ bổ sung 2–3 câu về một chiến lược thực tế
> đã quan sát, thay vì dự đoán trước nội dung của người khác.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 10 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | `_BENCHMARK_SCORE_` / 10 |
| **Tổng phần cá nhân (trước phản hồi demo)** | **`_PERSONAL_TOTAL_` / 60** |
