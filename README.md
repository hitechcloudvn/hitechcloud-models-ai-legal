<p align="center"><img src="docs/presentation/images/banner-en.png" alt="HiTechCloud Legal: A Vietnamese assistant for law, contracts and clauses that runs on a CPU and quotes its sources"></p>

# HiTechCloud Legal

**English** · [Tiếng Việt](README.vi.md)

This project answers questions about Vietnamese law, reviews contracts and offers clause templates, entirely on a CPU. It first searches a local library of legal documents, then a small model writes an answer based only on what was found and numbers each source. Law data sits outside the model, so an update to the law needs no retraining. Nothing is sent outside your machine.

**Showcase**: [features, flow, components](docs/presentation/SHOWCASE.md) · **Overview deck**: [PowerPoint](docs/presentation/hitechcloud-models-ai-legal-en.pptx), [PDF](docs/presentation/hitechcloud-models-ai-legal-en.pdf)

<p align="center"><img src="docs/presentation/images/features-en.png" alt="What it can do: Ask; Search; Draft; Review; Validity by date; Your own files"></p>

<p align="center">
<img src="docs/hinh/showcase-tra-cuu.png" width="32%" alt="Search results with the status of each article">
<img src="docs/hinh/showcase-ra-soat.png" width="32%" alt="Contract review by fixed rules">
<img src="docs/hinh/showcase-soan-thao.png" width="32%" alt="A clause template with its legal basis">
<img src="docs/hinh/cach-hoat-dong.png" width="32%" alt="How the pieces fit together">
<img src="docs/hinh/du-lieu.png" width="32%" alt="What the data set contains">
</p>

## How it works

<p align="center"><img src="docs/presentation/images/flow-en.png" alt="Question → Search → Answer → Check → Reader verifies"></p>

## At a glance

| | |
|---|---|
| Model | `hitechcloud-legal-1.7b` (GGUF 1.1 GB, about 3 GB of RAM) and `hitechcloud-legal-4b` (GGUF 2.5 GB, about 6 GB of RAM), fine-tuned from Qwen3. To use 4B, run `scripts/get_model.sh 4b`. Also on Hugging Face: [1.7B](https://huggingface.co/hitechcloud/HiTechCloud-Legal-1.7B-GGUF), [4B](https://huggingface.co/hitechcloud/HiTechCloud-Legal-4B-GGUF) |
| Legal library | 23,859 central documents in use (303,522 items); optional 37,777 local documents and 17,251 expired documents |
| Other government data | 4,075 administrative procedures, 127 statistical tables, 17,090 answers from ministries and agencies |
| Questions and answers | 76,049 verified pairs of question and article |
| Clause templates | 34 clauses, each with its legal basis and notes |

> Results are for reference only and do not replace a lawyer's opinion. A small model can be wrong. Always open the cited article and check that it is in force before you use it.

## Install

You need Python 3.10 or later and about 8 GB of free disk. The model uses about 3 GB of RAM.

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
```
```bash
cd hitechcloud-models-ai-legal && scripts/get_model.sh 1.7b
```
```bash
python -m hitechcloud_legal build-index
```

`build-index` runs once and takes 3 to 6 minutes. Add `--them dia-phuong het-hieu-luc co-quan` to include local documents, expired documents and guidance from government agencies. `search`, `draft` and `review` do not need a model.

## Usage

Questions and answers are in Vietnamese.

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

- `ask` finds the related articles, and the model answers from them with source numbers such as `[1]`. The program warns you when a citation does not exist or a figure is not in the sources.
- `draft` returns a ready-made clause by default. Run it without arguments to see the list. Add `--model` to let the model write one, which needs closer review.
- `review` checks a contract with fixed rules (penalty above the cap, interest, missing clauses, unclear arbitration or court) and does not depend on the model.

### API

```bash
python -m hitechcloud_legal serve --port 8090
```
```bash
curl -s localhost:8090/ask -d '{"text":"Thời hiệu khởi kiện tranh chấp hợp đồng là bao lâu?"}'
```

The endpoints are `/ask`, `/search`, `/draft`, `/review` and `/health`. To open it beyond localhost you must set `HTC_LEGAL_API_KEY` and send `Authorization: Bearer ...`; put it behind a TLS proxy. Questions are not logged.

If you already run `llama-server`, set `HTC_LEGAL_LLM_URL=http://127.0.0.1:8080` and skip `llama-cpp-python`. The GGUF models also work in Ollama or LM Studio, but without the search and citation checks the answers are wrong far more often. Details: [model card](models/README.md).

### Internal documents

```bash
python -m hitechcloud_legal ingest /path/to/documents
```

This reads `.docx`, `.txt` and `.md`, masks emails, phone numbers, identity card numbers, tax codes and bank accounts, and stores the result in `private/internal.db` **on your machine**. Git ignores `private/`. Masking works by pattern and does not catch everything, names in particular, so review the index before you share it.

This repository is public and contains no internal documents.

## Measured quality

Measured on 89 questions (81 on law, 8 out of scope) with the v2.0.0 library. GitHub scored the exact model files that were released:

| Model | Right answer | Right article cited | Out-of-scope questions refused | Answers with unsupported figures |
|---|---|---|---|---|
| **1.7B** (v2.0.0) | 68/81 (84%) | 62/81 (77%) | 5/8 | 1 |
| **4B** (v2.0.1) | 68/81 (84%) | 65/81 (80%) | 6/8 | 1 |

**The two are close.** 4B cites the right article in 3 more questions, but it is about half as fast and needs twice the RAM. Choose 1.7B for a small machine. The 1.7B model keeps the fine-tuning of v1.0.0, because every newly trained 1.7B version scored lower. Its main weakness is that it usually tries to answer questions that are not about law.

Scores shift by two or three questions between computers: the 1.7B model built and scored on our development machine got 70/81, 62/81 and 4/8.

For retrieval alone, the right article came first in 55 of 81 questions and within the top five in 72 of 81 (`eval/retrieval.py`). Scoring method, wrong answers and rejected versions: [evaluation](docs/danh-gia.md) (in Vietnamese).

## Keeping up with the law

Law data sits outside the model, so an update to the law needs no retraining. The library covers the Official Gazette up to 30 December 2026, including all 62 laws and codes numbered 01 to 62/2026/QH16.

The wording of 888 documents was merged from consolidated texts in the Gazette: 9,469 articles updated and 418 added. These articles name the consolidated document in the field `hop_nhat`. Where a consolidated text did not match the original (52 cases), the original was kept.

Validity is computed for **the day you ask**. A law that is not yet in force shows its start date and ranks after the law that applies today, unless the question mentions the new rules. Set `HTC_LEGAL_TODAY=2027-07-01` to look ahead.

Two changes worth knowing:

- [Law 27/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-27-2026-qh16-472123.htm) removes the 8% penalty cap of the Commercial Law from **1 January 2028** (Article 1 clause 11, Article 5 clause 2). Contracts signed earlier stay under the old rule unless the parties agree otherwise (Article 6 clause 1).
- [Law 52/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-52-2026-qh16-472146.htm) adds two public holidays, 27 July and 24 November, from **1 March 2027** (Article 1 clause 8).

`find_replaced.py` and `find_amended.py` read the final clauses of new documents and produce `data/updates-cong-bao.json` (441 replaced documents, 3,455 articles amended or repealed that the library has not merged). Handwritten notes are in `data/updates.json`. These notes appear as a bell mark next to the source.

## Data sets

| Set | Content | Items | File |
|---|---|---|---|
| GOV-LAW | Legal documents split by article | 775,848 | `data/corpus`, `data/mo-rong` |
| GOV-FIN, ADMIN, ENV, EDU, HEALTH, GEO | Field labels inside GOV-LAW (field `bo`); GEO includes resolutions on administrative units | see [thong-ke.json](data/thong-ke.json) | as above |
| GOV-PROC | Administrative procedures: steps, papers, time, fees | 21,793 | `data/gov/gov-proc.jsonl.xz` |
| GOV-STAT | Tables from the statistics office (population, labour, business, industry) | 572 | `data/gov/gov-stat.jsonl.xz` |
| GOV-ADMIN | Procedures and guidance on government portals | 180 | `data/gov/gov-admin.jsonl.xz` |
| GOV-QA | Questions with the number of the article that answers them | 76,049 | `data/gov/gov-qa.jsonl.xz` |
| GOV-QA-CP | Citizens' questions answered by ministries on the government portal | 17,090 | `data/gov/gov-qa-cp.jsonl.xz` |
| SFT | Training samples built from the sets above | 6,165 | `data/sft.jsonl.xz` |

[data/manifest.json](data/manifest.json) records the source, licence, latest date, item count and SHA256 of each file. Sources that could not be collected, and the order of the collection scripts, are described in [docs/du-lieu.md](docs/du-lieu.md) and in the Vietnamese README. Blocks set by websites were not bypassed.

## Limits

- The model can answer wrongly or cite the wrong article, and it usually answers questions outside the law instead of refusing.
- The library has no annexes or forms. About 320 documents in the Gazette index have no PDF, and some others are scans or are not divided into articles, so they are missing.
- Amendment notes and merged texts are produced by a program and may miss or confuse something. When an article carries a bell mark, open the amending law and read it.
- Administrative procedures come from a copy dated 23 June 2026; fees and time limits may have changed. The statistical tables carry no units.
- Answers from ministries apply to one situation at one time and are not used in search by default.
- Validity follows the data source and may lag behind. Case law, judgments and official guidance letters are not included.
- Do not use it to decide a person's rights automatically or to replace a lawyer in disputes and court cases.

## Training and automatic release

GitHub Actions tests every change, publishes a release when `VERSION` or an adapter changes, and continues training when the training data changes. A newly trained model is released **only when it scores higher than the current one and is not worse than v1.0.0**. GitHub's free machines have no GPU, so each run learns only a small part of the data. The 8B and 14B configurations are ready but **need a GPU machine** and have not been trained. Commands and variables are in [docs/huan-luyen.md](docs/huan-luyen.md).

## Documentation

These documents are in Vietnamese: [usage](docs/su-dung.md), [data](docs/du-lieu.md), [training](docs/huan-luyen.md), [evaluation](docs/danh-gia.md), [showcase](docs/showcase.md), [v2.0.0 release notes](docs/phat-hanh-v2.0.0.md). There is also a longer deck with data and score charts: [PowerPoint](docs/HiTechCloud-Legal-gioi-thieu.pptx), [PDF](docs/HiTechCloud-Legal-gioi-thieu.pdf).

## Sources and licence

From v2.0.0, HiTechCloud's source code, clause library, self-written training data and LoRA weights are under the [MIT + No Claude License (MITNC-1.0)](LICENSE): free to use, also commercially, except by Anthropic, PBC and its affiliates. Anyone who shares the work again must include the full licence. The source is public, but this is not an open source licence by the OSI definition.

The Qwen3 base models stay under [Apache 2.0](LICENSES/Apache-2.0.txt). Legal texts and third-party data keep their own licences, see [NOTICE](NOTICE). Releases v1.0.0 and v1.1.0 remain under Apache 2.0.

## Project documents

[License](LICENSE) · [Notices](NOTICE) · [Security policy](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Support](SUPPORT.md)
