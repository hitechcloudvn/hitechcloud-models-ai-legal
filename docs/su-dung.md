# Cài đặt và sử dụng

## Cài đặt

Cần Python 3.10 trở lên và khoảng 8 GB đĩa trống.

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
```
```bash
cd hitechcloud-models-ai-legal && scripts/get_model.sh 1.7b
```
```bash
python -m hitechcloud_legal build-index
```

`build-index` chạy một lần, mất 3–6 phút. Muốn tra thêm văn bản địa phương, văn bản đã hết hiệu lực và tài liệu hướng dẫn của cơ quan nhà nước:

```bash
python -m hitechcloud_legal build-index --them dia-phuong het-hieu-luc co-quan
```

`search`, `draft` và `review` không cần model.

## Hỏi đáp: `ask`

```bash
python -m hitechcloud_legal ask "Người lao động thử việc được trả ít nhất bao nhiêu phần trăm lương của công việc đó?"
```

Chương trình tìm bốn Điều sát nhất, model trả lời dựa trên đó và ghi số căn cứ như `[1]`. Bên dưới câu trả lời luôn có:

- **Căn cứ đã dùng**: tên văn bản, Điều và tình trạng hiệu lực, lấy từ kho dữ liệu.
- **🔔 Cập nhật**: Điều đó sắp bị sửa hoặc thay thế.
- **⚠ Cảnh báo**: câu trả lời không dẫn căn cứ, dẫn căn cứ không tồn tại, hoặc có con số không nằm trong căn cứ. Gặp cảnh báo này thì đừng dùng câu trả lời khi chưa tự kiểm tra.

## Tra cứu: `search`

```bash
python -m hitechcloud_legal search "đơn phương chấm dứt hợp đồng lao động"
```

Thêm `--full` để xem toàn văn từng Điều.

## Soạn điều khoản: `draft`

```bash
python -m hitechcloud_legal draft "điều khoản bảo mật thông tin"
```

Lấy từ 34 điều khoản soạn sẵn, kèm căn cứ và lưu ý. Gọi không tham số để xem danh sách. Thêm `--model` để model tự sinh; phần này còn yếu, cần rà soát kỹ.

## Rà hợp đồng: `review`

```bash
python -m hitechcloud_legal review hop-dong.docx
```

Đọc `.docx`, `.txt`, `.md`. Dùng quy tắc cố định: phạt vượt trần, lãi suất quá hạn mức, trọng tài hay toà án không rõ, điều khoản còn thiếu. Không thấy lỗi không có nghĩa là hợp đồng an toàn.

## Tài liệu nội bộ: `ingest`

```bash
python -m hitechcloud_legal ingest /duong-dan/thu-muc-tai-lieu
```

Che email, số điện thoại, CCCD, mã số thuế, số tài khoản rồi lưu vào `private/internal.db` **trên máy bạn**; `ask` sẽ tra cả kho này. Việc che dựa trên mẫu nên có thể sót, nhất là họ tên. Hãy xem lại trước khi chia sẻ tệp chỉ mục.

## API

```bash
python -m hitechcloud_legal serve --port 8090
```
```bash
curl -s localhost:8090/ask -d '{"text":"Thời hiệu khởi kiện tranh chấp hợp đồng là bao lâu?"}'
```

| Đường dẫn | Việc |
|---|---|
| `POST /ask` | hỏi đáp; `k` là số căn cứ, tối đa 6 |
| `POST /search` | tra cứu; `k` tối đa 10 |
| `POST /draft` | soạn điều khoản; `"model": true` để model tự sinh |
| `POST /review` | rà hợp đồng, gửi nội dung trong `text` |
| `GET /health` | kiểm tra máy chủ |

Mặc định chỉ nghe trên máy này. Muốn mở ra ngoài phải đặt `HTC_LEGAL_API_KEY`, gửi kèm `Authorization: Bearer ...`, và đặt sau proxy có TLS. Nội dung câu hỏi không được ghi log.

## Biến môi trường

| Biến | Tác dụng |
|---|---|
| `HTC_LEGAL_MODEL` | chọn `1.7b` hoặc `4b` khi máy có cả hai; mặc định dùng bản lớn hơn |
| `HTC_LEGAL_LLM_URL` | dùng `llama-server` có sẵn, ví dụ `http://127.0.0.1:8080` |
| `HTC_LEGAL_API_KEY` | khoá truy cập API |
| `HTC_LEGAL_TODAY` | xem tình trạng hiệu lực tại một ngày khác, ví dụ `2027-07-01` |

## Ollama, LM Studio

Dùng được tệp GGUF, nhưng khi đó **không có tra cứu và không kiểm tra trích dẫn**, câu trả lời dễ sai hơn nhiều. Cách chạy: [thẻ mô tả model](../models/README.md).
