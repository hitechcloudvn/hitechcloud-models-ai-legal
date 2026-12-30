#!/usr/bin/env bash
# Lấy mã nguồn llama.cpp (gói nguồn llama_cpp_python trên PyPI, có kiểm SHA256) và biên dịch các công cụ cần cho việc đóng gói.
#   scripts/get_llama_cpp.sh <thư mục>   -> <thư mục>/src, <thư mục>/bin/{llama-quantize,llama-gguf-split,llama-server}
set -euo pipefail
D=$1 V=0.3.38
[ -x "$D/bin/llama-server" ] && exit 0
mkdir -p "$D/dl"
python3 - "$V" "$D/dl/src.tar.gz" <<'PY'
import hashlib, json, sys, urllib.request
SHA = "0570c9736b5e2a239b651da18687238eeba7fc2369dcdfd8cbb009dc1321e23f"
f = next(x for x in json.load(urllib.request.urlopen(f"https://pypi.org/pypi/llama-cpp-python/{sys.argv[1]}/json"))["urls"] if x["packagetype"] == "sdist")
b = urllib.request.urlopen(f["url"]).read()
assert hashlib.sha256(b).hexdigest() == SHA, "sai SHA256"
open(sys.argv[2], "wb").write(b)
PY
mkdir -p "$D/src" && tar xzf "$D/dl/src.tar.gz" -C "$D/src" --strip-components=1
cmake -S "$D/src/vendor/llama.cpp" -B "$D/build" -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DBUILD_SHARED_LIBS=OFF >/dev/null
cmake --build "$D/build" --target llama-quantize llama-gguf-split llama-server -j"$(nproc)" >"$D/build.log" 2>&1 || { tail -30 "$D/build.log"; exit 1; }
ln -sfn build/bin "$D/bin"
