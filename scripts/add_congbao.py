#!/usr/bin/env python3
"""Tách văn bản Công báo (scripts/fetch_congbao.py) thành từng Điều, giữ đủ toàn văn phần điều khoản.

    python scripts/add_congbao.py <thư mục> <articles.jsonl đã có, hoặc -> <đầu ra .jsonl>
"""
import json, os, re, subprocess, sys, unicodedata
from collections import Counter
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
from build_corpus import pieces
from fetch_congbao import NORM, kind

ART = re.compile(r"^Điều\s+(\d+)([a-zđ]?)\s*(?:\.\s*(.*)|())$", re.S)
PEOPLE = re.compile(r"\b(bầu|miễn nhiệm|bổ nhiệm|phê chuẩn|bãi nhiệm|nhân sự|chất vấn)\b|thành lập (Hội đồng bầu cử|Ủy ban dự thảo)", re.I)  # nghị quyết nhân sự: không phải quy định chung, có tên người
SCAN = "\0"  # trang chỉ có ảnh quét, không có chữ
HEAD = re.compile(r"^(Chương|Mục|Tiểu mục|Phần|CHƯƠNG|MỤC|PHẦN)\s+([IVXLC\d]+|thứ)\b")


def paragraphs(pdf):
    t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", pdf, "-"], capture_output=True, check=True).stdout.decode("utf-8", "ignore")
    out = []
    for page in unicodedata.normalize("NFC", t).replace("Ð", "Đ").replace("ð", "đ").split("\f")[:-1]:
        ls = [x.replace("\xa0", " ").rstrip() for x in page.split("\n")]
        ls = [x for x in ls if x.strip() and not re.search(r"CÔNG BÁO/Số|^\s*(Ký bởi|Cơ quan|Ngày ký|Người ký|Email|Thời gian ký):|^\s*\d{1,3}$", x)]
        if len("".join("".join(ls).split())) < 25:
            if not out or out[-1] != SCAN:
                out.append(SCAN)
            continue
        left = min(len(x) - len(x.lstrip()) for x in ls)
        for x in ls:
            s = re.sub(r"\s+", " ", x).strip()
            if out and out[-1] != SCAN and len(x) - len(x.lstrip()) < left + 3 and not ART.match(s):
                out[-1] += " " + s
            else:
                out.append(s)
    return out


def split(ps, amend):
    """Văn bản sửa đổi trích nguyên các Điều của luật khác trong ngoặc “...”: không được coi đó là Điều của nó."""
    arts, cur, last, depth = [], None, 0, 0
    for p in ps:
        if p == SCAN:
            raise ValueError("có trang là ảnh quét, không lấy để tránh thiếu nội dung")
        m = ART.match(p)
        if m and not (amend and depth > 0) and (int(m[1]) == last + 1 or (int(m[1]) == last and m[2])):
            cur = {"article": m[1] + m[2], "title": (m[3] or "").strip(), "body": []}
            if len(cur["title"]) > 300:  # Điều không có tên, viết liền nội dung
                cur["body"], cur["title"] = [cur["title"]], ""
            arts.append(cur); last = int(m[1]); depth = 0
        elif cur is not None:
            if re.match(r"^(Nơi nhận|PHỤ LỤC|Phụ lục [IVX\d]+$|(Luật|Bộ luật|Pháp lệnh|Nghị quyết) này (đã )?được (Quốc hội|Ủy ban Thường vụ))", p) or re.match(r"^(TM\.|KT\.|CHỦ TỊCH QUỐC HỘI|BỘ TRƯỞNG$)", p):
                break
            if not (amend and depth > 0) and (HEAD.match(p) or (p.isupper() and len(p) > 8)):
                continue
            cur["body"].append(p)
            depth = max(0, depth + p.count("“") - p.count("”"))
    return arts


def name(x, k):
    t = re.sub(r"^.*?" + re.escape(x["raw"]) + r"\s*", "", x["name"]).strip(" -:.,") or x["name"]
    t = re.sub(r"^(bộ luật|luật|nghị định|nghị quyết|thông tư|pháp lệnh|quyết định)\s+(?=\S)", "", t, flags=re.I) if k in ("Luật", "Bộ luật", "Pháp lệnh") else t
    return f"{k} {t}" if k in ("Luật", "Bộ luật", "Pháp lệnh") else f"{k}: {t}"


def work(a):
    x, pdf = a
    try:
        ps = paragraphs(pdf)
        k = kind(x)
        nm = name(x, k)
        amend = bool(re.search(r"sửa đổi|bãi bỏ", nm, re.I))
        arts = split(ps, amend)
    except Exception as e:
        return x, str(e), []
    eff = x["effective"]
    if arts and (not eff or eff < x["issued"]):  # danh mục nguồn gõ nhầm năm: lấy theo điều khoản thi hành
        m = re.search(r"có hiệu lực (?:thi hành )?(?:kể )?từ ngày (\d{1,2})(?: tháng |/)(\d{1,2})(?: năm |/)(\d{4})", " ".join(" ".join(z["body"]) for z in arts[-6:]))
        tail = " ".join(" ".join(z["body"]) for z in arts[-6:])
        eff = f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" if m else x["issued"] if re.search(r"hiệu lực[^.;]{0,40}từ ngày (ký|(được )?[^.;]{0,60}thông qua)", tail) else ""
    rows = []
    for z in arts:
        for h, b in pieces(z, amend):
            t = (z["title"] or "") + (f" ({h})" if h else "")
            rows.append({"doc_id": "cb-" + x["id"], "number": x["number"], "type": k, "doc": nm, "issued": x["issued"], "effective": eff, "status": "Còn hiệu lực",
                         "article": z["article"], "title": t.strip(), "text": f"Điều {z['article']}. {t}\n".replace(". \n", ".\n") + "\n".join(b), "url": x["url"]})
    return x, "", rows


def main():
    d, base, dst = sys.argv[1:4]
    L = []
    for l in open(d + "/list.jsonl"):
        x = json.loads(l); x.setdefault("raw", x["number"])
        if NORM.match(x["number"]) and not (kind(x) == "Nghị quyết" and PEOPLE.search(x["name"])) and os.path.exists(f"{d}/pdf/{x['id']}.pdf"):
            L.append((x, f"{d}/pdf/{x['id']}.pdf"))
    have = {(r["number"], r["type"]) for r in map(json.loads, open(base))} if base != "-" else set()
    n = Counter(); done = set()
    with Pool() as p, open(dst, "w") as f:
        for x, err, rows in p.imap(work, L, chunksize=4):
            key = (x["number"], kind(x))
            if err or not rows:
                n["không tách được Điều"] += 1; print("bỏ", x["number"], x["name"][:80], err); continue
            if key in have or key in done:
                n["đã có"] += 1; continue
            done.add(key); n[key[1]] += 1; n["mục"] += len(rows)
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(dict(n))


if __name__ == "__main__":
    main()
