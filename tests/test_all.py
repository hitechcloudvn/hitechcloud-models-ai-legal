import json, os, sys, zipfile
import pytest
R = os.path.join(os.path.dirname(__file__), ".."); sys.path.insert(0, R)
from hitechcloud_legal import clauses, core, index, ingest, prompts, text, updates

DB = os.path.join(R, "build", "legal.db")
need_db = pytest.mark.skipif(not os.path.exists(DB), reason="chưa build-index")


def test_tone_and_terms():
    assert text.words("Hoà giải, uỷ quyền, hoàn trả, quý") == ["hòa", "giải", "ủy", "quyền", "hoàn", "trả", "quý"]
    assert text.norm("Thanh toán, TOÀ án, Quý, khoẻ") == "Thanh toán, TÒA án, Quý, khỏe"
    assert "hợp" in text.query_terms("HĐLĐ là gì")


@pytest.mark.parametrize("raw,gone", [("Ông Trần Văn Bình ký", "Trần Văn Bình"), ("ĐT: 0912.345.678", "0912"), ("CCCD số 012345678901", "0123456"),
    ("gửi abc@xyz.vn", "abc@"), ("Số tài khoản: 0123 4567 89", "4567"), ("Người đại diện: Lê Thị Hoa", "Hoa"), ("Bà NGUYỄN THỊ MAI", "MAI"), ("Ngày sinh: 01/02/1990", "1990")])
def test_scrub(raw, gone):
    assert gone not in text.scrub(raw)


def test_scrub_keeps_law():
    for s in ("Luật số 91/2015/QH13 phạt 5.000.000 đồng", "CÔNG TY CỔ PHẦN ABC", "Mã số thuế: 0312345678", "Mã số doanh nghiệp/MST: | 0312345678", "ngày 01/01/2026"):
        assert text.scrub(s) == s


def test_clauses_wellformed():
    c = clauses.load(); ids = [x["id"] for x in c]
    assert len(ids) == len(set(ids)) >= 34 and all(len(x["body"]) > 200 and x["basis"] for x in c)
    assert clauses.find("soạn điều khoản bất khả kháng")[0]["id"] == "bat-kha-khang"
    assert clauses.find("SLA uptime máy chủ")[0]["id"] == "sla-cloud"


@pytest.mark.parametrize("s,ref", [("Bên B chịu phạt 15% giá trị hợp đồng.", "36/2005/QH11:301"), ("Chậm trả chịu lãi 3%/tháng.", "91/2015/QH13:468"),
    ("Tranh chấp giải quyết tại Trọng tài hoặc Tòa án.", "54/2010/QH12:5"), ("Hợp đồng lao động: thời gian thử việc 4 tháng, lương thử việc bằng 70% lương.", "45/2019/QH14:26")])
def test_review_catches(s, ref):
    assert any(ref in f["basis"] for f in clauses.review(s))


def test_review_no_false_alarm():
    s = "Phạt 8% giá trị phần nghĩa vụ bị vi phạm. Lãi chậm trả 10%/năm. Tranh chấp giải quyết tại Tòa án có thẩm quyền. Bên A không được đơn phương thay đổi giá."
    assert not [f for f in clauses.review(s) if f["level"] == "cao"]
    for c in clauses.load():
        assert not [f for f in clauses.review(c["body"]) if f["level"] == "cao"], c["id"]


def test_review_missing_only_when_missing():
    miss = [f["issue"] for f in clauses.review("Điều 1. Thanh toán trong 10 ngày. Điều 2. Bất khả kháng.") if f["level"] == "thiếu"]
    assert not any("Thanh toán" in x or "Bất khả kháng" in x for x in miss) and any("Bảo mật" in x for x in miss)


def test_check_flags_bad_citation():
    r = [{"text": "Điều 1. phạt 8%", "type": "Luật", "doc": "Luật A", "number": "1", "article": "1"}]
    assert not core.check("Tối đa 8% [1].", r)
    assert len(core.check("Tối đa 25% [3].", r)) == 2


def test_ingest_private(tmp_path):
    d = tmp_path / "in"; d.mkdir()
    x = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + "".join(
        f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>" for t in ["Điều 1. Phí dịch vụ quản trị", "Bên A thanh toán phí quản trị máy chủ hằng tháng cho Bên B theo bảng giá đính kèm.", "Đại diện: Ông Phạm Văn Test, điện thoại 0987654321"]) + "</w:body></w:document>"
    with zipfile.ZipFile(d / "HopDong_Mau.docx", "w") as z: z.writestr("word/document.xml", x)
    n, k, bad = ingest.ingest(str(d), str(tmp_path / "p" / "i.db"))
    assert (n, k, bad) == (1, 1, [])
    r = index.Index(str(tmp_path / "p" / "i.db")).search("phí quản trị máy chủ")[0]
    assert "Phạm Văn Test" not in r["text"] and "0987654321" not in r["text"]


@need_db
def test_basis_exists_in_corpus():
    ix = index.Index(DB)
    refs = {b for c in clauses.load() for b in c["basis"]} | {g for l in open(f"{R}/eval/qa_eval.jsonl") for g in json.loads(l)["gold"]}
    refs |= {x.strip() for l in open(f"{R}/data/qa_train.txt") if l.startswith("? ") for x in l.rsplit("|", 1)[1].split(",")}
    src = open(f"{R}/hitechcloud_legal/clauses.py").read()
    import re; refs |= set(re.findall(r'"(\d+/\d+/QH\d+:\d+)"', src))
    miss = [r for r in refs if not ix.c.execute("SELECT 1 FROM art WHERE number=? AND article=?", r.split(":")).fetchone()]
    assert not miss


@need_db
def test_explicit_article_lookup():
    r = index.Index(DB).search("Điều 301 Luật Thương mại quy định gì?")[0]
    assert (r["number"], r["article"]) == ("36/2005/QH11", "301")


@need_db
def test_focus_keeps_relevant_line():
    r = index.Index(DB).search("Điều 113 Bộ luật Lao động")[0]
    assert len(prompts.focus(r["text"], "nghỉ hằng năm nặng nhọc độc hại", 500)) < 700


def test_updates():
    assert "01/01/2028" in updates.notes("36/2005/QH11", "301")[0]
    assert "27/7" in updates.notes("45/2019/QH14", "112")[0]
    assert "27/7" not in updates.notes("45/2019/QH14", "35")[0]
    assert not updates.notes("36/2005/QH11", "1") and not updates.notes("91/2015/QH13", "418")
