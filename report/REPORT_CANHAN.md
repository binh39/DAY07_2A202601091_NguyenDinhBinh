# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Nguyễn Đình Bình

**MSSV:** 2A202601091

**Nhóm:** K3 — chủ đề dịch vụ thư viện
**Ngày:** 2026-08-03

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Bài tập 1.1)

**Độ tương tự cosine cao nghĩa là gì?**

Hai vector embedding có cosine similarity cao khi chúng hướng gần giống nhau. Với văn bản, điều đó thường cho thấy hai câu hoặc đoạn đang biểu đạt nội dung tương tự, dù cách dùng từ có thể khác nhau.

**Ví dụ có độ tương tự cao:**

- Câu A: Sinh viên được mượn tối đa ba tài liệu trong 15 ngày.
- Câu B: Thời hạn mượn của sinh viên là 15 ngày với tối đa 3 cuốn.
- Lý do: Hai câu cùng nói về đối tượng, số lượng và thời hạn mượn, chỉ khác cách diễn đạt.

**Ví dụ có độ tương tự thấp:**

- Câu A: Thư viện cung cấp dịch vụ mượn trả sách cho sinh viên.
- Câu B: Công thức nấu phở cần chuẩn bị nước dùng và gia vị.
- Lý do: Hai câu thuộc hai chủ đề không liên quan là dịch vụ thư viện và nấu ăn.

**Tại sao ưu tiên cosine hơn khoảng cách Euclid cho text embeddings?**

Cosine tập trung vào hướng vector nên ít bị ảnh hưởng bởi độ lớn, trong khi Euclid thay đổi theo cả hướng lẫn độ lớn. Hướng vector thường thể hiện quan hệ nội dung phù hợp hơn khi so sánh text embeddings.

### Bài toán tính toán Chunking (Bài tập 1.2)

Với tài liệu 10.000 ký tự, `chunk_size=500`, `overlap=50`:

```text
ceil((10000 - 50) / (500 - 50))
= ceil(9950 / 450)
= ceil(22.111...)
= 23 chunks
```

Khi tăng overlap lên 100:

```text
ceil((10000 - 100) / (500 - 100))
= ceil(9900 / 400)
= 25 chunks
```

Số chunk tăng từ 23 lên 25. Overlap lớn hơn giúp giữ ngữ cảnh ở ranh giới chunk, nhưng làm tăng dung lượng lưu trữ và chi phí truy xuất.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

### Các hàm chia nhỏ

**`SentenceChunker.chunk`:** Tôi dùng regex `(?<=[.!?])(?:[ \t]+|\n+)` để tách sau dấu kết thúc câu khi tiếp theo là khoảng trắng hoặc xuống dòng. Các câu được `strip()`, loại phần rỗng rồi nhóm theo `max_sentences_per_chunk`; văn bản rỗng trả về danh sách rỗng.

**`RecursiveChunker.chunk` / `_split`:** Thuật toán thử lần lượt các separator theo độ ưu tiên, ghép phần nhỏ vào buffer đến giới hạn `chunk_size`, rồi đệ quy phần quá dài bằng separator tiếp theo. Base case là đoạn đã vừa kích thước; nếu hết separator hoặc gặp separator rỗng thì cắt cố định theo ký tự.

**`compute_similarity`:** Tính dot product chia cho tích độ lớn hai vector. Nếu một vector có độ lớn bằng 0 thì trả về `0.0` để tránh chia cho 0.

**`ChunkingStrategyComparator`:** Chạy ba chiến lược fixed-size, sentence và recursive trên cùng văn bản; trả về danh sách chunk, số lượng và độ dài trung bình để so sánh.

### Lớp EmbeddingStore

**`add_documents` + `search`:** Mỗi `Document` được chuẩn hóa thành record gồm ID, content, bản sao metadata, embedding và storage ID duy nhất. Store luôn giữ bản in-memory, có thể mirror sang ChromaDB nếu khả dụng; tìm kiếm nhúng query, tính dot product, sắp xếp giảm dần rồi lấy `top_k`.

**`search_with_filter` + `delete_document`:** Metadata được lọc trước khi tính similarity. `delete_document` tìm mọi chunk có `metadata['doc_id']` tương ứng, xóa khỏi bộ nhớ và mirror thao tác sang ChromaDB khi backend hoạt động.

### Tác tử KnowledgeBaseAgent

Agent lấy top-k chunk, đánh số từng nguồn và ghép vào phần `Ngữ cảnh` của prompt. Prompt yêu cầu chỉ trả lời từ ngữ cảnh và báo không đủ thông tin nếu thiếu căn cứ, sau đó được truyền cho `llm_fn`.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

### Kết quả kiểm thử

```text
$ python -m pytest tests/ -v
collected 42 items
tests/test_solution.py .......................................... [100%]
============================= 42 passed in 0.07s =============================
```

**Số lượng test vượt qua:** 42 / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|---|---|---|---|---:|---|
| 1 | Sinh viên được mượn tối đa ba tài liệu trong 15 ngày. | Thời hạn mượn của sinh viên là 15 ngày với tối đa 3 cuốn. | Cao | 0.5935 | Có |
| 2 | Tài liệu có thể được gia hạn trước ngày hết hạn. | Bạn đọc được kéo dài thời gian mượn trước khi sách đến hạn. | Cao | 0.5144 | Có |
| 3 | Thư viện cung cấp dịch vụ mượn trả sách cho sinh viên. | Công thức nấu phở cần chuẩn bị nước dùng và gia vị. | Thấp | 0.2239 | Có |
| 4 | Tại cơ sở Thủ Đức, sinh viên mượn sách ở phòng C111. | Phòng C111 là nơi làm thủ tục mượn tài liệu tại cơ sở Thủ Đức. | Cao | 0.5802 | Có |
| 5 | Luận văn và báo cáo khoa học được sử dụng tại thư viện. | Dự báo thời tiết ngày mai có mưa lớn trên diện rộng. | Thấp | 0.2700 | Có |

Cặp 2 có điểm thấp hơn cặp 1 và 4 dù cùng diễn đạt ý gia hạn, vì backend offline dùng character n-gram nên nhạy với mức độ trùng từ. Điều này cho thấy điểm similarity phụ thuộc mạnh vào backend: biểu diễn lexical nhận biết tốt từ/cụm gần nhau nhưng không hiểu đồng nghĩa sâu như mô hình semantic được huấn luyện.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Cấu hình: `HeadingSectionChunker(chunk_size=650)`, 11 chunks, backend `offline local UTF-8 char n-gram hashing`. Câu 1 dùng `metadata_filter={"audience": "student"}`. Chi tiết top-3 nằm trong `benchmark_results.md`.

| # | Câu hỏi | Top-1 chunk truy xuất được | Score | Liên quan? | Câu trả lời của Agent |
|---|---|---|---:|---|---|
| 1 | Sinh viên mượn tài liệu mã M.xxx tối đa bao nhiêu và bao lâu? | Quy định 3 tài liệu trong 15 ngày cho mã M.xxx/MVL.xxx | 0.5739 | Có | Tối đa 3 tài liệu/lượt trong 15 ngày |
| 2 | Sinh viên được mượn tối đa bao nhiêu giáo trình GT.xxx/M2VL.xxx? | Chính sách tài liệu theo loại và mã tài liệu | 0.5842 | Có | Tối đa 5 giáo trình/lượt |
| 3 | HCMUS cho mượn tối đa bao nhiêu cuốn mỗi lần? | Mục “Mượn sách” của HCMUS | 0.6794 | Có | Tối đa 5 cuốn/lần |
| 4 | Tài liệu HCMUS được gia hạn khi nào; quá hạn có gia hạn không? | Mục “Gia hạn, quá hạn và đặt mượn” | 0.6474 | Có | Gia hạn trong 2 ngày trước hạn; quá hạn không được gia hạn |
| 5 | Mượn sách ở đâu tại cơ sở Thủ Đức HCMUS? | Mục “Mượn sách”, phân biệt hai cơ sở | 0.5951 | Có | Làm thủ tục tại phòng C111 |

**Số câu có chunk liên quan trong top-3:** 5 / 5. Cả năm tài liệu đúng đều ở top-1, đạt điểm bằng chứng retrieval **10/10**.

**Bài học:** Giữ heading cùng nội dung giúp chunk có ngữ cảnh rõ và dễ truy vết nguồn. Đồng thời cần ghi rõ backend embedding vì cùng corpus nhưng cách biểu diễn vector khác nhau có thể làm thứ hạng retrieval thay đổi đáng kể.

---

## Tự đánh giá

| Tiêu chí | Điểm tự đánh giá |
|---|---:|
| Khởi động | 5 / 5 |
| Hướng tiếp cận | 10 / 10 |
| Hoàn thiện code | 30 / 30 |
| Dự đoán độ tương tự | 5 / 5 |
| Kết quả truy xuất | 10 / 10 |
| **Tổng phần cá nhân** | **60 / 60** |
