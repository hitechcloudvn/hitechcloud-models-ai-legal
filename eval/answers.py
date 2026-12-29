#!/usr/bin/env python3
"""So sánh model trên bộ câu hỏi viết tay (truy hồi + sinh). Đặt HTC_LEGAL_LLM_URL trước khi chạy.

Chỉ số: đúng ý chính (khớp từ khoá), có trích dẫn Điều đúng, từ chối đúng với câu ngoài phạm vi.
"""
import json, os, re, sys, time
R = os.path.join(os.path.dirname(__file__), ".."); sys.path.insert(0, R)
from hitechcloud_legal import core
from hitechcloud_legal.index import Index
ix = Index(os.path.join(R, "build", "legal.db")); Q = [json.loads(x) for x in open(os.environ.get("QA", os.path.join(R, "eval", "qa_eval.jsonl")))]
S = {"dung_y": 0, "trich_dung_dieu": 0, "tu_choi_dung": 0}; rec = []; t0 = time.time()
A = [q for q in Q if q["gold"]]; N = [q for q in Q if not q["gold"]]
for q in Q:
    r = core.ask(ix, q["q"]); a = r["answer"]
    cites = {int(x) for x in re.findall(r"\[(\d+)\]", a)}
    refs = [f"{s['label']}" for s in r["sources"] if s["n"] in cites]
    refuse = bool(re.search(r"chưa đủ căn cứ|không đủ căn cứ|không đủ để", a, re.I))
    if q["gold"]:
        ok = not refuse and all(re.search(rf"(?<!\d)(?:{m})(?!\d)", a, re.I) for m in q["must"])
        ct = any(f"({g.split(':')[0]}), Điều {g.split(':')[1]}" == x[-len(f"({g.split(':')[0]}), Điều {g.split(':')[1]}"):] for g in q["gold"] for x in refs)
        S["dung_y"] += ok; S["trich_dung_dieu"] += ct
    else:
        ok = ct = refuse; S["tu_choi_dung"] += refuse
    rec.append({"q": q["q"], "ok": ok, "cite": ct, "answer": a, "warnings": r["warnings"]})
out = {"dung_y": f"{S['dung_y']}/{len(A)}", "trich_dung_dieu": f"{S['trich_dung_dieu']}/{len(A)}", "tu_choi_dung": f"{S['tu_choi_dung']}/{len(N)}", "giay_moi_cau": round((time.time() - t0) / len(Q), 1)}
print(json.dumps(out, ensure_ascii=False))
if len(sys.argv) > 1: json.dump({"summary": out, "items": rec}, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
