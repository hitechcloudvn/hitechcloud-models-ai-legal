#!/usr/bin/env python3
"""Train LoRA trên CPU (bf16, nhanh hơn rõ khi CPU có AMX/AVX512-BF16). Loss chỉ tính trên câu trả lời.

    python scripts/train_lora.py --base Qwen/Qwen3-1.7B --data data/sft.jsonl --out adapter
"""
import argparse, ctypes, json, math, os, random, time
os.environ.setdefault("ONEDNN_PRIMITIVE_CACHE_CAPACITY", "128")  # nhiều độ dài khác nhau làm bộ đệm phình RAM
os.environ.setdefault("LRU_CACHE_CAPACITY", "128")
import torch
import torch.nn.functional as F
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="Qwen/Qwen3-1.7B"); ap.add_argument("--data", default="data/sft.jsonl"); ap.add_argument("--out", required=True)
ap.add_argument("--r", type=int, default=16); ap.add_argument("--first-layer", type=int, default=8, help="chỉ gắn LoRA từ lớp này trở lên")
ap.add_argument("--lr", type=float, default=2e-4); ap.add_argument("--epochs", type=float, default=1)
ap.add_argument("--batch-tokens", type=int, default=2000); ap.add_argument("--max-len", type=int, default=1500)
ap.add_argument("--val", type=int, default=24); ap.add_argument("--max-steps", type=int, default=0); ap.add_argument("--save-every", type=int, default=20)
a = ap.parse_args()
torch.manual_seed(0); rnd = random.Random(0); torch.set_num_threads(os.cpu_count())
tok = AutoTokenizer.from_pretrained(a.base)


def enc(r):
    p = tok.apply_chat_template(r["messages"][:-1], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    x = tok(p, add_special_tokens=False).input_ids
    y = tok(r["messages"][-1]["content"] + "<|im_end|>\n", add_special_tokens=False).input_ids
    return (x + y)[:a.max_len], len(x)


D = [enc(json.loads(l)) for l in open(a.data)]
D = [d for d in D if len(d[0]) > d[1] + 5]
rnd.shuffle(D)
val, train = D[:a.val], D[a.val:]


def batches(data, shuffle=True):
    s = sorted(data, key=lambda d: len(d[0]) + rnd.random() * 60); out, cur = [], []
    for d in s:
        if cur and len(d[0]) * (len(cur) + 1) > a.batch_tokens: out.append(cur); cur = []
        cur.append(d)
    out.append(cur)
    if shuffle: rnd.shuffle(out)
    return out


m = AutoModelForCausalLM.from_pretrained(a.base, dtype=torch.bfloat16)
layers = list(range(a.first_layer, m.config.num_hidden_layers))
m = get_peft_model(m, LoraConfig(r=a.r, lora_alpha=2 * a.r, lora_dropout=0.0, layers_to_transform=layers, task_type="CAUSAL_LM",
                                 target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "up_proj", "down_proj", "gate_proj"]))
m.print_trainable_parameters()
params = [p for p in m.parameters() if p.requires_grad]
for p in params: p.data = p.data.float()
opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.01)
core, head = m.base_model.model.model, m.base_model.model.lm_head


def loss_of(b):
    n = -(-max(len(x) for x, _ in b) // 64) * 64
    ids = torch.full((len(b), n), tok.pad_token_id); lab = torch.full((len(b), n), -100); att = torch.zeros(len(b), n, dtype=torch.long)
    for i, (x, k) in enumerate(b):
        t = torch.tensor(x); ids[i, :len(x)] = t; lab[i, k:len(x)] = t[k:]; att[i, :len(x)] = 1
    with torch.autocast("cpu", dtype=torch.bfloat16):
        h = core(input_ids=ids, attention_mask=att, use_cache=False).last_hidden_state
        mask = lab[:, 1:] != -100
        logits = head(h[:, :-1][mask])
    return F.cross_entropy(logits.float(), lab[:, 1:][mask]), int(att.sum())


@torch.no_grad()
def evaluate():
    m.eval(); v = [loss_of(b)[0].item() for b in batches(val, False)]; m.train(); return sum(v) / len(v)


B = batches(train) if a.epochs == 1 else sum([batches(train) for _ in range(math.ceil(a.epochs))], [])
if a.max_steps: B = B[:a.max_steps]
total, log = len(B), []
print(f"{len(train)} mẫu, {total} bước, {sum(len(x) for x, _ in train)} token | val trước train: {evaluate():.4f}", flush=True)
t0, ntok = time.time(), 0
start, ck = 0, os.path.join(a.out, "resume.pt")
if os.path.exists(ck):  # chạy lại cùng lệnh là tiếp tục từ điểm lưu gần nhất
    c = torch.load(ck); start, ntok, log = c["step"], c["ntok"], c["log"]; t0 -= c["sec"]; opt.load_state_dict(c["opt"])
    for p, v in zip(params, c["params"]): p.data.copy_(v)
    print(f"tiếp tục từ bước {start}", flush=True)
trim = getattr(ctypes.CDLL(None), "malloc_trim", None)
rss = lambda: int(next(l for l in open("/proc/self/status") if l.startswith("VmRSS")).split()[1]) / 1e6
for s, b in enumerate(B):
    if s < start: continue
    lr = a.lr * min(1, (s + 1) / 12) * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * s / total)))
    for g in opt.param_groups: g["lr"] = lr
    l, n = loss_of(b); l.backward()
    torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); opt.zero_grad(set_to_none=True); ntok += n
    log.append(l.item())
    del l
    if trim: trim(0)
    if (s + 1) % 10 == 0 or s < 3:
        el = time.time() - t0
        print(f"bước {s+1}/{total} loss {sum(log[-10:])/len(log[-10:]):.4f} | {ntok/el:.0f} tok/s | còn {el/(s+1)*(total-s-1)/60:.0f} phút | RAM {rss():.1f} GB", flush=True)
    if (s + 1) % a.save_every == 0:
        os.makedirs(a.out, exist_ok=True)
        torch.save({"step": s + 1, "ntok": ntok, "log": log, "sec": time.time() - t0, "opt": opt.state_dict(), "params": [p.data for p in params]}, ck + ".tmp"); os.replace(ck + ".tmp", ck)
v = evaluate(); m.save_pretrained(a.out); tok.save_pretrained(a.out)
json.dump({"base": a.base, "samples": len(train), "steps": total, "tokens": ntok, "minutes": round((time.time() - t0) / 60, 1), "val_loss": round(v, 4),
           "final_train_loss": round(sum(log[-20:]) / len(log[-20:]), 4), "r": a.r, "lr": a.lr, "first_layer": a.first_layer}, open(a.out + "/train_stats.json", "w"), indent=1)
if os.path.exists(ck): os.remove(ck)
print("val sau train:", v)
