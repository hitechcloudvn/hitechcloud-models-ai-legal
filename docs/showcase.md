# Showcase

Mọi hình dưới đây dựng từ kết quả chạy thật. Đầu ra nguyên văn nằm trong [`docs/nguon/ket-qua-that`](nguon/ket-qua-that).

## Hỏi đáp

Câu trả lời trích lời văn của Điều luật, kèm danh sách căn cứ để mở ra kiểm tra. Dòng "Lưu ý về hiệu lực" lấy từ dữ liệu, không phải do model viết.

![Hỏi về lương thử việc](hinh/showcase-hoi-dap.png)

Câu này model trả lời đúng. Không phải câu nào cũng vậy: hỏi "Làm việc ban đêm được trả thêm ít nhất bao nhiêu phần trăm lương?" thì bản 1.7B mở đúng Điều 98 Bộ luật Lao động nhưng chép nhầm mức làm thêm giờ, trong khi mức đúng là 30%. Vì vậy hãy luôn đọc điều luật được dẫn.

## Từ chối câu ngoài phạm vi

![Từ chối câu hỏi trồng rau](hinh/showcase-tu-choi.png)

## Rà hợp đồng

Hợp đồng mẫu tự soạn, cố ý cài ba lỗi thường gặp: lãi chậm trả 0,1%/ngày, phạt 20%, chọn cả trọng tài lẫn toà án. Công cụ chỉ ra đủ ba, kèm điều luật và cách sửa, rồi liệt kê các điều khoản còn thiếu.

![Kết quả rà hợp đồng](hinh/showcase-ra-soat.png)

## Tra cứu theo ý

Không cần nhớ số hiệu. Kết quả báo luôn Luật Hộ tịch 2014 sẽ bị thay thế từ 01/03/2027.

![Kết quả tra cứu hồ sơ đăng ký kết hôn](hinh/showcase-tra-cuu.png)

## Soạn điều khoản

Điều khoản lấy từ thư viện soạn sẵn, phần trong ngoặc vuông để các bên tự điền.

![Kết quả soạn điều khoản bảo mật](hinh/showcase-soan-thao.png)
