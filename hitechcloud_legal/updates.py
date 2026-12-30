"""Hiệu lực theo ngày: văn bản chưa có hiệu lực, đã bị thay thế, sắp bị sửa đổi. Không phải train lại.

data/updates.json: ghi chú viết tay. data/updates-cong-bao.json: tự dò từ điều khoản thi hành (scripts/find_replaced.py).
"""
import datetime
import json
import os
import re

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
_items = None
_auto = None


def today():
    return os.environ.get("HTC_LEGAL_TODAY") or datetime.date.today().isoformat()


def vn(d):
    return "/".join(reversed(d.split("-")))


def items():
    global _items
    if _items is None:
        _items = json.load(open(os.path.join(DATA, "updates.json"), encoding="utf-8"))["items"]
    return _items


def auto():
    global _auto
    if _auto is None:
        p = os.path.join(DATA, "updates-cong-bao.json")
        _auto = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"replaced": {}, "amended": {}}
    return _auto


def replaced(number, kind=""):
    """(số hiệu mới, ngày) nếu toàn bộ văn bản này bị văn bản mới tuyên bố hết hiệu lực."""
    r = auto()["replaced"].get(number)
    return r if r and (not kind or r["type"] == kind) else None


def state(r):
    """Tình trạng tại ngày hôm nay: "chua" (chưa có hiệu lực), "het" (đã bị thay thế) hoặc "con"."""
    if (r.get("effective") or "") > today():
        return "chua"
    if r.get("status") == "Hết hiệu lực toàn bộ" or "" < (r.get("expires") or "") <= today():
        return "het"
    g = replaced(r["number"], r.get("type", ""))
    return "het" if g and g["from"] <= today() else "con"


def status(r):
    s = state(r)
    if s == "chua":
        return f"Chưa có hiệu lực, áp dụng từ {vn(r['effective'])}"
    if s == "het":
        g = replaced(r["number"], r.get("type", ""))
        if not g or g["from"] > today():
            return "Hết hiệu lực toàn bộ" + (f" từ {vn(r['expires'])}" if r.get("expires") else "")
        return f"Đã bị thay thế bởi {g['by']} từ {vn(g['from'])}"
    return "Còn hiệu lực" if r.get("status") == "Chưa có hiệu lực" else r.get("status", "")


def notes(number, article=""):
    """Ưu tiên ghi chú riêng cho Điều; không có thì dùng ghi chú cấp văn bản."""
    m = re.match(r"\d+", str(article or ""))
    n = int(m.group()) if m else -1
    mine = [u for u in items() if u["number"] == number]
    spec = [u for u in mine if any(a <= n <= b for a, b in u["articles"])]
    out = [u["note"] for u in (spec or [u for u in mine if not u["articles"]])]
    if not spec:  # ghi chú viết tay cho đúng Điều này thì chính xác hơn phần tự dò
        for a in auto()["amended"].get(number, {}).get(str(article).lower(), []):
            when = "đã" if a["from"] <= today() else "sẽ"
            out.append(f"Điều {article} {when} được {a['verb']} theo {a['where']}, hiệu lực từ {vn(a['from'])}.".replace("được bãi bỏ", "bị bãi bỏ"))
    g = replaced(number)
    if g and g["from"] > today() and not any(re.search(r"số (\S+)", g["by"])[1] in x for x in out):
        out.append(f"Văn bản này sẽ bị thay thế bởi {g['by']} từ {vn(g['from'])}.")
    return out
