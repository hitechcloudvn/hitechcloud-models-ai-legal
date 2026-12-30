#!/usr/bin/env python3
"""Ghi data/manifest.json: mỗi tệp dữ liệu kèm nguồn, giấy phép, ngày thu thập, số mục và SHA256. Chạy sau khi dữ liệu đổi."""
import glob, hashlib, json, lzma, os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LAW = "Văn bản quy phạm pháp luật, không thuộc phạm vi bảo hộ quyền tác giả (Điều 15 Luật Sở hữu trí tuệ)"
SRC = {
    "corpus/van-ban": (["Cơ sở dữ liệu quốc gia về văn bản pháp luật (vbpl.vn), qua bộ th1nhng0/vietnamese-legal-documents (CC BY 4.0)", "Công báo điện tử congbao.chinhphu.vn"], LAW),
    "corpus/hitechcloud": (["Văn bản HiTechCloud đã công bố"], "Của HiTechCloud"),
    "mo-rong/": (["Cơ sở dữ liệu quốc gia về văn bản pháp luật (vbpl.vn), qua bộ th1nhng0/vietnamese-legal-documents (CC BY 4.0)"], LAW),
    "gov/gov-proc": (["Cổng Dịch vụ công quốc gia, qua bộ tmquan/dichvucong-gov-vn (CC BY 4.0)", "Cổng dịch vụ công thuế dichvucong.gdt.gov.vn"], "CC BY 4.0; phần thuế là thủ tục hành chính công khai"),
    "gov/gov-stat": (["Cục Thống kê, pxweb.nso.gov.vn"], "Số liệu thống kê nhà nước công bố, dẫn nguồn khi dùng"),
    "gov/gov-qa-cp": (["Cổng TTĐT Chính phủ, chinhsachonline.chinhphu.vn"], "Trả lời công khai của cơ quan nhà nước, dẫn nguồn khi dùng; đã bỏ tên người hỏi"),
    "gov/gov-qa.": (["Câu hỏi: phuocsang/hoidap-thuvienphapluat-200k (nhãn MIT) và Zalo AI Legal Text Retrieval (MIT); căn cứ: kho luật này"], "Chỉ gồm câu hỏi và số hiệu Điều; không chứa lời giải của bên biên tập"),
    "gov/gov-admin": (["Cổng thông tin điện tử của các bộ, ngành, tỉnh"], "Tài liệu hành chính công khai, dẫn nguồn khi dùng"),
    "sft": (["Dựng bằng scripts/build_sft.py từ các bộ trên"], "Apache 2.0 cho phần dựng; lời văn luật như trên"),
}


def one(p):
    n, c, d = 0, Counter(), []
    for l in lzma.open(p, "rt", encoding="utf-8"):
        r = json.loads(l); n += 1; c.update(r.get("bo") or []); d.append(r.get("collected") or r.get("date") or r.get("issued") or "")
    k = os.path.relpath(p, R + "/data"); s, lic = next(v for q, v in SRC.items() if k.startswith(q))
    days = [x for x in d if "1945" <= x[:4] <= "2027"]
    return k, {"muc": n, "byte": os.path.getsize(p), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(), "nguon": s, "giay_phep": lic, **({"moi_nhat": max(days)} if days else {}), **({"theo_bo": dict(c.most_common())} if c else {})}


if __name__ == "__main__":
    F = sorted(glob.glob(f"{R}/data/**/*.jsonl.xz", recursive=True))
    with ProcessPoolExecutor() as ex: files = dict(ex.map(one, F))
    json.dump({"phien_ban": open(f"{R}/VERSION").read().strip(), "tong_muc": sum(v["muc"] for v in files.values()), "tep": files}, open(f"{R}/data/manifest.json", "w"), ensure_ascii=False, indent=1)
    print(len(files), "tệp,", sum(v["muc"] for v in files.values()), "mục,", round(sum(v["byte"] for v in files.values()) / 1e6), "MB")
