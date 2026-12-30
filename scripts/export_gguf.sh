#!/usr/bin/env bash
# Gộp LoRA vào model nền, đổi sang GGUF và lượng tử hoá Q4_K_M. Tệp trên 1,9 GB được cắt phần (GitHub giới hạn 2 GB mỗi tệp).
#   scripts/export_gguf.sh <llama.cpp từ get_llama_cpp.sh> <model nền> <adapter hoặc -> <thư mục ra> <tên, ví dụ hitechcloud-legal-4b>
set -euo pipefail
L=$1 BASE=$2 ADAPTER=$3 OUT=$4 NAME=$5 T="$4/tmp-$5"
mkdir -p "$T"
if [ "$ADAPTER" != "-" ]; then
python3 - "$BASE" "$ADAPTER" "$T/merged" <<'PY'
import sys, torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer
m = AutoModelForCausalLM.from_pretrained(sys.argv[1], dtype=torch.bfloat16)
m = PeftModel.from_pretrained(m, sys.argv[2]).merge_and_unload()
m.save_pretrained(sys.argv[3]); AutoTokenizer.from_pretrained(sys.argv[1]).save_pretrained(sys.argv[3])
PY
[ "${XOA_NEN:-}" = 1 ] && rm -rf "$BASE"  # máy CI ít ổ đĩa
BASE="$T/merged"
fi
python3 "$L/src/vendor/llama.cpp/convert_hf_to_gguf.py" "$BASE" --outfile "$T/f16.gguf" --outtype f16 --model-name "$NAME" >"$T/convert.log" 2>&1 || { tail -20 "$T/convert.log"; exit 1; }
rm -rf "$T/merged"
"$L/bin/llama-quantize" "$T/f16.gguf" "$OUT/$NAME-Q4_K_M.gguf" Q4_K_M "$(nproc)" >"$T/quant.log" 2>&1
rm -rf "$T"
if [ "$(stat -c %s "$OUT/$NAME-Q4_K_M.gguf")" -gt 1900000000 ]; then
  "$L/bin/llama-gguf-split" --split-max-size 1900M "$OUT/$NAME-Q4_K_M.gguf" "$OUT/$NAME-Q4_K_M" >/dev/null
  rm "$OUT/$NAME-Q4_K_M.gguf"
fi
ls -la "$OUT" | grep "$NAME"
