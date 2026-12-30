"""Thư viện điều khoản mẫu và rà soát hợp đồng theo quy tắc (không cần model)."""
import os
import re

from .text import norm, query_terms, index_text

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "clauses.txt")


def load(path=DATA):
    out = []
    for ln in open(path, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("@"):
            i, title, kw, basis = [x.strip() for x in ln[1:].split("|")]
            out.append({"id": i, "title": title, "keywords": [k.strip() for k in kw.split(",")],
                        "basis": [b.strip() for b in basis.split(",")], "body": "", "notes": []})
        elif out and ln.startswith("!"):
            out[-1]["notes"].append(ln[1:].strip())
        elif out and ln and not ln.startswith("#"):
            out[-1]["body"] += ln + "\n"
    for c in out:
        c["body"] = c["body"].strip()
    return out


def find(query, clauses=None, k=3):
    terms, res = set(query_terms(query)), []
    for c in clauses or load():
        head = set(index_text(c["title"] + " . " + " . ".join(c["keywords"])).split())
        s = sum(2 if "_" in t else 1 for t in terms & head) + 0.1 * len(terms & set(index_text(c["body"]).split()))
        if terms & head:
            res.append((s, c))
    return [c for _, c in sorted(res, key=lambda x: -x[0])[:k]]


# --- Rà soát ---------------------------------------------------------------------------------------
PCT = r"(\d{1,3}(?:[.,]\d+)?)\s*%"
REQUIRED = [
    ("Thanh toán", r"thanh toán", "thanh-toan"), ("Phạt vi phạm / bồi thường", r"phạt vi phạm|bồi thường", "phat-vi-pham"),
    ("Bất khả kháng", r"bất khả kháng", "bat-kha-khang"), ("Chấm dứt hợp đồng", r"chấm dứt", "cham-dut"),
    ("Giải quyết tranh chấp", r"tranh chấp", "tranh-chap-toa-an"), ("Bảo mật", r"bảo mật|bí mật", "bao-mat"),
    ("Sửa đổi, phụ lục", r"phụ lục|sửa đổi", "sua-doi"), ("Hiệu lực, thời hạn", r"hiệu lực|thời hạn", "gia-han"),
]


def _num(s):
    return float(s.replace(",", "."))


def review(text):
    """Trả về danh sách {muc, vi_tri, van_de, can_cu, de_xuat}. Quy tắc chỉ bắt lỗi rõ ràng, không thay luật sư."""
    t = norm(text)
    out = []

    def add(level, where, issue, basis, fix):
        out.append({"level": level, "where": where.strip()[:220], "issue": issue, "basis": basis, "fix": fix})

    labor = bool(re.search(r"hợp đồng lao động|người lao động|thử việc", t, re.I))
    consumer = bool(re.search(r"người tiêu dùng|điều kiện giao dịch chung", t, re.I))
    for ln in (x for x in re.split(r"\n+|(?<=[.;])\s+(?=[A-ZÀ-ỸĐ])", t) if x.strip()):
        low = ln.lower()
        if not labor and "phạt" in low and "giảm" not in low:
            for p in re.findall(r"phạt[^.;\n]{0,80}?" + PCT, low):
                daily = re.search(r"%[^.;]{0,30}(?:/|mỗi|một|trên)\s*ngày", low)
                if _num(p) > 8 and not daily:
                    add("cao", ln, f"Mức phạt {p}% vượt trần 8% của hợp đồng thương mại.", ["36/2005/QH11:301"],
                        "Giảm còn tối đa 8% giá trị phần nghĩa vụ bị vi phạm và ghi thêm quyền đòi bồi thường thiệt hại.")
                elif daily and not re.search(r"không (?:vượt )?quá|tối đa", low):
                    add("trung bình", ln, "Phạt theo ngày nhưng không ghi mức trần.", ["36/2005/QH11:301"],
                        "Bổ sung: tổng mức phạt không quá 8% giá trị phần nghĩa vụ bị vi phạm.")
        if re.search(r"lãi", low):
            for p, unit in re.findall(PCT + r"\s*(?:/|mỗi|một|trên)?\s*(ngày|tháng|năm)", low):
                year = _num(p) * {"ngày": 365, "tháng": 12, "năm": 1}[unit]
                if year > 20:
                    add("cao", ln, f"Lãi suất {p}%/{unit} tương đương {f'{year:g}'.replace('.', ',')}%/năm, vượt giới hạn 20%/năm.",
                        ["91/2015/QH13:468"], "Đưa về mức không quá 20%/năm; phần vượt không có hiệu lực.")
        if re.search(r"trọng tài", low) and re.search(r"(hoặc|và|/)\s*(tại\s+)?(tòa án|trọng tài)", low):
            add("cao", ln, "Chọn đồng thời Trọng tài và Tòa án, dễ tranh cãi thẩm quyền.",
                ["54/2010/QH12:5", "36/2005/QH11:317"], "Chỉ chọn một cơ quan; nếu trọng tài thì ghi đúng tên trung tâm.")
        if re.search(r"(đơn phương|tự ý|có quyền) (thay đổi|sửa đổi|điều chỉnh)", low) and re.search(r"bất (cứ|kỳ) lúc nào|không cần (thông )?báo|không cần sự đồng ý|mà không", low):
            add("cao", ln, "Cho phép một bên đơn phương thay đổi hợp đồng.",
                ["91/2015/QH13:421"] + (["19/2023/QH15:25"] if consumer else []),
                "Sửa đổi phải có thỏa thuận bằng văn bản; nếu thay đổi điều kiện chung phải báo trước và cho quyền chấm dứt.")
        if re.search(r"không chịu (bất (kỳ|cứ) )?trách nhiệm (nào|trong mọi|với mọi|đối với mọi)|miễn (trừ )?mọi trách nhiệm", low):
            add("cao", ln, "Loại trừ toàn bộ trách nhiệm của một bên.",
                ["91/2015/QH13:360"] + (["19/2023/QH15:25"] if consumer else []),
                "Thay bằng giới hạn trách nhiệm có trần và loại trừ lỗi cố ý, bảo mật, tính mạng, sức khỏe.")
        if labor:
            m = re.search(r"thử việc[^.;\n]{0,60}?(\d+)\s*(ngày|tháng)", low)
            if m and int(m.group(1)) * (30 if m.group(2) == "tháng" else 1) > 60:
                add("cao", ln, f"Thời gian thử việc {m.group(1)} {m.group(2)} vượt 60 ngày (chỉ quản lý doanh nghiệp được tới 180 ngày).",
                    ["45/2019/QH14:25"], "Giảm về 60/30 ngày hoặc 06 ngày làm việc tùy tính chất công việc.")
            m = re.search(r"thử việc[^.;\n]{0,80}?" + PCT, low)
            if m and _num(m.group(1)) < 85:
                add("cao", ln, f"Lương thử việc {m.group(1)}% thấp hơn mức tối thiểu 85%.", ["45/2019/QH14:26"], "Nâng lên ít nhất 85%.")
            if re.search(r"(phạt tiền|trừ lương|cắt lương|khấu trừ lương)", low) and "không" not in low:
                add("cao", ln, "Phạt tiền, cắt lương thay cho xử lý kỷ luật lao động.", ["45/2019/QH14:127"],
                    "Bỏ khoản phạt; áp dụng hình thức kỷ luật theo Điều 124 và nội quy.")
            if re.search(r"giữ (bản (chính|gốc)|bằng|giấy tờ|cccd|căn cước)", low) and "không" not in low:
                add("cao", ln, "Giữ bản chính giấy tờ, văn bằng của người lao động.", ["45/2019/QH14:17"], "Bỏ điều khoản này.")
    if not labor:
        for name, rx, cid in REQUIRED:
            if not re.search(rx, t, re.I):
                out.append({"level": "thiếu", "where": "", "issue": f"Chưa thấy điều khoản: {name}.", "basis": [],
                            "fix": f"Tham khảo mẫu: python -m hitechcloud_legal draft {cid}"})
    order = {"cao": 0, "trung bình": 1, "thiếu": 2}
    return sorted(out, key=lambda x: order[x["level"]])
