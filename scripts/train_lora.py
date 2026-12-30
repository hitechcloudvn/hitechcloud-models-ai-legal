#!/usr/bin/env python3
"""Train LoRA trên CPU hoặc GPU. Loss chỉ tính trên câu trả lời.

    python scripts/train_lora.py --base Qwen/Qwen3-1.7B --data data/sft.jsonl.xz --out adapter [--init models/adapter-1.7b] [--tokens 1500000] [--max-minutes 320]

- CPU có AMX/AVX512-BF16 thì dùng bf16; CPU khác dùng float32 nếu đủ RAM (bf16 giả lập chậm hơn nhiều).
- --max-minutes: hết giờ thì lưu điểm dừng rồi thoát êm; chạy lại đúng lệnh cũ là tiếp tục. Xong hẳn thì có train_stats.json trong --out.
- --init: học tiếp từ adapter của bản trước thay vì bắt đầu lại.
"""
import argparse, ctypes, json, lzma, math, os, random, sys, time
os.environ.setdefault("ONEDNN_PRIMITIVE_CACHE_CAPACITY", "128")  # nhiều độ dài khác nhau làm bộ đệm phình RAM
os.environ.setdefault("LRU_CACHE_CAPACITY", "128")
import torch
import torch.nn.functional as F
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="Qwen/Qwen3-1.7B"); ap.add_argument("--data", default="data/sft.jsonl.xz"); ap.add_argument("--out", required=True)
ap.add_argument("--r", type=int, default=16); ap.add_argument("--first-layer", type=int, default=8, help="chỉ gắn LoRA từ lớp này trở lên")
ap.add_argument("--lr", type=float, default=2e-4); ap.add_argument("--epochs", type=float, default=1)
ap.add_argument("--batch-tokens", type=int, default=2000); ap.add_argument("--max-len", type=int, default=1500)
ap.add_argument("--val", type=int, default=24); ap.add_argument("--max-steps", type=int, default=0); ap.add_argument("--save-every", type=int, default=20)
ap.add_argument("--init", default=""); ap.add_argument("--tokens", type=int, default=0, help="chỉ học chừng này token, giữ tỷ lệ các loại mẫu"); ap.add_argument("--max-minutes", type=float, default=0)
ap.add_argument("--chot", action="store_true", help="hết giờ thì chốt adapter luôn thay vì để dành học tiếp"); ap.add_argument("--seed", type=int, default=0, help="đổi seed để mỗi đợt học phần dữ liệu khác")
a = ap.parse_args(); T0 = time.time()
if os.path.exists(a.out + "/train_stats.json"): print("đã train xong, không có gì để làm"); sys.exit()
torch.manual_seed(a.seed); rnd = random.Random(0); torch.set_num_threads(os.cpu_count())
tok = AutoTokenizer.from_pretrained(a.base)


def enc(r):
    p = tok.apply_chat_template(r["messages"][:-1], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    x = tok(p, add_special_tokens=False).input_ids
    y = tok(r["messages"][-1]["content"] + "<|im_end|>\n", add_special_tokens=False).input_ids
    return (x + y)[:a.max_len], len(x)


D = [enc(json.loads(l)) for l in (lzma.open if a.data.endswith(".xz") else open)(a.data, "rt", encoding="utf-8")]
D = [d for d in D if d[1] + 5 < len(d[0]) < a.max_len]  # mẫu bị cắt cụt dạy model dừng giữa chừng: bỏ
rnd.shuffle(D)
val, train = D[:a.val], D[a.val:]  # phần chấm giữ nguyên giữa các đợt
rnd = random.Random(a.seed); rnd.shuffle(train)
if a.tokens:
    n = 0
    for i, d in enumerate(train):
        n += len(d[0])
        if n > a.tokens: train = train[:i]; break


def batches(data, shuffle=True):
    s = sorted(data, key=lambda d: len(d[0]) + rnd.random() * 60); out, cur = [], []
    for d in s:
        if cur and len(d[0]) * (len(cur) + 1) > a.batch_tokens: out.append(cur); cur = []
        cur.append(d)
    out.append(cur)
    if shuffle: rnd.shuffle(out)
    return out


cuda = torch.cuda.is_available(); dev = "cuda" if cuda else "cpu"
flags = open("/proc/cpuinfo").read() if os.path.exists("/proc/cpuinfo") else ""
ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
size = sum(os.path.getsize(os.path.join(a.base, f)) for f in os.listdir(a.base) if f.endswith(".safetensors")) / 1e9 if os.path.isdir(a.base) else 0  # cỡ trọng số bf16
dt = torch.bfloat16 if cuda or "avx512_bf16" in flags or "amx_bf16" in flags or size * 2 > ram * .6 else torch.float32
print("thiết bị:", torch.cuda.get_device_name() if cuda else f"CPU {os.cpu_count()} luồng, {ram:.0f} GB RAM", "|", dt, flush=True)
m = AutoModelForCausalLM.from_pretrained(a.base, dtype=dt).to(dev)
layers = list(range(a.first_layer, m.config.num_hidden_layers))
m = PeftModel.from_pretrained(m, a.init, is_trainable=True) if a.init else get_peft_model(m, LoraConfig(r=a.r, lora_alpha=2 * a.r, lora_dropout=0.0, layers_to_transform=layers, task_type="CAUSAL_LM",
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
    ids, lab, att = ids.to(dev), lab.to(dev), att.to(dev)
    with torch.autocast(dev, dtype=torch.bfloat16, enabled=dt == torch.bfloat16):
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
    c = torch.load(ck, map_location=dev); start, ntok, log = c["step"], c["ntok"], c["log"]; t0 -= c["sec"]; opt.load_state_dict(c["opt"])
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
    late = a.max_minutes and time.time() - T0 > a.max_minutes * 60 and s + 1 < total
    if (s + 1) % a.save_every == 0 or late:
        os.makedirs(a.out, exist_ok=True)
        torch.save({"step": s + 1, "ntok": ntok, "log": log, "sec": time.time() - t0, "opt": opt.state_dict(), "params": [p.data for p in params]}, ck + ".tmp"); os.replace(ck + ".tmp", ck)
    if late and a.chot: print(f"hết giờ, chốt ở bước {s + 1}/{total}", flush=True); break
    if late: print(f"hết {a.max_minutes:.0f} phút, đã lưu ở bước {s + 1}/{total}", flush=True); sys.exit()
v = evaluate()
for p in params: p.data = p.data.to(torch.bfloat16)  # adapter nhỏ đi một nửa
m.save_pretrained(a.out); tok.save_pretrained(a.out)
json.dump({"base": a.base, "samples": len(train), "steps": len(log), "tokens": ntok, "minutes": round((time.time() - t0) / 60, 1), "val_loss": round(v, 4),
           "final_train_loss": round(sum(log[-20:]) / len(log[-20:]), 4), "r": a.r, "lr": a.lr, "first_layer": a.first_layer}, open(a.out + "/train_stats.json", "w"), indent=1)
if os.path.exists(ck): os.remove(ck)
print("val sau train:", v)
