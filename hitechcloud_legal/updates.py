"""Cảnh báo sửa đổi, thay thế mới hơn corpus. Sửa data/updates.json là đủ, không phải train lại."""
import json
import os
import re

PATH = os.path.join(os.path.dirname(__file__), "..", "data", "updates.json")
_items = None


def items():
    global _items
    if _items is None:
        _items = json.load(open(PATH, encoding="utf-8"))["items"]
    return _items


def notes(number, article=""):
    """Ưu tiên ghi chú riêng cho Điều; không có thì dùng ghi chú cấp văn bản."""
    m = re.match(r"\d+", str(article or ""))
    n = int(m.group()) if m else -1
    mine = [u for u in items() if u["number"] == number]
    spec = [u for u in mine if any(a <= n <= b for a, b in u["articles"])]
    return [u["note"] for u in (spec or [u for u in mine if not u["articles"]])]
