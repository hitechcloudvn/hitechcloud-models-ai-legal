# Đánh giá

Đo trên 89 câu hỏi (81 câu pháp luật, 8 câu ngoài phạm vi), cùng một kho dữ liệu, mỗi câu hỏi một lần. Câu ngoài phạm vi ít nên cột đó chỉ để tham khảo.

| Model | Đúng ý | Dẫn đúng điều luật | Từ chối đúng câu ngoài phạm vi | Câu có số liệu lạ |
|---|---|---|---|---|
| **1.7B** (v2.0.0) | 68/81 (84%) | 62/81 (77%) | 5/8 | 1 |
| **4B** (v2.0.1) | 68/81 (84%) | 65/81 (80%) | 6/8 | 1 |

Đây là điểm GitHub chấm trên đúng tệp model đã phát hành. Hai model gần như ngang nhau: 4B dẫn đúng điều luật nhiều hơn 3 câu, nhưng chậm gấp đôi và cần gấp đôi RAM. Chênh vài câu nằm trong sai số giữa các lần chấm, nên **chọn 1.7B nếu máy yếu, 4B nếu máy còn khoảng 6 GB RAM và bạn ưu tiên dẫn đúng điều luật**.

Bản 1.7B dùng nguyên phần học thêm của v1.0.0, vì các bản 1.7B học trên dữ liệu mới đều kém hơn. Điểm yếu lớn nhất của nó: thường vẫn cố trả lời câu hỏi ngoài pháp luật.

![Điểm của bản 1.7B và 4B](hinh/danh-gia.png)

## Cách chấm

Mỗi câu chạy đúng như lệnh `ask`: tra cứu trong kho, đưa bốn Điều tìm được cho model, rồi chấm câu trả lời bằng máy.

| Chỉ số | Cách tính |
|---|---|
| Đúng ý | câu trả lời có đủ các con số, từ khoá bắt buộc |
| Dẫn đúng điều luật | số căn cứ trong câu trả lời trỏ tới đúng Điều đã ghi trong đáp án |
| Từ chối đúng | câu ngoài pháp luật thì nói chưa đủ căn cứ |
| Số liệu lạ | có con số không nằm trong căn cứ lẫn câu hỏi |

Chấm bằng từ khoá nên không bắt được mọi lỗi diễn đạt, và một câu đúng ý nhưng dùng từ khác có thể bị tính sai. Bộ câu hỏi nhỏ: chênh nhau vài câu chưa đủ để kết luận model nào hơn.

13 trong số các Điều dùng để chấm (9 ở bộ `qa_eval`, 4 ở bộ `qa_mo_rong`) cũng xuất hiện trong phần mẫu huấn luyện viết tay, nên điểm có thể cao hơn thực tế một chút. Không câu hỏi nào trùng.

## Sai số giữa các lần chấm

Cùng adapter v1.0.0 nhưng chấm trên hai máy thì điểm khác nhau:

| Nơi chấm | Đúng ý | Dẫn đúng điều luật | Từ chối đúng |
|---|---|---|---|
| Máy GitHub (tệp phát hành trong v2.0.0, số ở bảng trên) | 68/81 | 62/81 | 5/8 |
| Máy phát triển (tệp đóng gói trên máy đó, số trong ghi chú v2.0.0) | 70/81 | 62/81 | 4/8 |

Hai tệp model không trùng từng byte: khoảng 0,3% số byte trong các khối trọng số nén lệch nhau, nhiều khả năng do hai máy làm tròn khác nhau khi đóng gói. Vì vậy chênh hai, ba câu chưa nói lên model nào tốt hơn. Mốc công bố trước v2.0.0 là 71/81, chấm bằng ứng dụng cũ, đã được thay bằng số đo lại.

## Tra cứu và model

Bộ tra cứu đưa đúng Điều vào bốn căn cứ cho 69/81 câu. Trong số đó, bản 1.7B trả lời đúng ý 63 câu. Bốn căn cứ gồm cả văn bản sửa đổi, nên con số này khác phép đo tra cứu riêng (72/81 trong năm kết quả đầu).

## Bản 1.7B sai ở đâu

24/81 câu chưa đạt cả hai tiêu chí đúng ý và dẫn đúng Điều:

- **2 câu bị từ chối** dù là câu pháp luật: một câu do tra cứu không tìm ra Điều cần thiết, một câu tra đúng Điều nhưng model vẫn từ chối.
- **11 câu sai hoặc thiếu ý.**
- **11 câu đúng ý nhưng dẫn Điều khác** với đáp án.

| Câu hỏi | Kết quả |
|---|---|
| Mức phạt tối đa trong hợp đồng thương mại là bao nhiêu phần trăm? | từ chối |
| Lãi suất cho vay giữa cá nhân tối đa bao nhiêu một năm? | sai hoặc thiếu ý |
| Phát hiện vi phạm bảo vệ dữ liệu cá nhân phải thông báo trong bao lâu? | sai hoặc thiếu ý |
| Công ty TNHH hai thành viên trở lên được có tối đa bao nhiêu thành viên? | từ chối |
| Trợ cấp thôi việc được tính như thế nào? | sai hoặc thiếu ý |
| Thiệt hại được bồi thường do vi phạm hợp đồng thương mại gồm những gì? | sai hoặc thiếu ý |
| Số giờ làm thêm tối đa trong một năm là bao nhiêu? | sai hoặc thiếu ý |
| Người lao động tự ý bỏ việc bao nhiêu ngày thì bị sa thải? | đúng ý, dẫn Điều khác |
| Cổ đông phổ thông phải thanh toán đủ số cổ phần đăng ký mua trong thời hạn nào? | sai hoặc thiếu ý |
| Doanh nghiệp tư nhân có tư cách pháp nhân không? Chủ chịu trách nhiệm thế nào? | sai hoặc thiếu ý |
| Thời hạn tạm ngừng kinh doanh phải thông báo trước bao nhiêu ngày? | đúng ý, dẫn Điều khác |
| Bằng độc quyền sáng chế có hiệu lực bao nhiêu năm? | sai hoặc thiếu ý |
| Bên thuê nhà được đơn phương chấm dứt hợp đồng thuê tài sản không thời hạn phải báo trước thế nào? | đúng ý, dẫn Điều khác |
| Thời hạn chuẩn bị xét xử sơ thẩm vụ án tranh chấp dân sự là bao lâu? | đúng ý, dẫn Điều khác |
| Nguyên đơn có nghĩa vụ chứng minh không? | đúng ý, dẫn Điều khác |
| Thời hiệu khiếu nại lần đầu quyết định hành chính là bao nhiêu ngày? | sai hoặc thiếu ý |
| Thời hạn giải quyết khiếu nại lần đầu là bao nhiêu ngày? | đúng ý, dẫn Điều khác |
| Tổ chức vi phạm hành chính bị phạt gấp mấy lần cá nhân? | đúng ý, dẫn Điều khác |
| Dữ liệu cá nhân nhạy cảm là gì? | đúng ý, dẫn Điều khác |
| Người tiêu dùng mua hàng qua mạng được trả lại hàng trong bao nhiêu ngày nếu không được cung cấp thông tin chính xác? | sai hoặc thiếu ý |
| Hợp đồng theo mẫu với người tiêu dùng phải dành thời gian đọc ít nhất bao lâu? | đúng ý, dẫn Điều khác |
| Doanh nghiệp mất khả năng thanh toán là gì? | đúng ý, dẫn Điều khác |
| Văn phòng luật sư chịu trách nhiệm tài sản thế nào? | sai hoặc thiếu ý |
| Quốc hội có nhiệm kỳ mấy năm? | đúng ý, dẫn Điều khác |

## Các bản thử bị loại

Các bản 1.7B học thêm trên dữ liệu mới và một bản trộn đều kém model của v1.0.0, nên v2.0.0 giữ nguyên model đó.

| Bản thử | Đúng ý | Dẫn đúng điều luật | Từ chối đúng | Lý do loại |
|---|---|---|---|---|
| 1.7B thứ nhất | 65/81 | 57/81 | 3/8 | dưới ngưỡng từ chối, kém v1.0.0 |
| 1.7B thứ hai | 67/81 | 60/81 | 2/8 | tự chế ngày hiệu lực của luật, 14 câu có số liệu lạ |
| 1.7B thứ ba | 62/81 | 59/81 | 8/8 | hay chép nhầm khoản, kém v1.0.0 |
| 1.7B thứ tư | 7/22 | 19/22 | 2/2 | từ chối cả câu trả lời được; dừng chấm sau 24 câu đầu |
| Trộn đều v1.0.0 và bản thứ ba | 66/81 | 57/81 | 7/8 | từ chối tốt hơn nhưng đúng ý và dẫn điều luật kém v1.0.0 |
| 1.7B thứ năm (GitHub học và chấm) | 63/81 | 60/81 | 8/8 | từ chối tốt nhưng đúng ý kém v1.0.0 |
| 4B thứ nhất | 68/81 | 62/81 | 6/8 | thay bằng bản học tiếp từ nó, dẫn đúng điều luật nhiều hơn 3 câu và phát hành trong v2.0.1 |

Bản 1.7B thứ nhất và thứ hai được chấm bằng ứng dụng trước khi có bộ lọc hiệu lực, nên điểm có thể lệch vài câu so với cách chấm hiện tại.

## Thử trộn adapter

Model v1.0.0 trả lời tốt nhưng ít khi từ chối; bản 1.7B thứ ba từ chối tốt nhưng hay chép nhầm. Trộn hai adapter là cách thử lấy cả hai điểm mạnh. Cách trộn được chọn trên bộ [`eval/chon.jsonl`](../eval/chon.jsonl), không trùng câu hỏi hay điều luật nào với đề chấm:

| Bản | Đúng ý | Dẫn đúng điều luật | Từ chối đúng |
|---|---|---|---|
| v1.0.0 | 19/24 | 16/24 | 1/13 |
| **50% v1.0.0 + 50% bản thứ ba** | 19/24 | 19/24 | 9/13 |
| 70% v1.0.0 + 30% bản thứ tư | 15/24 | 19/24 | 8/13 |

Lúc chọn, bộ này có thêm 2 câu hỏi về cùng điều luật với đề chấm. Hai câu đó đã được bỏ và kết quả chọn không đổi. Trên đề chấm 89 câu, bản trộn không giữ được kết quả này nên không được phát hành.

Tỷ lệ 1/13 cho thấy điểm yếu lớn nhất của bản 1.7B đang phát hành: **model thường vẫn cố trả lời câu hỏi ngoài pháp luật**.

## Tự chấm lại

Từng câu trả lời: [bản 1.7B](../eval/ket-qua-hitechcloud-legal-1.7b.json), [bản 4B](../eval/ket-qua-hitechcloud-legal-4b.json).

```bash
HTC_LEGAL_LLM_URL=http://127.0.0.1:8080 python eval/answers.py ket-qua.json
```
