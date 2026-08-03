# Kết quả benchmark cá nhân

- Backend: `offline local UTF-8 char n-gram hashing`
- Dữ liệu: `data/vinuni_library`
- Strategy: `RecursiveChunker(chunk_size=500)` (Phạm Đức Trung)
- Tổng số chunk: **72**

## Kết quả 5 câu hỏi

| # | Loại | Query | Gold answer | Doc/section kỳ vọng | Top-1 doc | Top-1 score | Vị trí evidence | Agent đúng | Điểm |
|---|---|---|---|---|---|---:|---:|---|---:|
| 1 | số liệu + metadata filter | How many items may a library patron borrow and for how long? | For the student audience: up to 3 items for two weeks per item. | undergraduate-library-services / Borrowing privileges | undergraduate-library-services | 0.4442 | 2 | Không | 1/2 |
| 2 | điều kiện | When is renewal of a library item not allowed? | An overdue item cannot be renewed, and renewal is not allowed if someone else has requested the item. | library-access-services-policy / Borrowing Rules / Renewals | library-access-services-policy | 0.4039 | 1 | Có | 2/2 |
| 3 | quy trình | How should faculty place materials on Course Reserve, and when must they submit the request? | Submit the reserve request form from the website or first-floor circulation desk at least 8 weeks before the course starts. | library-course-reserve / For Faculty | library-course-reserve | 0.6153 | 1 | Có | 2/2 |
| 4 | liệt kê | Who may access the VinUni 24/7 Learning Space after the library closes? | Current VinUni students, faculty, and staff. | library-hours-access / Access | library-hours-access | 0.6680 | 1 | Có | 2/2 |
| 5 | ngoại lệ | Under which exceptional circumstances may a VinUni library overdue fine be waived? | Only for unforeseen circumstances, such as hospitalization or serious illness, that made timely return or renewal impossible. | library-fines-damages / Library Fines Damage and Replacement Charges | library-fines-damages | 0.4736 | 1 | Có | 2/2 |

**Điểm bằng chứng retrieval: 9/10.**

> Chấm ở mức chunk: 2 điểm khi top-1 chứa đủ evidence và agent trả lời đúng; 1 điểm khi evidence chỉ ở top-2/3; 0 điểm khi top-3 thiếu evidence.

## Chi tiết top-3 và câu trả lời trích xuất

### Câu 1

- Metadata filter: `{'audience': 'student'}`
- Top-1: `undergraduate-library-services`, chunk `0`, score `0.4442`, relevant `Không` (missing evidence: borrow up to 3 items during two weeks per item) — # Undergraduate Students and Staff Library Services ## Borrowing ## My library card Your VinUniversity ID serves as your library card to borrow library materials or equipment. ## B
- Top-2: `undergraduate-library-services`, chunk `1`, score `0.4373`, relevant `Có` (contains all required evidence phrases) — Undergraduate students may borrow up to 3 items during two weeks per item. Books may be renewed once for one week if they are not overdue and there has been no request for them by
- Top-3: `undergraduate-library-services`, chunk `3`, score `0.3739`, relevant `Không` (missing evidence: borrow up to 3 items during two weeks per item) — Equipment can be borrowed during 1 working day. Due time is 15 minutes before library’s closing time. Equipment overdue for more than 05 days will be considered lost, and the borro
- Agent: Trích đoạn căn cứ: # Undergraduate Students and Staff Library Services ## Borrowing ## My library card Your VinUniversity ID serves as your library card to borrow library materials or equipment. ## Borrowing privileges
- Agent đúng theo evidence: `Không`

### Câu 2

- Metadata filter: `None`
- Top-1: `library-access-services-policy`, chunk `6`, score `0.4039`, relevant `Có` (contains all required evidence phrases) — Course Reserve Books Yes (2 hours) Circulation Desk (1F) 1 item/user/time; short-term use only Borrowing Rules Return or renew before due time; overdue items can’t be renewed. Rene
- Top-2: `library-fines-damages`, chunk `3`, score `0.4039`, relevant `Không` (missing evidence: overdue items can't be renewed; only if no one else has requested the item) — Library patrons will receive reminders to return or renew materials. Failure to receive this notice is not an acceptable reason to waive an overdue fine. Waiving overdue fines is o
- Top-3: `library-faq`, chunk `16`, score `0.3869`, relevant `Không` (missing evidence: overdue items can't be renewed; only if no one else has requested the item) — ## 15. Can I borrow someone else’s library card to access the library? No, you cannot. Sharing your VinUni library ID or library card with others is strictly prohibited. ## 16. How
- Agent: Trích đoạn căn cứ: Course Reserve Books Yes (2 hours) Circulation Desk (1F) 1 item/user/time; short-term use only Borrowing Rules Return or renew before due time; overdue items can’t be renewed. Renewal period = half of the original loan, allowed only if no one else has requested the item. Report any damage to library staff before check-out/check-in. If the due date is a holiday, it’s extended to the next open day. Do not hide, misplace, or take items without proper checkout.
- Agent đúng theo evidence: `Có`

### Câu 3

- Metadata filter: `None`
- Top-1: `library-course-reserve`, chunk `2`, score `0.6153`, relevant `Có` (contains all required evidence phrases) — Physical materials are placed in reserves collections on the first floor of the library at the request of faculty, staff, instructors during the time that the courses from differen
- Top-2: `library-course-reserve`, chunk `1`, score `0.5192`, relevant `Không` (missing evidence: reserve request form; at least 8 weeks) — Physical course reserves are found at the circulation desk. Course reserves are organized by call number. You will need the call number to access course reserves. Course reserves c
- Top-3: `library-access-services-policy`, chunk `8`, score `0.4967`, relevant `Không` (missing evidence: reserve request form; at least 8 weeks) — Based on library approval · Guests / Interns / Alumni Not eligible to borrow ## Note Faculty borrowing textbooks for teaching can request a 6-month loan, but items may be recalled
- Agent: Trích đoạn căn cứ: Physical materials are placed in reserves collections on the first floor of the library at the request of faculty, staff, instructors during the time that the courses from different academic units are being offered The reserve request form which is available in the library website or at the circulation desk on the first floor should be submitted to the library at least 8 weeks in prior to the start of the course. Please download the course reserve form for your course reserve.
- Agent đúng theo evidence: `Có`

### Câu 4

- Metadata filter: `None`
- Top-1: `library-hours-access`, chunk `2`, score `0.6680`, relevant `Có` (contains all required evidence phrases) — 24/7 learning space: access to the 24/7 Learning space after the Library closes is restricted to current VinUni students, faculty, and staff only. Location: Building A, VinUniversi
- Top-2: `library-hours-access`, chunk `1`, score `0.6077`, relevant `Không` (missing evidence: restricted to current vinuni students, faculty, and staff) — Saturday and Sunday: 9:00 am – 5:00 pm The 24/7 learning space will always remain open. ## 2) Access Students, faculty, staff, alumni, and members of the University can access the
- Top-3: `library-faq`, chunk `11`, score `0.5062`, relevant `Không` (missing evidence: restricted to current vinuni students, faculty, and staff) — To view information about borrowing books, due dates, or overdue status, you can visit the website Library – VinUniversity and select the ” My Library Account” section. Your login
- Agent: Trích đoạn căn cứ: 24/7 learning space: access to the 24/7 Learning space after the Library closes is restricted to current VinUni students, faculty, and staff only. Location: Building A, VinUniversity. Vinhomes Ocean Park, Gia Lam District, Hanoi.
- Agent đúng theo evidence: `Có`

### Câu 5

- Metadata filter: `None`
- Top-1: `library-fines-damages`, chunk `3`, score `0.4736`, relevant `Có` (contains all required evidence phrases) — Library patrons will receive reminders to return or renew materials. Failure to receive this notice is not an acceptable reason to waive an overdue fine. Waiving overdue fines is o
- Top-2: `library-faq`, chunk `11`, score `0.4313`, relevant `Không` (missing evidence: unforeseen circumstances; hospitalization or serious illness) — To view information about borrowing books, due dates, or overdue status, you can visit the website Library – VinUniversity and select the ” My Library Account” section. Your login
- Top-3: `library-access-services-policy`, chunk `13`, score `0.4249`, relevant `Không` (missing evidence: unforeseen circumstances; hospitalization or serious illness) — Academic use only. Max: 2 hours/session, 2 sessions/day (for all rooms combined). Arrive on time: Bookings will be cancelled after 10 minutes of no show. Check the instructions bef
- Agent: Trích đoạn căn cứ: Library patrons will receive reminders to return or renew materials. Failure to receive this notice is not an acceptable reason to waive an overdue fine. Waiving overdue fines is only permitted for unforeseen circumstances (e.g., hospitalization or serious illness) which has made it impossible to return or renew library items on time. For appeals, please email the library at [email protected]. Appeals will be handled on a case-by-case basis.
- Agent đúng theo evidence: `Có`

## Dự đoán và điểm cosine của 5 cặp câu

| # | Câu A | Câu B | Dự đoán | Điểm thực tế |
|---|---|---|---|---:|
| 1 | Undergraduate students may borrow three items for two weeks. | The undergraduate loan limit is 3 items with a two-week period. | cao | 0.4910 |
| 2 | Study rooms can be booked for no more than two hours per session. | Each room reservation has a maximum duration of 2 hours. | cao | 0.2429 |
| 3 | VinUni Library provides borrowing services for students. | A traditional soup recipe requires vegetables and spices. | thấp | 0.1418 |
| 4 | Students may use at most two course reserve items for two hours. | The course reserve limit is 2 items with a maximum use time of 2 hours. | cao | 0.5872 |
| 5 | Late library materials may result in an overdue fine. | Tomorrow's weather forecast predicts heavy rain. | thấp | 0.1118 |
