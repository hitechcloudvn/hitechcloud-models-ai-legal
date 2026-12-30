**HiTechCloud Legal 1.7B**: model AI tiếng Việt về pháp luật, hợp đồng và điều khoản, chạy trên CPU, không cần GPU.

| Thông số | |
|---|---|
| Kiến trúc | Qwen3, 1,72 tỷ tham số, tinh chỉnh từ Qwen3-1.7B |
| Định dạng | GGUF Q4_K_M, 1,1 GB |
| RAM | khoảng 3 GB |
| Giấy phép | Apache 2.0 |

### File tải về

| File | Dùng để |
|---|---|
| `hitechcloud-legal-1.7b-Q4_K_M.gguf` | **model, hầu hết mọi người chỉ cần file này** |
| `Modelfile` | chạy với Ollama |
| `adapter_model.safetensors`, `adapter_config.json` | LoRA, dành cho người muốn huấn luyện tiếp |
| `SHA256SUMS` | mã kiểm tra file model |

"Source code (zip)" chỉ có mã nguồn, không có model.

### Chạy nhanh với Ollama

Tải `.gguf` và `Modelfile` vào cùng thư mục, rồi:

```bash
ollama create hitechcloud-legal -f Modelfile
```
```bash
ollama run hitechcloud-legal --think=false
```

Để tra cứu 88.143 điều luật và kiểm tra trích dẫn, dùng [bộ công cụ trong kho](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal#cài-đặt).

### Đánh giá

| Bộ 24 câu viết tay, có tra cứu luật | Qwen3-1.7B gốc | Bản này |
|---|---|---|
| Trả lời đúng ý | 16/22 | 16/22 |
| Dẫn đúng điều luật | 10/22 | **19/22** |
| Từ chối đúng câu ngoài phạm vi | 1/2 | 2/2 |

### Giới hạn

Khoảng 1/4 số câu vẫn sai hoặc thiếu. Model có thể trả lời cả câu ngoài pháp luật và soạn điều khoản còn yếu. Chưa có toàn văn các luật thông qua tháng 11/2026. Kết quả chỉ để tham khảo, không thay thế ý kiến luật sư. Chi tiết: [thẻ mô tả model](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/models/README.md).
