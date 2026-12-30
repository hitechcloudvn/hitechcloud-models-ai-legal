#!/usr/bin/env python3
"""GOV-PROC (thủ tục hành chính) và GOV-STAT (số liệu thống kê), cùng dạng dòng với kho luật để dùng chung chỉ mục.

    python scripts/build_gov.py --dvc work/dvc/procedures.parquet --thong-ke work/thong-ke.jsonl
"""
from itertools import chain
import argparse, html, json, lzma, os, re, sys, unicodedata
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hitechcloud_legal.text import scrub
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PARTS = [("Trình tự thực hiện", ["execution_steps"]), ("Thành phần hồ sơ", ["profile_components"]), ("Thời hạn, cách nộp và phí", ["execution_methods", "fees"]),
         ("Yêu cầu, điều kiện và kết quả", ["requirements_conditions", "results"]), ("Căn cứ pháp lý", ["legal_basis"])]
HEAD = {"execution_methods": "Cách thức và thời hạn giải quyết", "fees": "Phí, lệ phí", "requirements_conditions": "Yêu cầu, điều kiện", "results": "Kết quả"}
WAY = {"ONLINE": "Nộp trực tuyến", "OFFLINE": "Nộp trực tiếp", "DIRECT": "Nộp trực tiếp", "IN_PERSON": "Nộp trực tiếp", "POSTAL": "Nộp qua bưu chính", "POST": "Nộp qua bưu chính"}
UNIT = {"WORKING_DAY": "ngày làm việc", "DAY": "ngày", "HOUR": "giờ", "WORKING_HOUR": "giờ làm việc", "MONTH": "tháng", "YEAR": "năm", "MINUTE": "phút"}


def clean(s):
    s = unicodedata.normalize("NFC", str(s or "")).replace("\xa0", " ")
    s = re.sub(r"^([A-Z_]+) — ", lambda m: WAY.get(m[1], m[1]) + ": ", s, flags=re.M)
    s = re.sub(r"(\d+) ([A-Z]+(?:_[A-Z]+)*)(?= — |$|\n)", lambda m: f"{m[1]} {UNIT.get(m[2], m[2])}", s)
    s = re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", s)).strip()
    return "" if s.lower() in ("không", "không có", "none", "nan", "") else s


def cut(s, n=3500):
    out, buf = [], ""
    for l in s.split("\n"):
        while len(l) > n:  # đoạn quá dài: cắt ở dấu câu
            i = max(l.rfind(x, 0, n) for x in (". ", "; ", ", ")); i = i + 1 if i > n // 2 else n
            if buf: out.append(buf); buf = ""
            out.append(l[:i]); l = l[i:].strip()
        if buf and len(buf) + len(l) > n: out.append(buf); buf = ""
        buf += ("\n" if buf else "") + l
    return out + ([buf] if buf else [])


def procedures(path):
    import pandas as pd
    d = pd.read_parquet(path).fillna("")
    for r in d.sort_values("scraped_at").drop_duplicates("code", keep="last").sort_values("code").to_dict("records"):
        name, org = clean(r["procedure_name"]).rstrip("."), clean(r["department_promulgate"])
        lv = [t for f, t in (("is_ministry", "cấp bộ"), ("is_province", "cấp tỉnh"), ("is_ward", "cấp xã")) if str(r[f]) == "True"]
        for title, cols in PARTS:
            body = []
            for c in cols:
                v = clean(r[c])
                if c == "legal_basis":  # nguồn viết dính "TT-BCAngày"
                    v = re.sub(r"(?<=[A-ZĐ])\s*(?=ngày \d|Ngày \d)", " ", v)
                if v: body.append((HEAD[c] + ":\n" if c in HEAD else "") + v)
            t = cut(scrub("\n".join(body)))
            for i, b in enumerate(t):
                tt = title + (f" (phần {i + 1}/{len(t)})" if len(t) > 1 else "")
                yield {"doc_id": "dvc-" + str(r["code"]), "number": str(r["code"]), "type": "Thủ tục hành chính", "doc": f"Thủ tục: {name}", "issued": "", "effective": "",
                       "status": f"Theo Cổng Dịch vụ công quốc gia, thu thập {str(r['scraped_at'])[:10]}", "article": "", "title": tt,
                       "text": f"{tt}\nThủ tục: {name}" + (f" ({', '.join(lv)})" if lv else "") + "\n" + b, "url": r["source_url"], "org": org, "bo": ["GOV-PROC"], "nhom": clean(r["category_name"])}


TAXH = re.compile(r"^(Trình tự thực hiện|Cách thức thực hiện|Thành phần,? số lượng hồ sơ|Thành phần hồ sơ|Thời hạn giải quyết|Đối tượng thực hiện[^:]*|Cơ quan (?:giải quyết|thực hiện)[^:]*|Kết quả thực hiện[^:]*|Lệ phí[^:]*|Phí[^:]*|Tên mẫu đơn[^:]*|Yêu cầu,? điều kiện[^:]*|Căn cứ pháp lý[^:]*)\s*:\s*(.*)$")


def tax(path):
    for r in (json.loads(l) for l in open(path)):
        sec, cur = [], None
        for l in clean(r["text"].split("\nQuay lại\n")[0]).split("\n"):
            m = TAXH.match(l)
            if m: cur = [m[1], [m[2]] if m[2] else []]; sec.append(cur)
            elif cur: cur[1].append(l)
        for t, b in sec:
            parts = cut(scrub("\n".join(b)))
            for i, x in enumerate(parts):
                if len(x) < 3: continue
                tt = t + (f" (phần {i + 1}/{len(parts)})" if len(parts) > 1 else "")
                yield {"doc_id": "thue-" + r["code"], "number": r["code"], "type": "Thủ tục hành chính", "doc": f"Thủ tục: {r['title']}", "issued": "", "effective": "", "status": f"Theo Cổng dịch vụ công thuế, thu thập {r['collected']}",
                       "article": "", "title": tt, "text": f"{tt}\nThủ tục: {r['title']}\n{x}", "url": r["url"], "org": "Cục Thuế", "bo": ["GOV-PROC", "GOV-FIN"], "nhom": "Thuế"}


# trang giới thiệu tổ chức, quy trình, hướng dẫn thì giữ; tin tức, hội nghị, danh sách liên kết thì bỏ
KEEP = re.compile(r"chức năng|nhiệm vụ,? quyền hạn|cơ cấu tổ chức|quy trình|hướng dẫn|thủ tục|điều kiện tự nhiên|đơn vị hành chính|giới thiệu chung|tổng quan|hỏi[ -]*đáp|câu hỏi", re.I)
NEWS = re.compile(r"hội nghị|tổng kết|phát động|tập huấn|khai mạc|đại hội|hội thảo|kỷ niệm|thăm|trao (?:giải|tặng|quyết định)|kiểm tra|dự thảo|lấy ý kiến|đề xuất|tin tức|sự kiện|marketing|quảng cáo|đẩy mạnh|tăng cường|triển khai|kết quả|danh sách|chuyên mục|trang \d+|cải cách|công bố|năm 20\d\d|đăng tải|tuyển|mời|thông báo", re.I)


CLEAN = {"vnnic.vn", "sav.gov.vn", "kcb.vn", "btgcp.gov.vn", "nso.gov.vn", "mst.gov.vn", "www.bocongan.gov.vn", "thanhtra.gov.vn", "mae.gov.vn"}  # các cổng tách được đúng thân bài; cổng tỉnh lẫn dải tin chạy nên không dùng


def portal(path):
    seen = set()
    for r in (json.loads(l) for l in open(path)):
        if r["host"] not in CLEAN: continue
        r["title"] = html.unescape(r["title"]); t, L = re.split(r"\s+[|–]\s+", r["title"])[0].strip(), [l for l in r["text"].split("\n") if len(l) > 1]
        body = "\n".join(L); links = sum(len(l) < 60 for l in L) / max(1, len(L))
        if not KEEP.search(t) or NEWS.search(t) or len(body) < 800 or links > .6 or t.lower() in seen or not 12 < len(t) < 220: continue
        seen.add(t.lower()); b = scrub(re.sub(r"(?m)^(?:A[−-]A\+|Đọc bài viết|In bài|Gửi email|Chia sẻ|Bỏ qua đến nội dung chính).*$\n?", "", body)); parts = cut(clean(b))
        for i, x in enumerate(parts[:30]):
            tt = t + (f" (phần {i + 1}/{len(parts)})" if len(parts) > 1 else "")
            yield {"doc_id": "cong-" + r["url"], "number": r["host"], "type": "Tài liệu cơ quan nhà nước", "doc": t, "issued": "", "effective": "", "status": f"Đăng trên {r['host']}, thu thập {r['collected']}", "article": "", "title": tt, "text": f"{tt}\n{x}", "url": r["url"], "org": r["host"], "bo": ["GOV-ADMIN"]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dvc"); ap.add_argument("--thong-ke"); ap.add_argument("--thue"); ap.add_argument("--cong"); a = ap.parse_args()
    os.makedirs(f"{R}/data/gov", exist_ok=True)
    for name, rows in (("gov-proc", chain(procedures(a.dvc), tax(a.thue) if a.thue else []) if a.dvc else None), ("gov-admin", portal(a.cong) if a.cong else None), ("gov-stat", ({**json.loads(l), "bo": ["GOV-STAT"]} for l in open(a.thong_ke)) if a.thong_ke else None)):
        if rows is None: continue
        rows = list(rows)
        with lzma.open(f"{R}/data/gov/{name}.jsonl.xz", "wt", preset=9, encoding="utf-8") as f:
            for r in rows: f.write(json.dumps({k: v for k, v in r.items() if v != "" or k in ("article", "title")}, ensure_ascii=False) + "\n")
        print(name, len({r["doc_id"] for r in rows}), "nguồn", len(rows), "mục", round(sum(len(r["text"]) for r in rows) / 1e6, 1), "triệu ký tự", max(len(r["text"]) for r in rows))


if __name__ == "__main__":
    main()
