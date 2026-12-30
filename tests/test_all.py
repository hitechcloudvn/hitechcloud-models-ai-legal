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
    assert not updates.notes("45/2019/QH14", "35")
    assert "khoản 9 Điều 1 Luật số 52/2026/QH16" in updates.notes("45/2019/QH14", "119")[0]
    assert not updates.notes("36/2005/QH11", "1") and not updates.notes("91/2015/QH13", "418")


def test_status_by_date(monkeypatch):
    """Luật mới và luật cũ đổi tình trạng đúng ngày, không cần dựng lại chỉ mục."""
    old = {"number": "100/2015/QH13", "type": "Bộ luật", "effective": "2018-01-01", "status": "Còn hiệu lực"}
    new = {"number": "36/2026/QH16", "type": "Bộ luật", "effective": "2027-03-01", "status": "Còn hiệu lực"}
    monkeypatch.setenv("HTC_LEGAL_TODAY", "2027-02-28")
    assert (updates.state(old), updates.state(new)) == ("con", "chua") and "01/03/2027" in updates.status(new)
    assert "36/2026/QH16" in updates.notes("100/2015/QH13", "1")[0]
    monkeypatch.setenv("HTC_LEGAL_TODAY", "2027-03-01")
    assert (updates.state(old), updates.state(new)) == ("het", "con") and "36/2026/QH16" in updates.status(old)


@need_db
def test_new_laws_searchable():
    ix = index.Index(DB)
    laws = {r[0] for r in ix.c.execute("SELECT DISTINCT number FROM art WHERE number LIKE '%/2026/QH16' AND type IN ('Luật','Bộ luật')")}
    assert {int(x.split("/")[0]) for x in laws} == set(range(1, 63))
    assert ix.search("Luật Đất đai mới 2026 quy định thời hạn sử dụng đất thế nào?", 1)[0]["number"] == "47/2026/QH16"


def test_split_keeps_all_text():
    sys.path.insert(0, os.path.join(R, "scripts"))
    import add_congbao as a
    ps = ["Điều 1. Sửa đổi, bổ sung một số điều của Luật A", "1. Sửa đổi Điều 5 như sau:", "“Điều 2. Trích dẫn", "1. Nội dung.”.",
          "2. Bãi bỏ Điều 9. " + "x " * 4000, "Điều 2. Hiệu lực thi hành", "Luật này có hiệu lực từ ngày 01 tháng 3 năm 2027."]
    arts = a.split(ps, True)
    assert [x["article"] for x in arts] == ["1", "2"] and "Trích dẫn" in " ".join(arts[0]["body"])
    parts = a.pieces(arts[0], True)
    assert len(parts) == 3 and "".join("".join(b) for _, b in parts).replace(" ", "") == "".join(ps[1:5]).replace(" ", "")


@need_db
def test_amendment_text_joins_sources(monkeypatch):
    ix, q = index.Index(DB), "Người lao động được nghỉ lễ, tết những ngày nào?"
    monkeypatch.setenv("HTC_LEGAL_TODAY", "2027-02-28")
    assert "52/2026/QH16" not in [r["number"] for r in ix.with_amendments(q, ix.search(q, 4))]
    monkeypatch.setenv("HTC_LEGAL_TODAY", "2027-03-01")
    rows = ix.with_amendments(q, ix.search(q, 4))
    assert len(rows) == 4 and any(r["number"] == "52/2026/QH16" and "Ngày Văn hóa Việt Nam" in r["text"] for r in rows)


def _scripts():
    sys.path.insert(0, os.path.join(R, "scripts"))


def test_consolidated_text_replaces_only_changed_articles():
    _scripts(); from collections import Counter; import merge_corpus as m
    B = dict(doc_id="1", number="1/2020/QH14", type="Luật", doc="Luật A", issued="2020-01-01", effective="2020-07-01", status="Còn hiệu lực")
    t = lambda a, x: dict(B, article=a, title="T", text=f"Điều {a}. T\n{x}")
    V = dict(B, number="9/VBHN-VPQH", type="Văn bản hợp nhất", issued="2025-01-01", base="1/2020/QH14", base_type="Luật", url="u")
    v = lambda a, x: dict(V, article=a, title="T", text=f"Điều {a}. T\n{x}")
    base = [t("1", "một hai ba bốn năm sáu"), t("2", "phạt tám phần trăm giá trị phần nghĩa vụ"), t("3", "giữ nguyên điều này không đổi gì")]
    docs = {("1/2020/QH14", "Luật"): list(base)}
    m.consolidate(docs, {"z": [v("1", "một hai ba bốn năm sáu"), v("2", "phạt mười hai phần trăm giá trị phần nghĩa vụ"), v("2a", "điều mới"), v("3", "giữ nguyên điều này không đổi gì")]}, Counter())
    got = docs["1/2020/QH14", "Luật"]
    assert [(r["number"], r["article"], bool(r.get("hop_nhat"))) for r in got] == [("1/2020/QH14", a, h) for a, h in (("1", False), ("2", True), ("2a", True), ("3", False))]
    assert "mười hai" in got[1]["text"]
    docs = {("1/2020/QH14", "Luật"): list(base)}  # bản hợp nhất không khớp thì không được đụng vào văn bản gốc
    m.consolidate(docs, {"z": [v("1", "nội dung khác hẳn hoàn toàn"), v("2", "của một văn bản nào đó"), v("3", "nhận nhầm số hiệu")]}, Counter())
    assert docs["1/2020/QH14", "Luật"] == base


def test_cited_article_resolution(monkeypatch):
    _scripts(); import build_qa as b
    monkeypatch.setattr(b, "NAME", {"luật đất đai": {("2013", "45/2013/QH13"), ("2024", "31/2024/QH15")}, "luật bảo hiểm xã hội": {("2024", "41/2024/QH15")}})
    assert b.resolve(" Luật Đất đai năm 2024 quy định") == ["31/2024/QH15"] and b.resolve(" Luật Đất đai 2013") == ["45/2013/QH13"]
    assert b.resolve(" Nghị định số 145/2020/NĐ-CP quy định") == ["145/2020/NĐ-CP"] and b.resolve(" Luật BHXH 2024, người lao động") == ["41/2024/QH15"]
    assert b.anonymous("Căn cứ nêu trên thì trường hợp bà Thanh Trà phản ánh, ông Nguyễn Văn An.") == "Căn cứ nêu trên thì trường hợp bà phản ánh, ông."


def test_sectors():
    _scripts(); import merge_corpus as m
    assert "GOV-EDU" in m.sectors("Thông tư: quy định về học phí") and "GOV-GEO" in m.sectors("Nghị quyết: về việc sắp xếp các đơn vị hành chính cấp xã")
    assert m.sectors("Thông tư: đánh giá kết quả") == ["GOV-LAW"]


def test_release_gate(tmp_path):
    import subprocess
    def res(name, y, c, tc=5, la=0):
        p = tmp_path / name; p.write_text(json.dumps({"tong_hop": {"a": {"dung_y": f"{y}/100", "trich_dung_dieu": f"{c}/100", "tu_choi_dung": f"{tc}/6", "cau_co_so_la": la}}})); return str(p)
    run = lambda *a: subprocess.run([sys.executable, f"{R}/scripts/ci.py", "cham", "1.7b", *a], capture_output=True).returncode
    assert run(res("a", 90, 90)) == 0 and run(res("b", 10, 90)) == 1
    assert run(res("e", 90, 90, tc=2)) == 1 and run(res("f", 90, 90, la=15)) == 1  # từ chối kém, hoặc hay bịa số liệu
    assert run(res("a", 90, 90), res("c", 80, 90)) == 0 and run(res("a", 90, 90), res("d", 95, 90)) == 1


def test_validity_comes_from_data():
    from hitechcloud_legal import core
    row = {"number": "54/2010/QH12", "type": "Luật", "status": "Hết hiệu lực một phần", "effective": "2011-01-01"}
    a = core.validity("Theo Luật Trọng tài thương mại [1]:\n\n> 02 năm.\n\nLưu ý: văn bản này có hiệu lực đến hết ngày 30/6/2024.", [row])
    assert "2024" not in a and "> 02 năm." in a and "[1] hết hiệu lực một phần" in a
    assert core.validity("Theo Bộ luật [1]: 5 năm.", [{**row, "status": "Còn hiệu lực"}]) == "Theo Bộ luật [1]: 5 năm."


def test_models_config():
    M = json.load(open(f"{R}/configs/models.json"))["models"]
    assert len({m["ten"] for m in M}) == len(M) and all(len(m["ban"]) == 40 and set(m["nguong"]) == {"dung_y", "trich_dung_dieu", "tu_choi_dung", "khong_so_la"} for m in M)


def test_model_download_choice(monkeypatch, tmp_path):
    _scripts(); import get_model as g
    from hitechcloud_legal import llm
    a = lambda *n: [{"name": x, "browser_download_url": "u/" + x} for x in n]
    R_ = [{"tag_name": "v3", "draft": False, "assets": []}, {"tag_name": "v2", "draft": False, "assets": a("hitechcloud-legal-4b-Q4_K_M-00002-of-00002.gguf", "hitechcloud-legal-4b-Q4_K_M-00001-of-00002.gguf", "SHA256SUMS-4b")},
          {"tag_name": "v1", "draft": False, "assets": a("hitechcloud-legal-1.7b-Q4_K_M.gguf", "SHA256SUMS")}]
    assert g.pick(R_, "4b")[0] == "v2" and len(g.pick(R_, "4b")[1]) == 2 and g.pick(R_, "1.7b")[0] == "v1"
    monkeypatch.setattr(llm, "HERE", str(tmp_path)); (tmp_path / "models").mkdir()
    for n in ("1.7b-Q4_K_M", "4b-Q4_K_M-00001-of-00002", "4b-Q4_K_M-00002-of-00002"): (tmp_path / "models" / f"hitechcloud-legal-{n}.gguf").touch()
    assert llm.model_path("").endswith("4b-Q4_K_M-00001-of-00002.gguf") and llm.model_path("1.7b").endswith("1.7b-Q4_K_M.gguf") and llm.model_path("/x/y.gguf") == "/x/y.gguf"


def test_tidy_masks_and_normalizes():
    _scripts(); import merge_corpus as m
    assert m.tidy("Liên hệ:\nabc@gmail.com, 0912345678") == "Liên hệ:\n[EMAIL], [SỐ ĐIỆN THOẠI]"
    assert m.tidy("ệ") == "ệ" and m.tidy("mã 1.0912345678 và 01/0912345678") == "mã 1.0912345678 và 01/0912345678"


def test_workflows_need_adapter_and_full_download():
    import subprocess
    env = {**os.environ, "GITHUB_OUTPUT": "", "GPU_RUNNER": "may-gpu", "CHON": "14b"}
    run = lambda need: subprocess.run([sys.executable, f"{R}/scripts/ci.py", "ma-tran"], env={**env, "CAN_ADAPTER": need}, capture_output=True, text=True)
    assert run("cpu").returncode == 0 and "thiếu models/adapter-14b" in run("tat-ca").stderr  # 14B chưa có adapter: học được, chưa phát hành được
    for w in ("_train", "_dong-goi"):  # hf chỉ nhận một mẫu cho mỗi --include
        assert '--include "*.json" --include "*.safetensors" --include "*.txt"' in open(f"{R}/.github/workflows/{w}.yml").read()


def test_in_tung_chu_cung_qua_bo_loc():
    """Màn hình dòng lệnh in từng chữ phải giống hệt câu trả lời đã lọc, kể cả khi câu tự chế bị cắt giữa chừng."""
    rows = [{"number": "x", "status": "", "text": ""}]
    for a in ["Theo Điều 1 [2].\n\n**Lưu ý:** văn bản này có hiệu lực đến 31/12/2024.\n", "A\nLưu ý: văn bản này sai\n\nB\n", "Theo lưu ý: văn bản này\nB\n\nLưu ý: văn bản này", "A\nLưu ý: phải báo trước", "Lưu"]:
        for n in (1, 2, 5, 999):
            out = []; live = core.Live(out.append)
            for i in range(0, len(a), n): live(a[i:i + n])
            assert "31/12" not in "".join(out)
            ans = core.validity(a, rows) + "\n\nLưu ý về hiệu lực: [1]"; live.finish(ans); assert "".join(out) == ans


def test_cong_cham_chan_ban_kem_v1(tmp_path):
    """Bản đạt mọi ngưỡng cố định nhưng trả lời kém v1.0.0 thì không được phát hành."""
    import subprocess
    for y, code in ((62, 1), (71, 0)):  # 62/81 là bản thử thật đã bị loại
        f = tmp_path / f"{y}.json"
        f.write_text(json.dumps({"tong_hop": {"x": {"dung_y": f"{y}/81", "trich_dung_dieu": "60/81", "tu_choi_dung": "8/8", "cau_co_so_la": 0}}}))
        assert subprocess.run([sys.executable, f"{R}/scripts/ci.py", "cham", "1.7b", str(f)], capture_output=True).returncode == code


def test_cong_cham_voi_chinh_v1(tmp_path):
    """Đúng adapter v1.0.0 thì không so với v1.0.0, nhưng vẫn phải qua ngưỡng cố định; adapter khác một chút thì vẫn bị so."""
    import shutil, subprocess
    kq = tmp_path / "kq.json"; ad = tmp_path / "ad"; shutil.copytree(f"{R}/models/adapter", ad)
    def cham(y, t, d):
        kq.write_text(json.dumps({"tong_hop": {"x": {"dung_y": f"{y}/81", "trich_dung_dieu": "62/81", "tu_choi_dung": f"{t}/8", "cau_co_so_la": 1}}}))
        return subprocess.run([sys.executable, f"{R}/scripts/ci.py", "cham", "1.7b", str(kq)], capture_output=True, env={**os.environ, "ADAPTER": str(d)}).returncode
    assert cham(68, 5, ad) == 0 and cham(68, 5, tmp_path / "khong-co") == 0  # điểm thật của v1.0.0 trên máy GitHub ngày 30/12/2026: đạt cả khi bị so
    assert cham(65, 5, ad) == 0  # máy khác lệch thêm vài câu: chính v1.0.0 thì không bị coi là kém v1.0.0
    assert cham(68, 3, ad) == 1 and cham(45, 5, ad) == 1  # dưới ngưỡng cố định
    assert cham(65, 5, tmp_path / "khong-co") == 1
    (ad / "adapter_config.json").write_text((ad / "adapter_config.json").read_text().replace('"lora_alpha": 19.2', '"lora_alpha": 25'))
    assert cham(65, 5, ad) == 1


def test_khong_phat_hanh_lai_adapter_da_co(tmp_path):
    """Adapter 4B trong kho trùng bản đã phát hành thì bỏ qua; khác hoặc chưa từng phát hành thì vẫn phát hành."""
    import shutil, subprocess
    ad = tmp_path / "ad"; shutil.copytree(f"{R}/models/adapter-4b", ad); c = ad / "adapter_config.json"
    c.write_text(json.dumps({**json.loads(c.read_text()), "base_model_name_or_path": "nen"}))  # CI ghi tên thư mục tạm
    gh = tmp_path / "gh"; gh.write_text(f"""#!/bin/sh
if [ "$2" = list ]; then echo '[{{"tagName":"v9"}}]'; exit 0; fi
[ "$5" = hitechcloud-legal-4b-adapter.tar.gz ] && tar czf "$7/$5" -C {ad} .
"""); gh.chmod(0o755)
    def run(): return subprocess.run([sys.executable, f"{R}/scripts/ci.py", "chua-phat-hanh", "1.7b,4b"], capture_output=True, text=True, check=True, env={**os.environ, "GITHUB_OUTPUT": "", "PATH": f"{tmp_path}:{os.environ['PATH']}"}).stdout.splitlines()[-1]
    assert run() == "ten = 1.7b"
    c.write_text(c.read_text().replace('"r": 16', '"r": 8')); assert run() == "ten = 1.7b,4b"


def test_bo_chon_khong_lan_de_cham():
    """Bộ câu dùng để chọn cách trộn adapter không được trùng câu hỏi hay điều luật của đề chấm."""
    doc = lambda f: [json.loads(l) for l in open(f"{R}/eval/{f}.jsonl")]
    cham = doc("qa_eval") + doc("qa_mo_rong"); chon = doc("chon"); dieu = {g for r in cham for g in r["gold"]}
    assert len(chon) == 37 and not {r["q"].lower() for r in chon} & {r["q"].lower() for r in cham}
    trung = [r["q"] for r in chon if set(r["gold"]) & dieu]
    assert not trung, trung
