#!/usr/bin/env python3
"""Tách văn bản Công báo (scripts/fetch_congbao.py) thành từng Điều, giữ đủ toàn văn phần điều khoản.

    python scripts/add_congbao.py <thư mục> <articles.jsonl đã có, hoặc -> <đầu ra .jsonl>
"""
import html, json, os, re, subprocess, sys, unicodedata
from collections import Counter
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
from build_corpus import pieces
from fetch_congbao import NORM, PEOPLE, kind

ART = re.compile(r"^Điều\s+(\d+)([a-zđ]?)\s*(?:\.\s*(.*)|())$", re.S)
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


def paragraphs_hn(pdf):
    """Văn bản hợp nhất có số chú thích nhỏ dính liền chữ ("8%1") và chú thích cuối trang. Đọc kèm cỡ chữ để bỏ chúng."""
    t = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "-enc", "UTF-8", pdf], capture_output=True, check=True).stdout.decode("utf-8", "ignore")
    t = unicodedata.normalize("NFC", t).replace("Ð", "Đ").replace("ð", "đ")
    size = {m[1]: int(m[2]) for m in re.finditer(r'<fontspec id="(\d+)" size="(-?\d+)"', t)}
    pages, chars = [], Counter()
    for pg in re.split(r"<page ", t)[1:]:
        el = []
        for m in re.finditer(r'<text top="(-?\d+)" left="(-?\d+)" width="(-?\d+)" height="(-?\d+)" font="(\d+)">(.*?)</text>', pg, re.S):
            x = html.unescape(re.sub(r"<[^>]+>", "", m[6])).replace("\xa0", " ")
            if x.strip():
                el.append((int(m[1]) + int(m[4]), int(m[2]), int(m[3]), size.get(m[5], 0), x)); chars[size.get(m[5], 0)] += len(x)
        pages.append(el)
    body, out = chars.most_common(1)[0][0] if chars else 0, []
    for el in pages:
        if sum(len(e[4]) for e in el) < 25:
            if not out or out[-1] != SCAN:
                out.append(SCAN)
            continue
        # số chú thích nhỏ nằm cao hơn dòng chữ: ghép dòng bằng chữ thường trước, rồi mới gắn số nhỏ vào dòng chứa nó
        mark = lambda e: e[3] < body * .75 and re.match(r"^\s*[\[(]?\d{1,3}[\])]?\s*$", e[4])
        lines = []
        for e in sorted((e for e in el if not mark(e)), key=lambda e: (e[0], e[1])):
            if lines and abs(e[0] - lines[-1][0]) <= 6:
                lines[-1][1].append(e)
            else:
                lines.append([e[0], [e]])
        note = 1e9  # từ dòng này xuống là chú thích cuối trang: dòng mở đầu bằng số nhỏ, đứng trước chữ
        for e in filter(mark, el):
            near = [z for z in lines if -4 <= z[0] - e[0] <= 18]
            if not near:
                continue
            z = min(near, key=lambda z: z[0] - e[0])
            if e[1] < min(q[1] for q in z[1]) and max(q[3] for q in z[1]) <= body:
                note = min(note, z[0])
            elif e[4].strip() in "23":
                z[1].append(e)
        keep = []
        for y, es in lines:
            if y >= note:
                break
            es.sort(key=lambda e: e[1])
            if max(e[3] for e in es) <= body - 2 and out:
                continue  # chữ nhỏ hơn thân bài: chú thích nối từ trang trước
            txt, end = "", None
            for _, l, w, z, x in es:
                if mark((0, l, w, z, x)) and not re.search(r"(^|[\s\d/])[kcdm]?m$", txt):
                    continue
                txt += (" " if end is not None and l - end > 2 and not txt.endswith(" ") else "") + x; end = l + w
            if txt.strip():
                keep.append((es[0][1], re.sub(r"\s+", " ", txt).strip()))
        keep = [k for k in keep if not re.search(r"CÔNG BÁO/Số|^(Ký bởi|Cơ quan|Ngày ký|Người ký|Email|Thời gian ký):|^\d{1,3}$", k[1])]
        if not keep:
            continue
        left = Counter(k[0] // 4 * 4 for k in keep if len(k[1]) > 60).most_common(1)
        left = left[0][0] if left else min(k[0] for k in keep)
        left = min([left] + [k[0] for k in keep if len(k[1]) > 60])
        for l, x in keep:
            if out and out[-1] != SCAN and l < left + 22 and not ART.match(x):
                out[-1] += " " + x
            else:
                out.append(x)
    return out


BASE = re.compile(r"(Bộ luật|Luật|Nghị định|Nghị quyết|Thông tư liên tịch|Thông tư|Pháp lệnh|Quyết định)\b[^;“”]{0,200}?số\s*:?\s*(\d+/(?:\d{4}/)?[A-ZĐ][A-ZĐa-z0-9-]+)")


def split(ps, amend, gap=1):
    """Văn bản sửa đổi trích nguyên các Điều của luật khác trong ngoặc “...”: không được coi đó là Điều của nó."""
    arts, cur, last, depth = [], None, 0, 0
    for p in ps:
        if p == SCAN:
            raise ValueError("có trang là ảnh quét, không lấy để tránh thiếu nội dung")
        m = ART.match(p)
        if m and not (amend and depth > 0) and (last < int(m[1]) <= last + gap or (int(m[1]) == last and m[2])):
            cur = {"article": m[1] + m[2], "title": (m[3] or "").strip(), "body": []}
            if len(cur["title"]) > 300:  # Điều không có tên, viết liền nội dung
                cur["body"], cur["title"] = [cur["title"]], ""
            arts.append(cur); last = int(m[1]); depth = 0
        elif cur is not None:
            if gap > 1 and re.match(r"^(PHỤ LỤC|Phụ lục\b(?! này)|Mẫu số|MẪU|XÁC THỰC VĂN BẢN|BIỂU MẪU)", p):
                break
            if re.match(r"^(Nơi nhận|PHỤ LỤC|Phụ lục [IVX\d]+$|(Luật|Bộ luật|Pháp lệnh|Nghị quyết) này (đã )?được (Quốc hội|Ủy ban Thường vụ))", p) or re.match(r"^(TM\.|KT\.|CHỦ TỊCH QUỐC HỘI|BỘ TRƯỞNG$)", p):
                break
            if not (amend and depth > 0) and (HEAD.match(p) or (p.isupper() and len(p) > 8)):
                continue
            cur["body"].append(p)
            depth = max(0, depth + p.count("“") - p.count("”"))
    return arts


def name(x, k):
    t = re.sub(r"^.*?" + re.escape(x["raw"]) + r"\s*(hợp nhất\s+)?", "", x["name"]).strip(" -:.,") or x["name"]
    t = re.sub(r"^(bộ luật|luật|nghị định|nghị quyết|thông tư|pháp lệnh|quyết định)\s+(?=\S)", "", t, flags=re.I) if k in ("Luật", "Bộ luật", "Pháp lệnh") else t
    return f"{k} {t}" if k in ("Luật", "Bộ luật", "Pháp lệnh") else f"{k}: {t}"


def work(a):
    x, pdf = a
    try:
        k = kind(x)
        hn = k == "Văn bản hợp nhất"
        ps = paragraphs_hn(pdf) if hn else paragraphs(pdf)
        nm = name(x, k)
        amend = bool(re.search(r"sửa đổi|bãi bỏ", nm, re.I))
        base = {}
        if hn:  # văn bản gốc là văn bản đầu tiên được nêu số hiệu sau tiêu đề
            head = " ".join(ps[1:next((i for i, p in enumerate(ps) if ART.match(p)), 30)])
            m = BASE.search(re.sub(r"^.*?VBHN[-A-ZĐa-z]*", "", head))
            if m: base = {"base": m[2], "base_type": m[1]}
        arts = split(ps, amend and not hn, 12 if hn else 1)  # Điều bị bãi bỏ làm số thứ tự nhảy cách
    except Exception as e:
        return x, str(e), []
    eff = x["effective"]
    if arts and (not eff or eff < x["issued"]):  # danh mục nguồn gõ nhầm năm: lấy theo điều khoản thi hành
        m = re.search(r"có hiệu lực (?:thi hành )?(?:kể )?từ ngày (\d{1,2})(?: tháng |/)(\d{1,2})(?: năm |/)(\d{4})", " ".join(" ".join(z["body"]) for z in arts[-6:]))
        tail = " ".join(" ".join(z["body"]) for z in arts[-6:])
        eff = f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" if m else x["issued"] if re.search(r"hiệu lực[^.;]{0,40}từ ngày (ký|(được )?[^.;]{0,60}thông qua)", tail) else ""
    rows = []
    for z in arts:
        for h, b in pieces(z, amend and not hn):
            t = (z["title"] or "") + (f" ({h})" if h else "")
            rows.append({"doc_id": "cb-" + x["id"], "number": x["number"], "type": k, "doc": nm, "issued": x["issued"], "effective": eff, "status": "Bản hợp nhất, dùng để tra cứu" if hn else "Còn hiệu lực",
                         "article": z["article"], "title": t.strip(), "text": f"Điều {z['article']}. {t}\n".replace(". \n", ".\n") + "\n".join(b), "url": x["url"], **base})
    return x, "", rows


def main():
    d, base, dst = sys.argv[1:4]
    L = []
    for l in open(d + "/list.jsonl"):
        x = json.loads(l); x.setdefault("raw", x["number"])
        if NORM.match(x["number"]) and not (kind(x) == "Nghị quyết" and PEOPLE.search(x["name"])) and os.path.exists(f"{d}/pdf/{x['id']}.pdf"):
            L.append((x, f"{d}/pdf/{x['id']}.pdf"))
    have = {(r["number"], r["type"], r["issued"]) for r in map(json.loads, open(base))} if base != "-" else set()
    n = Counter(); done = set()
    with Pool() as p, open(dst, "w") as f:
        for x, err, rows in p.imap(work, L, chunksize=4):
            key = (x["number"], kind(x), x["issued"])  # số VBHN không ghi năm, lặp lại giữa các năm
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
