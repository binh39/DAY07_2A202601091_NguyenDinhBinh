# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Nguyễn Đình Bình

**MSSV:** 2A202601091

**Nhóm:** F1

**Ngày:** 03/08/2026

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**

> Cosine similarity cao cho thấy hai vector embedding tạo với nhau góc nhỏ, hay nói cách khác là chúng cùng hướng trong không gian vector. Với embedding văn bản, điều này thường cho thấy hai đoạn có nội dung gần nhau về mặt ngữ nghĩa, kể cả khi cách dùng từ không hoàn toàn giống nhau.

**Ví dụ có độ tương tự CAO:**

- Câu A: Sinh viên có thể gia hạn sách đang mượn tại thư viện.
- Câu B: Người học được phép kéo dài thời gian mượn tài liệu.
- Lý do: Cả hai câu đều đề cập đến cùng một chính sách là gia hạn thời hạn mượn tài liệu; khác biệt chủ yếu nằm ở cách diễn đạt.

**Ví dụ có độ tương tự THẤP:**

- Câu A: Thư viện yêu cầu người mượn trả sách trước hạn.
- Câu B: Sinh viên cần đăng ký môn học cho học kỳ tiếp theo.
- Lý do: Hai câu nói về hai nghiệp vụ khác nhau: một bên là lưu thông tài liệu thư viện, bên còn lại là đăng ký học phần.

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**

> Khi so sánh embedding, điều quan trọng thường là hướng biểu diễn nội dung hơn là độ dài vector. Cosine similarity đo mức độ cùng hướng nên phù hợp để xếp hạng văn bản theo mức liên quan ngữ nghĩa. Trong khi đó, khoảng cách Euclid bị ảnh hưởng trực tiếp bởi độ lớn của vector; hai vector biểu diễn ý tương tự nhưng có norm khác nhau vẫn có thể có khoảng cách Euclid đáng kể.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, `chunk_size=500`, `overlap=50`. Bao nhiêu chunks?**

> Khoảng tiến giữa hai chunk là `500 - 50 = 450` ký tự. Áp dụng công thức `ceil((length - overlap) / (chunk_size - overlap))`: `ceil((10.000 - 50) / (500 - 50)) = ceil(9.950 / 450) = 23`.
>
> Đáp án: **23 chunks**.

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**

> Khi `overlap=100`, bước tiến chỉ còn `500 - 100 = 400` ký tự. Khi đó số chunk là `ceil((10.000 - 100) / (500 - 100)) = ceil(9.900 / 400) = 25`, tức tăng từ 23 lên 25. Overlap lớn giúp nội dung gần ranh giới xuất hiện ở cả hai chunk liên tiếp, giảm nguy cơ mất ngữ cảnh khi retrieval. Đổi lại, hệ thống phải lưu nhiều dữ liệu trùng lặp hơn, sinh thêm embedding và tốn chi phí tìm kiếm hơn.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi lập trình (implement) các phần chính trong gói `src`.

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:

> Tôi coi dấu `.`, `!` và `?` là các điểm kết thúc câu cơ bản. Regex được dùng để tách tại phần khoảng trắng ngay sau các dấu này, nhờ đó dấu kết thúc vẫn thuộc về câu trước. Sau khi loại các chuỗi rỗng và khoảng trắng dư, tôi gom liên tiếp số câu không vượt quá `max_sentences_per_chunk`. Cách này tạo chunk dễ đọc hơn so với cắt theo số ký tự thuần túy.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:

> Tôi xây dựng thuật toán theo nguyên tắc ưu tiên giữ cấu trúc tự nhiên của văn bản. Hệ thống thử tách theo đoạn văn trước, sau đó đến dòng, câu, từ và cuối cùng là ký tự. Những đoạn nhỏ được gộp lại nếu tổng độ dài vẫn nằm trong `chunk_size`; một đoạn quá dài sẽ được chia tiếp bằng separator có độ ưu tiên thấp hơn. Nếu không còn separator phù hợp, hàm cắt cố định để luôn tạo được kết quả và tránh đệ quy vô hạn.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:

> Khi thêm dữ liệu, mỗi `Document` được chuyển thành một record độc lập gồm `id`, nội dung, metadata và vector embedding. Tôi sao chép metadata để không làm thay đổi document gốc, đồng thời bảo đảm mỗi record có `doc_id` phục vụ việc lọc và xóa về sau. Khi tìm kiếm, embedding của câu hỏi chỉ được tạo một lần, rồi so sánh với từng record và sắp xếp giảm dần theo điểm tương đồng trước khi lấy `top_k`.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:

> Với tìm kiếm có filter, tôi chọn các record có metadata thỏa tất cả điều kiện trước, rồi mới tính điểm và xếp hạng. Ví dụ, filter `audience=student` sẽ loại các chính sách chỉ dành cho faculty hoặc staff. Với chức năng xóa, tôi loại mọi chunk có cùng `doc_id`, vì một document sau khi chunk thường tạo ra nhiều record trong store. Hàm trả về trạng thái để biết thao tác xóa có thực sự tác động hay không.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:

> Agent bắt đầu bằng việc retrieve các chunk liên quan nhất từ vector store. Tôi đưa các chunk này vào prompt cùng số thứ tự, `doc_id` và thông tin nguồn để kết quả có thể kiểm tra lại. Prompt yêu cầu mô hình chỉ trả lời dựa trên context được cung cấp. Nếu không có chunk nào phù hợp, agent trả về thông báo thiếu dữ liệu thay vì tự suy đoán câu trả lời.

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


| Cặp | Câu A                                                              | Câu B                                                              | Dự đoán | Điểm thực tế | Đúng?                       |
| ---- | ------------------------------------------------------------------- | ------------------------------------------------------------------- | ---------- | ---------------- | ----------------------------- |
| 1    | Sinh viên đăng ký học phần trên cổng học vụ.              | Người học chọn môn học qua hệ thống đào tạo.             | Cao        | 0,155293         | Có — cao nhất trong 5 cặp |
| 2    | Thư viện cho phép sinh viên gia hạn tài liệu.                | Sinh viên có thể kéo dài thời gian mượn sách.              | Cao        | -0,060855        | Không                        |
| 3    | Học phí phải được thanh toán trước hạn.                   | Cây xanh cần ánh sáng để quang hợp.                          | Thấp      | -0,052795        | Có                           |
| 4    | Sinh viên cần kiểm tra môn tiên quyết trước khi đăng ký. | Đăng ký học phần có thể yêu cầu điều kiện tiên quyết. | Cao        | -0,004012        | Không                        |
| 5    | Ký túc xá có giờ đóng cửa.                                  | Thư viện cung cấp không gian học tập.                         | Thấp      | -0,006825        | Có                           |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**

> Cặp 2 và cặp 4 bất ngờ nhất vì hai câu gần như đồng nghĩa nhưng điểm lại xấp xỉ 0 hoặc âm. Các điểm trên được tính bằng `MockEmbedder`, vốn tạo vector xác định từ toàn bộ chuỗi nhưng không học ngữ nghĩa; vì vậy nó phù hợp để kiểm tra luồng code chứ không phù hợp để kết luận chất lượng biểu diễn tiếng Việt. Khi benchmark chính thức, nhóm nên dùng cùng một local multilingual embedder để so sánh có ý nghĩa.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Tôi chạy cùng 5 câu hỏi chuẩn ghi trong `REPORT_NHOM.md` bằng
`HeadingAwareChunker(chunk_size=1200)` và model local
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
Bộ dữ liệu gồm 7 tài liệu VinUni Library đã làm sạch, tạo 48 chunk. Câu 1 và
câu 3 dùng bộ lọc `audience=student`; các câu còn lại tìm trên toàn bộ corpus.
Kết quả dùng local multilingual embedding nên phù hợp hơn để đánh giá mức độ liên
quan ngữ nghĩa của các query tiếng Anh trong corpus.


| # | Câu hỏi (Query)                                            | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt)                                                           |
| - | ------------------------------------------------------------ | ------------------------------------------ | ------------ | --------------------------------- | ----------------------------------------------------------------------------------------------- |
| 1 | Undergraduate: số item, thời hạn, số lần gia hạn? | `undergraduate-library-services::chunk_1` | 0,687499 | Có, hạng 1 | 3 items, 2 weeks, gia hạn một lần trong 1 tuần |
| 2 | Giới hạn đặt phòng theo tuần/ngày/phiên? | `library-room-booking::chunk_0` | 0,598840 | Có, hạng 1 | Đặt cùng ngày hoặc trước tối đa 1 tuần; 2 giờ/phiên, 2 phiên/ngày, 4 phiên/tuần |
| 3 | Tài liệu được giữ để nhận trong bao lâu? | `undergraduate-library-services::chunk_2` | 0,683093 | Có trong top-3, hạng 2 | Top-1 nói về thiết bị nên agent không trả lời đúng thời hạn giữ tài liệu |
| 4 | Thiết bị quá hạn hơn 5 ngày thì sao? | `undergraduate-library-services::chunk_2` | 0,789779 | Có, hạng 1 | Được xem là mất và phải trả chi phí thay thế |
| 5 | Faculty đặt Course Reserve thế nào và trước bao lâu? | `library-course-reserve::chunk_2` | 0,738828 | Có, hạng 1 | Gửi reserve request form ít nhất 8 tuần trước khóa học |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** **5 / 5**
**Điểm retrieval theo rubric:** **9 / 10**.

Kết quả đầy đủ có thể tái lập bằng `python bench.py --provider local` và được
lưu trong `report/benchmark_results_local.json`. Agent dùng câu trả lời trích xuất
offline: chỉ chọn câu từ context đã retrieve và gắn chỉ số nguồn, không phát
sinh thêm sự kiện khi máy không có API key.

**A/B metadata filter và failure case:**

> Với query 1, khi dùng `audience=student`, top-1 là
> `undergraduate-library-services` (0,687499). Khi bỏ filter, top-1 chuyển thành
> `faculty-library-services` (0,706078), tức có thể trả về quyền mượn của đối tượng
> sai. Filter đã giảm nhiễu theo audience. Failure case của strategy xuất hiện ở
> query 3: chunk chứa câu “Requested items will be held for two days” ở hạng 2
> (0,605447), trong khi chunk hạng 1 nói về equipment loans (0,683093). Vì agent
> trích top-1, câu trả lời không có đáp án dù evidence đã nằm trong top-3. Cách cải
> thiện là giảm `chunk_size`, thêm overlap, hoặc cho agent tổng hợp nhiều chunk.

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**

> Chưa thể điền trung thực vì buổi demo chưa diễn ra và chưa nhận kết quả từ các
> thành viên khác. Sau buổi demo, tôi sẽ bổ sung 2–3 câu về một chiến lược thực tế
> đã quan sát, thay vì dự đoán trước nội dung của người khác.

---

## Tự Đánh Giá (Phần Cá Nhân)


| Tiêu chí                                           | Điểm tự đánh giá      |
| ---------------------------------------------------- | --------------------------- |
| Khởi động (Warm-up)                               | 5 / 5                       |
| Hướng tiếp cận của tôi (My Approach)           | 10 / 10                     |
| Hoàn thiện code (Core Implementation — tests)     | 30 / 30                     |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5                       |
| Kết quả truy xuất của tôi (Competition Results) | 9 / 10 |
| **Tổng phần cá nhân (trước phản hồi demo)** | **59 / 60** |
