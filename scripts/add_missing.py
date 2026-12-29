#!/usr/bin/env python3
"""Bổ sung các luật mà bản vbpl chỉ có PDF rỗng. Lấy nguyên văn luật từ tmquan/thuvienphapluat-vn-vbpl
(chỉ dùng văn bản quy phạm pháp luật, là đối tượng không được bảo hộ quyền tác giả theo Điều 15 Luật SHTT)."""
import json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from build_corpus import split_articles

MISSING = {  # số hiệu: (tên, điều kiện lọc, ban hành, hiệu lực, tình trạng)
    "31/2024/QH15": ("Luật Đất đai", "\"doc_number\"='31/2024/QH15'", "2024-01-18", "2024-08-01", "Hết hiệu lực một phần"),
    "48/2024/QH15": ("Luật Thuế giá trị gia tăng", "\"doc_number\"='48/2024/QH15'", "2024-11-26", "2025-07-01", "Hết hiệu lực một phần"),
    "105/2025/QH15": ("Luật Giám định tư pháp", "\"doc_number\"='105/2025/QH15'", "2025-12-05", "2026-05-01", "Còn hiệu lực"),
    "63/2025/QH15": ("Luật Tổ chức Chính phủ", "\"doc_number\"='63/2025/QH15'", "2025-02-18", "2025-03-01", "Còn hiệu lực"),
    "134/2025/QH15": ("Luật Trí tuệ nhân tạo", "\"doc_number\"='134/2025/QH15'", "2025-12-10", "2026-03-01", "Còn hiệu lực"),
    "122/2025/QH15": ("Luật Thương mại điện tử", "\"doc_number\"='122/2025/QH15'", "2025-12-10", "2026-07-01", "Còn hiệu lực"),
    "41/2024/QH15": ("Luật Bảo hiểm xã hội", "\"id\"='557190'", "2024-06-29", "2025-07-01", "Hết hiệu lực một phần"),
}


def rows(where):
    u = "https://datasets-server.huggingface.co/filter?" + urllib.parse.urlencode(
        {"dataset": "tmquan/thuvienphapluat-vn-vbpl", "config": "documents", "split": "train", "where": where, "length": 5})
    for i in range(5):
        try:
            return [r["row"] for r in json.load(urllib.request.urlopen(u, timeout=50))["rows"]]
        except Exception as e:
            print("thử lại:", e, file=sys.stderr); time.sleep(5 * (i + 1))
    return []


MARK = re.compile(r"^(Điều\s+\d|\d{1,3}[a-zđ]?\.|[a-zđ]{1,2}\)|Chương\s|Mục\s|PHẦN|Phần thứ|-\s|“)")


def join_wrapped(lines):
    """Nối các dòng bị ngắt giữa câu trong bản markdown nguồn."""
    out = []
    for x in lines:
        if out and not MARK.match(x) and (not x[0].isupper() or not re.search(r"[.;:!?”]$", out[-1]) and not x.isupper() and not re.match(r"^Điều\s+\d+\.", out[-1])
                                                   and not (len(out) > 1 and re.match(r"^Điều\s+\d+\.?$", out[-2]))):
            out[-1] += " " + x
        else:
            out.append(x)
    return out


def main(path):
    have = {json.loads(l)["number"] for l in open(path)}
    with open(path, "a") as f:
        for num, (name, where, issued, eff, status) in MISSING.items():
            if num in have:
                continue
            c = [r for r in rows(where) if r["doc_type"] == "Luật" and not r["is_english"]]
            if not c:
                print("KHÔNG CÓ", num); continue
            r = max(c, key=lambda r: r["vn_chars"])
            if name.split(" ", 1)[1].lower() not in r["vn_text"][:3000].lower():
                print("tên luật không khớp", num, r["title"]); continue
            t = re.sub(r"!\[[^\]]*\]\([^)]*\)|\[([^\]]*)\]\([^)]*\)", r"\1", r["vn_text"])
            lines = [re.sub(r"\s+", " ", re.sub(r"[*_#>\\]+", "", x)).strip() for x in t.split("\n")]
            a = split_articles(join_wrapped([x for x in lines if x]), gap=2)  # nguồn đôi khi thiếu một tiêu đề Điều
            for x in a:
                body = x["body"][1:] if x["title"] and x["body"] and x["body"][0] == x["title"] else x["body"]
                f.write(json.dumps({"doc_id": "tvpl-" + str(r["id"]), "number": num, "type": "Luật", "doc": name, "issued": issued, "effective": eff,
                    "status": status, "article": x["article"], "title": x["title"], "text": (f"Điều {x['article']}. {x['title']}\n" + "\n".join(body))[:12000]}, ensure_ascii=False) + "\n")
            print(num, name, len(a), "điều; cuối:", a[-1]["article"] if a else None)


if __name__ == "__main__":
    main(sys.argv[1])
