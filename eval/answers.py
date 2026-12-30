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
part = a.out + ".dang-chay"  # lưu từng câu: bị ngắt giữa chừng thì chạy lại đúng lệnh cũ là chấm tiếp
done = {(r["bo"], r["q"]): r for r in map(json.loads, open(part))} if os.path.exists(part) else {}


def one(f, q):
    t0 = time.time(); r = core.ask(ix, q["q"]); t = r["answer"]; cites = {int(x) for x in re.findall(r"\[(\d+)\]", t)}
    refuse = bool(re.search(r"chưa đủ căn cứ|không đủ căn cứ|không đủ để", t, re.I)); ct = found = refuse
    has = lambda s: any(s["label"].endswith(f"({g.split(':')[0]}), Điều {g.split(':')[1]}") for g in q["gold"])
    ok = refuse
    if q["gold"]:
        ok = not refuse and all(re.search(rf"(?<!\d)(?:{x})(?!\d)", t, re.I) for x in q["must"])
        ct, found = any(s["n"] in cites and has(s) for s in r["sources"]), any(has(s) for s in r["sources"])
    return {"bo": f, "q": q["q"], "ok": ok, "cite": ct, "tra_dung": found, "giay": round(time.time() - t0, 1), "answer": t, "warnings": r["warnings"]}


for f in a.bo:
    Q = [json.loads(x) for x in open(os.path.join(R, "eval", f))]; Q = Q[:a.moi] if a.moi else Q; X = []
    for q in Q:
        r = done.get((f, q["q"])) or one(f, q); X.append((q, r))
        if (f, q["q"]) not in done: open(part, "a").write(json.dumps(r, ensure_ascii=False) + "\n")
    law, off = [r for q, r in X if q["gold"]], [r for q, r in X if not q["gold"]]; hit = [r for r in law if r["tra_dung"]]; n = lambda L, k: sum(r[k] for r in L)
    res["chi_tiet"] += [r for _, r in X]
    res["tong_hop"][f] = {"dung_y": f"{n(law, 'ok')}/{len(law)}", "trich_dung_dieu": f"{n(law, 'cite')}/{len(law)}", "doc_hieu": f"{n(hit, 'ok')}/{len(hit)}", "tu_choi_dung": f"{n(off, 'ok')}/{len(off)}",
                          "cau_co_so_la": sum(any("Số liệu không có" in w for w in r["warnings"]) for _, r in X), "giay_moi_cau": round(n([r for _, r in X], "giay") / len(X), 1)}
    print(f, json.dumps(res["tong_hop"][f], ensure_ascii=False), flush=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
os.remove(part)
