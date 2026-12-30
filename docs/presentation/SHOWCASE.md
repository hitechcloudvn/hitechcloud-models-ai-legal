<p align="center"><img src="images/banner-en.png" alt="HiTechCloud Legal"></p>

# HiTechCloud Legal: showcase

**English** · [Tiếng Việt](SHOWCASE.vi.md) · [Back to README](../../README.md)

A Vietnamese assistant for law, contracts and clauses that runs on a CPU and quotes its sources.

Download: [PowerPoint](hitechcloud-models-ai-legal-en.pptx) · [PDF](hitechcloud-models-ai-legal-en.pdf)

## Why search first and answer second

| Before | With this project |
| --- | --- |
| Laws change more often than models can be trained | Law text is stored outside the model and updated on its own |
| A model alone can invent an article number | The program warns when a citation does not exist or a figure is not in the source |
| Contracts are confidential | Search, review and answers run on your own computer without a GPU |

## What it can do

<img src="images/features-en.png" alt="Ask; Search; Draft; Review; Validity by date; Your own files">

## Screenshots

**Search results with the status of each article**

<img src="../../docs/hinh/showcase-tra-cuu.png" alt="Search results with the status of each article">

**Contract review by fixed rules**

<img src="../../docs/hinh/showcase-ra-soat.png" alt="Contract review by fixed rules">

**A clause template with its legal basis**

<img src="../../docs/hinh/showcase-soan-thao.png" alt="A clause template with its legal basis">

**How the pieces fit together**

<img src="../../docs/hinh/cach-hoat-dong.png" alt="How the pieces fit together">

**What the data set contains**

<img src="../../docs/hinh/du-lieu.png" alt="What the data set contains">

## How a question is answered

<img src="images/flow-en.png" alt="Question → Search → Answer → Check → Reader verifies">

## What is in the repository

| Part | What it does |
| --- | --- |
| hitechcloud_legal | The program: ask, search, draft, review, ingest and serve |
| data | Legal corpus, procedures, statistics, questions and answers, with a manifest of sources |
| models | Model card and adapters for the 1.7B and 4B models, tuned from Qwen3 |
| eval | Retrieval and answer scoring |
| scripts | Collecting, cleaning, training and exporting |
| docs | Usage, data, training and showcase, in Vietnamese |

## Install on one computer

1. Check that you have Python 3.10 or later and about 8 GB of free disk
2. Choose 1.7b on machines with less than 8 GB of RAM, otherwise 4b
3. Build the index once, which takes 3 to 6 minutes
4. Ask a question and open the article it cites

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone \
  https://github.com/hitechcloudvn/hitechcloud-models-ai-legal
cd hitechcloud-models-ai-legal && scripts/get_model.sh 4b
python -m hitechcloud_legal build-index

python -m hitechcloud_legal ask "Lương làm đêm tính ra sao?"
# search and review work without the model
python -m hitechcloud_legal search "chấm dứt hợp đồng"
python -m hitechcloud_legal review hop-dong.docx
```

## Read before relying on it

- **Not a lawyer.** Results are for reference. Do not use them to decide someone's rights or to replace a lawyer in a dispute.
- **Search misses some answers.** The right article came first in 55 of 81 test questions and in the top five in 72 of 81.
- **Answer quality of v2.0.0 not published.** The scores of the new version are still being measured. The v1.0.0 results are in eval/.
- **Gaps in the library.** No annexes, forms, case law, judgments or official guidance letters. Amendment notes may miss something.

## Deck preview

[<img src="images/deck-en.png" alt="Deck preview">](hitechcloud-models-ai-legal-en.pdf)
