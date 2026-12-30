#!/usr/bin/env python3
"""GOV-QA: nối câu hỏi thật của người dân với đúng Điều luật đang áp dụng trong kho.

    python scripts/build_qa.py --hoidap work/hoidap/data --zalo work/zalo --out data/gov/gov-qa.jsonl.xz

Chỉ lấy CÂU HỎI và số hiệu Điều được viện dẫn. Lời giải của bên biên tập chỉ dùng để kiểm chứng (câu trả lời có thật sự
trích Điều đó không, trích những dòng nào) rồi bỏ, không ghi ra tệp. Cặp nào không kiểm chứng được thì loại.
Mỗi dòng: q, ref "số hiệu:Điều", dong (các dòng của Điều trả lời câu hỏi, đếm từ 0), nguon.
"""
import argparse, glob, json, lzma, os, re, sys, unicodedata
from collections import Counter, defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hitechcloud_legal import updates
from hitechcloud_legal.index import read_rows
from hitechcloud_legal.text import scrub

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CITE = re.compile(r"Điều\s+(\d+[a-zđ]?)\b(?!\s*của\s+(?:Quy chế|Quy định|Điều lệ))(.{0,220})", re.S)
NUM = re.compile(r"\d+/\d{4}/[A-ZĐ][A-ZĐa-zđ0-9-]*\d*")
W = lambda s: re.findall(r"\w+", s.lower())
ART, NAME = {}, {}


def prepare(paths):
    for p in paths:
        for r in read_rows(p):
            if not r["article"] or r["type"] in ("HiTechCloud", "Văn bản hợp nhất") or updates.state(r) != "con": continue
            ART.setdefault(r["number"].upper(), defaultdict(list))[r["article"]].append(r)
            if r["type"] in ("Luật", "Bộ luật", "Pháp lệnh"):
                NAME.setdefault(" ".join(W(r["doc"])), set()).add((r["issued"][:4], r["number"].upper()))


def grams(ws):
    return Counter(zip(ws, ws[1:], ws[2:]))


def resolve(rest):
    """Số hiệu đứng ngay sau "Điều N", hoặc tên luật (kèm năm nếu có)."""
    rest = re.split(r"\bĐiều\s+\d", rest)[0].replace("BHXH", "Bảo hiểm xã hội").replace("BHYT", "Bảo hiểm y tế").replace("ATVSLĐ", "An toàn, vệ sinh lao động")
    m = NUM.search(rest)
    if m: return [m[0].upper()]
    ws = W(rest); i = next((i for i, w in enumerate(ws[:12]) if w in ("luật", "bộ", "pháp") and (w == "luật" or ws[i + 1:i + 2] in (["luật"], ["lệnh"]))), None)
    if i is None: return []
    for n in range(min(16, len(ws) - i), 1, -1):
        c = NAME.get(" ".join(ws[i:i + n]))
        if c:
            y = ws[i + n] if i + n < len(ws) else ""
            y = ws[i + n + 1] if y == "năm" and i + n + 1 < len(ws) else y
            if re.fullmatch(r"(19|20)\d\d", y): return [x for t, x in c if t == y]
            return [max(c)[1]]
    return []


def one(a):
    q, ans = a
    q = re.sub(r"\s+", " ", unicodedata.normalize("NFC", q)).strip(); ans = unicodedata.normalize("NFC", ans)
    if not 20 <= len(q) <= 300 or scrub(q) != q: return "câu hỏi quá ngắn, quá dài hoặc có thông tin cá nhân", None
    ag, best, cited = grams(W(ans)), None, False
    total = sum(ag.values()) or 1
    for m in CITE.finditer(ans):
        for num in resolve(m[2]):
            rows = ART.get(num, {}).get(m[1])
            if not rows: continue
            cited = True
            if len({r["doc"] for r in rows}) > 1: continue  # nghị định có quy chế kèm theo cũng đánh số Điều 1, 2: không rõ là Điều nào
            lines = [l for r in rows for l in r["text"].split("\n")]
            hit = []
            for i, l in enumerate(lines):
                g = grams(W(l)); n = sum(g.values())
                if n >= 4 and sum((g & ag).values()) >= .85 * n and i: hit.append(i)
            size = sum(sum(grams(W(lines[i])).values()) for i in hit)
            if size >= 12 and (best is None or size > best[0]): best = (size, num, m[1], hit, rows[0]["number"], len(rows))
    if best is None: return ("nguồn đã trích Điều nhưng lời văn không còn khớp quy định đang áp dụng" if cited else "không viện dẫn Điều nào còn hiệu lực trong kho"), None
    return "", {"q": q, "ref": f"{best[4]}:{best[2]}", "dong": best[3], "nguon": "hoidap"}


NAMED = re.compile(r"\b([Ôô]ng|[Bb]à|[Aa]nh|[Cc]hị|[Bb]ạn) (?:(?:[A-ZĐ]\.|[A-ZÀ-ỸĐ][a-zà-ỹđ]*)(?:\s+|(?=[,.;:)]))){1,5}")


def anonymous(s):
    return scrub(re.sub(r"[ \t]+", " ", NAMED.sub(r"\1 ", unicodedata.normalize("NFC", s) + " ")).replace(" ,", ",").replace(" .", ".").strip())


def agency(r):
    """Trả lời của bộ, ngành trên Cổng TTĐT Chính phủ: bỏ tên người hỏi, dò các Điều được viện dẫn còn áp dụng."""
    q, a = anonymous(r["q"]), anonymous(r["a"])
    m = re.match(r"^(.{3,160}?)(?: có ý kiến)? trả lời[^\n]{0,60}:?\s*\n", a)
    org = m[1].strip() if m else "Cổng Thông tin điện tử Chính phủ"
    if m: a = a[m.end():].strip()
    a = re.sub(r"\n[^\n]*(?:trân trọng|cung cấp (?:các )?thông tin nêu trên|để (?:ông|bà|bạn)[^\n]{0,20} (?:biết|được biết))[^\n]*$", "", a, flags=re.I).strip()
    refs = []
    for m in CITE.finditer(a):
        for num in resolve(m[2]):
            rows = ART.get(num, {}).get(m[1])
            if rows and len({x["doc"] for x in rows}) == 1: refs.append(f"{rows[0]['number']}:{m[1]}")
    title = r["title"].strip()
    return {"q": q or title, "title": title, "a": a, "org": org, "date": r["date"], "refs": list(dict.fromkeys(refs)), "url": r["url"]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--hoidap"); ap.add_argument("--zalo"); ap.add_argument("--chinhphu"); ap.add_argument("--out", default=f"{R}/data/gov/gov-qa.jsonl.xz")
    ap.add_argument("--corpus", nargs="*", default=sorted(glob.glob(f"{R}/data/corpus/van-ban-phap-luat*.xz"))); a = ap.parse_args()
    import pandas as pd
    prepare(a.corpus); print(len(ART), "văn bản đang áp dụng", flush=True)
    n, out = Counter(), {}
    if a.hoidap:
        d = pd.concat([pd.read_parquet(f, columns=["question", "answer"]) for f in sorted(glob.glob(a.hoidap + "/*.parquet"))])
        with Pool(4) as p:
            for why, r in p.imap(one, zip(d.question, d.answer), chunksize=500):
                if r is None: n[why] += 1; continue
                k = " ".join(W(r["q"]))
                if k in out: n["trùng câu hỏi"] += 1; continue
                out[k] = r
    if a.chinhphu:
        with Pool(4) as p: rows = p.map(agency, [json.loads(l) for l in open(a.chinhphu)], chunksize=200)
        rows = [r for r in {(r["q"], r["a"][:200]): r for r in rows}.values() if len(r["a"]) >= 80]; rows.sort(key=lambda r: (r["date"], r["url"]))
        dst = os.path.join(os.path.dirname(a.out), "gov-qa-cp.jsonl.xz"); os.makedirs(os.path.dirname(a.out), exist_ok=True)
        with lzma.open(dst, "wt", encoding="utf-8") as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(len(rows), "câu trả lời của cơ quan nhà nước,", sum(bool(r["refs"]) for r in rows), "câu viện dẫn Điều còn áp dụng,", rows[0]["date"], "đến", rows[-1]["date"], flush=True)
    if a.zalo:
        Q = {str(r.get("id", r.get("_id"))): r["text"] for r in read_rows(f"{a.zalo}/queries.jsonl")}
        text = {str(r.get("id", r.get("_id"))): r["text"] for r in read_rows(f"{a.zalo}/corpus.jsonl")}
        for r in read_rows(f"{a.zalo}/qrels/train.jsonl"):
            m = re.match(r"(.+)\+(\d+[a-zđ]?)$", str(r["corpus-id"]).lower()); q = Q.get(str(r["query-id"]), "")
            rows = ART.get(m[1].replace(" ", "").upper(), {}).get(m[2]) if m and float(r["score"]) > 0 else None
            if not rows or len({x["doc"] for x in rows}) > 1 or len(q) < 20: n["zalo: Điều không còn áp dụng"] += 1; continue
            g, h = grams(W(text.get(str(r["corpus-id"]), ""))), grams(W(" ".join(x["text"] for x in rows)))
            if sum((g & h).values()) < .7 * min(sum(g.values()), sum(h.values())): n["zalo: Điều đã đổi lời văn"] += 1; continue
            out.setdefault(" ".join(W(q)), {"q": q.strip(), "ref": f"{rows[0]['number']}:{m[2]}", "dong": [], "nguon": "zalo"})
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with lzma.open(a.out, "wt", encoding="utf-8") as f:
        for r in out.values(): f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(out), "cặp hỏi đáp,", len({r["ref"] for r in out.values()}), "Điều,", dict(Counter(r["nguon"] for r in out.values()))); print(dict(n))


if __name__ == "__main__":
    main()
