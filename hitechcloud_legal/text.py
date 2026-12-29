"""Chuẩn hoá tiếng Việt, tách từ khoá và lọc dữ liệu cá nhân."""
import re
import unicodedata

WORD = re.compile(r"[0-9a-zà-ỹđ]+", re.I)
STOP = set("""là của và các có được cho trong theo với thì mà ở tại từ đến này đó những một khi bị để về ra vào
như thế nào gì không bao nhiêu phải hay hoặc tôi em anh chị ạ xin hỏi ai đâu sao vậy nếu do bởi cần nên sẽ đã đang
việc người quy định pháp luật luật điều khoản mấy lâu""".split())

ALIAS = {
    "blds": "bộ luật dân sự", "blhs": "bộ luật hình sự", "blld": "bộ luật lao động", "bllđ": "bộ luật lao động",
    "bltthstt": "bộ luật tố tụng hình sự", "blttds": "bộ luật tố tụng dân sự", "ldn": "luật doanh nghiệp",
    "tnhh": "trách nhiệm hữu hạn", "ctcp": "công ty cổ phần", "hđlđ": "hợp đồng lao động", "nlđ": "người lao động",
    "nsdlđ": "người sử dụng lao động", "bhxh": "bảo hiểm xã hội", "bhyt": "bảo hiểm y tế", "bhtn": "bảo hiểm thất nghiệp",
    "gtgt": "giá trị gia tăng", "vat": "thuế giá trị gia tăng", "tndn": "thu nhập doanh nghiệp",
    "tncn": "thu nhập cá nhân", "shtt": "sở hữu trí tuệ", "dlcn": "dữ liệu cá nhân", "hđ": "hợp đồng",
    "sla": "chất lượng dịch vụ cam kết", "nda": "bảo mật thông tin bí mật kinh doanh",
}


def _tone_table():
    out = {}
    marks = "\u0300\u0301\u0309\u0303\u0323"
    for x, y in ("oa", "oe", "uy"):
        for m in marks:
            for X, Y in ((x, y), (x.upper(), y), (x.upper(), y.upper())):
                out[unicodedata.normalize("NFC", X + Y + m)] = unicodedata.normalize("NFC", X + m + Y)
    return out


_TONE = _tone_table()
# chỉ âm tiết mở mới đặt dấu kiểu cũ: "hoà" → "hòa" nhưng giữ "toán", "quý"
_OPEN = re.compile(r"(?<![qQ])(" + "|".join(_TONE) + r")(?![A-Za-zÀ-ỹĐđ])")


def norm(s: str) -> str:
    """NFC + thống nhất vị trí dấu thanh (hoà → hòa, thuý → thúy)."""
    return _OPEN.sub(lambda m: _TONE[m.group(1)], unicodedata.normalize("NFC", s))


def words(s: str) -> list:
    return WORD.findall(norm(s).lower())


def index_text(s: str) -> str:
    """Âm tiết đơn + cặp âm tiết liền nhau (thay cho bộ tách từ nặng)."""
    w = words(s)
    return " ".join(w) + " " + " ".join(f"{a}_{b}" for a, b in zip(w, w[1:]))


def query_terms(q: str) -> list:
    w = []
    for t in words(q):
        w += ALIAS.get(t, t).split()
    uni = [t for t in w if t not in STOP]
    bi = [f"{a}_{b}" for a, b in zip(w, w[1:]) if not (a in STOP and b in STOP)]
    return list(dict.fromkeys(uni + bi))


# --- Lọc dữ liệu cá nhân -------------------------------------------------------------------------
_NAME = r"(?:[A-ZÀ-ỸĐ][a-zà-ỹđ]+|[A-ZÀ-ỸĐ]{2,})(?:[ \t]+(?:[A-ZÀ-ỸĐ][a-zà-ỹđ]+|[A-ZÀ-ỸĐ]{2,})){1,4}"
_TAX = re.compile(r"(?i)(?:mã số (?:thuế|doanh nghiệp)|mst|tax code)[^\d\n]*$")
_PII = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    (re.compile(r"(?i)((?:số\s+)?(?:cccd|cmnd|căn cước(?: công dân)?|hộ chiếu|chứng minh nhân dân)(?:\s*/\s*\w+)*(?:\s+số)?\s*[:：]?\s*)[A-Z]?\d{7,12}\b"), r"\1[GIẤY_TỜ]"),
    (re.compile(r"(?i)((?:số\s+)?(?:tài khoản|stk|account(?: no\.?)?)(?:\s+(?:số|ngân hàng))?\s*[:：]?\s*)\d[\d .-]{5,20}\d"), r"\1[TÀI_KHOẢN]"),
    (re.compile(r"(?<![\d.,/])(?:\+?84|0)(?:[ .-]?\d){8,10}(?![\d/])"), lambda m: m.group() if _TAX.search(m.string[max(0, m.start() - 40):m.start()]) else "[ĐIỆN_THOẠI]"),
    (re.compile(r"(?<!\d)\d{12}(?!\d)"), "[GIẤY_TỜ]"),
    (re.compile(r"(?i)((?:sinh ngày|ngày sinh)\s*[:：]?\s*)\d{1,2}[/.-]\d{1,2}[/.-]\d{4}"), r"\1[NGÀY_SINH]"),
    (re.compile(r"((?<!\w)(?:[Ôô]ng|ÔNG|[Bb]à|BÀ|[Ôô]ng/[Bb]à|[Nn]gười đại diện(?: theo pháp luật)?|[Đđ]ại diện|[Hh]ọ (?:và )?tên|[Nn]gười ký|[Nn]gười liên hệ|[Nn]gười phụ trách)[ \t]*[:：]?[ \t]*(?:(?:[Ôô]ng|[Bb]à)[ \t]+)?)" + _NAME), r"\1[HỌ_TÊN]"),
    (re.compile(r"(?i)((?:địa chỉ (?:thường trú|cư trú|nhà riêng)|hộ khẩu thường trú|nơi thường trú|chỗ ở hiện tại)\s*[:：]\s*)[^\n]+"), r"\1[ĐỊA_CHỈ]"),
]


def scrub(s: str) -> str:
    """Che email, điện thoại, giấy tờ tuỳ thân, tài khoản, ngày sinh, họ tên sau danh xưng, nơi cư trú.

    Đây là bộ lọc theo mẫu: giảm rủi ro chứ không bảo đảm tuyệt đối, cần người kiểm lại.
    """
    s = unicodedata.normalize("NFC", s)
    for rx, rep in _PII:
        s = rx.sub(rep, s)
    return s
