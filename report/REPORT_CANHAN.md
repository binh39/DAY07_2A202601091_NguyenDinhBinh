# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Phạm Đức Trung

**MSSV:** 2A202601253

**Nhóm:** F1

**Ngày:** 2026-08-03

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Bài tập 1.1)

Cosine similarity cao nghĩa là hai vector embedding có hướng gần giống nhau; với văn bản, chúng thường thể hiện nội dung tương tự dù cách dùng từ có thể khác.

**Ví dụ có độ tương tự cao:**

- Câu A: Undergraduate students may borrow three items for two weeks.
- Câu B: The undergraduate loan limit is 3 items with a two-week period.
- Lý do: Hai câu cùng nói về giới hạn ba tài liệu và thời hạn hai tuần của sinh viên đại học VinUni.

**Ví dụ có độ tương tự thấp:**

- Câu A: VinUni Library provides borrowing services for students.
- Câu B: A traditional soup recipe requires vegetables and spices.
- Lý do: Hai câu thuộc hai chủ đề không liên quan là dịch vụ thư viện và nấu ăn.

Cosine tập trung vào hướng vector nên ít bị ảnh hưởng bởi độ lớn, trong khi khoảng cách Euclid thay đổi theo cả hướng lẫn độ lớn. Hướng vector thường phù hợp hơn để biểu diễn quan hệ nội dung giữa text embeddings.

### Bài toán Chunking (Bài tập 1.2)

Với 10.000 ký tự, `chunk_size=500`, `overlap=50`:

```text
ceil((10000 - 50) / (500 - 50))
= ceil(9950 / 450)
= 23 chunks
```

Khi tăng overlap lên 100:

```text
ceil((10000 - 100) / (500 - 100))
= ceil(9900 / 400)
= 25 chunks
```

Số chunk tăng từ 23 lên 25. Overlap lớn hơn giúp giữ ngữ cảnh ở ranh giới chunk nhưng làm tăng số record, dung lượng và chi phí truy xuất.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

### Chunking và similarity

**`SentenceChunker.chunk`:** Dùng regex `(?<=[.!?])(?:[ \t]+|\n+)` để tách tại khoảng trắng sau dấu kết thúc câu. Các câu được `strip()`, bỏ phần rỗng và nhóm tối đa theo `max_sentences_per_chunk`; text rỗng trả `[]`.

**`RecursiveChunker.chunk` / `_split`:** Thử separator theo thứ tự đoạn, dòng, câu, từ và ký tự; ghép các phần vào buffer đến trước khi vượt `chunk_size`. Đoạn quá dài được xử lý bằng separator tiếp theo; khi hết separator hoặc separator rỗng thì cắt fixed-size để bảo đảm đệ quy kết thúc.

**`compute_similarity`:** Tính dot product chia cho tích norm hai vector. Nếu một norm bằng 0 thì trả `0.0` trước khi chia.

**`ChunkingStrategyComparator`:** Chạy fixed-size, sentence và recursive trên cùng input; trả về `count`, `avg_length` và `chunks`, đồng thời tránh chia cho 0 khi text rỗng.

### EmbeddingStore

Mỗi `Document` được chuẩn hóa thành record gồm ID, content, bản sao metadata, embedding và storage ID duy nhất. Store giữ bản in-memory, có thể mirror sang ChromaDB; tìm kiếm nhúng query, tính dot product, sắp xếp giảm dần rồi lấy `top_k`.

`search_with_filter` lọc chính xác metadata trước khi tính similarity. `delete_document` xóa mọi chunk có `metadata['doc_id']` tương ứng khỏi bộ nhớ và ChromaDB nếu backend này hoạt động.

### KnowledgeBaseAgent

Agent truy xuất top-k chunk, đánh số nguồn và ghép vào phần `Ngữ cảnh`. Prompt yêu cầu chỉ trả lời từ ngữ cảnh và báo không đủ thông tin nếu thiếu căn cứ, sau đó gọi `llm_fn`.

### Chiến lược cá nhân trên corpus VinUni

Tôi dùng `RecursiveChunker(chunk_size=500)`: ưu tiên tách theo đoạn, dòng, câu và từ trước khi phải cắt theo ký tự. Đây là biến strategy duy nhất của benchmark cá nhân; corpus, năm query, embedder và cách tính điểm được giữ giống benchmark chung để so sánh công bằng.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

```text
$ python -m pytest tests/ -v
collected 42 items
tests/test_solution.py .......................................... [100%]
============================= 42 passed in 0.08s =============================
```

**Số lượng test vượt qua:** 42 / 42

Checkpoint chunking/similarity theo tài liệu hướng dẫn:

```text
$ python -m pytest tests -k "Chunker or Similarity or Compare" -v
====================== 23 passed, 19 deselected in 0.04s ======================
```

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|---|---|---|---|---:|---|
| 1 | Undergraduate students may borrow three items for two weeks. | The undergraduate loan limit is 3 items with a two-week period. | Cao | 0.4910 | Có |
| 2 | Study rooms can be booked for no more than two hours per session. | Each room reservation has a maximum duration of 2 hours. | Cao | 0.2429 | Có, tương đối |
| 3 | VinUni Library provides borrowing services for students. | A traditional soup recipe requires vegetables and spices. | Thấp | 0.1418 | Có |
| 4 | Students may use at most two course reserve items for two hours. | The course reserve limit is 2 items with a maximum use time of 2 hours. | Cao | 0.5872 | Có |
| 5 | Late library materials may result in an overdue fine. | Tomorrow's weather forecast predicts heavy rain. | Thấp | 0.1118 | Có |

Cặp 2 bất ngờ nhất vì cùng nói giới hạn đặt phòng hai giờ nhưng chỉ đạt 0.2429 do ít character n-gram trùng nhau. Điểm này vẫn cao hơn hai cặp khác chủ đề, cho thấy backend lexical phân biệt được phần nào nhưng không hiểu đồng nghĩa sâu như embedding semantic đã huấn luyện.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Cấu hình benchmark:

- Corpus: `data/vinuni_library` do Phạm Đình Minh thu thập.
- 8 tài liệu Markdown, provenance trong `sources.csv`.
- `RecursiveChunker(chunk_size=500)` tạo 72 chunks.
- Backend: `offline local UTF-8 char n-gram hashing`.
- Đây là lexical hashing deterministic, không phải semantic multilingual. `sentence-transformers` đã được cài nhưng model local lỗi tương thích `Pooling`; vì vậy kết quả được phân tích theo evidence, coherence và provenance, không coi cosine score là bằng chứng đúng.
- Câu 1 lọc `audience=student`; bốn câu còn lại tìm trên toàn corpus.
- Năm query đã khóa chung cho nhóm, lần lượt kiểm tra số liệu, điều kiện, quy trình, liệt kê và ngoại lệ.
- `load_documents()` loại front matter trước khi chunk; metadata được trải lại lên từng chunk bởi `ingest.py`.
- Chi tiết top-3, `doc_id`, `chunk_index`, preview và gold answer: `benchmark_results.md`.
- Kết quả máy của cả năm strategy: `report/benchmark_results.json`.

| # | Loại | Evidence chunk tốt nhất | Vị trí | Agent đúng? | Điểm |
|---|---|---|---:|---|---:|
| 1 | Số liệu + filter | `undergraduate-library-services`, chunk 1, score 0.4373 | 2 | Không | 1/2 |
| 2 | Điều kiện | `library-access-services-policy`, chunk 6, score 0.4039 | 1 | Có | 2/2 |
| 3 | Quy trình | `library-course-reserve`, chunk 2, score 0.6153 | 1 | Có | 2/2 |
| 4 | Liệt kê | `library-hours-access`, chunk 2, score 0.6680 | 1 | Có | 2/2 |
| 5 | Ngoại lệ | `library-fines-damages`, chunk 3, score 0.4736 | 1 | Có | 2/2 |

**Kết quả chấm ở mức chunk:** **9/10**. Cả 5 gold answer có evidence trong top-3, nhưng câu 1 chỉ được 1 điểm: top-1 là đúng `doc_id` nhưng là chunk 0 nói về thẻ thư viện, không chứa “3 items / two weeks”; evidence thật nằm ở chunk 1, top-2. Agent trích top-1 nên không trả lời được con số.

**A/B metadata filter:** Với filter, top-3 câu 1 là các chunk undergraduate `(0, 1, 3)` và evidence ở hạng 2. Không filter, top-3 thành `library-faq:3`, `faculty-library-services:0`, `undergraduate-library-services:0`; evidence biến mất hoàn toàn. Filter tăng precision và recall evidence, tránh trộn quyền mượn faculty.

**Failure case cá nhân:** Query 1 chứng minh score/doc đúng chưa đủ. Nguyên nhân là chunk tiêu đề/thẻ thư viện có nhiều từ chủ đề nên thắng chunk chứa số liệu; Recursive không lặp heading vào chunk 1. Cải thiện: gắn heading vào mỗi chunk con, thêm overlap nhỏ trong section hoặc rerank theo sự hiện diện của số liệu/đơn vị. Không đổi query sau khi thấy thất bại.

---

## Tự đánh giá

| Tiêu chí | Điểm tự đánh giá |
|---|---:|
| Khởi động | 5 / 5 |
| Hướng tiếp cận | 10 / 10 |
| Hoàn thiện code | 30 / 30 |
| Dự đoán độ tương tự | 5 / 5 |
| Kết quả truy xuất | 9 / 10 |
| **Tổng phần cá nhân** | **59 / 60** |
