**HiTechCloud Legal v2.0.0**: model 1.7B tiếng Việt về pháp luật, hợp đồng và thủ tục hành chính, chạy trên CPU, kèm kho 907.532 mục dữ liệu.

### Cài đặt

Cần khoảng 3 GB RAM trống, không cần GPU.

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
```
```bash
cd hitechcloud-models-ai-legal && scripts/get_model.sh 1.7b && python -m hitechcloud_legal build-index
```
```bash
python -m hitechcloud_legal ask "Người lao động thử việc được trả ít nhất bao nhiêu phần trăm lương của công việc đó?"
```

### Mới trong bản này

- **Kho luật** từ 10.400 lên 23.859 văn bản trung ương đang dùng, thêm 37.777 văn bản địa phương và 17.251 văn bản đã hết hiệu lực (tuỳ chọn). 9.469 Điều được cập nhật lời văn theo văn bản hợp nhất.
- **Thủ tục hành chính**: 4.075 thủ tục với trình tự, hồ sơ, thời hạn, phí.
- **Số liệu thống kê**: 127 bảng của Cục Thống kê.
- **Hỏi đáp**: 76.049 cặp câu hỏi – điều luật, 17.090 câu trả lời của bộ, ngành.
- **Model 1.7B giữ nguyên như v1.0.0.** Các bản 1.7B học thêm trên dữ liệu mới đều chấm kém hơn nên không được phát hành.
- **Ghi chú hiệu lực đáng tin hơn**: tình trạng hiệu lực lấy từ dữ liệu; câu do model tự viết về hiệu lực bị lọc bỏ.
- **Bản 4B** chưa có trong lần phát hành này. Bản 4B sẽ được thêm khi học lại xong và qua cổng chấm.
- **Giấy phép mới**: phần của HiTechCloud chuyển từ Apache 2.0 sang [MIT + No Claude License (MITNC-1.0)](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/LICENSE). Dùng tự do kể cả thương mại, trừ Anthropic, PBC và công ty liên kết. Model nền Qwen3 vẫn theo Apache 2.0.
- GitHub Actions tự kiểm thử, huấn luyện tiếp và phát hành.

### Đánh giá

Đo trên 89 câu hỏi (81 câu pháp luật, 8 câu ngoài phạm vi), cùng một kho dữ liệu, mỗi câu hỏi một lần. Câu ngoài phạm vi ít nên cột đó chỉ để tham khảo.

| Model | Đúng ý | Dẫn đúng điều luật | Từ chối đúng câu ngoài phạm vi | Câu có số liệu lạ |
|---|---|---|---|---|
| **1.7B** | 70/81 (86%) | 62/81 (77%) | 4/8 | 1 |

**Model 1.7B giữ nguyên như v1.0.0.** Các bản 1.7B học thêm trên dữ liệu mới đều trả lời kém hơn nên không được phát hành. Phần mới của v2.0.0 là kho dữ liệu, tra cứu và ứng dụng.

Điểm yếu lớn nhất: model thường vẫn cố trả lời câu hỏi ngoài pháp luật.

### Giới hạn

- **Model thường vẫn trả lời câu hỏi ngoài pháp luật** thay vì từ chối. Trên 13 câu ngoài phạm vi ở bộ thử riêng, model chỉ từ chối đúng 1 câu.
- Model có thể trả lời sai hoặc chọn nhầm điều luật. Các câu sai đã biết: [đánh giá](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/docs/danh-gia.md).
- Kết quả chỉ để tham khảo, không thay thế ý kiến luật sư. Luôn mở điều luật được dẫn để kiểm tra.
- Kho không có phụ lục, biểu mẫu. Thủ tục hành chính lấy từ bản sao ngày 23/6/2026.
- Nguồn và giấy phép từng tệp: `manifest.json`, [NOTICE](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/NOTICE).
