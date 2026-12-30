# hitechcloud-models-ai-legal

Trợ lý AI tiếng Việt về **pháp luật, hợp đồng và điều khoản**, chạy hoàn toàn trên **CPU**. Không cần GPU, không gửi dữ liệu ra ngoài.

| | |
|---|---|
| Model | `hitechcloud-legal-1.7b`, 1,72 tỷ tham số, tinh chỉnh từ Qwen3-1.7B |
| File | GGUF Q4_K_M, khoảng 1,1 GB |
| RAM | khoảng 3 GB khi chạy hỏi đáp |
| Kho luật | 88.143 điều từ văn bản quy phạm pháp luật, 9.835 mục từ văn bản HiTechCloud đã công bố |
| Điều khoản mẫu | 34 điều khoản song hành với căn cứ và lưu ý |

> Kết quả chỉ để tham khảo, không thay thế ý kiến luật sư. Model nhỏ có thể sai; luôn mở điều luật được dẫn và kiểm tra hiệu lực trước khi dùng.

## Cài đặt

Cần Python 3.10+, Git LFS và khoảng 3 GB đĩa trống.

```bash
git clone https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
```
```bash
cd hitechcloud-models-ai-legal && scripts/get_model.sh
```
```bash
python -m hitechcloud_legal build-index
```

`build-index` chạy một lần, mất 1–2 phút. `search`, `draft` và `review` không cần model.

## Sử dụng

```bash
python -m hitechcloud_legal ask "Làm việc ban đêm được trả thêm ít nhất bao nhiêu phần trăm lương?"
```
```bash
python -m hitechcloud_legal search "đơn phương chấm dứt hợp đồng lao động"
```
```bash
python -m hitechcloud_legal draft "điều khoản bảo mật thông tin"
```
```bash
python -m hitechcloud_legal review hop-dong.docx
```

- `ask`: tìm điều luật liên quan, model trả lời dựa trên đó và ghi số căn cứ `[1]`. Chương trình tự cảnh báo khi trích dẫn không tồn tại hoặc con số không có trong căn cứ.
- `draft`: mặc định lấy điều khoản soạn sẵn; gọi không tham số để xem danh sách; thêm `--model` để model tự sinh (cần rà soát kỹ hơn).
- `review`: rà hợp đồng bằng quy tắc cố định (phạt vượt trần, lãi suất, điều khoản thiếu, trọng tài hay toà án không rõ...), không phụ thuộc model.

### API

```bash
python -m hitechcloud_legal serve --port 8090
```
```bash
curl -s localhost:8090/ask -d '{"text":"Thời hiệu khởi kiện tranh chấp hợp đồng là bao lâu?"}'
```

Có `/ask`, `/search`, `/draft`, `/review`, `/health`. Muốn mở ra ngoài localhost phải đặt `HTC_LEGAL_API_KEY` và gửi `Authorization: Bearer ...`; hãy đặt sau proxy TLS. Nội dung câu hỏi không được ghi log.

Nếu đã có `llama-server` thì đặt `HTC_LEGAL_LLM_URL=http://127.0.0.1:8080`, không cần `llama-cpp-python`. Model GGUF cũng dùng được với Ollama hay LM Studio, nhưng khi đó không có phần tra cứu và kiểm tra trích dẫn, nên câu trả lời dễ sai hơn nhiều. Cách chạy và thông số: [thẻ mô tả model](models/README.md).

### Tài liệu nội bộ

```bash
python -m hitechcloud_legal ingest /duong-dan/thu-muc-tai-lieu
```

Đọc `.docx`, `.txt`, `.md`, che email, số điện thoại, CCCD, mã số thuế, số tài khoản rồi lưu vào `private/internal.db` **trên máy bạn**. Thư mục `private/` đã bị git bỏ qua. Việc che dựa trên mẫu, không bắt được mọi trường hợp (nhất là họ tên), nên vẫn cần xem lại trước khi chia sẻ chỉ mục.

Kho này công khai nên không chứa tài liệu nội bộ.

## Chất lượng đo được

Cùng phần tra cứu, cùng câu hỏi, cả hai đều nén Q4_K_M:

| Bộ 24 câu viết tay | Qwen3-1.7B gốc | hitechcloud-legal-1.7b |
|---|---|---|
| Trả lời đúng ý chính | 16/22 | 16/22 |
| Dẫn đúng điều luật | 10/22 | **19/22** |
| Từ chối đúng câu ngoài phạm vi | 1/2 | 2/2 |

Tinh chỉnh giúp dẫn nguồn tốt hơn rõ rệt, **không** làm tăng số câu trả lời đúng. Khoảng 1/4 số câu vẫn sai hoặc thiếu, ví dụ câu hỏi trần phạt 8% và trần lãi suất cho vay giữa cá nhân ở dạng ngắn. Câu trả lời từng câu: [eval/ket-qua-v1.0.0.json](eval/ket-qua-v1.0.0.json).

- Bộ câu hỏi nhỏ, chấm bằng khớp từ khoá, nên chỉ có giá trị tham khảo. Một số điều luật trong bộ này cũng xuất hiện trong dữ liệu huấn luyện viết tay (câu hỏi khác), và kết quả của bản thử đầu trên bộ này đã được dùng để tìm lỗi dữ liệu.
- Trên bộ 12 câu dùng để chọn phiên bản: đúng ý 9/11, dẫn đúng 8/11, nhưng 0/1 từ chối: model vẫn trả lời câu hỏi nấu ăn. Đừng dựa vào model để chặn câu hỏi ngoài phạm vi.
- Truy hồi điều luật: đúng ở vị trí đầu 16/22, trong 5 kết quả đầu 20/22.

## Cập nhật pháp luật

Dữ liệu luật nằm ngoài model, nên cập nhật luật không cần huấn luyện lại:

1. `data/updates.json`: ghi chú văn bản mới sửa đổi, bãi bỏ; hiện 🔔 cạnh căn cứ liên quan. Kiểm tra lần cuối 29/12/2026.
2. `scripts/build_corpus.py` và `scripts/add_missing.py`: dựng lại kho điều luật từ nguồn, rồi chạy `build-index`.

Hai thay đổi đáng chú ý, ghi theo bài báo chứ chưa đối chiếu bản chính thức:

- [Luật 27/2026/QH16](https://luatvietan.vn/luat-so-27-2026-qh16-sua-doi.html) bỏ trần phạt 8% của Luật Thương mại từ **01/01/2028**, hợp đồng ký trước đó vẫn theo quy định cũ.
- [Luật 52/2026/QH16](https://lsvn.vn/nang-so-ngay-nghi-huong-nguyen-luong-cua-nguoi-lao-dong-len-13-ngay-nam-a182947.html) thêm hai ngày nghỉ lễ 27/7 và 24/11, hiệu lực **01/3/2027**.

## Giới hạn

- Chưa có toàn văn các luật thông qua tháng 11/2026; mới có ghi chú cho một số luật trong đó. Điều 244 Luật Đất đai 2024 bị thiếu ở nguồn.
- Trạng thái hiệu lực lấy theo nguồn dữ liệu, có thể chậm hơn thực tế. Không bao gồm án lệ, bản án, công văn hướng dẫn.
- Không dùng để tự động quyết định quyền lợi của cá nhân, hay thay luật sư trong tranh chấp và tố tụng.

## Tự dựng lại

```bash
pip install -r requirements-train.txt
```
```bash
python scripts/train_lora.py --base Qwen/Qwen3-1.7B --lr 1.5e-4 --out adapter-moi
```
```bash
LLAMA_CPP=~/llama.cpp scripts/export_gguf.sh Qwen/Qwen3-1.7B adapter-moi /tmp/export
```

Bản phát hành dùng 60% cường độ LoRA (`lora_alpha` 19,2 thay vì 32 trong `adapter_config.json`), chọn trên `eval/qa_dev.jsonl`. Adapter nằm ở `models/adapter`.

`data/sft.jsonl` có 444 mẫu: trích dẫn điều luật, soạn thảo, tình huống, từ chối khi thiếu căn cứ, rà soát, văn bản HiTechCloud. Huấn luyện trên 4 nhân CPU mất khoảng 33 phút với hơn 4 GB RAM.

Kiểm thử và đo:

```bash
python -m pytest -q tests && python eval/retrieval.py
```
```bash
HTC_LEGAL_LLM_URL=http://127.0.0.1:8080 python eval/answers.py
```

## Nguồn và giấy phép

Mã nguồn và trọng số: Apache 2.0. Nguồn dữ liệu, model nền và phần không thuộc Apache 2.0: xem [NOTICE](NOTICE).
