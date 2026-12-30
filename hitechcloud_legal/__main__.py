import argparse
import glob
import os
import sys

from . import clauses, core, index, updates

ROOT = os.path.join(os.path.dirname(__file__), "..")
DB = os.environ.get("HTC_LEGAL_DB", os.path.join(ROOT, "build", "legal.db"))
PRIV = os.environ.get("HTC_LEGAL_PRIVATE_DB", os.path.join(ROOT, "private", "internal.db"))


def read(p):
    if p == "-":
        return sys.stdin.read()
    if p.lower().endswith(".docx"):
        from .ingest import docx_text
        return docx_text(p)
    return open(p, encoding="utf-8").read()


def basis(ix, refs):
    for b in refs:
        n, a = b.split(":")
        r = ix.c.execute("SELECT * FROM art WHERE number=? AND article=?", (n, a)).fetchone() if ix else None
        yield f"Điều {a} {r['doc']} ({n}) — {r['title']} [{updates.status(dict(r))}]" if r else f"Điều {a}, {n}"


def main():
    ap = argparse.ArgumentParser(prog="hitechcloud_legal", description="Trợ lý pháp lý - hợp đồng tiếng Việt chạy trên CPU")
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("build-index", help="dựng chỉ mục từ data/corpus/*.jsonl.xz")
    p.add_argument("--them", nargs="+", default=[], choices=["dia-phuong", "het-hieu-luc", "co-quan"], help="thêm văn bản địa phương, văn bản đã hết hiệu lực (data/mo-rong), hoặc tài liệu hướng dẫn của cơ quan nhà nước (data/gov)")
    p = s.add_parser("ask", help="hỏi đáp có căn cứ"); p.add_argument("q"); p.add_argument("-k", type=int, default=4)
    p = s.add_parser("search", help="tra cứu điều luật, không cần model"); p.add_argument("q"); p.add_argument("-k", type=int, default=5); p.add_argument("--full", action="store_true")
    p = s.add_parser("draft", help="lấy/soạn điều khoản mẫu"); p.add_argument("q", nargs="?"); p.add_argument("--model", action="store_true", help="dùng model sinh thay vì thư viện")
    p = s.add_parser("review", help="rà soát hợp đồng .docx/.txt theo quy tắc"); p.add_argument("file")
    p = s.add_parser("ingest", help="nạp tài liệu nội bộ vào chỉ mục riêng trên máy"); p.add_argument("folder")
    p = s.add_parser("serve", help="chạy API HTTP"); p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=8090)
    a = ap.parse_args()

    if a.cmd == "build-index":
        src = sorted(glob.glob(os.path.join(ROOT, "data", "corpus", "*.jsonl.xz")))
        src += [p for p in (os.path.join(ROOT, "data", "gov", f) for f in ("gov-proc.jsonl.xz", "gov-stat.jsonl.xz")) if os.path.exists(p)]
        for t in a.them:
            if t == "co-quan":
                src.append(os.path.join(ROOT, "data", "gov", "gov-admin.jsonl.xz")); continue
            src += sorted(glob.glob(os.path.join(ROOT, "data", "mo-rong", t + "*.jsonl.xz")))
        os.makedirs(os.path.dirname(DB), exist_ok=True)
        print("đang dựng chỉ mục, khoảng 3-6 phút...")
        print(index.build(src, DB), "điều/mục ->", os.path.normpath(DB))
        return
    if a.cmd == "ingest":
        from .ingest import ingest
        n, k, bad = ingest(a.folder, PRIV)
        print(f"{n} file, {k} mục -> {os.path.normpath(PRIV)} (chỉ lưu trên máy này)")
        for b in bad:
            print("bỏ qua:", b)
        return
    ix = index.Index(DB) if os.path.exists(DB) or a.cmd in ("ask", "search", "serve") else None
    extra = index.Index(PRIV) if os.path.exists(PRIV) else None
    if a.cmd == "ask":
        r = core.ask(ix, a.q, a.k, stream=lambda t: print(t, end="", flush=True), extra=extra)
        print("" if r["sources"] else r["answer"], "\n\nCăn cứ đã dùng:")
        for x in r["sources"]:
            print(f"  [{x['n']}] {x['label']} — {x['title']} | {x['status']}" + (f" | hiệu lực từ {x['effective']}" if x["effective"] else ""))
        for u in dict.fromkeys(u for x in r["sources"] for u in x["updates"]):
            print("🔔 Cập nhật:", u)
        for w in r["warnings"]:
            print("⚠", w)
        print("\n" + core.DISCLAIMER)
    elif a.cmd == "search":
        rows = (extra.search(a.q, 2) if extra else []) + ix.search(a.q, a.k)
        for x, r in zip(core.sources(rows), rows):
            print(f"[{x['n']}] {x['label']} — {x['title']} | {x['status']}\n{r['text'] if a.full else r['text'][:400]}")
            print("".join(f"🔔 Cập nhật: {u}\n" for u in x["updates"]))
    elif a.cmd == "draft":
        if not a.q:
            for c in clauses.load():
                print(f"{c['id']:<26}{c['title']}")
            return
        r = core.draft(a.q, a.model)
        print(f"[{r['source']}] {r['title']}\n\n{r['text']}\n")
        for b in basis(ix, r["basis"]):
            print("Căn cứ:", b)
        for n in r["notes"]:
            print("Lưu ý:", n)
        for n in r.get("updates", []):
            print("🔔 Cập nhật:", n)
    elif a.cmd == "review":
        for i, f in enumerate(clauses.review(read(a.file)), 1):
            print(f"{i}. [{f['level'].upper()}] {f['issue']}" + (f"\n   Trích: {f['where']}" if f["where"] else ""))
            for b in basis(ix, f["basis"]):
                print("   Căn cứ:", b)
            print("   Đề xuất:", f["fix"])
            for u in dict.fromkeys(u for b in f["basis"] for u in updates.notes(*b.split(":"))):
                print("   🔔 Cập nhật:", u)
        print("\n" + core.DISCLAIMER)
    elif a.cmd == "serve":
        from .server import serve
        serve(ix, extra, a.host, a.port)


if __name__ == "__main__":
    main()
