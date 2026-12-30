#!/usr/bin/env python3
"""Tải văn bản quy phạm pháp luật từ Công báo điện tử nước CHXHCN Việt Nam (https://congbao.chinhphu.vn).

    python scripts/fetch_congbao.py list <thư mục> [ngày bắt đầu, mặc định 2025-01-01] [loại ...]
    python scripts/fetch_congbao.py get  <thư mục> [trang-thai.jsonl]   # có trang-thai: chỉ tải văn bản kho chưa có chữ

`list` ghi danh mục vào list.jsonl; `get` tải bản PDF có chữ ký số của các văn bản quy phạm pháp luật. Chạy lại là tiếp tục.
"""
import html, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

B = "https://congbao.chinhphu.vn"
# theo LOẠI văn bản, không theo cơ quan: các bộ đã sáp nhập (GTVT, TTTT, KHĐT, LĐTBXH...) không còn trong danh mục cơ quan
ORG = ("luat-l13 hien-phap-l26 phap-lenh-l14 nghi-dinh-l1 nghi-quyet-l6 nghi-quyet-lien-tich-l28 thong-tu-l3 thong-tu-lien-tich-l5 "
       "thong-tu-lien-bo-l68 quyet-dinh-l2 chi-thi-l4 van-ban-hop-nhat-l7 quoc-hoi-c31").split()
# chỉ văn bản quy phạm pháp luật: có năm trong số hiệu, đúng loại
NORM = re.compile(r"^\d+/20\d\d/(QH\d+|UBTVQH\d+|PL-UBTVQH\d+|NĐ-CP|NQ-CP|QĐ-TTg|TT-[A-ZĐ]+|TTLT-.+|NQ-HĐTP|NQLT.*|QĐ-B[A-ZĐ]+|CT-[A-ZĐ]+)$|^\d+/NQ-UBTVQH\d+$|^\d+/(?:20\d\d/)?VBHN-[A-ZĐ-]+$")
PEOPLE = re.compile(r"\b(bầu|miễn nhiệm|bổ nhiệm|phê chuẩn|bãi nhiệm|nhân sự|chất vấn|chỉ định|điều động|kỷ luật|khen thưởng|số lượng (?:Thứ trưởng|Phó)|cho thôi|tạm đình chỉ|danh sách)\b|thành lập (Hội đồng bầu cử|Ủy ban dự thảo)", re.I)  # nghị quyết nhân sự: không phải quy định chung, có tên người
iso = lambda s: "-".join(reversed(s.split("/"))) if s else ""


def kind(x):
    t = re.match(r"(Văn bản hợp nhất|Chỉ thị|Luật|Nghị định|Nghị quyết liên tịch|Nghị quyết|Pháp lệnh|Quyết định|Thông tư liên tịch|Thông tư)", x["name"])
    k = t.group(1) if t else ""
    return "Bộ luật" if k == "Luật" and re.search(r"QH\d+ bộ luật ", x["name"]) else k


def get(url, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    raise err


def items(page):
    for b in re.split(r'<div class="item--vb event--btn" data-id="', html.unescape(page))[1:]:
        num, day = re.search(r"Ký hiệu:\s*([^<]+?)\s*<", b), re.search(r"\[Ban hành:\s*([\d/]+)\]", b)
        t = re.search(r'<a href="(/van-ban/[^"#]+)" title="([^"]*)" class="sapo"', b)
        if num and day and t:
            eff = re.search(r"\[Hiệu lực:\s*([\d/]+)\]", b)
            raw = re.sub(r"\s+", "", num.group(1))
            yield {"id": b.split('"', 1)[0], "raw": raw, "number": raw.replace("/1016/QH16", "/2026/QH16"),  # nguồn gõ nhầm 42/1016/QH16
                   "name": re.sub(r"\s+", " ", t.group(2)).strip(), "url": B + t.group(1),
                   "issued": iso(day.group(1)), "effective": iso(eff.group(1)) if eff else ""}


def list_org(org, since):
    out, old, seen, p = [], 0, set(), 1
    page = lambda p: list(items(get(f"{B}/van-ban-dang-cong-bao/{org}{'' if p == 1 else f'/trang-{p}'}.htm").decode("utf-8", "ignore")))
    with ThreadPoolExecutor(6) as ex:
        while old < 2 and p < 3000:
            for a in ex.map(page, range(p, p + 12)):
                a = [x for x in a if x["id"] not in seen]  # quá trang cuối thì cổng trả lại trang 1
                seen |= {x["id"] for x in a}
                out += [x for x in a if x["issued"] >= since]
                old = old + 1 if all(x["issued"] < since for x in a) else 0  # danh mục không xếp tuyệt đối theo ngày
            p += 12
    print(org, p, "trang", len(out), "văn bản", flush=True)
    return out


def main():
    cmd, d = sys.argv[1:3]
    os.makedirs(d + "/pdf", exist_ok=True)
    if cmd == "list":
        since = (sys.argv[3:] or ["2025-01-01"])[0]
        a = {x["id"]: x for o in (sys.argv[4:] or ORG) for x in list_org(o, since)}
        with open(d + "/list.jsonl", "w") as f:
            for x in a.values():
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
        return print(len(a), "văn bản")
    todo = [x for x in (json.loads(l) for l in open(d + "/list.jsonl")) if NORM.match(x["number"]) and not (kind(x) == "Nghị quyết" and PEOPLE.search(x["name"]))]
    if len(sys.argv) > 3:
        nz = lambda n: re.sub(r"\s", "", re.sub(r"^0+(?=\d)", "", n.upper()))
        have = {nz(r["number"]) for r in map(json.loads, open(sys.argv[3])) if r["co_chu"] and r["tier"] != "dia-phuong"}
        new = {}
        for x in sorted(todo, key=lambda x: x["issued"]):  # văn bản hợp nhất: chỉ cần bản mới nhất của mỗi văn bản gốc
            if kind(x) == "Văn bản hợp nhất":
                new[re.sub(r"\W+", " ", re.sub(r"^.*?" + re.escape(x["raw"]), "", x["name"])).strip().lower()] = x
            elif nz(x["number"]) not in have:
                new[x["id"]] = x
        todo = list(new.values())
    todo.sort(key=lambda x: x["issued"], reverse=True)  # văn bản mới trước
    print(len(todo), "văn bản cần tải", flush=True)

    def one(x):
        p = f"{d}/pdf/{x['id']}.pdf"
        if os.path.exists(p):
            return 0
        try:
            u = re.search(r'https://congbaocdn\.chinhphu\.vn/[^"\s]+?_signed\.pdf|https://congbaocdn\.chinhphu\.vn/[^"\s]+?\.pdf', html.unescape(get(x["url"]).decode("utf-8", "ignore")))
            b = get(u.group()) if u else b""
            if not b.startswith(b"%PDF"):
                raise ValueError("không có PDF")
            open(p + ".tmp", "wb").write(b); os.replace(p + ".tmp", p); return 0
        except Exception as e:
            print("lỗi", x["number"], x["url"], e, flush=True); return 1
    with ThreadPoolExecutor(8) as ex:
        print("lỗi:", sum(ex.map(one, todo)))


if __name__ == "__main__":
    main()
