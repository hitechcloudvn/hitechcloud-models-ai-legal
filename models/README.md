---
license: apache-2.0
language:
- vi
base_model: Qwen/Qwen3-1.7B
base_model_relation: quantized
pipeline_tag: text-generation
tags:
- legal
- contract
- vietnamese
- gguf
- cpu
- rag
---

# HiTechCloud Legal 1.7B

Model ngôn ngữ tiếng Việt cho pháp luật, hợp đồng và điều khoản, chạy trên CPU. Được tinh chỉnh từ [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) để trả lời **dựa trên điều luật được đưa vào câu hỏi** và ghi rõ nguồn.

## Thông số

| | |
|---|---|
| Kiến trúc | Qwen3, 28 lớp, 1,72 tỷ tham số |
| Phiên bản | 1.0.0 |
| Định dạng | GGUF, lượng tử hoá Q4_K_M, 1,1 GB |
| Ngữ cảnh | tối đa 40.960 token; đã đo với 6.144 |
| RAM | khoảng 3 GB |
| Tốc độ | khoảng 14 giây cho một câu hỏi trên 4 nhân Xeon, tính cả nạp model |
| Khuôn hội thoại | ChatML, tắt chế độ suy nghĩ |
| Giấy phép | Apache 2.0, xem [NOTICE](../NOTICE) |

## Các file

| File | Nội dung |
|---|---|
| `hitechcloud-legal-1.7b-Q4_K_M.gguf` | model hoàn chỉnh, dùng file này |
| `Modelfile` | cấu hình cho Ollama |
| `adapter/` | trọng số LoRA để gộp với Qwen3-1.7B hoặc huấn luyện tiếp |
| `SHA256SUMS` | mã kiểm tra |

## Cách dùng

**Khuyên dùng:** bộ công cụ trong [kho này](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal), vì có tra cứu 10.400 văn bản pháp luật và kiểm tra trích dẫn.

**Ollama** (chỉ có model, không tra cứu luật):

```bash
ollama create hitechcloud-legal -f Modelfile
```
```bash
ollama run hitechcloud-legal --think=false
```

Phải có `--think=false` (qua API: `"think": false`), nếu không model sẽ suy nghĩ dài bằng tiếng Anh trước khi trả lời.

**llama.cpp:**

```bash
llama-server -m hitechcloud-legal-1.7b-Q4_K_M.gguf -c 6144 --jinja --chat-template-kwargs '{"enable_thinking":false}'
```

Khi dùng model riêng lẻ, hãy đưa điều luật vào câu hỏi theo mẫu dưới. Hỏi thẳng mà không kèm điều luật thì model dễ bịa số hiệu, con số.

```text
CĂN CỨ:
[1] Bộ luật Dân sự (91/2015/QH13), Điều 429
Thời hiệu khởi kiện để yêu cầu Tòa án giải quyết tranh chấp hợp đồng là 03 năm, ...

CÂU HỎI: Thời hiệu khởi kiện tranh chấp hợp đồng là mấy năm?
```

## Huấn luyện

LoRA (r = 16, lớp 8–27) trên 444 mẫu: hỏi đáp có căn cứ, tình huống, soạn điều khoản, rà soát, từ chối. Bản phát hành dùng 60% cường độ LoRA. Dữ liệu: [`data/sft.jsonl`](../data/sft.jsonl), mã: [`scripts/train_lora.py`](../scripts/train_lora.py).

## Đánh giá

Đo cùng phần tra cứu điều luật, bộ 24 câu viết tay, chấm bằng khớp từ khoá:

| | Qwen3-1.7B gốc | HiTechCloud Legal 1.7B |
|---|---|---|
| Trả lời đúng ý chính | 16/22 | 16/22 |
| Dẫn đúng điều luật | 10/22 | **19/22** |
| Từ chối đúng câu ngoài phạm vi | 1/2 | 2/2 |

Bộ thử nhỏ, chỉ để tham khảo. Lưu ý về cách đo: xem [README chính](../README.md#chất-lượng-đo-được).

## Giới hạn

- Khoảng 1/4 số câu vẫn sai hoặc thiếu. Luôn mở điều luật được dẫn để kiểm tra.
- Có thể trả lời cả câu ngoài pháp luật.
- Tự soạn điều khoản còn yếu: có thể lẫn vai các bên hoặc dẫn sai điều luật. Nên dùng 34 điều khoản soạn sẵn (`python -m hitechcloud_legal draft`).
- Không thay thế ý kiến luật sư; không dùng để tự động quyết định quyền lợi của cá nhân.
