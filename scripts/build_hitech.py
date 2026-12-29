#!/usr/bin/env python3
"""Tách văn bản ĐÃ CÔNG BỐ tại legal.hitechcloud.vn thành từng Điều/mục, đã lọc dữ liệu cá nhân."""
import argparse, glob, json, os, re, sys
from bs4 import BeautifulSoup
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from hitechcloud_legal.text import scrub

H = re.compile(r"^(?:Điều\s+(\d+)[\.:]|(\d{1,2}|[IVX]+)[\.\)])\s+(.{3,160})$")


def parse(path):
    s = BeautifulSoup(open(path, encoding="utf-8", errors="ignore"), "lxml")
    c, h1 = s.select_one(".hpm-support-detail-content"), s.select_one("article h1") or s.select_one("h1")
    if not c or not h1:
        return
    for t in c(["script", "style", "nav", "form", "button"]):
        t.decompose()
    heads = {id(t) for t in c(["h2", "h3"])}
    title = re.sub(r"\s+", " ", h1.get_text()).strip()
    secs, cur = [], ["", []]
    for e in c.find_all(["h2", "h3", "h4", "p", "li", "tr"]):
        if e.find_parent("tr") or (e.name == "li" and e.find("p")):
            continue
        t = re.sub(r"\s+", " ", " | ".join(x.get_text(" ") for x in e(["td", "th"])) if e.name == "tr" else e.get_text(" ")).strip()
        if not t:
            continue
        if id(e) in heads or re.match(r"^Điều\s+\d+[\.:]", t) and len(t) < 180:
            secs.append(cur)
            cur = [t, []]
        else:
            cur[1].append(t)
    secs.append(cur)
    slug = os.path.basename(path)[:-5]
    for head, body in secs:
        text = scrub((head + "\n" + "\n".join(body)).strip())
        if len(text) < 120:
            continue
        m = re.match(r"^Điều\s+(\d+)[\.:]\s*(.*)", head)
        yield {"number": slug, "type": "HiTechCloud", "doc": title, "article": m.group(1) if m else "",
               "title": (m.group(2) if m else head)[:300], "text": text[:8000], "status": "Văn bản HiTechCloud công bố",
               "url": f"https://legal.hitechcloud.vn/van-ban/{slug}/"}


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--src", required=True); a.add_argument("--out", required=True); a = a.parse_args()
    n, docs, seen = 0, 0, set()
    with open(a.out, "w") as f:
        for p in sorted(glob.glob(a.src + "/*.html")):
            k = 0
            for r in parse(p):
                if r["text"] in seen:
                    continue
                seen.add(r["text"]); k += 1
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += k; docs += k > 0
    print(docs, "văn bản,", n, "mục")
