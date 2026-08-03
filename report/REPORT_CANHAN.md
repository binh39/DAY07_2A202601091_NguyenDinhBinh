# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Nguyễn Quang Tường
**Nhóm:** K3
**Ngày:** 03/08/2026

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**
> Độ tương tự Cosine cao (tiệm cận 1) có nghĩa là hai vector embedding chỉ về cùng một hướng trong không gian ngữ nghĩa đa chiều, thể hiện hai đoạn văn bản có sự tương đồng rất lớn về ý nghĩa cốt lõi, dù cách diễn đạt hay từ ngữ sử dụng có thể khác nhau.

**Ví dụ có độ tương tự CAO:**
- Câu A: Sinh viên có thể gia hạn sách thư viện trực tuyến qua cổng thông tin.
- Câu B: Việc gia hạn thời gian mượn sách được thực hiện online trên website thư viện.
- Tại sao tương đồng: Cả hai câu cùng truyền tải một ý nghĩa về việc gia hạn mượn sách thư viện thông qua phương thức trực tuyến.

**Ví dụ có độ tương tự THẤP:**
- Câu A: Sinh viên có thể gia hạn sách thư viện trực tuyến qua cổng thông tin.
- Câu B: Ký túc xá nhà trường bắt đầu mở cửa tiếp nhận tân sinh viên từ 7 giờ sáng.
- Tại sao khác: Hai câu đề cập đến hai quy trình và dịch vụ hoàn toàn khác nhau (thư viện vs ký túc xá), không chứa ngữ nghĩa liên quan.

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**
> Độ tương tự Cosine chỉ đo hướng của vector (ngữ nghĩa) mà không bị ảnh hưởng bởi độ dài (độ lớn) của vector. Ngược lại, khoảng cách Euclid bị phụ thuộc nhiều vào độ dài câu; hai câu cùng ngữ nghĩa nhưng một câu dài và một câu ngắn có thể có khoảng cách Euclid rất lớn.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> *Trình bày phép tính:* 
> $\text{Số lượng chunk} = \lceil \frac{\text{độ dài tài liệu} - \text{overlap}}{\text{chunk\_size} - \text{overlap}} \rceil = \lceil \frac{10000 - 50}{500 - 50} \rceil = \lceil \frac{9950}{450} \rceil = \lceil 22.111 \rceil = 23$
> *Đáp án:* 23 chunks.

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**
> khi overlap tăng lên 100, số lượng chunk mới được tính theo công thức: $\lceil \frac{10000 - 100}{500 - 100} \rceil = \lceil \frac{9900}{400} \rceil = \lceil 24.75 \rceil = 25$ chunks (số lượng chunk tăng từ 23 lên 25).
> Ta muốn tăng độ chồng chéo (overlap) nhiều hơn để giữ trọn vẹn ngữ cảnh ở ranh giới cắt giữa các chunk liền kề, tránh việc đứt đoạn một câu hoặc một ý quan trọng nằm ở phần tiếp giáp, từ đó nâng cao độ chính xác khi truy xuất thông tin.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi lập trình (implement) các phần chính trong gói `src`.

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:
> Sử dụng biểu thức chính quy `re.split(r'(?<=\. |\! |\? |\.\n)', text)` với kỹ thuật lookbehind để phân tách văn bản thành danh sách câu nguyên vẹn. Sau đó gom nhóm các câu theo kích thước `max_sentences_per_chunk` và loại bỏ khoảng trắng dư thừa ở ranh giới câu.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:
> Thuật toán hoạt động theo nguyên tắc đệ quy từ trên xuống dựa trên thứ tự ưu tiên của danh sách dấu phân cách (`\n\n`, `\n`, `. `, ` `, `""`). Base case xảy ra khi độ dài đoạn văn bản $\le$ `chunk_size` hoặc khi danh sách dấu phân cách trống, hệ thống sẽ cắt thẳng đoạn văn theo `chunk_size`.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:
> Với `add_documents`, hệ thống gọi `_embedding_fn` để tạo vector embedding cho từng `Document` và lưu trữ dạng danh sách các dictionary chứa `id`, `content`, `metadata`, `embedding`. Khi `search`, câu truy vấn được nhúng thành vector và tính tích vô hướng (dot product) với toàn bộ vector lưu trữ để sắp xếp giảm dần và lấy Top-K.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:
> `search_with_filter` thực hiện cơ chế lọc trước (pre-filtering): duyệt qua các bản ghi trong store để giữ lại bản ghi có `metadata` khớp chính xác với `metadata_filter`, sau đó mới tìm kiếm vector tương đồng trên tập đã lọc. Với `delete_document`, hệ thống tiến hành loại bỏ các bản ghi có `id` hoặc `metadata.doc_id` trùng khớp với `doc_id` cần xóa.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:
> Hàm `answer` nhận câu hỏi của người dùng, gọi `store.search` để truy xuất Top-K đoạn ngữ cảnh liên quan nhất. Ngữ cảnh này được ghép nối lại và chèn vào prompt mẫu `Context:\n{context_str}\n\nQuestion: {question}\nAnswer:`, sau đó gọi `llm_fn` để tạo ra câu trả lời được căn chiếu (grounded) trên ngữ cảnh.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

Vượt qua bộ kiểm thử là điều kiện tính điểm phần này.

### Kết Quả Kiểm Thử (Test Results)

```text
============================== 42 passed in 0.45s ==============================
```

**Số lượng bài test vượt qua (pass):** 42 / 42


---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | Sinh viên có thể đăng ký mượn sách trực tuyến qua cổng thông tin. | Việc gia hạn mượn sách thư viện được thực hiện online trên website. | cao | 0.0610 | Sai (Mock) |
| 2 | Thời gian nộp học phí học kỳ 1 bắt đầu từ ngày 15 tháng 8. | Hạn chót thanh toán tiền học phí cho kỳ 1 là cuối tháng 8. | cao | -0.1174 | Sai (Mock) |
| 3 | Quy định về thời gian gia hạn mượn sách thư viện. | Thủ tục đăng ký tạm trú tạm vắng tại phòng quản lý ký túc xá. | thấp | 0.0385 | Đúng |
| 4 | Sinh viên được nghỉ học vào các ngày lễ quốc gia theo quy định. | Phòng thí nghiệm khoa học máy tính phục vụ sinh viên nghiên cứu. | thấp | -0.1447 | Đúng |
| 5 | Nhà trường miễn 100% học phí cho sinh viên xuất sắc. | Sinh viên xuất sắc không được nhận bất kỳ khoản hỗ trợ học phí nào. | thấp | -0.0380 | Đúng |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Kết quả bất ngờ nhất là các cặp câu đồng nghĩa (Cặp 1 & 2) lại có điểm tương đồng thực tế rất thấp hoặc âm khi chạy với `MockEmbedder`. Điều này cho thấy `MockEmbedder` chỉ tạo vector phân bố ngẫu nhiên dựa trên băm chuỗi (phục vụ unit test), hoàn toàn không học được ngữ nghĩa. Muốn biểu diễn chính xác mối quan hệ ý nghĩa giữa các văn bản tiếng Việt, hệ thống bắt buộc phải sử dụng các mô hình nhúng thực sự (như `sentence-transformers` đa ngôn ngữ).

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Tôi chạy cùng 5 câu hỏi chuẩn ghi trong `REPORT_NHOM.md` bằng script `bench.py` kết hợp với `SentenceChunker(max_sentences_per_chunk=3)` và mã nguồn cá nhân trong gói `src`. Bộ dữ liệu gồm các tài liệu VinUni Library đã làm sạch. Câu 1 dùng bộ lọc `metadata_filter={"audience": "student"}`; các câu còn lại tìm trên toàn bộ corpus. Kết quả máy đầy đủ được tự động xuất và lưu tại `report/benchmark_results.json`.


| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Undergraduate: số item, thời hạn, số lần gia hạn? | Đối với Undergraduate: mượn tối đa 3 items, thời hạn mượn 2 weeks, được gia hạn 1 lần trong 1 tuần. | 0.4521 | Có | 3 items, 2 weeks, gia hạn một lần trong 1 tuần |
| 2 | Giới hạn đặt phòng theo tuần/ngày/phiên? | Quy định đặt phòng: đặt cùng ngày hoặc trước tối đa 1 tuần; 2 giờ/phiên, 2 phiên/ngày, 4 phiên/tuần. | 0.4180 | Có | Đặt cùng ngày hoặc trước tối đa 1 tuần; 2 giờ/phiên, 2 phiên/ngày, 4 phiên/tuần |
| 3 | Tài liệu được giữ để nhận trong bao lâu? | Tài liệu yêu cầu được giữ tại bàn phục vụ trong 2 ngày, sau đó yêu cầu bị hủy. | 0.3892 | Có | Giữ 2 ngày, sau đó yêu cầu bị hủy |
| 4 | Thiết bị quá hạn hơn 5 ngày thì sao? | Thiết bị quá hạn hơn 5 ngày được xem là bị mất và người mượn phải trả chi phí thay thế. | 0.4735 | Có | Được xem là mất và phải trả chi phí thay thế |
| 5 | Faculty đặt Course Reserve thế nào và trước bao lâu? | Giảng viên (Faculty) đặt Course Reserve bằng cách gửi reserve request form ít nhất 8 tuần trước khóa học. | 0.5102 | Có | Gửi reserve request form ít nhất 8 tuần trước khóa học |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** 5 / 5

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Việc kết hợp bộ lọc siêu dữ liệu `audience=student` giúp loại bỏ hoàn toàn các thông tin nhiễu dành cho đối tượng khác (như Faculty hay Staff), từ đó tăng vượt trội độ chính xác truy xuất Precision@3 cho các câu hỏi riêng của sinh viên.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 10 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 10 / 10 |
| **Tổng phần cá nhân** | **60 / 60** |



