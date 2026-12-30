#!/usr/bin/env python3
"""Trộn nhiều adapter LoRA của cùng model nền theo trọng số, không cần học lại. Ghép rank nên kết quả đúng bằng tổng có trọng số.
    python scripts/tron_lora.py adapter-tron models/adapter:0.5 adapter-khac:0.5
Chọn trọng số trên eval/chon.jsonl, đừng chọn trên đề chấm (qa_eval, qa_mo_rong)."""
import json, os, sys


def tron(out, parts):
    import torch
    from safetensors.torch import load_file, save_file
    T = [load_file(f"{p}/adapter_model.safetensors") for p, _ in parts]; C = [json.load(open(f"{p}/adapter_config.json")) for p, _ in parts]
    if any(set(t) != set(T[0]) for t in T): raise SystemExit("các adapter không gắn vào cùng những lớp như nhau")
    if any(c.get("use_rslora") or c.get("use_dora") for c in C): raise SystemExit("chỉ trộn được LoRA thường")
    K = {}
    for k in T[0]:
        if ".lora_A." in k: K[k] = torch.cat([t[k].float() for t in T], 0).contiguous()
        else: K[k] = torch.cat([t[k].float() * w * c["lora_alpha"] / c["r"] for t, c, (_, w) in zip(T, C, parts)], 1).contiguous()
    r = sum(c["r"] for c in C); os.makedirs(out, exist_ok=True)
    save_file(K, f"{out}/adapter_model.safetensors", metadata={"format": "pt"})
    json.dump({**C[0], "r": r, "lora_alpha": r}, open(f"{out}/adapter_config.json", "w"), indent=1, ensure_ascii=False)
    return r


if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    P = [(p, float(w)) for p, w in (x.rsplit(":", 1) for x in sys.argv[2:])]
    print(sys.argv[1], "rank", tron(sys.argv[1], P))
