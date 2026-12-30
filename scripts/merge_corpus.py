#!/usr/bin/env python3
"""Gộp các nguồn thành một corpus. Nguồn đứng trước được ưu tiên khi trùng số hiệu + loại.

    python scripts/merge_corpus.py <đầu ra .jsonl> <congbao.jsonl> <vbpl.jsonl> [<bổ sung.jsonl> ...]

Bản Công báo chỉ thay bản cũ khi không thiếu Điều nào so với bản cũ, nên lỗi tách không làm mất nội dung.
"""
import json, re, sys
from collections import Counter, defaultdict


def norm(n):
    return re.sub(r"^0+(?=\d)", "", n.upper())  # 08/2026/QH16 và 8/2026/QH16 là một


def main(dst, *srcs):
    docs, n = {}, Counter()
    for s in srcs:
        cur = defaultdict(list)
        for r in map(json.loads, open(s)):
            r["number"] = re.sub(r"^\D+(?=\d)", "", r["number"]).strip()  # "Luật số: 118/2025/QH15"
            cur[norm(r["number"]), r["type"].replace("Bộ luật", "Luật")].append(r)
        for k, v in cur.items():
            if k in docs:
                a, b = len({r["article"] for r in docs[k]}), len({r["article"] for r in v})
                if a >= b:
                    n["giữ bản ưu tiên"] += 1; continue
                n["bản ưu tiên thiếu Điều, dùng bản sau"] += 1
            docs[k] = v
    for v in docs.values():
        for r in v:  # tên văn bản viết hoa toàn bộ thì đưa về chữ thường
            m = re.match(r"^(Luật|Bộ luật|Pháp lệnh|[^:]+:) (.+)$", r["doc"])
            if m and m[2].isupper():
                t = m[2].lower(); r["doc"] = f"{m[1]} {t[:1].upper() + t[1:] if not m[1].endswith(':') else t}"
    with open(dst, "w") as f:
        for k in sorted(docs):
            for r in docs[k]:
                f.write(json.dumps(r, ensure_ascii=False) + "\n"); n["mục"] += 1
    print(len(docs), "văn bản;", dict(n))


if __name__ == "__main__":
    main(*sys.argv[1:])
