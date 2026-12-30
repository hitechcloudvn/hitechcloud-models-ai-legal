#!/usr/bin/env python3
"""Dựng corpus cấp Điều từ CSDL văn bản pháp luật (vbpl.vn) bản mở trên Hugging Face.

Nguồn: th1nhng0/vietnamese-legal-documents (CC-BY-4.0).
Chỉ giữ văn bản trung ương chưa hết hiệu lực; mỗi dòng đầu ra là một Điều.

    python scripts/build_corpus.py --src raw/vbpl/data --out work/articles.jsonl
"""
import argparse, json, re, unicodedata
from datetime import date
from multiprocessing import Pool

LIVE = {"Còn hiệu lực", "Hết hiệu lực một phần", "Chưa có hiệu lực"}
CORE = {"Hiến pháp", "Bộ luật", "Luật", "Pháp lệnh", "Nghị định"}
# Thông tư/nghị quyết chỉ lấy khi thuộc nhóm hợp đồng - doanh nghiệp - dân sự - công nghệ...
TOPIC = re.compile(
    r"hợp đồng|doanh nghiệp|thương mại|lao động|tiền lương|bảo hiểm|thuế|hóa đơn|hoá đơn|kế toán|"
    r"đầu tư|đấu thầu|sở hữu trí tuệ|quyền tác giả|nhãn hiệu|sáng chế|dân sự|hình sự|tố tụng|trọng tài|"
    r"hòa giải|hoà giải|công chứng|chứng thực|đất đai|nhà ở|bất động sản|xây dựng|người tiêu dùng|"
    r"an ninh mạng|an toàn thông tin|dữ liệu|viễn thông|internet|tên miền|điện tử|chữ ký số|công nghệ thông tin|"
    r"phần mềm|thi hành án|phá sản|cạnh tranh|quảng cáo|ngân hàng|tín dụng|giao dịch bảo đảm|biện pháp bảo đảm|"
    r"chứng khoán|xử phạt|lãi suất|phạt vi phạm|hôn nhân|thừa kế|trách nhiệm bồi thường|trí tuệ nhân tạo", re.I)
AMEND = re.compile(r"sửa đổi|bổ sung|bãi bỏ", re.I)
ART = re.compile(r"^Điều\s+(\d+[a-zđ]?)\s*[\.\:]\s*(.*)$", re.I)
MAX = 5000  # ký tự tối đa của một mục; Điều dài hơn được chia theo khoản, không cắt bỏ
STOP = re.compile(r"^(Nơi nhận|TM\. |KT\. |PHỤ LỤC|Phụ lục\b)")


def d(s):
    try:
        x = [int(v) for v in s.split("/")]
        return date(x[2], x[1], x[0]).isoformat()
    except Exception:
        return ""


def text_of(html):
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html, "lxml")
    for t in s(["style", "script", "head"]):
        t.decompose()
    for t in s(["br"]):
        t.replace_with("\n")
    for t in s(["p", "div", "tr", "li", "h1", "h2", "h3", "h4", "h5"]):
        t.append("\n")
    for t in s(["td", "th"]):
        t.append(" ")
    out = unicodedata.normalize("NFC", s.get_text()).replace("Ð", "Đ").replace("ð", "đ")
    lines = [re.sub(r"[ \t\r\xa0]+", " ", x).strip() for x in out.split("\n")]
    return [x for x in lines if x]


def pieces(a, amend):
    """Điều quá dài được chia theo khoản, không cắt bỏ chữ nào."""
    if sum(map(len, a["body"])) <= (1500 if amend else MAX):
        return [("", a["body"])]
    ks, depth = [[]], 0
    for p in a["body"]:
        if depth == 0 and re.match(r"^\d{1,3}[a-zđ]?\.\s", p) and ks[-1]:
            ks.append([])
        ks[-1].append(p)
        depth = max(0, depth + p.count("“") - p.count("”"))
    out = []
    for k in ks:
        n = re.match(r"^(\d{1,3}[a-zđ]?)\.\s", k[0])
        head = f"khoản {n[1]}: {k[0][n.end():][:160].rstrip(' :')}" if n and amend else (f"khoản {n[1]}" if n else "")
        buf, size = [], 0
        for p in k:  # một khoản vẫn dài thì chia tiếp theo đoạn
            for q in ([p] if len(p) <= MAX else re.findall(r".{1,4500}(?:\s|$)", p)):
                if buf and size + len(q) > MAX:
                    out.append((head, buf)); buf, size = [], 0
                buf.append(q); size += len(q)
        out.append((head, buf))
    if amend:
        return out
    merged = []
    for h, b in out:  # văn bản thường: gộp các khoản ngắn liền nhau
        if merged and sum(map(len, merged[-1][1])) + sum(map(len, b)) <= MAX:
            merged[-1] = (merged[-1][0].split(" đến ")[0] + (f" đến {h}" if h else ""), merged[-1][1] + b)
        else:
            merged.append((h, b))
    return merged


def split_articles(lines, gap=1):
    """Tách Điều; bỏ các Điều được trích bên trong văn bản sửa đổi (số thứ tự không tăng)."""
    arts, cur, last = [], None, 0
    for i, ln in enumerate(lines):
        m = ART.match(ln)
        num = int(re.match(r"\d+", m.group(1)).group()) if m else 0
        if m and (last < num <= last + gap or (num == last and re.search(r"[a-zđ]$", m.group(1), re.I))):
            title = m.group(2).strip()
            if not title and i + 1 < len(lines) and not re.match(r"^\d+[\.\)]", lines[i + 1]):
                title = lines[i + 1]
            cur = {"article": m.group(1), "title": title[:300], "body": []}
            arts.append(cur)
            last = num
        elif cur is not None:
            if STOP.match(ln):
                cur = None
                if ln.upper().startswith("PHỤ LỤC") or ln.startswith("Nơi nhận"):
                    break
            else:
                if re.match(r"^(Chương|Mục|Phần|CHƯƠNG|MỤC|PHẦN)\s+([IVXLC\d]+|thứ)\b", ln) or (ln.isupper() and len(ln) > 8):
                    continue
                cur["body"].append(ln)
    return arts


def work(row):
    meta, html = row
    try:
        arts = split_articles(text_of(html))
    except Exception:
        return []
    out = []
    for a in arts:
        body = "\n".join(a["body"]).strip()
        if a["title"] and a["body"] and a["body"][0].strip() == a["title"]:
            body = body[len(a["title"]):].strip()
        amend = bool(AMEND.search(meta["doc"]))
        for head, part in pieces({"body": body.split("\n")}, amend):
            title = a["title"] + (f" ({head})" if head else "")
            text = f"Điều {a['article']}. {title}\n".replace(". \n", ".\n") + "\n".join(part)
            if len(text.strip()) >= 40:
                out.append({**meta, "article": a["article"], "title": title.strip(), "text": text.strip()})
    return out


def name_of(r):
    t = re.sub(r"\s+", " ", r.title).strip()
    t = re.sub(r"\s*(số\s*)?" + re.escape(r.so_ky_hieu) + r"\s*", " ", t, flags=re.I).strip()
    if t.isupper():
        t = t.lower()
    kind = r.loai_van_ban
    if t.lower().startswith(kind.lower()):
        t = t[len(kind):].strip()
    t = re.sub(r"^(số|năm \d{4})\s*", "", t).strip(" -:.,")
    if kind in ("Luật", "Bộ luật", "Pháp lệnh", "Hiến pháp"):
        t = t[:1].upper() + t[1:] if t else t
        return f"{kind} {t}".strip()
    return f"{kind}: {t}"


def main():
    import pandas as pd
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-year", type=int, default=2000)
    ap.add_argument("--narrow", action="store_true", help="chỉ lấy thông tư, nghị quyết thuộc nhóm chủ đề TOPIC")
    a = ap.parse_args()
    m = pd.read_parquet(f"{a.src}/metadata.parquet").fillna("")
    m["issued"] = m.ngay_ban_hanh.map(d)
    m["effective"] = m.ngay_co_hieu_luc.map(d)
    m = m[m.pham_vi.isin(["Trung ương", "Toàn quốc"]) & (m.so_ky_hieu != "") & (m.issued >= str(a.min_year))]
    # Một số hiệu có thể có nhiều bản ghi: hết hiệu lực toàn bộ ở bản nào thì loại cả nhóm nếu không có bản "còn".
    m["key"] = m.so_ky_hieu.str.replace(r"\s", "", regex=True).str.upper()
    law = m[m.loai_van_ban.isin(CORE)]
    other = m[m.loai_van_ban.isin(["Thông tư", "Nghị quyết", "Thông tư liên tịch"]) & (m.issued >= "2012")
              & (m.title.str.contains(TOPIC) & ~m.title.str.contains(AMEND) if a.narrow else True)]
    if not a.narrow:  # quyết định quy phạm của Thủ tướng: số hiệu có năm
        other = pd.concat([other, m[(m.loai_van_ban == "Quyết định") & (m.issued >= "2012") & m.so_ky_hieu.str.contains(r"^\d+/20\d\d/QĐ-TTg$")]])
    vbhn = m[(m.loai_van_ban == "Văn bản hợp nhất") & m.title.str.contains(TOPIC)]
    sel = pd.concat([law, other, vbhn])
    sel = sel[sel.tinh_trang_hieu_luc.isin(LIVE)].drop_duplicates("id")
    ids = set(sel.id)
    meta = {}
    for r in sel.itertuples():
        meta[r.id] = {"doc_id": r.id, "number": r.so_ky_hieu.strip(), "type": r.loai_van_ban, "doc": name_of(r),
                      "issued": r.issued, "effective": r.effective, "status": r.tinh_trang_hieu_luc, "_k": r.key + r.loai_van_ban}
    print("chọn", len(meta), "văn bản")

    def rows():
        f = pq.ParquetFile(f"{a.src}/content.parquet")
        for g in range(f.num_row_groups):
            t = f.read_row_group(g)
            t = t.filter(pc.is_in(t["id"], value_set=pa.array(list(ids))))
            for x in t.to_pylist():
                if x["content_html"]:
                    yield meta[x["id"]], x["content_html"]

    best = {}
    with Pool() as p:
        for arts in p.imap_unordered(work, rows(), chunksize=16):
            if not arts:
                continue
            k = arts[0]["_k"]
            size = sum(len(x["text"]) for x in arts)
            if k not in best or size > best[k][0]:
                best[k] = (size, arts)
    # trạng thái thận trọng nhất trong các bản ghi trùng số hiệu
    worst = {}
    for v in meta.values():
        if v["status"] == "Hết hiệu lực một phần":
            worst[v["_k"]] = v["status"]
    n = 0
    with open(a.out, "w") as f:
        for k in sorted(best):
            for x in best[k][1]:
                x["status"] = worst.get(k, x["status"])
                x.pop("_k")
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
                n += 1
    print("văn bản có Điều:", len(best), "| số Điều:", n)


if __name__ == "__main__":
    main()
