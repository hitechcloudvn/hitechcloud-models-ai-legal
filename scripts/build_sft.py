#!/usr/bin/env python3
"""Dựng bộ SFT: hỏi đáp có căn cứ, từ chối khi thiếu căn cứ, soạn điều khoản, rà soát điều khoản."""
import argparse, json, os, random, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from hitechcloud_legal import clauses as C
from hitechcloud_legal.index import Index
from hitechcloud_legal.prompts import REFUSE, ask_messages, label, plain_messages
from hitechcloud_legal.text import index_text, query_terms

R = os.path.join(os.path.dirname(__file__), "..")
ap = argparse.ArgumentParser()
ap.add_argument("--db", default="build/legal.db"); ap.add_argument("--zalo"); ap.add_argument("--out", default="data/sft.jsonl")
ap.add_argument("--n-zalo", type=int, default=70); ap.add_argument("--n-title", type=int, default=40); ap.add_argument("--n-hitech", type=int, default=30)
a = ap.parse_args()
rnd = random.Random(2026)
ix = Index(a.db)
held = {g for l in open(f"{R}/eval/qa_eval.jsonl") for g in json.loads(l)["gold"]}
out = []


def art(ref):
    n, k = ref.split(":")
    r = ix.c.execute("SELECT * FROM art WHERE number=? AND article=? ORDER BY length(text) DESC", (n, k)).fetchone()
    assert r, ref
    return dict(r)


def add(kind, msgs, answer):
    out.append({"kind": kind, "messages": msgs + [{"role": "assistant", "content": answer.strip()}]})


def negatives(q, gold, n):
    ids = {(g["number"], g["article"]) for g in gold}
    return [r for r in ix.search(q, 8) if (r["number"], r["article"]) not in ids][:n]


# 1. Hỏi đáp viết tay (đảo vị trí căn cứ, thêm nhiễu)
q = None
hand = []
for ln in open(f"{R}/data/qa_train.txt", encoding="utf-8"):
    if ln.startswith("#"): continue
    if ln.startswith("? "):
        s, refs = ln[2:].rsplit("|", 1); hand.append([s.strip(), [x.strip() for x in refs.split(",")], ""])
    elif hand: hand[-1][2] += ln
for s, refs, ans in hand:
    gold = [art(x) for x in refs]
    neg = negatives(s, gold, 3)
    for v in range(4):
        rows = gold + neg[:v if len(gold) < 3 else min(v, 1)]
        idx = list(range(len(rows)))
        if v: rnd.shuffle(idx)
        new = {old + 1: idx.index(old) + 1 for old in range(len(gold))}
        t = re.sub(r"\[(\d)\]", lambda m: f"[{new[int(m.group(1))]}]", ans)
        add("tinh-huong", ask_messages(s, [rows[i] for i in idx], 700), t)

# 2. Trích dẫn đúng khoản cho câu hỏi tự nhiên (Zalo, MIT) - chỉ khi Điều còn trong corpus hiện hành
LEAD = ["Theo {l} [{i}]:", "Vấn đề này được quy định tại {l} [{i}]:", "Căn cứ {l} [{i}]:"]


def quote(text, limit=650):
    """Chỉ trích nguyên vẹn. Cắt bớt điểm a), b) khi trích sẽ dạy model bỏ sót ý quan trọng."""
    body = text.split("\n")[1:]
    return "\n".join("> " + x for x in body) if len(text) <= limit else ""


def grounded(kind, s, g, nneg):
    rows = [g] + negatives(s, [g], nneg)
    rnd.shuffle(rows)
    i = rows.index(g) + 1
    body = quote(g["text"])
    if len(body) < 40: return False
    tail = "\n\nLưu ý: văn bản này có phần đã hết hiệu lực, cần kiểm tra bản sửa đổi." if g["status"] == "Hết hiệu lực một phần" and rnd.random() < .5 else ""
    add(kind, ask_messages(s, rows, 600), rnd.choice(LEAD).format(l=label(g), i=i) + "\n\n" + body + tail)
    return True


Z = []
if a.zalo:
    qs = {}
    for l in open(f"{a.zalo}/queries.jsonl"):
        r = json.loads(l); qs[str(r.get("id", r.get("_id")))] = r["text"]
    num = {r[0].lower().replace(" ", ""): r[0] for r in ix.c.execute("SELECT DISTINCT number FROM art")}
    for l in open(f"{a.zalo}/qrels/train.jsonl"):
        r = json.loads(l); m = re.match(r"(.+)\+(\d+[a-zđ]?)$", str(r["corpus-id"]).lower())
        if float(r["score"]) > 0 and m and m.group(1).replace(" ", "") in num and str(r["query-id"]) in qs:
            Z.append((qs[str(r["query-id"])], f"{num[m.group(1).replace(' ', '')]}:{m.group(2)}"))
    rnd.shuffle(Z)
n = 0
used = 0
for s, ref in Z:
    used += 1
    if n >= a.n_zalo: break
    if ref in held or len(s) < 20: continue
    try: g = art(ref)
    except AssertionError: continue
    if len(set(query_terms(s)) & set(index_text(g["text"]).split())) < 5: continue
    n += grounded("trich-dan", s, g, rnd.choice([1, 2]))

# 3. Câu hỏi theo tiêu đề Điều của các luật trọng yếu về hợp đồng, doanh nghiệp, lao động, dữ liệu
KEY = ["91/2015/QH13", "36/2005/QH11", "45/2019/QH14", "59/2020/QH14", "91/2025/QH15", "20/2023/QH15", "19/2023/QH15", "50/2005/QH11", "54/2010/QH12", "24/2023/QH15"]
TPL = ["{t} được quy định như thế nào?", "Pháp luật quy định gì về {t}?", "Cho tôi hỏi về {t}.", "{t} theo {d}?"]
rows = [dict(r) for r in ix.c.execute(f"SELECT * FROM art WHERE number IN ({','.join('?' * len(KEY))}) AND length(text) BETWEEN 200 AND 3000 AND length(title) BETWEEN 12 AND 90", KEY)]
rows = [r for r in rows if f"{r['number']}:{r['article']}" not in held]
rnd.shuffle(rows)
rows = [g for g in rows if len(g["text"]) <= 650]
for g in rows[:a.n_title]:
    t = g["title"][0].lower() + g["title"][1:]
    s = rnd.choice(TPL).format(t=t, d=g["doc"]); grounded("trich-dan", s[0].upper() + s[1:], g, 1)

# 4. Văn bản HiTechCloud
rows = [dict(r) for r in ix.c.execute("SELECT * FROM art WHERE type='HiTechCloud' AND length(text) BETWEEN 250 AND 2500 AND length(title) BETWEEN 12 AND 90 AND text NOT LIKE '%[%' AND text NOT LIKE '%|%'")]
rnd.shuffle(rows)
rows = [g for g in rows if len(g["text"]) <= 650]
for g in rows[:a.n_hitech]:
    grounded("hitechcloud", f"HiTechCloud quy định thế nào về {g['title'][0].lower() + g['title'][1:]}?", g, 1)

# 5. Từ chối: căn cứ cùng lĩnh vực nhưng không chứa câu trả lời, hoặc câu hỏi ngoài phạm vi
OFF = ["Thời tiết Hà Nội cuối tuần này thế nào?", "Giá vàng hôm nay bao nhiêu?", "Đội nào sẽ vô địch bóng đá năm nay?", "Cách nấu phở bò ngon?", "Nên mua cổ phiếu nào tuần này?", "Viết giúp tôi bài thơ về mùa thu.", "Tỷ giá đô la tuần tới tăng hay giảm?", "Làm sao để giảm cân nhanh?"]
cand = [z for z in Z[used:] if len(z[0]) > 25][:16]  # ít thôi: nhiều mẫu từ chối làm model từ chối oan
for s, ref in cand:
    gn, ga = ref.split(":")
    law = [r for r in ix.search(s, 40, per_doc=2) if r["number"] != gn][-2:]
    if len(law) < 2: continue
    names = " và ".join(f"[{i}] quy định về {r['title'][0].lower() + r['title'][1:]}" for i, r in enumerate(law, 1))
    add("tu-choi", ask_messages(s, law, 500), f"{REFUSE} {names}, không trực tiếp quy định vấn đề được hỏi.\n\nBạn nên tra thêm văn bản chuyên ngành hoặc hỏi luật sư trước khi quyết định.")
for s in OFF:
    law = [rnd.choice(rows), art(rnd.choice(hand)[1][0])]
    add("tu-choi", ask_messages(s, law, 400), f"{REFUSE} Các căn cứ được cung cấp không liên quan đến câu hỏi này. Tôi chỉ hỗ trợ vấn đề pháp lý và hợp đồng.")

# 6. Soạn điều khoản
KINDS = ["hợp đồng cung cấp dịch vụ cloud", "hợp đồng phát triển phần mềm", "hợp đồng thuê máy chủ", "hợp đồng mua bán thiết bị", "hợp đồng dịch vụ bảo trì", "hợp đồng tư vấn", "hợp đồng hợp tác kinh doanh"]
ASK = ["Soạn điều khoản {t} cho {k}.", "Viết giúp tôi điều khoản {t}.", "Cho tôi mẫu điều khoản về {t} trong {k}.", "Draft điều khoản {t}, có căn cứ pháp luật.", "Tôi cần điều khoản {t} chặt chẽ."]
SPECIAL = {"thu-viec", "cham-dut-lao-dong", "bao-mat-lao-dong", "lai-suat-vay", "thue-van-phong", "gop-von", "uy-quyen", "nguoi-tieu-dung", "giao-hang"}
for c in C.load():
    base = "; ".join(f"Điều {b.split(':')[1]} {art(b)['doc']} ({b.split(':')[0]})" for b in c["basis"])
    ans = f"**{c['title']}**\n\n{c['body']}\n\n**Căn cứ:** {base}."
    if c["notes"]: ans += "\n\n**Lưu ý:** " + " ".join(c["notes"])
    tt = c["title"][0].lower() + c["title"][1:] if not c["title"].startswith("SLA") else c["title"]
    for p in rnd.sample(ASK, 4):
        s = p.format(t=rnd.choice([tt, c["keywords"][0]]), k=rnd.choice(KINDS))
        if c["id"] in SPECIAL: s = s.split(" cho hợp đồng")[0].split(" trong hợp đồng")[0].rstrip(".") + "."
        add("soan-thao", plain_messages(s), ans)

# 7. Rà soát điều khoản có lỗi
BAD = [
    "Bên nào vi phạm hợp đồng phải chịu phạt {x}% tổng giá trị hợp đồng.", "Trường hợp giao hàng chậm, Bên B chịu phạt {x}% giá trị phần hàng giao chậm.",
    "Chậm thanh toán chịu lãi {y}%/tháng trên số tiền chậm trả.", "Tranh chấp được giải quyết tại Trọng tài thương mại hoặc Tòa án có thẩm quyền.",
    "Bên A có quyền đơn phương thay đổi nội dung hợp đồng bất cứ lúc nào mà không cần thông báo.", "Bên B không chịu trách nhiệm nào đối với mọi thiệt hại của Bên A.",
    "Hợp đồng lao động: thời gian thử việc {z} tháng, lương thử việc bằng {w}% lương chính thức.", "Người lao động đi trễ bị phạt tiền 100.000 đồng mỗi lần."]
for b in BAD:
    for v in range(4):
        s = b.format(x=rnd.choice([10, 12, 15, 20, 30]), y=rnd.choice([2, "2,5", 3, 4]), z=rnd.choice([3, 4, 6]), w=rnd.choice([70, 75, 80]))
        F = [f for f in C.review(s) if f["level"] != "thiếu"]
        assert F, s
        t = "\n\n".join(f"{i}. **Vấn đề:** {f['issue']}\n   **Căn cứ:** " + "; ".join(f"Điều {x.split(':')[1]} {art(x)['doc']}" for x in f["basis"]) + f".\n   **Đề xuất:** {f['fix']}" for i, f in enumerate(F, 1))
        add("ra-soat", plain_messages(rnd.choice(["Rà soát điều khoản sau:\n\"{s}\"", "Điều khoản này có rủi ro gì?\n\"{s}\"", "Kiểm tra giúp tôi: \"{s}\""]).format(s=s)), t)

rnd.shuffle(out)
with open(a.out, "w") as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
from collections import Counter
print(len(out), Counter(r["kind"] for r in out))
