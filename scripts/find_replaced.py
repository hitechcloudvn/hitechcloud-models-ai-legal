#!/usr/bin/env python3
"""Dò văn bản bị thay thế TOÀN BỘ từ điều khoản thi hành của văn bản mới.

    python scripts/find_replaced.py "data/corpus/van-ban*.xz" data/updates-cong-bao.json

Thận trọng: chỉ nhận câu nói cả văn bản hết hiệu lực; bỏ câu chỉ bãi bỏ một số điều. Văn bản cũ không bị xoá khỏi kho.
"""
import json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from find_amended import load

NUM = r"\d+(?:/\d{4})?/(?:[A-ZĐ][A-ZĐ0-9]*)(?:-[A-ZĐ0-9]+)*"
REF = re.compile(rf"(Bộ luật|Luật|Pháp lệnh|Nghị định|Nghị quyết|Thông tư liên tịch|Thông tư|Quyết định)\b(?:(?!Bộ luật|Luật|Pháp lệnh|Nghị định|Nghị quyết|Thông tư|Quyết định)[^;“”])*?\bsố\s+({NUM})")
# phần chữ đứng ngay trước tên văn bản phải trống hoặc chỉ là câu dẫn, nếu không thì đó là bãi bỏ một phần hay chỉ nhắc tới
LEAD = re.compile(r"^\s*(?:(?:\d[\d.]*[.)]|[a-zđ]{1,2}\)|-)\s+)*(?:(?:và|các|những|Các|toàn bộ|văn bản|Kể từ ngày [^,]*,)\s*)*(?:Luật\s+)?$")  # "Luật Luật sư"
RANK = {"Bộ luật": 5, "Luật": 5, "Nghị quyết": 4, "Pháp lệnh": 4, "Nghị định": 3, "Quyết định": 2, "Thông tư liên tịch": 1, "Thông tư": 1}
DAY = re.compile(r"(?:kể )?từ ngày (\d{1,2})(?: tháng |/)(\d{1,2})(?: năm |/)(\d{4})")


def clauses(text):
    """Tách khoản/điểm; câu dẫn "Các văn bản sau hết hiệu lực:" được nối vào từng điểm bên dưới."""
    lead = ""
    for p in text.split("\n")[1:]:
        if re.match(r"^([a-zđ]{1,2}\)|-|\d+\.\d+\.?)\s", p):
            yield (lead + " " + p).strip() if lead else p, bool(lead)
        else:
            lead = p if p.rstrip().endswith(":") and "hết hiệu lực" in p else ""
            if not lead:
                yield p, False


def main(src, dst):
    R = load(src)
    docs = {(r["number"], r["type"]): r for r in R}
    out = {}
    for r in R:
        if r["issued"] < "2024-07" or "hết hiệu lực" not in r["text"] or r["type"] == "Văn bản hợp nhất" or not r["effective"]:
            continue
        if re.search(r"^“|như sau:", r["text"], re.M) and len(r["text"]) > 1500:
            continue
        for c, listed in clauses(r["text"]):
            i = c.find("hết hiệu lực")
            if i < 0 or re.search(r"không hết hiệu lực|tiếp tục (có hiệu lực|được áp dụng)|được (dẫn chiếu|viện dẫn)|(Trường hợp|Khi) .*hết hiệu lực|cho đến khi", c):
                continue
            seg = c if listed else c[:i]
            tail = c[i:]
            if re.search(r"^hết hiệu lực[^.;]{0,60}\btrừ\b", tail):
                tr = " (trừ một số quy định)"
            else:
                tr = ""
            seg = re.sub(r"\((?:đã )?được [^)]*\)|(?:đã )?được (?:sửa đổi|thay thế|bổ sung|đính chính)[^;]*?(?=hết hiệu lực|;|$)", " ", seg)
            for m in REF.finditer(seg):
                before = re.split(r"[;:,]|\.\s+(?=[A-ZĐ]|$)|\bvà (?=Bộ luật|Luật|Nghị định|Thông tư|Pháp lệnh|Nghị quyết|Quyết định)", seg[:m.start()])[-1]
                k = (m[2], m[1])
                if not LEAD.match(before) or RANK.get(m[1], 0) > RANK.get(r["type"], 0) or k not in docs or k == (r["number"], r["type"]) or docs[k]["issued"] >= r["issued"]:
                    continue
                d = DAY.search(tail) or DAY.search(c[:i])
                day = f"{d[3]}-{int(d[2]):02d}-{int(d[1]):02d}" if d and int(d[3]) >= int(r["issued"][:4]) else r["effective"]
                name = r["doc"] if r["type"] in ("Luật", "Bộ luật", "Pháp lệnh") else r["type"]
                new = {"type": m[1], "by": f"{name} số {r['number']}{tr}", "from": day, "source": r.get("url") or r["doc_id"], "clause": c[:400]}
                if m[2] not in out or new["from"] < out[m[2]]["from"]:
                    out[m[2]] = new
    json.dump({"note": "Tự dò từ điều khoản thi hành, có thể sót hoặc nhầm; xem clause và source.", "replaced": dict(sorted(out.items()))}, open(dst, "w"), ensure_ascii=False, indent=1)
    print(len(out), "văn bản bị thay thế;", Counter(v["type"] for v in out.values()))


if __name__ == "__main__":
    main(*sys.argv[1:3])
