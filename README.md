![HiTechCloud Legal](docs/hinh/bia.png)

# HiTechCloud Legal

Trợ lý AI tiếng Việt về **pháp luật và hợp đồng**, mã nguồn công khai, chạy hoàn toàn trên **CPU**. Hỏi bằng câu thường ngày, nhận câu trả lời kèm điều luật để mở ra kiểm tra. Tài liệu của bạn không rời khỏi máy.

[Tải bản phát hành](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/releases) · [Showcase](docs/showcase.md) · [Hướng dẫn sử dụng](docs/su-dung.md) · [Giới thiệu PDF](docs/HiTechCloud-Legal-gioi-thieu.pdf) · [PowerPoint](docs/HiTechCloud-Legal-gioi-thieu.pptx)

> Kết quả chỉ để tham khảo, không thay thế ý kiến luật sư. Model nhỏ có thể sai; luôn mở điều luật được dẫn và kiểm tra hiệu lực trước khi dùng.

## Làm được gì

| | |
|---|---|
| **Hỏi đáp** | trả lời câu hỏi pháp luật, kèm điều luật và tình trạng hiệu lực |
| **Tra cứu** | tìm điều luật theo ý trong 303.522 mục, không cần nhớ số hiệu, không cần model |
| **Soạn điều khoản** | 34 điều khoản mẫu song hành với căn cứ pháp luật và lưu ý |
| **Rà hợp đồng** | chỉ ra mức phạt vượt trần, lãi suất quá hạn mức, điều khoản còn thiếu |

![Hỏi đáp](docs/hinh/showcase-hoi-dap.png)

Xem thêm trong [showcase](docs/showcase.md).

## Cài đặt

Cần Python 3.10 trở lên, khoảng 8 GB đĩa trống và 3 GB RAM trống.

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
```
```bash
cd hitechcloud-models-ai-legal && scripts/get_model.sh 1.7b
```
```bash
python -m hitechcloud_legal build-index
```
```bash
python -m hitechcloud_legal ask "Người lao động thử việc được trả ít nhất bao nhiêu phần trăm lương của công việc đó?"
```

`build-index` chạy một lần, mất 3–6 phút. Các lệnh khác, API và cách nạp tài liệu nội bộ: [hướng dẫn sử dụng](docs/su-dung.md).

## Cách hoạt động

![Các bước xử lý một câu hỏi](docs/hinh/cach-hoat-dong.png)

Điều luật nằm trong kho dữ liệu, không nằm trong trí nhớ của model. Vì vậy luật thay đổi thì chỉ cần cập nhật kho, và tình trạng hiệu lực luôn tính theo ngày bạn hỏi.

## Chất lượng đo được

Đo trên 89 câu hỏi (81 câu pháp luật, 8 câu ngoài phạm vi), cùng một kho dữ liệu, mỗi câu hỏi một lần. Câu ngoài phạm vi ít nên cột đó chỉ để tham khảo.

| Model | Đúng ý | Dẫn đúng điều luật | Từ chối đúng câu ngoài phạm vi | Câu có số liệu lạ |
|---|---|---|---|---|
| **1.7B** | 71/81 (88%) | 62/81 (77%) | 4/8 | 1 |

**Model 1.7B giữ nguyên như v1.0.0.** Các bản học thêm trên dữ liệu mới đều trả lời kém hơn nên không được phát hành. Phần mới của v2.0.0 là kho dữ liệu, tra cứu và ứng dụng.

Điểm yếu lớn nhất: model thường vẫn cố trả lời câu hỏi ngoài pháp luật.

Phần tra cứu tìm đúng Điều ở vị trí đầu cho 55/81 câu, trong năm kết quả đầu cho 72/81 câu. Cách chấm và từng câu trả lời: [đánh giá](docs/danh-gia.md).

## Dữ liệu

![Số mục của từng bộ dữ liệu](docs/hinh/du-lieu.png)

Kho lấy đến hết danh mục Công báo ngày 30/12/2026. Mỗi tệp ghi rõ nguồn, giấy phép và mã SHA256. Chi tiết từng bộ, nguồn chưa lấy được và cách dựng lại: [dữ liệu](docs/du-lieu.md).

## Giới hạn

- Model có thể trả lời sai hoặc chọn nhầm điều luật.
- Model thường vẫn trả lời câu hỏi ngoài pháp luật thay vì từ chối.
- Kho chưa có phụ lục, biểu mẫu, án lệ, bản án, công văn hướng dẫn. Thủ tục hành chính lấy từ bản sao ngày 23/6/2026.
- Không dùng để tự động quyết định quyền lợi của cá nhân, hay thay luật sư trong tranh chấp và tố tụng.

## Tài liệu

| | |
|---|---|
| [Cài đặt và sử dụng](docs/su-dung.md) | các lệnh, API, biến môi trường, tài liệu nội bộ |
| [Showcase](docs/showcase.md) | kết quả chạy thật của từng tính năng |
| [Đánh giá](docs/danh-gia.md) | điểm từng model, cách chấm, điểm yếu đã biết |
| [Dữ liệu](docs/du-lieu.md) | các bộ dữ liệu, nguồn, cập nhật pháp luật |
| [Huấn luyện và phát hành](docs/huan-luyen.md) | GitHub Actions, cổng chấm điểm, chạy trên máy riêng |
| [Thẻ mô tả model](models/README.md) | thông số, dùng với llama.cpp và Ollama |
| [Ghi chú v2.0.0](docs/phat-hanh-v2.0.0.md) | điểm mới của bản này |

## Giấy phép

Từ v2.0.0, mã nguồn, thư viện điều khoản, dữ liệu huấn luyện tự viết và trọng số LoRA của HiTechCloud theo [MIT + No Claude License (MITNC-1.0)](LICENSE): dùng tự do kể cả thương mại, trừ Anthropic, PBC và công ty liên kết. Khi chia sẻ lại phải kèm nguyên giấy phép này. Đây là giấy phép công khai mã nguồn, không phải giấy phép mã nguồn mở theo định nghĩa OSI.

Model nền Qwen3 vẫn theo [Apache 2.0](LICENSES/Apache-2.0.txt). Văn bản pháp luật và dữ liệu của bên thứ ba giữ giấy phép riêng, xem [NOTICE](NOTICE). Các bản v1.0.0 và v1.1.0 đã phát hành vẫn theo Apache 2.0.
