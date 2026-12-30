#!/usr/bin/env python3
"""Tạo eval/qa_tu_dong.jsonl: câu hỏi thật có đáp số duy nhất trong Điều luật, dùng để chấm model trên mẫu lớn hơn bộ viết tay.

    python scripts/build_eval.py [số câu]     # chỉ chạy khi muốn thay bộ đề; các Điều trong đề bị loại khỏi bộ huấn luyện
"""
import json, os, random, re, sys
from collections import Counter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, R)
from hitechcloud_legal import updates
from hitechcloud_legal.index import Index, read_rows
QTY = re.compile(r"(?<![\d/.,-])0?(\d+(?:[.,]\d+)*)(?:\s*\([^)]{2,20}\))?\s*(%|phần trăm|ngày làm việc|ngày|tháng|năm|giờ|tuổi|đồng|triệu đồng)(?!\w)(?! \d)", re.I)
ASK = {"%|phần trăm": r"bao nhiêu (?:phần trăm|%)|mức|tỷ lệ|tối đa|tối thiểu", "ngày làm việc|ngày|tháng|năm|giờ": r"bao lâu|bao nhiêu (?:ngày|tháng|năm|giờ)|mấy (?:ngày|tháng|năm)|thời hạn|thời gian", "tuổi": r"tuổi", "đồng|triệu đồng": r"bao nhiêu tiền|phạt bao nhiêu|mức (?:phạt|hỗ trợ|trợ cấp|phí)|bao nhiêu"}
want = int((sys.argv[1:] or [80])[0]); rnd = random.Random(7); ix = Index(f"{R}/build/legal.db"); out, seen = [], Counter()
Q = [r for r in read_rows(f"{R}/data/gov/gov-qa.jsonl.xz") if r["dong"] and 30 < len(r["q"]) < 160 and not re.search(r"\b20[012]\d\b|này|trên|nêu", r["q"])]; rnd.shuffle(Q)
for r in Q:
    n, a = r["ref"].split(":"); g = [dict(x) for x in ix.c.execute("SELECT * FROM art WHERE number=? AND article=?", (n, a))]
    if len(g) != 1 or g[0]["type"] not in ("Luật", "Bộ luật", "Nghị định", "Thông tư") or updates.state(g[0]) != "con" or g[0]["status"] != "Còn hiệu lực" or updates.notes(n, a) or seen[n]: continue
    t = g[0]["text"].split("\n"); L = [t[i] for i in r["dong"] if i < len(t)]
    v = {(m[1], m[2].lower()) for x in L for m in QTY.finditer(x)}
    if len(v) != 1 or sum(map(len, L)) > 700: continue
    num, unit = v.pop(); kind = next((k for k in ASK if re.fullmatch(k, unit)), None)
    if not kind or not re.search(ASK[kind], r["q"], re.I) or re.search(rf"\b0?{re.escape(num)}\b", r["q"]): continue
    seen[n] += 1; out.append({"q": r["q"], "gold": [r["ref"]], "must": [rf"0?{re.escape(num)}(?:\s*\([^)]*\))?\s*(?:{unit}|phần trăm)" if unit == "%" else rf"0?{re.escape(num)}(?:\s*\([^)]*\))?\s*{unit}"]})
    if len(out) == want: break
with open(f"{R}/eval/qa_tu_dong.jsonl", "w") as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(out), "câu,", len(seen), "văn bản")
