#!/usr/bin/env bash
# Tải model GGUF (Git LFS) và cài thư viện chạy CPU.
set -euo pipefail
cd "$(dirname "$0")/.."
git lfs install --local
git lfs pull --include "models/*.gguf"
(cd models && sha256sum -c SHA256SUMS)
python3 -m pip install -r requirements.txt
