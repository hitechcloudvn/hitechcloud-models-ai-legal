"""Ghép truy hồi + model + kiểm tra trích dẫn."""
import re

from . import clauses, llm, updates
from .prompts import REFUSE, ask_messages, label, plain_messages

DISCLAIMER = "Thông tin tham khảo, không thay thế ý kiến luật sư. Hãy kiểm tra hiệu lực văn bản trước khi áp dụng."


def sources(rows):
    return [{"n": i, "label": label(r), "title": r["title"], "status": updates.status(r), "effective": r.get("effective", ""),
             "url": r.get("url", ""), "updates": updates.notes(r["number"], r["article"])} for i, r in enumerate(rows, 1)]


def check(answer, rows, question=""):
    """Phát hiện trích dẫn không tồn tại và con số không có trong căn cứ."""
    warn = []
    bad = sorted({int(x) for x in re.findall(r"\[(\d{1,2})\]", answer)} - set(range(1, len(rows) + 1)))
    if bad:
        warn.append(f"Câu trả lời dẫn căn cứ không tồn tại: {bad}")
    if not re.search(r"\[\d", answer) and "Chưa đủ căn cứ" not in answer:
        warn.append("Câu trả lời không trích dẫn căn cứ nào.")
    ctx = " ".join([question] + [r["text"] + " " + label(r) + " ".join(updates.notes(r["number"], r["article"])) for r in rows])
    known = {n.lstrip("0") for n in re.findall(r"\d+", ctx)}
    odd = sorted({n for n in re.findall(r"(?<![\[\d])\d{2,}(?!\])", re.sub(r"\[\d+\]", "", answer)) if n.lstrip("0") not in known})
    if odd:
        warn.append("Số liệu không có trong căn cứ, cần kiểm tra lại: " + ", ".join(odd[:8]))
    return warn


MADE_UP = "lưuývănbảnnày"  # câu "Lưu ý: văn bản này…" do model tự viết hay sai ngày hiệu lực, sai văn bản sửa đổi


def _key(line):
    return re.sub(r"[*:\s]", "", line).lower()


def validity(answer, rows):
    """Bỏ câu "Lưu ý: văn bản này…" của model, thay bằng tình trạng lấy từ dữ liệu của các văn bản được dẫn."""
    answer = "".join(x for x in answer.splitlines(True) if not _key(x).startswith(MADE_UP)).rstrip()
    cited = {int(x) for x in re.findall(r"\[(\d{1,2})\]", answer)}
    st = [(i, updates.status(r)) for i, r in enumerate(rows, 1) if i in cited and r.get("number")]
    note = [f"[{i}] {s[0].lower() + s[1:]}" for i, s in st if s and s != "Còn hiệu lực"]
    return answer + ("\n\nLưu ý về hiệu lực: " + "; ".join(note) + ". Cần kiểm tra bản sửa đổi." if note else "")


class Live:
    """In từng chữ nhưng giữ lại dòng có thể là câu tự chế, để màn hình không bao giờ hiện nội dung mà validity() sẽ bỏ."""

    def __init__(self, stream):
        self.stream, self.hold, self.sent = stream, "", ""

    def __call__(self, text):
        for part in re.findall(r"[^\n]*\n|[^\n]+", text):
            self.hold += part; start = self.hold.rfind("\n", 0, -1) + 1; k = _key(self.hold[start:])
            middle = not start and self.sent and self.sent[-1] != "\n"  # đang ở giữa một dòng đã in
            if not middle and k.startswith(MADE_UP):
                if part.endswith("\n"): self.hold = self.hold[:start]
            elif k and (middle or part.endswith("\n") or not MADE_UP.startswith(k)):
                n = len(self.hold.rstrip()); self._put(self.hold[:n]); self.hold = self.hold[n:]  # giữ khoảng trắng cuối: có thể là cuối câu trả lời

    def _put(self, text):
        self.sent += text; self.stream(text)

    def finish(self, answer):
        if answer.startswith(self.sent): self._put(answer[len(self.sent):])


def ask(index, question, k=4, stream=None, extra=None):
    rows = index.with_amendments(question, index.search(question, k))
    if extra:  # chỉ mục riêng (tài liệu nội bộ) lưu trên máy người dùng
        rows = (extra.search(question, 2) + rows)[:k + 1]
    if not rows:
        return {"answer": REFUSE + " Không tìm thấy văn bản liên quan.", "sources": [], "warnings": []}
    live = Live(stream) if stream else None
    raw = llm.chat(ask_messages(question, rows), stream=live)
    ans = validity(raw, rows)
    if live: live.finish(ans)
    return {"answer": ans, "sources": sources(rows), "warnings": check(raw, rows, question), "disclaimer": DISCLAIMER}


def draft(request, use_model=False, stream=None):
    lib = clauses.load()
    exact = [c for c in lib if c["id"] == request.strip()]
    found = exact or clauses.find(request, lib, 1)
    if found and not use_model:
        c = found[0]
        return {"source": "thư viện điều khoản", "id": c["id"], "title": c["title"], "text": c["body"], "basis": c["basis"], "notes": c["notes"],
                "updates": sorted({n for b in c["basis"] for n in updates.notes(*b.split(":"))})}
    return {"source": "model sinh, cần rà soát kỹ", "id": "", "title": request, "text": llm.chat(plain_messages(request), 900, stream), "basis": [], "notes": []}
