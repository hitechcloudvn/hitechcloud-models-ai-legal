**HiTechCloud Legal v2.0.1** bổ sung **model 4B**. Kho dữ liệu, ứng dụng và model 1.7B không đổi so với [v2.0.0](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/releases/tag/v2.0.0); model 1.7B vẫn tải ở bản đó.

### Nên dùng bản nào

| | 1.7B (v2.0.0) | 4B (v2.0.1) |
|---|---|---|
| Đúng ý | 68/81 (84%) | 68/81 (84%) |
| Dẫn đúng điều luật | 62/81 (77%) | 65/81 (80%) |
| Từ chối đúng câu ngoài phạm vi | 5/8 | 6/8 |
| Câu có số liệu lạ | 1 | 1 |
| Thời gian mỗi câu trên máy GitHub | khoảng 25 giây | khoảng 53 giây |
| RAM | khoảng 3 GB | khoảng 6 GB |
| Dung lượng tải | 1,1 GB | 2,5 GB |

Hai model gần ngang nhau, và chênh vài câu nằm trong sai số giữa các lần chấm. Chọn **1.7B nếu máy yếu**; chọn **4B nếu máy còn khoảng 6 GB RAM** và bạn ưu tiên dẫn đúng điều luật. GitHub chấm cả hai trên cùng 89 câu hỏi, bằng đúng tệp đã phát hành.

### Cài đặt

Không cần GPU.

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
```
```bash
cd hitechcloud-models-ai-legal && scripts/get_model.sh 4b && python -m hitechcloud_legal build-index
```
```bash
python -m hitechcloud_legal ask "Người lao động thử việc được trả ít nhất bao nhiêu phần trăm lương của công việc đó?"
```

Tải bằng tay thì lấy **cả hai phần** `.gguf` vào cùng thư mục. Máy có cả hai model thì ứng dụng dùng bản 4B; đặt `HTC_LEGAL_MODEL=1.7b` để dùng bản nhỏ.

### Giới hạn

- Model có thể trả lời sai hoặc chọn nhầm điều luật, và đôi khi vẫn trả lời câu hỏi ngoài pháp luật. Chi tiết: [đánh giá](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/docs/danh-gia.md).
- Kết quả chỉ để tham khảo, không thay thế ý kiến luật sư. Luôn mở điều luật được dẫn để kiểm tra.
- Giấy phép: [MIT + No Claude License (MITNC-1.0)](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/LICENSE); model nền Qwen3 theo Apache 2.0.
