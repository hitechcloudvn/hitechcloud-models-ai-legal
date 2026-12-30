# Dữ liệu

![Số mục của từng bộ dữ liệu](hinh/du-lieu.png)

## Các bộ

| Bộ | Nội dung | Số mục | Tệp |
|---|---|---|---|
| GOV-LAW | văn bản quy phạm pháp luật tách theo Điều | 775.848 | `data/corpus`, `data/mo-rong` |
| GOV-FIN, ADMIN, ENV, EDU, HEALTH, GEO | nhãn lĩnh vực trong GOV-LAW (trường `bo`); GEO gồm nghị quyết sắp xếp đơn vị hành chính | xem [thong-ke.json](../data/thong-ke.json) | như trên |
| GOV-PROC | thủ tục hành chính: trình tự, hồ sơ, thời hạn, phí | 21.793 | `data/gov/gov-proc.jsonl.xz` |
| GOV-STAT | bảng số liệu Cục Thống kê (dân số, lao động, doanh nghiệp, công nghiệp) | 572 | `data/gov/gov-stat.jsonl.xz` |
| GOV-ADMIN | quy trình, hướng dẫn trên cổng của cơ quan nhà nước | 180 | `data/gov/gov-admin.jsonl.xz` |
| GOV-QA | câu hỏi kèm số hiệu Điều trả lời | 76.049 | `data/gov/gov-qa.jsonl.xz` |
| GOV-QA-CP | hỏi đáp của người dân với bộ, ngành trên Cổng Chính phủ | 17.090 | `data/gov/gov-qa-cp.jsonl.xz` |
| SFT | mẫu huấn luyện dựng từ các bộ trên | 6.165 | `data/sft.jsonl.xz` |

[data/manifest.json](../data/manifest.json) ghi nguồn, giấy phép, ngày mới nhất, số mục và SHA256 của từng tệp. [danh-muc-cong-gov-vn.json](../data/gov/danh-muc-cong-gov-vn.json) liệt kê 1.175 tên miền `.gov.vn` đã thấy và tình trạng của từng cổng.

## Nguồn chưa lấy được

`vbpl.vn` và `dichvucong.gov.vn` không cho máy thu thập kết nối trực tiếp (dùng bản sao CC BY 4.0), 95 cổng khác không phản hồi hoặc từ chối máy tự động, trong đó có cổng của các bộ Giáo dục, Y tế, Nội vụ và Bảo hiểm xã hội. Chúng tôi không vượt chặn. Hầu hết tên miền còn lại mới chỉ thấy qua liên kết, chưa thu thập.

## Dựng lại kho

Chạy theo thứ tự (mỗi script có hướng dẫn ở đầu tệp):

| Bước | Script |
|---|---|
| Thu thập | `fetch_congbao.py`, `fetch_gov.py`, `fetch_thong_ke.py` |
| Làm sạch, tách Điều | `build_corpus.py`, `add_congbao.py`, `build_gov.py`, `build_qa.py` |
| Gộp, ghép văn bản hợp nhất, gắn nhãn | `merge_corpus.py`, `find_replaced.py`, `find_amended.py` |
| Dựng mẫu huấn luyện và đề chấm | `build_sft.py`, `build_eval.py` |
| Ghi nguồn gốc, kiểm tra | `build_manifest.py`, `check_data.py` |

## Cập nhật pháp luật

Dữ liệu luật nằm ngoài model, nên cập nhật luật không cần huấn luyện lại. Kho lấy đến hết danh mục Công báo ngày 30/12/2026, gồm cả 62 luật, bộ luật mang số từ 01 đến 62/2026/QH16.

888 văn bản đã được ghép lời văn từ văn bản hợp nhất trên Công báo: 9.469 Điều cập nhật nội dung, 418 Điều bổ sung mới. Những Điều này ghi rõ số văn bản hợp nhất trong trường `hop_nhat`. Văn bản hợp nhất không khớp văn bản gốc (52 trường hợp) thì giữ nguyên bản gốc.

Tình trạng tính theo **ngày bạn hỏi**: luật chưa có hiệu lực được ghi rõ ngày áp dụng và xếp sau luật đang áp dụng, trừ khi câu hỏi nhắc tới quy định mới. Đến ngày có hiệu lực, thứ tự tự đổi. Đặt `HTC_LEGAL_TODAY=2027-07-01` để xem trước.

Hai thay đổi đáng chú ý:

- [Luật 27/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-27-2026-qh16-472123.htm) bỏ trần phạt 8% của Luật Thương mại từ **01/01/2028** (khoản 11 Điều 1, khoản 2 Điều 5); hợp đồng ký trước đó vẫn theo quy định cũ, trừ khi các bên thỏa thuận khác (khoản 1 Điều 6).
- [Luật 52/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-52-2026-qh16-472146.htm) thêm hai ngày nghỉ lễ 27/7 và 24/11, hiệu lực **01/3/2027** (khoản 8 Điều 1).

`find_replaced.py` và `find_amended.py` đọc điều khoản thi hành để tạo `data/updates-cong-bao.json` (441 văn bản bị thay thế, 3.455 điều bị sửa hoặc bãi bỏ mà kho chưa ghép); ghi chú viết tay nằm ở `data/updates.json`. Các ghi chú này hiện 🔔 cạnh căn cứ.

## Giới hạn của kho dữ liệu

- Kho không có phụ lục, biểu mẫu kèm theo văn bản. Khoảng 320 văn bản trong danh mục Công báo không có tệp PDF, một số khác là ảnh quét hoặc không chia theo Điều nên chưa có trong kho.
- Ghi chú sửa đổi, thay thế và việc ghép văn bản hợp nhất do chương trình tự làm, có thể sót hoặc nhầm. Khi một Điều có 🔔, hãy mở luật sửa đổi để đọc.
- Thủ tục hành chính lấy từ bản sao ngày 23/6/2026; phí và thời hạn có thể đã đổi. Bảng số liệu của Cục Thống kê không kèm đơn vị tính.
- Trả lời của bộ, ngành áp dụng cho từng tình huống, tại thời điểm trả lời; mặc định không đưa vào tra cứu.
- Trạng thái hiệu lực lấy theo nguồn dữ liệu, có thể chậm hơn thực tế. Không bao gồm án lệ, bản án, công văn hướng dẫn.
- Không dùng để tự động quyết định quyền lợi của cá nhân, hay thay luật sư trong tranh chấp và tố tụng.
