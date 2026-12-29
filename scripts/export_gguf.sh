#!/usr/bin/env bash
# Gộp LoRA vào model nền, đổi sang GGUF và lượng tử hoá Q4_K_M.
#   LLAMA_CPP=~/llama.cpp scripts/export_gguf.sh <model nền> <adapter> <thư mục tạm>
set -euo pipefail
BASE=$1 ADAPTER=$2 TMP=$3 OUT="$(cd "$(dirname "$0")/.." && pwd)/models"
mkdir -p "$TMP/merged" "$OUT"
python3 - "$BASE" "$ADAPTER" "$TMP/merged" <<'PY'
import sys, torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer
m = AutoModelForCausalLM.from_pretrained(sys.argv[1], dtype=torch.bfloat16)
m = PeftModel.from_pretrained(m, sys.argv[2]).merge_and_unload()
m.save_pretrained(sys.argv[3]); AutoTokenizer.from_pretrained(sys.argv[1]).save_pretrained(sys.argv[3])
PY
python3 "$LLAMA_CPP/convert_hf_to_gguf.py" "$TMP/merged" --outfile "$TMP/f16.gguf" --outtype f16 --model-name "HiTechCloud Legal 1.7B"
"$LLAMA_CPP/build/bin/llama-quantize" "$TMP/f16.gguf" "$OUT/hitechcloud-legal-1.7b-Q4_K_M.gguf" Q4_K_M "$(nproc)"
(cd "$OUT" && sha256sum ./*.gguf > SHA256SUMS)
