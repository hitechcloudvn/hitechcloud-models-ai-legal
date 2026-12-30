"""Gọi model qua llama-server (HTTP) hoặc llama-cpp-python."""
import glob
import json
import os
import urllib.request

HERE = os.path.join(os.path.dirname(__file__), "..")


def model_path(want):
    """Đường dẫn GGUF; `want` là đường dẫn, tên cỡ ("4b") hoặc trống = model lớn nhất đã tải. Model cắt phần thì nạp phần đầu."""
    if want.endswith(".gguf"):
        return want
    for n in [want] if want else ["14b", "8b", "4b", "1.7b"]:
        f = sorted(glob.glob(os.path.join(HERE, "models", f"hitechcloud-legal-{n}-Q4_K_M*.gguf")))
        if f:
            return f[0]
    return os.path.join(HERE, "models", f"hitechcloud-legal-{want or '1.7b'}-Q4_K_M.gguf")


MODEL = model_path(os.environ.get("HTC_LEGAL_MODEL", ""))
URL = os.environ.get("HTC_LEGAL_LLM_URL", "")
_llm = None
OPT = {"temperature": 0.0, "repeat_penalty": 1.05}


def chat(messages, max_tokens=700, stream=None):
    """Trả về chuỗi; nếu có hàm `stream` thì gọi nó với từng mẩu chữ."""
    if URL:
        body = {"messages": messages, "max_tokens": max_tokens, "stream": bool(stream),
                "chat_template_kwargs": {"enable_thinking": False}, **OPT}
        req = urllib.request.Request(URL.rstrip("/") + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            if not stream:
                return json.load(r)["choices"][0]["message"]["content"].strip()
            out = []
            for ln in r:
                ln = ln.decode().strip()
                if ln.startswith("data: ") and ln != "data: [DONE]":
                    ch = json.loads(ln[6:])["choices"]
                    t = (ch[0]["delta"].get("content") if ch else "") or ""
                    out.append(t); stream(t)
            return "".join(out).strip()
    global _llm
    if _llm is None:
        if not os.path.exists(MODEL):
            raise SystemExit(f"Không thấy model {MODEL}. Chạy scripts/get_model.sh hoặc đặt HTC_LEGAL_MODEL / HTC_LEGAL_LLM_URL.")
        try:
            from llama_cpp import Llama
        except ImportError:
            raise SystemExit("Cần: pip install llama-cpp-python, hoặc chạy llama-server rồi đặt HTC_LEGAL_LLM_URL.")
        _llm = Llama(model_path=MODEL, n_ctx=4096, n_threads=os.cpu_count(), verbose=False)
    # tự dựng ChatML để luôn tắt chế độ suy nghĩ, giống lúc huấn luyện
    p = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages) + "<|im_start|>assistant\n<think>\n\n</think>\n\n"
    out = []
    for ch in _llm.create_completion(p, max_tokens=max_tokens, stop=["<|im_end|>"], stream=True, **OPT):
        t = ch["choices"][0]["text"]
        out.append(t)
        if stream:
            stream(t)
    return "".join(out).strip()
