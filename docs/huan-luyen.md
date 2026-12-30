# Huấn luyện và phát hành tự động

![Các bước từ dữ liệu tới bản phát hành](hinh/tu-dong-phat-hanh.png)

GitHub Actions làm ba việc:

| Workflow | Khi nào chạy | Làm gì |
|---|---|---|
| Kiểm thử | mỗi pull request, mỗi lần đẩy lên `main` | kiểm dữ liệu, chạy test, đo tra cứu |
| Phát hành | `VERSION` hoặc `models/adapter-*` trên `main` đổi | gộp adapter vừa đổi, nén GGUF, chấm điểm, tạo bản phát hành; phiên bản đã có thì tăng số cuối |
| Huấn luyện | `data/sft.jsonl.xz` hoặc `configs/models.json` trên `main` đổi, hoặc bấm chạy tay | học tiếp từ bản mới nhất, chấm điểm, **chỉ phát hành khi điểm cao hơn bản đang có** |

## Giới hạn của máy GitHub

Máy miễn phí của GitHub không có GPU, nên mỗi lần chỉ học thêm được một phần nhỏ dữ liệu (150.000 token với bản 1.7B, 120.000 token với bản 4B). Bản 8B và 14B đã cấu hình sẵn nhưng **cần máy có GPU**: gắn self-hosted runner rồi đặt biến `GPU_RUNNER` bằng nhãn của máy đó trong Settings → Variables. Chưa có máy này thì hai bản đó chưa được huấn luyện.

## Cổng chấm điểm

Model phải đạt **cả bốn** ngưỡng trên 89 câu hỏi mới được phát hành. Ngưỡng nằm trong [`configs/models.json`](../configs/models.json).

| Model | Đúng ý | Dẫn đúng điều luật | Từ chối đúng | Câu không có số liệu lạ |
|---|---|---|---|---|
| 1.7B | 60% | 70% | 50% | 93% |
| 4B, 8B, 14B | 65% | 75% | 50% | 93% |

**Model còn không được kém v1.0.0.** Điểm chung (hai phần đúng ý, một phần dẫn đúng điều luật) thấp hơn v1.0.0 quá 2 điểm phần trăm thì không phát hành, dù đạt mọi ngưỡng. Mốc này đo trên cùng kho dữ liệu, nằm ở [`eval/ket-qua-v1.0.0-kho-moi.json`](../eval/ket-qua-v1.0.0-kho-moi.json). Riêng adapter trùng SHA256 với v1.0.0 thì bỏ phép so này, vì cùng một model mà mỗi máy đã chấm lệch nhau vài câu; bốn ngưỡng vẫn áp dụng.

Hai ngưỡng cuối được thêm sau khi một bản thử đạt điểm trả lời nhưng tự chế ngày hiệu lực của luật. Model học tiếp trên GitHub còn phải hơn điểm của bản đang phát hành.

Mỗi model đi riêng: model nào đạt thì công bố ngay, model xong sau được thêm vào cùng bản phát hành.

## Hugging Face

Muốn đưa cả lên Hugging Face: đặt secret `HF_TOKEN` và biến `HF_REPO`.

## Huấn luyện trên máy riêng

```bash
pip install -r requirements-train.txt && hf download Qwen/Qwen3-4B --local-dir nen-4b
```
```bash
python scripts/train_lora.py --base nen-4b --init models/adapter-4b --out adapter-moi --first-layer 18 --batch-tokens 1200 --tokens 200000
```
```bash
scripts/get_llama_cpp.sh "$PWD/llama" && mkdir -p ra && scripts/export_gguf.sh "$PWD/llama" nen-4b adapter-moi ra hitechcloud-legal-4b
```

## Trộn adapter

Học thêm có thể làm model giỏi việc này mà kém việc khác. Trộn adapter mới với adapter cũ là cách thử giữ điểm mạnh của cả hai mà không phải học lại. Bản trộn vẫn phải qua cổng chấm; lần thử cho v2.0.0 đã không qua, xem [đánh giá](danh-gia.md).

```bash
python scripts/tron_lora.py adapter-tron models/adapter:0.5 adapter-moi:0.5
```

Chọn trọng số trên `eval/chon.jsonl`, không chọn trên đề chấm.

## Kiểm thử và đo

```bash
python scripts/check_data.py && python -m pytest -q tests && python eval/retrieval.py
```
```bash
HTC_LEGAL_LLM_URL=http://127.0.0.1:8080 python eval/answers.py ket-qua.json
```

## Tạo lại hình, PDF và PowerPoint

Hình và tài liệu giới thiệu lấy số từ kho và từ kết quả chạy thật trong `docs/nguon/ket-qua-that`, nên chạy lại là có bản mới. Cần Node.js cùng `playwright`, `pptxgenjs`, `react`, `react-dom`, `react-icons`, `sharp`.

```bash
node docs/nguon/tao-hinh.js && node docs/nguon/tao-pdf.js && node docs/nguon/tao-slide.js
```
