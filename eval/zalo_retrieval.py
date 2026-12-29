#!/usr/bin/env python3
"""Đo truy hồi trên Zalo AI Legal Text Retrieval (MIT, bản GreenNode)."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from hitechcloud_legal import index
src, split = sys.argv[1], (sys.argv[2:] or ["test"])[0]
rd = lambda p: [json.loads(x) for x in open(f"{src}/{p}")]
gid = lambda r: str(r.get("id", r.get("_id")))
db = os.path.join(tempfile.gettempdir(), "zalo_legal.db")
if not os.path.exists(db):
    tmp = db + ".jsonl"
    with open(tmp, "w") as f:
        for r in rd("corpus.jsonl"):
            f.write(json.dumps({"number": gid(r), "title": r.get("title", ""), "text": r["text"]}, ensure_ascii=False) + "\n")
    index.build([tmp], db); os.remove(tmp)
ix, Q, G = index.Index(db), {gid(r): r["text"] for r in rd("queries.jsonl")}, {}
for r in rd(f"qrels/{split}.jsonl"):
    if float(r["score"]) > 0: G.setdefault(str(r["query-id"]), set()).add(str(r["corpus-id"]))
G = {k: v for k, v in G.items() if k in Q}
rec, mrr = {1: 0, 3: 0, 5: 0, 10: 0}, 0
for q, gold in G.items():
    got = [r["number"] for r in ix.search(Q[q], 10)]
    for k in rec: rec[k] += len(gold & set(got[:k])) / len(gold)
    mrr += next((1 / (i + 1) for i, g in enumerate(got) if g in gold), 0)
print(json.dumps({"split": split, "queries": len(G), **{f"recall@{k}": round(v / len(G), 4) for k, v in rec.items()}, "mrr@10": round(mrr / len(G), 4)}))
