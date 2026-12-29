#!/usr/bin/env python3
"""Truy hồi trên bộ câu hỏi viết tay: Điều đúng có nằm trong top-k không?"""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from hitechcloud_legal.index import Index
ix = Index(sys.argv[1] if len(sys.argv) > 1 else "build/legal.db")
Q = [json.loads(x) for x in open(os.path.join(os.path.dirname(__file__), "qa_eval.jsonl"))]
Q = [q for q in Q if q["gold"]]
hit = {1: 0, 3: 0, 5: 0}; t = time.time()
for q in Q:
    got = [f"{r['number']}:{r['article']}" for r in ix.search(q["q"], 5)]
    for k in hit: hit[k] += bool(set(q["gold"]) & set(got[:k]))
    if not set(q["gold"]) & set(got): print("TRƯỢT:", q["q"], got)
print({f"hit@{k}": f"{v}/{len(Q)}" for k, v in hit.items()}, f"{(time.time()-t)/len(Q)*1000:.0f} ms/câu")
