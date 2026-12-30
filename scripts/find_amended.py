#!/usr/bin/env python3
"""Dò từng Điều bị sửa đổi, bãi bỏ bởi luật/nghị định sửa đổi, ghi thêm vào data/updates-cong-bao.json.

    python scripts/find_amended.py "data/corpus/van-ban*.xz" data/updates-cong-bao.json
"""
import glob, json, lzma, re, sys
from collections import defaultdict

TARGET = re.compile(r"của (Bộ luật|Luật|Pháp lệnh|Nghị định)\b\s*(.*?)(?=\s*\((?:khoản|đã|được)|\s+(?:đã|ngày|của Chính phủ|được)\b|$)")
NUM = re.compile(r"số\s+(\d+/\d{4}/[A-ZĐ0-9-]+)")


def load(src):
    """Một tệp .jsonl hoặc nhiều phần .jsonl.xz viết dạng "data/corpus/van-ban*.xz"."""
    return [{"effective": "", "issued": "", "hop_nhat": "", **json.loads(l)} for p in sorted(glob.glob(src)) for l in (lzma.open if p.endswith(".xz") else open)(p, "rt", encoding="utf-8")]


def main(src, dst):
    R = load(src)
    byname, bynum = {}, {}
    for r in R:
        bynum[r["number"]] = r
        if r["type"] in ("Luật", "Bộ luật", "Pháp lệnh"):
            byname.setdefault(re.sub(r"\W+", " ", r["doc"].lower()).strip(), {})[r["number"]] = r["issued"]
    done = {}  # Điều đã được ghép lời văn hợp nhất: ngày của văn bản hợp nhất
    for r in R:
        m = re.search(r"ngày (\d\d)/(\d\d)/(\d{4})", r.get("hop_nhat", ""))
        if m: done[r["number"], str(r["article"]).lower()] = f"{m[3]}-{m[2]}-{m[1]}"
    out = defaultdict(dict)
    for r in R:
        if r["issued"] < "2025-01-01" or r["type"] not in ("Luật", "Nghị định") or not r["effective"] or not re.search("sửa đổi|bãi bỏ", r["doc"] + r["title"], re.I):
            continue
        m = TARGET.search(r["title"])
        if not m:
            continue
        n = NUM.search(m[2])
        if n:
            num = n[1]
        else:
            name = re.sub(r"\W+", " ", f"{m[1]} {m[2]}".lower()).strip()
            c = [(d, k) for k, d in byname.get(name, {}).items() if d < r["issued"]]
            num = max(c)[1] if c else ""  # luật cùng tên mới nhất ban hành trước luật sửa đổi
        if num not in bynum:
            continue
        lines = [x for x in r["text"].split("\n")[1:]]
        depth, heads = 0, []
        for p in lines:  # chỉ đọc câu lệnh sửa đổi, không đọc phần trích trong “ ”
            if depth == 0:
                heads.append(p.split("“")[0])
            depth = max(0, depth + p.count("“") - p.count("”"))
        k = re.search(r"\(khoản (\d+[a-zđ]?)", r["title"])
        where = (f"khoản {k[1]} " if k else "") + f"Điều {r['article']} {r['type']} số {r['number']}"
        for h in heads:
            if not re.search(r"sửa đổi|bổ sung|bãi bỏ|thay thế", h, re.I):
                continue
            for a in re.findall(r"Điều (\d+[a-zđ]?)\b(?! (?:của )?(?:Luật|Nghị định) này)", re.sub(r"(?:vào )?sau (?:khoản \d+[a-zđ]? )?Điều \d+[a-zđ]?", " ", h)):
                if r["effective"] <= done.get((num, a.lower()), ""): continue  # lời văn trong kho đã gồm lần sửa này
                verb = "bãi bỏ" if re.search(r"^\W*(\d+[a-zđ]?\.|[a-zđ]\))?\s*Bãi bỏ", h) else "sửa đổi"
                out[num].setdefault(a, {})[where] = {"verb": verb, "from": r["effective"], "doc": r["number"]}
    d = json.load(open(dst))
    d["amended"] = {n: {a: [dict(v, where=w) for w, v in sorted(ws.items(), key=lambda t: t[1]["from"])][-3:] for a, ws in arts.items()} for n, arts in sorted(out.items())}
    json.dump(d, open(dst, "w"), ensure_ascii=False, indent=0)
    print(len(out), "văn bản bị sửa;", sum(map(len, out.values())), "Điều")


if __name__ == "__main__":
    main(*sys.argv[1:3])
