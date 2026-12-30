"""Khuôn lời nhắc dùng CHUNG cho huấn luyện và chạy thật. Đổi ở đây thì phải train lại."""
import re

from . import updates
from .text import query_terms, index_text

SYSTEM = ("Bạn là HiTechCloud Legal, trợ lý pháp lý và hợp đồng tiếng Việt. Khi có CĂN CỨ, chỉ trả lời theo căn cứ, "
          "trích dẫn bằng số trong ngoặc vuông như [1]. Nếu căn cứ không đủ, nói rõ chưa đủ căn cứ, không tự nghĩ ra "
          "điều luật hay con số.")
REFUSE = "**Chưa đủ căn cứ để trả lời.**"


def focus(text, question, limit=900):
    """Rút gọn một Điều dài: giữ tiêu đề và các dòng liên quan nhất, đúng thứ tự gốc."""
    if len(text) <= limit:
        return text
    lines = text.split("\n")
    terms = set(query_terms(question))
    scored = []
    for i, ln in enumerate(lines[1:], 1):
        toks = set(index_text(ln).split())
        scored.append((len(terms & toks) / (1 + len(toks) / 60), -i))
    keep, used = {0}, len(lines[0])
    for s, neg in sorted(scored, reverse=True):
        i = -neg
        n = len(lines[i])
        if used + n > limit:
            if len(keep) == 1:
                lines[i] = lines[i][:limit - used].rsplit(" ", 1)[0] + " …"
                keep.add(i)
                break
            continue
        keep.add(i)
        used += n + 1
        # điểm a), b)... cần câu dẫn của khoản chứa nó
        if re.match(r"^[a-zđ]\)", lines[i]):
            j = i - 1
            while j > 0 and re.match(r"^[a-zđ]\)", lines[j]):
                j -= 1
            if j not in keep and used + len(lines[j]) <= limit * 1.2:
                keep.add(j)
                used += len(lines[j])
    out, prev = [], -1
    for i in sorted(keep):
        if i != prev + 1:
            out.append("(…)")
        out.append(lines[i])
        prev = i
    return "\n".join(out)


def label(r):
    art = f", Điều {r['article']}" if r.get("article") else ""
    if r["type"] == "HiTechCloud":
        return f"{r['doc']} (HiTechCloud){art}"
    return f"{r['doc']} ({r['number']}){art}"


def context(rows, question, limit=900):
    out = []
    for i, r in enumerate(rows, 1):
        warn = " — có phần đã hết hiệu lực" if r.get("status") == "Hết hiệu lực một phần" else ""
        if r.get("number") and updates.state(r) != "con":
            warn = " — " + updates.status(r)[0].lower() + updates.status(r)[1:]
        out.append(f"[{i}] {label(r)}{warn}\n{focus(r['text'], question, limit)}")
    return "\n\n".join(out)


def ask_messages(question, rows, limit=900):
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"CĂN CỨ:\n{context(rows, question, limit)}\n\nCÂU HỎI: {question}"}]


def plain_messages(request):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": request}]
