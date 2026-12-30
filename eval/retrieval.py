#!/usr/bin/env python3
"""Truy hồi trên bộ câu hỏi viết tay: Điều đúng có nằm trong top-k không?

    python eval/retrieval.py [chỉ mục] [qa_eval.jsonl qa_mo_rong.jsonl ...]
"""
import json, os, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from hitechcloud_legal.index import Index
MIN = float(sys.argv.pop(sys.argv.index("--toi-thieu") + 1)) if "--toi-thieu" in sys.argv else 0  # hit@5 thấp hơn mức này thì báo lỗi
if MIN: sys.argv.remove("--toi-thieu")
DB = sys.argv[1] if len(sys.argv) > 1 else "build/legal.db"
Q = [json.loads(x) for f in (sys.argv[2:] or ["qa_eval.jsonl", "qa_mo_rong.jsonl"]) for x in open(os.path.join(os.path.dirname(__file__), f))]
Q = [q for q in Q if q["gold"]]


def one(q):
    global ix
    if "ix" not in globals(): ix = Index(DB)
    t = time.time(); r = [f"{r['number']}:{r['article']}" for r in ix.search(q["q"], 5)]; return r, time.time() - t


if __name__ == "__main__":
    hit = {1: 0, 3: 0, 5: 0}
    with Pool() as p: R = p.map(one, Q, chunksize=4)
    for q, (got, _) in zip(Q, R):
        for k in hit: hit[k] += bool(set(q["gold"]) & set(got[:k]))
        if not set(q["gold"]) & set(got): print("TRƯỢT:", q["q"], q["gold"], got)
    print({f"hit@{k}": f"{v}/{len(Q)}" for k, v in hit.items()}, f"{sum(t for _, t in R) / len(Q) * 1000:.0f} ms/câu")
    if hit[5] < MIN * len(Q): sys.exit(f"hit@5 dưới {MIN:.0%}")
