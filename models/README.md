---
license: other
license_name: mitnc-1.0
license_link: https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/LICENSE
language:
- vi
base_model:
- Qwen/Qwen3-1.7B
- Qwen/Qwen3-4B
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

# HiTechCloud Legal

Model ngôn ngữ tiếng Việt cho pháp luật, hợp đồng, thủ tục hành chính, chạy trên CPU. Tinh chỉnh từ Qwen3 để trả lời **dựa trên điều luật được đưa vào câu hỏi** và ghi rõ nguồn.

## Thông số

| | 1.7B | 4B |
|---|---|---|
| Model nền | [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) |
| GGUF Q4_K_M | 1,1 GB | 2,5 GB, cắt 2 phần |
| RAM khi chạy | khoảng 3 GB | khoảng 6 GB |
| Khuôn hội thoại | ChatML, tắt chế độ suy nghĩ | như bên |
| Giấy phép | [MIT + No Claude (MITNC-1.0)](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/LICENSE) cho phần tinh chỉnh, Apache 2.0 cho model nền, xem [NOTICE](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/NOTICE) | như bên |

Hai model có trên Hugging Face: [1.7B](https://huggingface.co/hitechcloud/HiTechCloud-Legal-1.7B-GGUF) và [4B](https://huggingface.co/hitechcloud/HiTechCloud-Legal-4B-GGUF) (một tệp, không phải nối).

Tệp GGUF nằm trong [Releases](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/releases). Bản 1.7B nằm trong **v2.0.0**, bản 4B trong **v2.0.1**; `scripts/get_model.sh` tự tìm đúng bản. Tải 4B bằng tay thì phải lấy **cả hai phần** vào cùng thư mục, khi chạy chỉ tới phần `00001`. Thư mục này giữ trọng số LoRA (`adapter-1.7b`, `adapter-4b`) để gộp với model nền hoặc huấn luyện tiếp.

## Cách dùng

**Khuyên dùng:** bộ công cụ trong [kho này](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal), vì có tra cứu văn bản pháp luật và kiểm tra trích dẫn.

**llama.cpp:**

```bash
llama-server -m hitechcloud-legal-4b-Q4_K_M-00001-of-00002.gguf -c 6144 -np 1 --cache-ram 0 --jinja --chat-template-kwargs '{"enable_thinking":false}'
```

Thiếu `--cache-ram 0` thì `llama-server` giữ bộ đệm lời nhắc, có thể chiếm thêm tới 8 GB RAM.

**Ollama** (chỉ có model, không tra cứu luật):

```bash
ollama create hitechcloud-legal -f Modelfile
```
```bash
ollama run hitechcloud-legal --think=false
```

`Modelfile` trỏ tới bản 1.7B. Muốn dùng bản 4B với Ollama thì nối hai phần trước, rồi sửa dòng `FROM`:

```bash
llama-gguf-split --merge hitechcloud-legal-4b-Q4_K_M-00001-of-00002.gguf hitechcloud-legal-4b-Q4_K_M.gguf
```

Phải có `--think=false` (qua API: `"think": false`), nếu không model sẽ suy nghĩ dài bằng tiếng Anh trước khi trả lời.

Khi dùng model riêng lẻ, hãy đưa điều luật vào câu hỏi theo mẫu dưới. Hỏi thẳng mà không kèm điều luật thì model dễ bịa số hiệu, con số.

```text
CĂN CỨ:
[1] Bộ luật Dân sự (91/2015/QH13), Điều 429
Thời hiệu khởi kiện để yêu cầu Tòa án giải quyết tranh chấp hợp đồng là 03 năm, ...

CÂU HỎI: Thời hiệu khởi kiện tranh chấp hợp đồng là mấy năm?
```

## Huấn luyện

LoRA gắn từ lớp 8 với bản 1.7B, từ lớp 18 với bản 4B. r = 16. Bản 1.7B của v2.0.0 **giữ nguyên model v1.0.0**, học trên 420 mẫu. Bộ mẫu lớn hơn để học tiếp: [`data/sft.jsonl.xz`](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/data/sft.jsonl.xz), 6.165 mẫu: trích dẫn điều luật, giải đáp của bộ, ngành cho người dân, định nghĩa, thủ tục hành chính, số liệu, soạn và rà soát điều khoản, từ chối khi thiếu căn cứ. Câu trả lời dựng từ lời văn luật; mọi con số đều phải có trong căn cứ; các Điều dùng để chấm điểm bị loại khỏi bộ huấn luyện (trừ một số trong phần viết tay).

## Đánh giá

Đo trên 89 câu hỏi (81 câu pháp luật, 8 câu ngoài phạm vi), cùng một kho dữ liệu, mỗi câu hỏi một lần. Câu ngoài phạm vi ít nên cột đó chỉ để tham khảo.

| Model | Đúng ý | Dẫn đúng điều luật | Từ chối đúng câu ngoài phạm vi | Câu có số liệu lạ |
|---|---|---|---|---|
| **1.7B** (v2.0.0) | 68/81 (84%) | 62/81 (77%) | 5/8 | 1 |
| **4B** (v2.0.1) | 68/81 (84%) | 65/81 (80%) | 6/8 | 1 |

Đây là điểm GitHub chấm trên đúng tệp model đã phát hành. Hai model gần như ngang nhau: 4B dẫn đúng điều luật nhiều hơn 3 câu, nhưng chậm gấp đôi và cần gấp đôi RAM. Chênh vài câu nằm trong sai số giữa các lần chấm, nên **chọn 1.7B nếu máy yếu, 4B nếu máy còn khoảng 6 GB RAM và bạn ưu tiên dẫn đúng điều luật**.

Bản 1.7B dùng nguyên phần học thêm của v1.0.0, vì các bản 1.7B học trên dữ liệu mới đều kém hơn. Điểm yếu lớn nhất của nó: thường vẫn cố trả lời câu hỏi ngoài pháp luật.

Cách chấm và các câu trả lời sai: [đánh giá](https://github.com/hitechcloudvn/hitechcloud-models-ai-legal/blob/main/docs/danh-gia.md).

## Giới hạn

- Có thể trả lời sai hoặc thiếu. Luôn mở điều luật được dẫn để kiểm tra.
- Có thể trả lời cả câu ngoài pháp luật.
- Tự soạn điều khoản còn yếu. Nên dùng 34 điều khoản soạn sẵn (`python -m hitechcloud_legal draft`).
- Không thay thế ý kiến luật sư; không dùng để tự động quyết định quyền lợi của cá nhân.
