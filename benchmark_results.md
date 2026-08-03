# Kết quả benchmark cá nhân

- Backend: `offline local UTF-8 char n-gram hashing`
- Dữ liệu: `data/library-services`
- Chunker: `HeadingSectionChunker(chunk_size=650)`
- Tổng số chunk: **11**

## Kết quả 5 câu hỏi

| # | Query | Gold answer | Top-1 doc | Top-1 score | Vị trí doc đúng | Điểm retrieval |
|---|---|---|---|---:|---:|---:|
| 1 | Sinh viên được mượn tài liệu tham khảo mã M.xxx tối đa bao nhiêu cuốn và trong bao lâu? | Tối đa 3 tài liệu mỗi lượt trong thời hạn tối đa 15 ngày. | hnmu-library-rules | 0.5739 | 1 | 2/2 |
| 2 | Theo chính sách HNMU, sinh viên được mượn tối đa bao nhiêu giáo trình mã GT.xxx hoặc M2VL.xxx mỗi lượt? | Sinh viên được mượn về tối đa 5 giáo trình mỗi lượt. | hnmu-library-rules | 0.5842 | 1 | 2/2 |
| 3 | Mỗi lần bạn đọc được mượn tối đa bao nhiêu cuốn tại Thư viện Đại học Khoa học Tự nhiên? | Mỗi lần được mượn tối đa 5 cuốn. | hcmus-circulation-service | 0.6794 | 1 | 2/2 |
| 4 | Tài liệu của HCMUS được gia hạn khi nào và tài liệu quá hạn có được gia hạn không? | Có thể gia hạn trong vòng 2 ngày trước hạn; tài liệu quá hạn không được gia hạn. | hcmus-circulation-service | 0.6474 | 1 | 2/2 |
| 5 | Sinh viên làm thủ tục mượn sách ở đâu tại cơ sở Thủ Đức của HCMUS? | Làm thủ tục tại phòng C111 ở cơ sở Thủ Đức. | hcmus-circulation-service | 0.5951 | 1 | 2/2 |

**Điểm bằng chứng retrieval: 10/10.**

> Điểm này đo vị trí tài liệu chứa gold answer: top-1 = 2, top-2/3 = 1, không có trong top-3 = 0.

## Chi tiết top-3 và câu trả lời trích xuất

### Câu 1

- Metadata filter: `{'audience': 'student'}`
- Top-1: `hnmu-library-rules`, score `0.5739` — ## Thông tin dùng cho truy xuất Với câu hỏi về số lượng và thời hạn mượn, cần xác định đúng loại tài liệu và đối tượng sinh viên. Quy định ba tài liệu trong 15 ngày áp dụng cho nhó
- Top-2: `hnmu-library-rules`, score `0.5708` — - Tài liệu tham khảo có mã `D.xxx`, `DVL.xxx`, `V.xxx`, `VL.xxx`, `A.xxx`, `P.xxx` hoặc `TC.xxx` được sử dụng tại chỗ ở tầng 1. - Tài liệu tham khảo có mã `M.xxx` hoặc `MVL.xxx` nằ
- Top-3: `hcmus-circulation-service`, score `0.5261` — # Dịch vụ lưu hành tài liệu Dịch vụ lưu hành của Thư viện Trường Đại học Khoa học Tự nhiên, ĐHQG TP.HCM hỗ trợ sinh viên, học viên cao học, nghiên cứu sinh, giảng viên và người lao
- Agent: Trích đoạn căn cứ: ## Thông tin dùng cho truy xuất Với câu hỏi về số lượng và thời hạn mượn, cần xác định đúng loại tài liệu và đối tượng sinh viên. Quy định ba tài liệu trong 15 ngày áp dụng cho nhóm tài liệu tham khảo có mã `M.xxx` hoặc `MVL.xxx`; giáo trình có giới hạn khác.

### Câu 2

- Metadata filter: `None`
- Top-1: `hnmu-library-rules`, score `0.5842` — - Tài liệu tham khảo có mã `D.xxx`, `DVL.xxx`, `V.xxx`, `VL.xxx`, `A.xxx`, `P.xxx` hoặc `TC.xxx` được sử dụng tại chỗ ở tầng 1. - Tài liệu tham khảo có mã `M.xxx` hoặc `MVL.xxx` nằ
- Top-2: `hcmus-circulation-service`, score `0.4744` — ## Mượn sách - Tại cơ sở Nguyễn Văn Cừ, thủ tục mượn sách về nhà được thực hiện ở quầy lưu hành tầng 9, tòa nhà I. - Tại cơ sở Thủ Đức, thủ tục được thực hiện tại phòng C111. - Bạn
- Top-3: `hnmu-library-rules`, score `0.4586` — ## Chính sách dành cho sinh viên
- Agent: Trích đoạn căn cứ: - Tài liệu tham khảo có mã `D.xxx`, `DVL.xxx`, `V.xxx`, `VL.xxx`, `A.xxx`, `P.xxx` hoặc `TC.xxx` được sử dụng tại chỗ ở tầng 1. - Tài liệu tham khảo có mã `M.xxx` hoặc `MVL.xxx` nằm ở tầng 2. Sinh viên được mượn về tối đa ba tài liệu mỗi lượt, trong thời hạn tối đa 15 ngày. - Tài

### Câu 3

- Metadata filter: `None`
- Top-1: `hcmus-circulation-service`, score `0.6794` — ## Mượn sách - Tại cơ sở Nguyễn Văn Cừ, thủ tục mượn sách về nhà được thực hiện ở quầy lưu hành tầng 9, tòa nhà I. - Tại cơ sở Thủ Đức, thủ tục được thực hiện tại phòng C111. - Bạn
- Top-2: `hnmu-library-rules`, score `0.5734` — ## Điều kiện sử dụng thư viện Bạn đọc phải xuất trình thẻ hợp lệ khi vào thư viện và không được sử dụng thẻ của người khác. Thẻ sinh viên Đại học Thủ đô Hà Nội là một trong các loạ
- Top-3: `hcmus-circulation-service`, score `0.5055` — ## Gia hạn, quá hạn và đặt mượn Bạn đọc có thể gia hạn tài liệu trong vòng hai ngày trước ngày hết hạn, trực tiếp tại thư viện hoặc qua tài khoản cá nhân trên website. Thời gian gi
- Agent: Trích đoạn căn cứ: ## Mượn sách - Tại cơ sở Nguyễn Văn Cừ, thủ tục mượn sách về nhà được thực hiện ở quầy lưu hành tầng 9, tòa nhà I. - Tại cơ sở Thủ Đức, thủ tục được thực hiện tại phòng C111. - Bạn đọc cần xuất trình thẻ sinh viên hoặc ứng dụng VNUHCM Libraries tại quầy. - Mỗi lần, bạn đọc được m

### Câu 4

- Metadata filter: `None`
- Top-1: `hcmus-circulation-service`, score `0.6474` — ## Gia hạn, quá hạn và đặt mượn Bạn đọc có thể gia hạn tài liệu trong vòng hai ngày trước ngày hết hạn, trực tiếp tại thư viện hoặc qua tài khoản cá nhân trên website. Thời gian gi
- Top-2: `hnmu-library-rules`, score `0.5197` — Không được tự ý mang tài liệu ra khỏi phòng khi chưa được cán bộ thư viện cho phép. Bạn đọc không được làm rách, làm hỏng, tráo đổi hoặc viết vào tài liệu. Việc sao chụp phải tuân 
- Top-3: `hnmu-library-rules`, score `0.4994` — ## Thông tin dùng cho truy xuất Với câu hỏi về số lượng và thời hạn mượn, cần xác định đúng loại tài liệu và đối tượng sinh viên. Quy định ba tài liệu trong 15 ngày áp dụng cho nhó
- Agent: Trích đoạn căn cứ: ## Gia hạn, quá hạn và đặt mượn Bạn đọc có thể gia hạn tài liệu trong vòng hai ngày trước ngày hết hạn, trực tiếp tại thư viện hoặc qua tài khoản cá nhân trên website. Thời gian gia hạn được tính tiếp từ ngày hết hạn. Tài liệu đã quá hạn không được gia hạn, đồng thời người dùng k

### Câu 5

- Metadata filter: `None`
- Top-1: `hcmus-circulation-service`, score `0.5951` — ## Mượn sách - Tại cơ sở Nguyễn Văn Cừ, thủ tục mượn sách về nhà được thực hiện ở quầy lưu hành tầng 9, tòa nhà I. - Tại cơ sở Thủ Đức, thủ tục được thực hiện tại phòng C111. - Bạn
- Top-2: `hcmus-circulation-service`, score `0.4913` — # Dịch vụ lưu hành tài liệu Dịch vụ lưu hành của Thư viện Trường Đại học Khoa học Tự nhiên, ĐHQG TP.HCM hỗ trợ sinh viên, học viên cao học, nghiên cứu sinh, giảng viên và người lao
- Top-3: `hnmu-library-rules`, score `0.4410` — ## Điều kiện sử dụng thư viện Bạn đọc phải xuất trình thẻ hợp lệ khi vào thư viện và không được sử dụng thẻ của người khác. Thẻ sinh viên Đại học Thủ đô Hà Nội là một trong các loạ
- Agent: Trích đoạn căn cứ: ## Mượn sách - Tại cơ sở Nguyễn Văn Cừ, thủ tục mượn sách về nhà được thực hiện ở quầy lưu hành tầng 9, tòa nhà I. - Tại cơ sở Thủ Đức, thủ tục được thực hiện tại phòng C111. - Bạn đọc cần xuất trình thẻ sinh viên hoặc ứng dụng VNUHCM Libraries tại quầy. - Mỗi lần, bạn đọc được m

## Dự đoán và điểm cosine của 5 cặp câu

| # | Câu A | Câu B | Dự đoán | Điểm thực tế |
|---|---|---|---|---:|
| 1 | Sinh viên được mượn tối đa ba tài liệu trong 15 ngày. | Thời hạn mượn của sinh viên là 15 ngày với tối đa 3 cuốn. | cao | 0.5935 |
| 2 | Tài liệu có thể được gia hạn trước ngày hết hạn. | Bạn đọc được kéo dài thời gian mượn trước khi sách đến hạn. | cao | 0.5144 |
| 3 | Thư viện cung cấp dịch vụ mượn trả sách cho sinh viên. | Công thức nấu phở cần chuẩn bị nước dùng và gia vị. | thấp | 0.2239 |
| 4 | Tại cơ sở Thủ Đức, sinh viên mượn sách ở phòng C111. | Phòng C111 là nơi làm thủ tục mượn tài liệu tại cơ sở Thủ Đức. | cao | 0.5802 |
| 5 | Luận văn và báo cáo khoa học được sử dụng tại thư viện. | Dự báo thời tiết ngày mai có mưa lớn trên diện rộng. | thấp | 0.2700 |
