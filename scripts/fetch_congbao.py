#!/usr/bin/env python3
"""Tải văn bản quy phạm pháp luật từ Công báo điện tử nước CHXHCN Việt Nam (https://congbao.chinhphu.vn).

    python scripts/fetch_congbao.py list <thư mục> [ngày bắt đầu, mặc định 2025-01-01]
    python scripts/fetch_congbao.py get  <thư mục>

`list` ghi danh mục vào list.jsonl; `get` tải bản PDF có chữ ký số của các văn bản quy phạm pháp luật. Chạy lại là tiếp tục.
"""
import html, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

B = "https://congbao.chinhphu.vn"
ORG = ("quoc-hoi-c31 uy-ban-thuong-vu-quoc-hoi-c28 chinh-phu-c1 thu-tuong-chinh-phu-c2 bo-cong-an-c26 bo-cong-thuong-c3 bo-dan-toc-va-ton-giao-c168 "
       "bo-giao-duc-va-dao-tao-c4 bo-khoa-hoc-va-cong-nghe-c13 bo-ngoai-giao-c22 bo-nong-nghiep-va-moi-truong-c167 bo-noi-vu-c5 bo-quoc-phong-c17 "
       "bo-tai-chinh-c10 bo-tu-phap-c15 bo-van-hoa-the-thao-va-du-loch-c23 bo-xay-dung-c16 bo-y-te-c25 ngan-hang-nha-nuoc-viet-nam-c7 "
       "thanh-tra-chinh-phu-c29 van-phong-chinh-phu-c30 hoi-dong-tham-phan-toa-an-nhan-dan-toi-cao-c44 chanh-an-toa-an-nhan-dan-toi-cao-c24 "
       "vien-truong-vien-kiem-sat-nhan-dan-toi-cao-c27 tong-kiem-toan-nha-nuoc-c49").split()
# chỉ văn bản quy phạm pháp luật: có năm trong số hiệu, đúng loại
NORM = re.compile(r"^\d+/20\d\d/(QH\d+|UBTVQH\d+|PL-UBTVQH\d+|NĐ-CP|NQ-CP|QĐ-TTg|TT-[A-ZĐ]+|TTLT-.+|NQ-HĐTP|NQLT.*)$")
iso = lambda s: "-".join(reversed(s.split("/"))) if s else ""


def kind(x):
    t = re.match(r"(Luật|Nghị định|Nghị quyết liên tịch|Nghị quyết|Pháp lệnh|Quyết định|Thông tư liên tịch|Thông tư)", x["name"])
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
    out, old, seen = [], 0, set()
    for p in range(1, 400):
        a = list(items(get(f"{B}/van-ban-dang-cong-bao/{org}{'' if p == 1 else f'/trang-{p}'}.htm").decode("utf-8", "ignore")))
        a = [x for x in a if x["id"] not in seen]  # cơ quan ít văn bản: trang quá số cuối trả lại trang 1
        seen |= {x["id"] for x in a}
        out += [x for x in a if x["issued"] >= since]
        old = old + 1 if all(x["issued"] < since for x in a) else 0  # danh mục không xếp tuyệt đối theo ngày
        if not a or old >= 2:
            break
    print(org, p, "trang", len(out), "văn bản", flush=True)
    return out


def main():
    cmd, d = sys.argv[1:3]
    os.makedirs(d + "/pdf", exist_ok=True)
    if cmd == "list":
        since = (sys.argv[3:] or ["2025-01-01"])[0]
        with ThreadPoolExecutor(5) as ex:
            a = {x["id"]: x for r in ex.map(lambda o: list_org(o, since), ORG) for x in r}
        with open(d + "/list.jsonl", "w") as f:
            for x in a.values():
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
        return print(len(a), "văn bản")
    todo = [x for x in (json.loads(l) for l in open(d + "/list.jsonl")) if NORM.match(x["number"])]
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
    with ThreadPoolExecutor(5) as ex:
        print("lỗi:", sum(ex.map(one, todo)))


if __name__ == "__main__":
    main()
