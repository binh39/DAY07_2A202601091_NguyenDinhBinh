# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Đổng Đại Huy

**MSSV:** 2A202601901

**Nhóm:** F1

**Ngày:** 03/08/2026

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity)

Độ tương tự cosine cao nghĩa là hai vector embedding có hướng gần nhau, vì vậy
hai đoạn văn bản thường biểu đạt nội dung hoặc ý nghĩa gần nhau dù cách dùng từ
có thể khác nhau.

**Ví dụ có độ tương tự cao:**

- Câu A: Sinh viên có thể mượn ba tài liệu thư viện trong hai tuần.
- Câu B: Người học được phép giữ ba cuốn sách đã mượn trong thời hạn 14 ngày.
- Hai câu cùng nói về số lượng và thời hạn mượn tài liệu của sinh viên.

**Ví dụ có độ tương tự thấp:**

- Câu A: Thiết bị thư viện quá hạn hơn năm ngày được xem là đã mất.
- Câu B: Cây xanh cần ánh sáng để quang hợp.
- Hai câu thuộc hai chủ đề hoàn toàn khác nhau và không chia sẻ cùng ý định.

Cosine similarity tập trung vào hướng của vector, tức mẫu biểu diễn ngữ nghĩa,
và ít bị ảnh hưởng bởi độ lớn của vector. Khoảng cách Euclid phụ thuộc cả độ lớn,
nên hai embedding cùng hướng nhưng khác norm vẫn có thể bị xem là xa nhau.

### Bài toán tính toán Chunking

Với `chunk_size=500`, `overlap=50`, bước trượt là `450` ký tự:

`ceil((10.000 - 50) / (500 - 50)) = ceil(9.950 / 450) = 23 chunks`.

Khi tăng overlap lên 100, bước trượt còn 400 ký tự và số chunk là
`ceil((10.000 - 100) / (500 - 100)) = ceil(24,75) = 25 chunks`. Overlap lớn
hơn giúp giữ ngữ cảnh nằm ở ranh giới hai chunk, đổi lại có nhiều nội dung lặp,
nhiều embedding hơn và chi phí truy xuất cao hơn.

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

### Các hàm chia nhỏ

**`SentenceChunker.chunk`:** Tôi dùng regex
`(?<=[.!?])(?:[ \t]+|\n+)` để tách tại khoảng trắng hoặc xuống dòng sau dấu kết
thúc câu, nhờ đó dấu câu được giữ ở câu phía trước. Text rỗng trả danh sách rỗng;
các phần chỉ chứa khoảng trắng bị loại và số câu mỗi chunk luôn ít nhất là một.

**`RecursiveChunker.chunk` / `_split`:** Thuật toán thử lần lượt ranh giới đoạn,
dòng, câu, từ rồi ký tự. Các phần nhỏ được ghép đến gần `chunk_size`, còn phần
quá dài được xử lý tiếp bằng separator ưu tiên thấp hơn. Base case là text đã
không vượt giới hạn; nếu hết separator thì cắt cố định để đệ quy luôn kết thúc.

### Lớp EmbeddingStore

**`add_documents` + `search`:** Mỗi `Document` được chuyển thành record gồm ID,
content, bản sao metadata và embedding; `doc_id` được bổ sung nếu chưa có.
`search` chỉ tạo embedding query một lần, tính tích vô hướng với các embedding đã
chuẩn hóa, sắp điểm giảm dần và trả tối đa `top_k` kết quả.

**`search_with_filter` + `delete_document`:** Metadata được lọc trước khi tính và
xếp hạng similarity, với tất cả cặp key/value trong bộ lọc đều phải khớp.
`delete_document` loại mọi chunk có cùng `metadata['doc_id']` và trả `True` khi
kích thước store thực sự giảm.

### Tác tử KnowledgeBaseAgent

`answer` truy xuất top-k chunk, đánh số nguồn `[1]`, `[2]` và đưa `doc_id`, URL
cùng nội dung vào Context. Prompt yêu cầu chỉ trả lời từ Context và nói rõ khi
thiếu bằng chứng; nếu store không trả kết quả, agent báo thiếu ngữ cảnh mà không
gọi hàm LLM.

### Chiến lược retrieval cá nhân

Tôi dùng `RecursiveChunker(chunk_size=1200)`, khác với chiến lược
`HeadingAwareChunker(chunk_size=1200)` của Phạm Đình Minh. Mức 1200 ký tự ưu tiên
ranh giới tự nhiên và giảm số chunk phải tìm kiếm, nhưng không lặp lại heading ở
mọi chunk nên có thể mất tín hiệu tên mục khi một section bị chia nhỏ.

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

```text
$ python -m pytest tests -v
collected 42 items
tests/test_solution.py ..........................................       [100%]
42 passed
```

**Số lượng bài test vượt qua:** 42 / 42.

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

Các điểm dưới đây được tính bằng `LexicalHashEmbedder` và cosine similarity. Đây
là backend kiểm tra offline có ý nghĩa từ vựng, nhưng không thay thế mô hình
embedding ngữ nghĩa đa ngữ dùng cho benchmark chính thức.

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|---|---|---|---|---:|---|
| 1 | Undergraduate students may borrow three library items for two weeks. | Students can check out three items from the library for a two-week period. | Cao | 0,174955 | Có |
| 2 | A room may be booked for at most two hours per session. | Each study-room reservation is limited to two hours. | Cao | 0,237931 | Có |
| 3 | Requested books are held for pickup for two days. | Reserved library items remain available for collection for forty-eight hours. | Cao | 0,000000 | Không |
| 4 | Overdue equipment is considered lost after more than five days. | Plants need sunlight and water to grow. | Thấp | 0,000000 | Có |
| 5 | Faculty should submit the Course Reserve form eight weeks early. | The library opens study rooms for group discussion. | Thấp | 0,000000 | Có |

Cặp 3 bất ngờ nhất: hai câu gần như đồng nghĩa nhưng không có unigram/bigram nội
dung chung nên lexical hashing cho điểm 0. Điều này cho thấy trùng từ không đủ để
biểu diễn ý nghĩa; một mô hình embedding đã huấn luyện có thể đặt các cách diễn
đạt đồng nghĩa gần nhau hơn trong không gian vector.

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Tôi chạy đúng 5 câu hỏi chung trên 8 tài liệu đã làm sạch bằng
`RecursiveChunker(chunk_size=1200)`. Chiến lược tạo 29 chunks; câu 1 và câu 3 dùng
`metadata_filter={"audience": "student"}` để tránh lẫn tài liệu faculty. Kết quả
offline có thể tái lập từ `report/benchmark_results_huy_lexical.json`.

| # | Câu hỏi | Top-1 chunk truy xuất được | Score | Relevant | Câu trả lời agent |
|---|---|---|---:|---|---|
| 1 | Undergraduate được mượn bao nhiêu item, trong bao lâu và gia hạn thế nào? | Quyền mượn undergraduate: 3 items, 2 tuần, gia hạn một lần thêm 1 tuần | 0,135956 | Có, hạng 1 | 3 items; 2 weeks; renew once for 1 week |
| 2 | Các giới hạn đặt phòng theo phiên, ngày, tuần và thời điểm đặt? | Quy định đặt phòng học nhóm | 0,301685 | Có, hạng 1 | Cùng ngày hoặc trước tối đa 1 tuần; 2 giờ/phiên, 2 phiên/ngày, 4 phiên/tuần |
| 3 | Tài liệu được yêu cầu được giữ để nhận trong bao lâu? | Hướng dẫn request và pickup của undergraduate | 0,181893 | Có, hạng 1 | Giữ trong 2 ngày |
| 4 | Thiết bị quá hạn hơn 5 ngày thì sao? | Đoạn quy định thiết bị và hậu quả quá hạn | 0,235114 | Có, hạng 1 | Được xem là mất và người mượn phải trả chi phí thay thế |
| 5 | Faculty đặt Course Reserve thế nào và trước bao lâu? | Reserve request form và hạn nộp | 0,211531 | Có, hạng 1 | Nộp reserve request form ít nhất 8 tuần trước khóa học |

**Số câu có chunk liên quan trong top-3:** 5 / 5.

**Điểm retrieval theo rubric:** 10 / 10.

So với HeadingAware, Recursive tạo ít chunk hơn (29 so với 68) và vẫn đưa đúng
evidence của cả 5 câu lên hạng 1. HeadingAware cung cấp ngữ cảnh tên mục ổn định
hơn, còn Recursive 1200 hiệu quả hơn về số vector trên corpus đã được làm sạch;
kết quả có thể thay đổi với tài liệu ít ranh giới tự nhiên hơn.

**Điều hay nhất học được qua demo:** Chưa bổ sung vì chưa có thông tin xác nhận
về buổi demo. Nội dung này sẽ được cập nhật bằng quan sát thực tế sau hoạt động
nhóm, không suy đoán trước kết quả của thành viên khác.

## Tự đánh giá

| Tiêu chí | Điểm tự đánh giá |
|---|---:|
| Khởi động | 5 / 5 |
| Hướng tiếp cận | 10 / 10 |
| Hoàn thiện code | 30 / 30 |
| Dự đoán độ tương tự | 5 / 5 |
| Kết quả truy xuất | 10 / 10 |
| **Tổng phần cá nhân trước phản hồi demo** | **60 / 60** |
