<p align="center"><img src="images/banner-vi.png" alt="HiTechCloud Legal"></p>

# Showcase: HiTechCloud Legal

[English](SHOWCASE.md) · **Tiếng Việt** · [Về README](../../README.vi.md)

Trợ lý tiếng Việt về pháp luật, hợp đồng và điều khoản, chạy trên CPU, trả lời kèm căn cứ.

Tải về: [PowerPoint](hitechcloud-models-ai-legal-vi.pptx) · [PDF](hitechcloud-models-ai-legal-vi.pdf)

## Vì sao tìm trước rồi mới trả lời

| Trước đây | Với dự án này |
| --- | --- |
| Luật đổi nhanh hơn việc huấn luyện mô hình | Văn bản luật nằm ngoài mô hình và được cập nhật riêng |
| Mô hình đứng một mình có thể bịa số điều luật | Chương trình cảnh báo khi trích dẫn không có thật hoặc con số không nằm trong căn cứ |
| Hợp đồng là tài liệu mật | Tra cứu, rà soát và trả lời chạy trên máy của bạn, không cần GPU |

## Làm được những gì

<img src="images/features-vi.png" alt="Hỏi đáp; Tra cứu; Soạn thảo; Rà soát; Hiệu lực theo ngày; Tài liệu nội bộ">

## Hình ảnh thực tế

**Kết quả tra cứu kèm tình trạng hiệu lực**

<img src="../../docs/hinh/showcase-tra-cuu.png" alt="Kết quả tra cứu kèm tình trạng hiệu lực">

**Rà soát hợp đồng bằng quy tắc cố định**

<img src="../../docs/hinh/showcase-ra-soat.png" alt="Rà soát hợp đồng bằng quy tắc cố định">

**Điều khoản mẫu kèm căn cứ**

<img src="../../docs/hinh/showcase-soan-thao.png" alt="Điều khoản mẫu kèm căn cứ">

**Cách các phần phối hợp**

<img src="../../docs/hinh/cach-hoat-dong.png" alt="Cách các phần phối hợp">

**Bộ dữ liệu gồm những gì**

<img src="../../docs/hinh/du-lieu.png" alt="Bộ dữ liệu gồm những gì">

## Một câu hỏi được trả lời ra sao

<img src="images/flow-vi.png" alt="Câu hỏi → Tra cứu → Trả lời → Kiểm tra → Người đọc xác minh">

## Trong kho mã có gì

| Thành phần | Nhiệm vụ |
| --- | --- |
| hitechcloud_legal | Chương trình: hỏi, tra cứu, soạn thảo, rà soát, nạp tài liệu, chạy API |
| data | Kho luật, thủ tục, số liệu, hỏi đáp, kèm bảng kê nguồn |
| models | Thẻ mô tả và adapter của bản 1.7B, 4B, tinh chỉnh từ Qwen3 |
| eval | Chấm điểm tra cứu và câu trả lời |
| scripts | Thu thập, làm sạch, huấn luyện, xuất mô hình |
| docs | Cách dùng, dữ liệu, huấn luyện, showcase |

## Cài trên một máy tính

1. Kiểm tra máy có Python 3.10 trở lên và khoảng 8 GB đĩa trống
2. Tải bản 1.7B (1,1 GB), khi chạy dùng khoảng 3 GB RAM
3. Dựng chỉ mục một lần, mất 3 đến 6 phút
4. Hỏi một câu rồi mở đúng điều luật được dẫn

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone \
  https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
cd hitechcloud-models-ai-legal && scripts/get_model.sh 1.7b
python -m hitechcloud_legal build-index

python -m hitechcloud_legal ask "Lương làm đêm tính ra sao?"
# search and review work without the model
python -m hitechcloud_legal search "chấm dứt hợp đồng"
python -m hitechcloud_legal review hop-dong.docx
```

## Đọc trước khi tin dùng

- **Không thay luật sư.** Kết quả chỉ để tham khảo. Không dùng để quyết định quyền lợi của ai hay thay luật sư trong tranh chấp.
- **Tra cứu vẫn sót.** Điều luật đúng đứng đầu ở 55 trong 81 câu thử, nằm trong 5 kết quả đầu ở 72 trong 81 câu.
- **Model vẫn trả lời sai.** Đúng ý 68 trong 81 câu thử. Bản 1.7B chỉ từ chối đúng 5 trong 8 câu ngoài pháp luật.
- **Kho luật còn thiếu.** Chưa có phụ lục, biểu mẫu, án lệ, bản án, công văn hướng dẫn. Ghi chú sửa đổi có thể sót.

## Xem trước bài giới thiệu

[<img src="images/deck-vi.png" alt="Xem trước bài giới thiệu">](hitechcloud-models-ai-legal-vi.pdf)
