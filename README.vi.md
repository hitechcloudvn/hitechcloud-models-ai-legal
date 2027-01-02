<p align="center"><img src="docs/presentation/images/banner-vi.png" alt="HiTechCloud Legal: Trợ lý tiếng Việt về pháp luật, hợp đồng và điều khoản, chạy trên CPU, trả lời kèm căn cứ"></p>

# HiTechCloud Legal

[English](README.md) · **Tiếng Việt**

Dự án này trả lời câu hỏi về pháp luật Việt Nam, rà hợp đồng và cung cấp điều khoản mẫu, chạy hoàn toàn trên CPU. Chương trình tìm trong kho văn bản đặt trên máy trước, sau đó mô hình nhỏ viết câu trả lời chỉ dựa trên phần tìm được và đánh số từng căn cứ. Dữ liệu luật nằm ngoài mô hình nên luật đổi không cần huấn luyện lại. Không có dữ liệu nào gửi ra khỏi máy.

**Showcase**: [tính năng, luồng xử lý, thành phần](docs/presentation/SHOWCASE.vi.md) · **Bài giới thiệu**: [PowerPoint](docs/presentation/hitechcloud-models-ai-legal-vi.pptx), [PDF](docs/presentation/hitechcloud-models-ai-legal-vi.pdf)

<p align="center"><img src="docs/presentation/images/features-vi.png" alt="Làm được những gì: Hỏi đáp; Tra cứu; Soạn thảo; Rà soát; Hiệu lực theo ngày; Tài liệu nội bộ"></p>

<p align="center">
<img src="docs/hinh/showcase-tra-cuu.png" width="32%" alt="Kết quả tra cứu kèm tình trạng hiệu lực">
<img src="docs/hinh/showcase-ra-soat.png" width="32%" alt="Rà soát hợp đồng bằng quy tắc cố định">
<img src="docs/hinh/showcase-soan-thao.png" width="32%" alt="Điều khoản mẫu kèm căn cứ">
<img src="docs/hinh/cach-hoat-dong.png" width="32%" alt="Cách các phần phối hợp">
<img src="docs/hinh/du-lieu.png" width="32%" alt="Bộ dữ liệu gồm những gì">
</p>

## Cách hoạt động

<p align="center"><img src="docs/presentation/images/flow-vi.png" alt="Câu hỏi → Tra cứu → Trả lời → Kiểm tra → Người đọc xác minh"></p>

## Tóm tắt

| | |
|---|---|
| Model | `hitechcloud-legal-1.7b` (GGUF 1,1 GB, RAM khoảng 3 GB) và `hitechcloud-legal-4b` (GGUF 2,5 GB, RAM khoảng 6 GB), tinh chỉnh từ Qwen3. Muốn dùng 4B thì chạy `scripts/get_model.sh 4b`. Có cả trên Hugging Face: [1.7B](https://huggingface.co/hitechcloud/HiTechCloud-Legal-1.7B-GGUF), [4B](https://huggingface.co/hitechcloud/HiTechCloud-Legal-4B-GGUF) |
| Kho luật | 23.859 văn bản trung ương đang dùng (303.522 mục); tuỳ chọn thêm 37.777 văn bản địa phương và 17.251 văn bản đã hết hiệu lực |
| Dữ liệu nhà nước khác | 4.075 thủ tục hành chính, 127 bảng số liệu thống kê, 17.090 câu trả lời của bộ, ngành |
| Hỏi đáp | 76.049 cặp câu hỏi, điều luật đã kiểm chứng |
| Điều khoản mẫu | 34 điều khoản, mỗi điều kèm căn cứ và lưu ý |

> Kết quả chỉ để tham khảo, không thay thế ý kiến luật sư. Model nhỏ có thể sai; luôn mở điều luật được dẫn và kiểm tra hiệu lực trước khi dùng.

## Cài đặt

Cần Python 3.10+ và khoảng 8 GB đĩa trống. Model dùng khoảng 3 GB RAM.

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
```
```bash
cd hitechcloud-models-ai-legal && scripts/get_model.sh 1.7b
```
```bash
python -m hitechcloud_legal build-index
```

`build-index` chạy một lần, mất 3–6 phút. Thêm `--them dia-phuong het-hieu-luc co-quan` để tra cả văn bản địa phương, văn bản đã hết hiệu lực và tài liệu hướng dẫn của cơ quan nhà nước. `search`, `draft` và `review` không cần model.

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

Đo trên 89 câu hỏi (81 câu pháp luật, 8 câu ngoài phạm vi) với kho dữ liệu v2.0.0. GitHub chấm trên đúng tệp model đã phát hành:

| Model | Đúng ý | Dẫn đúng điều luật | Từ chối đúng câu ngoài phạm vi | Câu có số liệu lạ |
|---|---|---|---|---|
| **1.7B** (v2.0.0) | 68/81 (84%) | 62/81 (77%) | 5/8 | 1 |
| **4B** (v2.0.1) | 68/81 (84%) | 65/81 (80%) | 6/8 | 1 |

**Hai model gần ngang nhau.** Bản 4B dẫn đúng điều luật nhiều hơn 3 câu, nhưng chậm gấp đôi và cần gấp đôi RAM. Máy yếu thì chọn 1.7B. Bản 1.7B dùng nguyên phần học thêm của v1.0.0, vì các bản 1.7B học trên dữ liệu mới đều chấm kém hơn. Điểm yếu lớn nhất: model thường vẫn cố trả lời câu hỏi ngoài pháp luật.

Điểm lệch hai, ba câu giữa các máy: bản 1.7B đóng gói và chấm trên máy phát triển được 70/81, 62/81 và 4/8.

Riêng phần tra cứu: đúng ở vị trí đầu 55/81 câu, trong 5 kết quả đầu 72/81 câu (`eval/retrieval.py`). Cách chấm, các câu sai và các bản bị loại: [đánh giá](docs/danh-gia.md).

## Cập nhật pháp luật

Dữ liệu luật nằm ngoài model, nên cập nhật luật không cần huấn luyện lại. Kho lấy đến hết danh mục Công báo ngày 30/12/2026, gồm cả 62 luật, bộ luật mang số từ 01 đến 62/2026/QH16.

888 văn bản đã được ghép lời văn từ văn bản hợp nhất trên Công báo: 9.469 Điều cập nhật nội dung, 418 Điều bổ sung mới. Những Điều này ghi rõ số văn bản hợp nhất trong trường `hop_nhat`. Văn bản hợp nhất không khớp văn bản gốc (52 trường hợp) thì giữ nguyên bản gốc.

Tình trạng tính theo **ngày bạn hỏi**: luật chưa có hiệu lực được ghi rõ ngày áp dụng và xếp sau luật đang áp dụng, trừ khi câu hỏi nhắc tới quy định mới. Đến ngày có hiệu lực, thứ tự tự đổi. Đặt `HTC_LEGAL_TODAY=2027-07-01` để xem trước.

Hai thay đổi đáng chú ý:

- [Luật 27/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-27-2026-qh16-472123.htm) bỏ trần phạt 8% của Luật Thương mại từ **01/01/2028** (khoản 11 Điều 1, khoản 2 Điều 5); hợp đồng ký trước đó vẫn theo quy định cũ, trừ khi các bên thỏa thuận khác (khoản 1 Điều 6).
- [Luật 52/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-52-2026-qh16-472146.htm) thêm hai ngày nghỉ lễ 27/7 và 24/11, hiệu lực **01/3/2027** (khoản 8 Điều 1).

`find_replaced.py` và `find_amended.py` đọc điều khoản thi hành để tạo `data/updates-cong-bao.json` (441 văn bản bị thay thế, 3.455 điều bị sửa hoặc bãi bỏ mà kho chưa ghép); ghi chú viết tay nằm ở `data/updates.json`. Các ghi chú này hiện biểu tượng chuông cạnh căn cứ.

## Bộ dữ liệu

| Bộ | Nội dung | Số mục | Tệp |
|---|---|---|---|
| GOV-LAW | văn bản quy phạm pháp luật tách theo Điều | 775.848 | `data/corpus`, `data/mo-rong` |
| GOV-FIN, ADMIN, ENV, EDU, HEALTH, GEO | nhãn lĩnh vực trong GOV-LAW (trường `bo`); GEO gồm nghị quyết sắp xếp đơn vị hành chính | xem [thong-ke.json](data/thong-ke.json) | như trên |
| GOV-PROC | thủ tục hành chính: trình tự, hồ sơ, thời hạn, phí | 21.793 | `data/gov/gov-proc.jsonl.xz` |
| GOV-STAT | bảng số liệu Cục Thống kê (dân số, lao động, doanh nghiệp, công nghiệp) | 572 | `data/gov/gov-stat.jsonl.xz` |
| GOV-ADMIN | quy trình, hướng dẫn trên cổng của cơ quan nhà nước | 180 | `data/gov/gov-admin.jsonl.xz` |
| GOV-QA | câu hỏi kèm số hiệu Điều trả lời | 76.049 | `data/gov/gov-qa.jsonl.xz` |
| GOV-QA-CP | hỏi đáp của người dân với bộ, ngành trên Cổng Chính phủ | 17.090 | `data/gov/gov-qa-cp.jsonl.xz` |
| SFT | mẫu huấn luyện dựng từ các bộ trên | 6.165 | `data/sft.jsonl.xz` |

[data/manifest.json](data/manifest.json) ghi nguồn, giấy phép, ngày mới nhất, số mục và SHA256 của từng tệp. [danh-muc-cong-gov-vn.json](data/gov/danh-muc-cong-gov-vn.json) liệt kê 1.175 tên miền `.gov.vn` đã thấy và tình trạng của từng cổng.

Nguồn chưa lấy được: `vbpl.vn` và `dichvucong.gov.vn` không cho máy thu thập kết nối trực tiếp (dùng bản sao CC BY 4.0), 95 cổng khác không phản hồi hoặc từ chối máy tự động, trong đó có cổng của các bộ Giáo dục, Y tế, Nội vụ và Bảo hiểm xã hội. Chúng tôi không vượt chặn. Hầu hết tên miền còn lại mới chỉ thấy qua liên kết, chưa thu thập.

Thu thập và dựng lại, theo thứ tự (mỗi script có hướng dẫn ở đầu tệp):

| Bước | Script |
|---|---|
| Thu thập | `fetch_congbao.py`, `fetch_gov.py`, `fetch_thong_ke.py` |
| Làm sạch, tách Điều | `build_corpus.py`, `add_congbao.py`, `build_gov.py`, `build_qa.py` |
| Gộp, ghép văn bản hợp nhất, gắn nhãn | `merge_corpus.py`, `find_replaced.py`, `find_amended.py` |
| Dựng mẫu huấn luyện và đề chấm | `build_sft.py`, `build_eval.py` |
| Ghi nguồn gốc, kiểm tra | `build_manifest.py`, `check_data.py` |

## Giới hạn

- Model có thể trả lời sai, dẫn nhầm điều luật, và thường vẫn trả lời câu hỏi ngoài pháp luật thay vì từ chối.
- Kho không có phụ lục, biểu mẫu kèm theo văn bản. Khoảng 320 văn bản trong danh mục Công báo không có tệp PDF, một số khác là ảnh quét hoặc không chia theo Điều nên chưa có trong kho.
- Ghi chú sửa đổi, thay thế và việc ghép văn bản hợp nhất do chương trình tự làm, có thể sót hoặc nhầm. Khi một Điều có biểu tượng chuông, hãy mở luật sửa đổi để đọc.
- Thủ tục hành chính lấy từ bản sao ngày 23/6/2026; phí và thời hạn có thể đã đổi. Bảng số liệu của Cục Thống kê không kèm đơn vị tính.
- Trả lời của bộ, ngành áp dụng cho từng tình huống, tại thời điểm trả lời; mặc định không đưa vào tra cứu.
- Trạng thái hiệu lực lấy theo nguồn dữ liệu, có thể chậm hơn thực tế. Không bao gồm án lệ, bản án, công văn hướng dẫn.
- Không dùng để tự động quyết định quyền lợi của cá nhân, hay thay luật sư trong tranh chấp và tố tụng.

## Huấn luyện và phát hành tự động

GitHub Actions làm ba việc:

| Workflow | Khi nào chạy | Làm gì |
|---|---|---|
| Kiểm thử | mỗi pull request, mỗi lần đẩy lên `main` | kiểm dữ liệu, chạy test, đo tra cứu |
| Phát hành | `VERSION` hoặc `models/adapter-*` trên `main` đổi, và phiên bản đó chưa phát hành | gộp adapter trong `models/`, nén GGUF, chấm điểm, tạo bản phát hành |
| Huấn luyện | `data/sft.jsonl.xz` hoặc `configs/models.json` trên `main` đổi, hoặc bấm chạy tay | học tiếp từ bản mới nhất, chấm điểm, **chỉ phát hành khi điểm cao hơn bản đang có và không kém v1.0.0** |

Máy miễn phí của GitHub không có GPU, nên mỗi lần chỉ học thêm được một phần nhỏ dữ liệu (150.000 token với bản 1.7B, 120.000 token với bản 4B). Bản 8B và 14B đã cấu hình sẵn nhưng **cần máy có GPU**: gắn self-hosted runner rồi đặt biến `GPU_RUNNER` bằng nhãn của máy đó trong Settings → Variables. Chưa có máy này thì hai bản đó chưa được huấn luyện.

Đưa cả lên Hugging Face: đặt secret `HF_TOKEN` và biến `HF_REPO`.

Chạy trên máy riêng:

```bash
pip install -r requirements-train.txt && hf download Qwen/Qwen3-4B --local-dir nen-4b
```
```bash
python scripts/train_lora.py --base nen-4b --init models/adapter-4b --out adapter-moi --first-layer 18 --batch-tokens 1200 --tokens 200000
```
```bash
scripts/get_llama_cpp.sh "$PWD/llama" && mkdir -p ra && scripts/export_gguf.sh "$PWD/llama" nen-4b adapter-moi ra hitechcloud-legal-4b
```

Kiểm thử và đo:

```bash
python scripts/check_data.py && python -m pytest -q tests && python eval/retrieval.py
```
```bash
HTC_LEGAL_LLM_URL=http://127.0.0.1:8080 python eval/answers.py ket-qua.json
```

## Tài liệu

[Sử dụng](docs/su-dung.md), [dữ liệu](docs/du-lieu.md), [huấn luyện](docs/huan-luyen.md), [đánh giá](docs/danh-gia.md), [showcase](docs/showcase.md), [ghi chú v2.0.0](docs/phat-hanh-v2.0.0.md). Bài giới thiệu dài hơn, có biểu đồ dữ liệu và điểm: [PowerPoint](docs/HiTechCloud-Legal-gioi-thieu.pptx), [PDF](docs/HiTechCloud-Legal-gioi-thieu.pdf).

## Nguồn và giấy phép

Từ v2.0.0, mã nguồn, thư viện điều khoản, dữ liệu huấn luyện tự viết và trọng số LoRA của HiTechCloud theo [MIT + No Claude License (MITNC-1.0)](LICENSE): dùng tự do kể cả thương mại, trừ Anthropic, PBC và công ty liên kết. Khi chia sẻ lại phải kèm nguyên giấy phép này. Đây là giấy phép công khai mã nguồn, không phải giấy phép mã nguồn mở theo định nghĩa OSI.

Model nền Qwen3 vẫn theo [Apache 2.0](LICENSES/Apache-2.0.txt). Văn bản pháp luật và dữ liệu của bên thứ ba giữ giấy phép riêng, xem [NOTICE](NOTICE). Các bản v1.0.0 và v1.1.0 đã phát hành vẫn theo Apache 2.0.

## Tài liệu dự án

[Giấy phép](LICENSE) · [Thông báo pháp lý](NOTICE) · [Chính sách bảo mật](SECURITY.md) · [Đóng góp](CONTRIBUTING.md) · [Quy tắc ứng xử](CODE_OF_CONDUCT.md) · [Hỗ trợ](SUPPORT.md)
