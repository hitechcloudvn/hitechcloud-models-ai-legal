#!/usr/bin/env python3
"""Dựng corpus cấp Điều từ CSDL văn bản pháp luật (vbpl.vn) bản mở trên Hugging Face.

Nguồn: th1nhng0/vietnamese-legal-documents (CC-BY-4.0).
Chia ba tầng: trung ương còn hiệu lực, địa phương còn hiệu lực, trung ương đã hết hiệu lực (để tra lịch sử).
Mỗi dòng đầu ra là một Điều; văn bản không chia theo Điều (chỉ thị, thông tư cũ) thì tách theo mục.

    python scripts/build_corpus.py --src raw/vbpl/data --out work/kho
"""
import argparse, json, os, re, sys, unicodedata
from collections import Counter
from datetime import date
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hitechcloud_legal.text import scrub

PRIVATE = re.compile(r"(CMND|CCCD|căn cước|hộ chiếu|chứng minh nhân dân)[^\n]{0,20}\d{9,12}|(?<!\d)0[39]\d{2}[ .]?\d{3}[ .]?\d{3}(?!\d)", re.I)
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


# Quyết định cá biệt (nhân sự, khen thưởng, thành lập đơn vị, phê duyệt dự án riêng...) không phải quy phạm, lại hay có tên người
SINGLE = re.compile(
    r"điều động|bổ nhiệm|miễn nhiệm|bãi nhiệm|khen thưởng|tặng (thưởng|huân|bằng|kỷ niệm)|kỷ luật|nghỉ hưu|nâng (bậc )?lương|phê chuẩn kết quả bầu|"
    r"kết quả bầu|cử (ông|bà|cán bộ|đoàn)|cho phép (thành lập|đổi tên)|phê duyệt (bản )?điều lệ (của )?(hội|hiệp hội|liên)|công nhận (ông|bà|điều lệ|kết quả)|"
    r"danh sách (giám sát|các ông)|thành lập (hội đồng (nghiệm|xét|thẩm)|tổ công tác|ban chỉ đạo|đoàn|lâm trường|bệnh viện|trường|trung tâm|công ty|tổng công ty|chi cục|phòng)|"
    r"(chuyển|đổi) (chế độ hạch toán|tên)|giao (chỉ tiêu|kế hoạch)|kiện toàn|công bố (danh mục |tập |kết quả )?.{0,30}(thủ tục hành chính|hệ thống hóa|hết hiệu lực)|phê duyệt (dự án|quyết toán|kế hoạch lựa chọn)", re.I)
NORMNO = re.compile(r"^\d+[a-z]?/(19|20)\d\d/")
REGUL = re.compile(r"ban hành|quy định|quy chế|quy trình|hướng dẫn|chế độ|mức (thu|chi|giá|phí)|chính sách|tiêu chuẩn|định mức|sửa đổi|bổ sung|điều chỉnh", re.I)
CENTRAL = {"Hiến pháp", "Bộ luật", "Luật", "Pháp lệnh", "Nghị định", "Thông tư", "Thông tư liên tịch", "Thông tư liên bộ", "Nghị quyết", "Nghị quyết liên tịch",
           "Quyết định", "Chỉ thị", "Văn bản hợp nhất", "Sắc lệnh", "Sắc luật"}
LOCAL = {"Quyết định", "Nghị quyết", "Chỉ thị"}
SEC = re.compile(r"^(?:(?P<r>[IVX]{1,5}|[A-H])\s*[\.\)\-–/:]\s*|(?:PHẦN|Phần|MỤC|Mục|CHƯƠNG|Chương)\s+(?P<p>[IVX\d]+|thứ \S+)\b[\s\.:\-–]*|(?P<n>\d{1,2})\s*[\.\)/\-]\s+)(?P<t>.*)$")
END = re.compile(r"^(Nơi nhận|TM\.|KT\.|TL\.|TUQ\.|PHỤ LỤC|Phụ lục\b|(BỘ|THỨ|THỐNG) (TRƯỞNG|ĐỐC)|CHỦ TỊCH$|THỦ TƯỚNG( CHÍNH PHỦ)?$)")
VOWEL = re.compile(r"[ạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹđơư]", re.I)


def split_sections(lines):
    """Chỉ thị, thông tư cũ không chia theo Điều: tách theo phần I, II hoặc 1, 2; không thấy mục nào thì giữ nguyên cả văn bản."""
    ls = []
    for x in lines:
        if ls and END.match(x):
            break
        ls.append(x)
    start = next((i for i, x in enumerate(ls) if SEC.match(x) and i > 2), None)
    if start is None:
        body = [x for x in ls if len(x) > 40]
        return [{"article": "", "title": "Toàn văn", "body": body}] if sum(map(len, body)) > 200 else []
    rom = any(SEC.match(x)["r"] or SEC.match(x)["p"] for x in ls if SEC.match(x))
    out, intro = [], [x for x in ls[:start] if len(x) > 60]
    if intro:
        out.append({"article": "", "title": "Phần mở đầu", "body": intro})
    for x in ls[start:]:
        m = SEC.match(x)
        if m and ((m["r"] or m["p"]) if rom else m["n"]):
            k = m["r"] or m["p"] or m["n"]
            t = re.split(r"(?<=[.;:])\s", m["t"])[0][:200].strip(" .:;")
            out.append({"article": "", "title": f"Mục {k}" + (f". {t}" if t else ""), "body": [x]})
        elif out:
            out[-1]["body"].append(x)
        else:
            out.append({"article": "", "title": "Phần mở đầu", "body": [x]})
    return out


ATTACH = re.compile(r"^(BẢN )?(QUY CHẾ|QUY ĐỊNH|ĐIỀU LỆ|NỘI QUY|QUY TRÌNH|HƯỚNG DẪN|QUY CHUẨN|QUY TẮC|CHẾ ĐỘ|DANH MỤC|CHÍNH SÁCH)\b", re.I)


def segments(lines):
    """Quy chế, quy định "ban hành kèm theo" đánh số lại từ Điều 1: tách thành phần riêng, không để lẫn vào văn bản chính."""
    cuts, seen, depth = [], False, 0
    for i, x in enumerate(lines):
        m = ART.match(x)
        if m and depth == 0:
            if m[1] == "1" and seen:
                lo = max(cuts[-1][0] + 1 if cuts else 0, i - 60)
                h = [j for j in range(lo, i) if ATTACH.match(lines[j]) and len(lines[j]) < 200 and (lines[j].isupper() or re.match(r"^(Bản )?(Quy|Điều lệ|Nội quy|Chế độ|Hướng)", lines[j]) and any("kèm theo" in z.lower() for z in lines[j:i]))]
                if h:
                    cuts.append((h[0], ATTACH.match(lines[h[0]])[2].capitalize()))
            seen = True
        depth = max(0, depth + x.count("“") - x.count("”"))
    out, a, lab = [], 0, ""
    for j, l in cuts:
        out.append((lab, lines[a:j])); a, lab = j, f"{l} kèm theo"
    return out + [(lab, lines[a:])]


DUTY = re.compile(r"chịu trách nhiệm (thi hành|thực hiện|tổ chức thực hiện)|căn cứ quyết định thi hành", re.I)
SIGN = re.compile(r"\n\(?(Đã ký|đã ký|ĐÃ KÝ)\)?\W*(\n.*)?$", re.S)


def broken(text):
    """Chữ hỏng: bảng mã TCVN3/VNI chưa chuyển, ký tự thay thế, hoặc gần như không có dấu tiếng Việt."""
    n = len(re.findall(r"[^\W\d_]", text)) or 1
    return "\ufffd" in text or len(VOWEL.findall(text)) / n < 0.04 or len(re.findall(r"[µ¸¶·¹¨»¾¼½Æ©ÊÇÈÉË®Ì¬­]", text)) / n > 0.03


def work(row):
    meta, html = row
    try:
        lines, parts = text_of(html), []
        for lab, seg in segments(lines):
            arts = split_articles(seg)
            parts.append((lab, arts or ([] if lab else split_sections(seg))))
    except Exception as e:
        return meta, f"lỗi: {type(e).__name__}", []
    out, seen = [], set()
    amend = bool(AMEND.search(meta["doc"]))
    loose = meta["type"] in ("Quyết định", "Chỉ thị", "Nghị quyết")
    for lab, arts in parts:
        doc = meta["doc"] + (f" — {lab}" if lab else "")
        for a in arts:
            body = SIGN.sub("", "\n".join(a["body"]).strip() + "\n").strip()
            if a["title"] and a["body"] and a["body"][0].strip() == a["title"]:
                body = body[len(a["title"]):].strip()
            if loose and len(a["title"] + body) < 700 and DUTY.search(a["title"] + " " + body) and not re.search(r"hiệu lực|bãi bỏ|thay thế", a["title"] + body):
                continue  # "Chánh Văn phòng, Giám đốc các Sở... chịu trách nhiệm thi hành": không có quy định nào, chỉ gây nhiễu
            for head, part in pieces({"body": body.split("\n")}, amend and not lab):
                title = (a["title"] + (f" ({head})" if head else "")).strip()
                top = f"Điều {a['article']}. {title}" if a["article"] else title
                text = f"{top}\n".replace(". \n", ".\n") + "\n".join(part)
                if PRIVATE.search(text):
                    text = scrub(text)
                if len(text.strip()) >= 40 and text not in seen:
                    seen.add(text)
                    out.append({**meta, "doc": doc, "article": a["article"], "title": title, "text": text.strip()})
    if not out:
        return meta, "không có nội dung (nguồn chỉ có ảnh hoặc PDF)", []
    if broken(" ".join(x["text"] for x in out)):
        return meta, "chữ hỏng bảng mã", []
    return meta, "", out


def number(s):
    s = re.sub(r"\s+", " ", s.replace("Ð", "Đ").replace("ð", "đ").replace("'", "")).strip(' ."')
    s = re.sub(r"^(ban nhap|(Nghị quyết|Quyết định|Chỉ thị|Thông tư|Nghị định|Luật)?\s*(số|Số)\s*:?)\s*(?=\d)", "", s)
    return re.sub(r"\.sua$|^[.,](?=\d)", "", s).strip()


def name_of(r, org=""):
    t = re.sub(r"\s+", " ", r.title.replace("Ð", "Đ")).strip()
    t = re.sub(r"\s*(số\s*:?\s*)?" + re.escape(r.so_ky_hieu.strip()) + r"\s*", " ", t, flags=re.I).strip()
    if t.isupper():
        t = t.lower()
    kind = r.loai_van_ban
    if t.lower().startswith(kind.lower()):
        t = t[len(kind):].strip()
    t = re.sub(r"^(số|năm \d{4})\s*", "", t).strip(" -:.,")
    t = re.sub(r"^(về việc|v/v)\s*:?\s*", "", t, flags=re.I)
    if kind in ("Luật", "Bộ luật", "Pháp lệnh", "Hiến pháp"):
        t = t[:1].upper() + t[1:] if t else t
        return f"{kind} {t}".strip()
    return f"{kind}{f' của {org}' if org else ''}: {t[:1].upper() + t[1:]}"


def org_of(s):
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"\bTỉnh\b", "tỉnh", re.sub(r"\bThành phố\b", "thành phố", s))


def main():
    import pandas as pd
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True, help="thư mục ra: trung-uong, dia-phuong, het-hieu-luc .jsonl và bao-cao.json")
    ap.add_argument("--today", default=date.today().isoformat())
    a = ap.parse_args()
    m = pd.read_parquet(f"{a.src}/metadata.parquet").fillna("").drop_duplicates("id")
    for c, s in (("issued", "ngay_ban_hanh"), ("effective", "ngay_co_hieu_luc"), ("expires", "ngay_het_hieu_luc")):
        m[c] = m[s].map(d)
    m["so_ky_hieu"] = m.so_ky_hieu.map(number)
    m["central"] = m.pham_vi.isin(["Trung ương", "Toàn quốc"]) | ~m.co_quan_ban_hanh.str.contains(r"UBND|HĐND|Ủy ban nhân dân|Uỷ ban nhân dân|Hội đồng nhân dân", case=False)
    norm = m.so_ky_hieu.str.contains(NORMNO.pattern)
    single = m.title.str.contains(SINGLE.pattern, flags=re.I) & ~m.title.str.contains(r"quy chế|quy định (về|chi tiết|mức|chức năng)", case=False)
    decide = m.loai_van_ban.isin(["Quyết định", "Chỉ thị", "Nghị quyết"])
    keep = (m.so_ky_hieu != "") & (~decide | ~single & (norm | m.title.str.contains(REGUL.pattern, flags=re.I)))
    keep &= (m.central & m.loai_van_ban.isin(CENTRAL)) | (~m.central & m.loai_van_ban.isin(LOCAL))
    dead = m.tinh_trang_hieu_luc.isin(["Hết hiệu lực toàn bộ", "Không còn phù hợp"]) | ((m.expires != "") & (m.expires <= a.today) & (m.tinh_trang_hieu_luc != "Hết hiệu lực một phần"))
    unsure = m.tinh_trang_hieu_luc.isin(["Chưa xác định", "Ngưng hiệu lực", "Ngưng hiệu lực một phần"]) & (m.loai_van_ban != "Văn bản hợp nhất")
    m["tier"] = ""
    m.loc[keep & m.central & ~dead & ~unsure, "tier"] = "trung-uong"
    m.loc[keep & ~m.central & ~dead & ~unsure, "tier"] = "dia-phuong"
    m.loc[keep & m.central & dead, "tier"] = "het-hieu-luc"
    print(m.tier.value_counts().to_dict(), flush=True)

    # văn bản khác đã "thay thế" nó nhưng nguồn vẫn ghi còn hiệu lực: giữ lại, nhưng phải cảnh báo
    r = pd.read_parquet(f"{a.src}/relationships.parquet")
    r = r[r.relationship == "Thay thế"].merge(m[["id", "loai_van_ban", "so_ky_hieu", "issued", "effective"]], left_on="doc_id", right_on="id")
    rank = {"Hiến pháp": 6, "Bộ luật": 5, "Luật": 5, "Nghị quyết": 4, "Pháp lệnh": 4, "Nghị định": 3, "Quyết định": 2, "Thông tư liên tịch": 2, "Thông tư": 2}
    words = lambda t: set(re.findall(r"\w+", t.lower())) - set("số của về việc ban hành quy định một điều luật nghị thông tư quyết và các cho theo có trong ngày năm tháng tại hướng dẫn thi thực hiện bộ chi tiết sửa đổi bổ sung".split())
    kinds, by, name = dict(zip(m.id, m.loai_van_ban)), {}, dict(zip(m.id, m.title))
    for x in r.itertuples():  # nguồn có chỗ ghi nhầm nghị định "thay thế" luật: chỉ nhận văn bản ngang hoặc cao hơn
        if x.effective and x.effective <= a.today and rank.get(x.loai_van_ban, 1) >= rank.get(kinds.get(x.other_doc_id), 1) and kinds.get(x.other_doc_id) not in ("Luật", "Bộ luật", "Hiến pháp"):
            p, q = words(name.get(x.doc_id, "")), words(name.get(x.other_doc_id, ""))
            if len(p & q) < 0.35 * max(1, min(len(p), len(q))):
                continue  # quan hệ ghi nhầm hai văn bản khác hẳn nhau
            by[x.other_doc_id] = f"{x.loai_van_ban} số {x.so_ky_hieu}"
    meta = {}
    for x in m[m.tier != ""].itertuples():
        org = "" if x.central else org_of(x.co_quan_ban_hanh)
        st = {"Chưa xác định": "Bản hợp nhất, dùng để tra cứu"}.get(x.tinh_trang_hieu_luc, x.tinh_trang_hieu_luc) if x.tier != "het-hieu-luc" else "Hết hiệu lực toàn bộ"
        if x.tier != "het-hieu-luc" and x.id in by and st == "Còn hiệu lực":
            st = f"Cần kiểm tra hiệu lực: đã có {by[x.id]} thay thế toàn bộ hoặc một phần"
        kind = "Thông tư liên tịch" if x.loai_van_ban == "Thông tư liên bộ" else x.loai_van_ban
        z = {"doc_id": x.id, "number": f"Hiến pháp {x.issued[:4]}" if kind == "Hiến pháp" else x.so_ky_hieu, "type": kind, "doc": name_of(x, org), "issued": x.issued, "effective": x.effective, "status": st,
             "_t": x.tier, "_k": "|".join([re.sub(r"\s", "", x.so_ky_hieu).upper(), kind] + ([] if x.central and re.search(r"/(19|20)\d\d/", x.so_ky_hieu) else [x.issued, org]))}
        if x.expires: z["expires"] = x.expires
        if org: z["org"] = org
        elif not re.search(r"/(QH|UBTVQH|NĐ|PL)", x.so_ky_hieu): z["org"] = org_of(x.co_quan_ban_hanh)
        meta[x.id] = z

    def rows():
        f = pq.ParquetFile(f"{a.src}/content.parquet")
        for g in range(f.num_row_groups):
            t = f.read_row_group(g)
            t = t.filter(pc.is_in(t["id"], value_set=pa.array(list(meta))))
            for x in t.to_pylist():
                yield meta[x["id"]], x["content_html"] or ""

    best, skip = {}, Counter()
    with Pool() as p:
        for mt, err, arts in p.imap_unordered(work, rows(), chunksize=16):
            if err:
                skip[mt["_t"] + ": " + err] += 1
                continue
            k, size = (mt["_t"], mt["_k"]), sum(len(x["text"]) for x in arts)
            if k not in best or size > best[k][0]:
                skip[mt["_t"] + ": trùng số hiệu"] += k in best
                best[k] = (size, arts)
            else:
                skip[mt["_t"] + ": trùng số hiệu"] += 1
    live = {k for t, k in best if t == "trung-uong"}
    os.makedirs(a.out, exist_ok=True)
    with open(f"{a.out}/trang-thai.jsonl", "w") as f:  # tình trạng của mọi văn bản, kể cả văn bản nguồn không có chữ
        for k, z in meta.items():
            f.write(json.dumps({**{q: v for q, v in z.items() if q[0] != "_"}, "tier": z["_t"], "co_chu": (z["_t"], z["_k"]) in best}, ensure_ascii=False) + "\n")
    rep = {"bo_qua": dict(skip.most_common())}
    for t in ("trung-uong", "dia-phuong", "het-hieu-luc"):
        n = c = nd = 0
        with open(f"{a.out}/{t}.jsonl", "w") as f:
            for k in sorted(k for k in best if k[0] == t):
                if t == "het-hieu-luc" and k[1] in live:
                    continue
                nd += 1
                for x in best[k][1]:
                    x = {q: v for q, v in x.items() if q[0] != "_"}
                    f.write(json.dumps(x, ensure_ascii=False) + "\n")
                    n += 1; c += len(x["text"])
        rep[t] = {"van_ban": nd, "muc": n, "trieu_ky_tu": round(c / 1e6, 1)}
    json.dump(rep, open(f"{a.out}/bao-cao.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
