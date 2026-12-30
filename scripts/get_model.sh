#!/usr/bin/env bash
# Tải model GGUF từ GitHub Releases (có kiểm SHA256) và cài thư viện chạy CPU.
#   scripts/get_model.sh [1.7b|4b]
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/get_model.py "${1:-1.7b}"
python3 -m pip install -r requirements.txt
