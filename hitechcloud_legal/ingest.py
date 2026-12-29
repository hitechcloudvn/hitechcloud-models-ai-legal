"""Nạp tài liệu nội bộ (.docx, .txt, .md) vào chỉ mục RIÊNG trên máy, đã lọc dữ liệu cá nhân.

Chỉ mục nằm ở private/ (đã có trong .gitignore), không bao giờ được đẩy lên GitHub.
"""
import json
import os
import re
import zipfile
from xml.etree import ElementTree

from . import index
from .text import scrub

NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_text(path):
    with zipfile.ZipFile(path) as z:
        if z.getinfo("word/document.xml").file_size > 50_000_000:
            raise ValueError("file quá lớn")
        data = z.read("word/document.xml")
    if b"<!DOCTYPE" in data[:2000]:
        raise ValueError("XML không hợp lệ")
    root = ElementTree.fromstring(data)
    return "\n".join("".join((t.text or "") if t.tag == NS + "t" else "\t" if t.tag == NS + "tab" else "" for t in p.iter()) for p in root.iter(NS + "p"))


def sections(text, limit=1800):
    head, buf, out = "", [], []

    def flush():
        if sum(map(len, buf)) > 60:
            out.append((head, "\n".join(([head] if head else []) + buf)))
        buf.clear()

    for ln in (x.strip() for x in text.split("\n")):
        if not ln:
            continue
        if re.match(r"^(Điều|ĐIỀU)\s+\d+", ln) and len(ln) < 200:
            flush(); head = ln
        else:
            if sum(map(len, buf)) + len(ln) > limit:
                flush()
            buf.append(ln)
    flush()
    return out


def ingest(folder, db="private/internal.db"):
    os.makedirs(os.path.dirname(db) or ".", exist_ok=True)
    tmp, n, bad = db + ".jsonl", 0, []
    with open(tmp, "w", encoding="utf-8") as f:
        for root, _, files in os.walk(folder):
            for name in sorted(files):
                p, ext = os.path.join(root, name), os.path.splitext(name)[1].lower()
                if ext not in (".docx", ".txt", ".md") or name.startswith("~$"):
                    continue
                try:
                    text = docx_text(p) if ext == ".docx" else open(p, encoding="utf-8", errors="ignore").read()
                except Exception as e:
                    bad.append(f"{name}: {e}"); continue
                n += 1
                title = scrub(re.sub(r"[_-]+", " ", os.path.splitext(name)[0]))
                for h, body in sections(scrub(text)):
                    m = re.match(r"^Điều\s+(\d+)[.:]?\s*(.*)", h, re.I)
                    f.write(json.dumps({"number": title, "type": "HiTechCloud", "doc": title, "article": m.group(1) if m else "",
                                        "title": (m.group(2) if m else "")[:300], "text": body, "status": "Tài liệu nội bộ"}, ensure_ascii=False) + "\n")
    k = index.build([tmp], db)
    os.remove(tmp)
    return n, k, bad
