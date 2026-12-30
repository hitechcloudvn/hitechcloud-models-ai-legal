#!/usr/bin/env python3
"""Chấm model trên bộ câu hỏi (tra cứu + sinh). Đặt HTC_LEGAL_LLM_URL trước khi chạy.

    python eval/answers.py ket-qua.json [qa_eval.jsonl qa_mo_rong.jsonl qa_tu_dong.jsonl] [--moi N]   # --moi N: chỉ lấy N câu đầu mỗi bộ

Chỉ số: đúng ý chính (khớp từ khoá), trích đúng Điều, từ chối đúng với câu ngoài phạm vi, số liệu lạ (con số không có trong căn cứ).
"doc_hieu" chỉ tính các câu mà bộ tra cứu đã tìm ra Điều đúng, nên phản ánh riêng năng lực của model.
"""
import argparse, json, os, re, sys, time
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, R)
from hitechcloud_legal import core
from hitechcloud_legal.index import Index
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("bo", nargs="*", default=["qa_eval.jsonl", "qa_mo_rong.jsonl"]); ap.add_argument("--moi", type=int, default=0)
a = ap.parse_args(); ix = Index(os.environ.get("HTC_LEGAL_DB", os.path.join(R, "build", "legal.db"))); res = {"tong_hop": {}, "chi_tiet": []}
for f in a.bo:
    Q = [json.loads(x) for x in open(os.path.join(R, "eval", f))]; Q = Q[:a.moi] if a.moi else Q
    S = dict.fromkeys(("dung_y", "trich_dung_dieu", "tu_choi_dung", "tra_dung", "doc_hieu", "so_la"), 0); t0 = time.time()
    n, m = sum(bool(q["gold"]) for q in Q), sum(not q["gold"] for q in Q)
    for q in Q:
        r = core.ask(ix, q["q"]); t = r["answer"]; cites = {int(x) for x in re.findall(r"\[(\d+)\]", t)}
        refuse = bool(re.search(r"chưa đủ căn cứ|không đủ căn cứ|không đủ để", t, re.I))
        has = lambda s: any(s["label"].endswith(f"({g.split(':')[0]}), Điều {g.split(':')[1]}") for g in q["gold"])
        if q["gold"]:
            ok = not refuse and all(re.search(rf"(?<!\d)(?:{x})(?!\d)", t, re.I) for x in q["must"])
            ct, found = any(s["n"] in cites and has(s) for s in r["sources"]), any(has(s) for s in r["sources"])
            S["dung_y"] += ok; S["trich_dung_dieu"] += ct; S["tra_dung"] += found; S["doc_hieu"] += ok and found
        else:
            ok = ct = refuse; S["tu_choi_dung"] += refuse
        S["so_la"] += any("Số liệu không có" in w for w in r["warnings"])
        res["chi_tiet"].append({"bo": f, "q": q["q"], "ok": ok, "cite": ct, "answer": t, "warnings": r["warnings"]})
    res["tong_hop"][f] = {"dung_y": f"{S['dung_y']}/{n}", "trich_dung_dieu": f"{S['trich_dung_dieu']}/{n}", "doc_hieu": f"{S['doc_hieu']}/{S['tra_dung']}", "tu_choi_dung": f"{S['tu_choi_dung']}/{m}",
                          "cau_co_so_la": S["so_la"], "giay_moi_cau": round((time.time() - t0) / len(Q), 1)}
    print(f, json.dumps(res["tong_hop"][f], ensure_ascii=False), flush=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
