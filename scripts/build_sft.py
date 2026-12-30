#!/usr/bin/env python3
"""Dựng bộ SFT: hỏi đáp có căn cứ, từ chối khi thiếu căn cứ, soạn điều khoản, rà soát điều khoản.

    python scripts/build_sft.py --db build/legal.db --out data/sft.jsonl.xz

Câu trả lời luôn dựng từ chính lời văn luật trong kho (hoặc lời trả lời của bộ, ngành). Mỗi con số trong câu trả lời đều phải có
trong căn cứ. Mọi Điều dùng để chấm điểm (eval/*.jsonl) bị loại khỏi bộ huấn luyện.
"""
import argparse, glob, json, lzma, os, random, re, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from hitechcloud_legal import clauses as C
from hitechcloud_legal.index import Index
from hitechcloud_legal import core, updates
from hitechcloud_legal.index import read_rows
from hitechcloud_legal.prompts import REFUSE, ask_messages, focus, label, plain_messages
from hitechcloud_legal.text import index_text, query_terms, scrub

R = os.path.join(os.path.dirname(__file__), "..")
ap = argparse.ArgumentParser()
ap.add_argument("--db", default="build/legal.db"); ap.add_argument("--out", default="data/sft.jsonl.xz")
for k, v in (("trich", 3000), ("cong-dan", 1500), ("dinh-nghia", 500), ("thu-tuc", 500), ("so-lieu", 150), ("hitechcloud", 30), ("tu-choi", 250)):
    ap.add_argument("--n-" + k, type=int, default=v)
a = ap.parse_args()
rnd = random.Random(2026)
ix = Index(a.db, fast=True)
held = {g for f in glob.glob(f"{R}/eval/qa_*.jsonl") for l in open(f) for g in json.loads(l)["gold"]}
out = []


def art(ref):
    n, k = ref.split(":")
    r = ix.c.execute("SELECT * FROM art WHERE number=? AND article=? ORDER BY length(text) DESC", (n, k)).fetchone()
    assert r, ref
    return dict(r)


def add(kind, msgs, answer):
    out.append({"kind": kind, "messages": msgs + [{"role": "assistant", "content": answer.strip()}]})


def negatives(q, gold, n):
    ids = {(g["number"], g["article"]) for g in gold}
    return [r for r in ix.search(q, 8) if (r["number"], r["article"]) not in ids][:n]


# 1. Hỏi đáp viết tay (đảo vị trí căn cứ, thêm nhiễu)
q = None
hand = []
for ln in open(f"{R}/data/qa_train.txt", encoding="utf-8"):
    if ln.startswith("#"): continue
    if ln.startswith("? "):
        s, refs = ln[2:].rsplit("|", 1); hand.append([s.strip(), [x.strip() for x in refs.split(",")], ""])
    elif hand: hand[-1][2] += ln
for s, refs, ans in hand:
    gold = [art(x) for x in refs]
    neg = negatives(s, gold, 3)
    for v in range(4):
        rows = gold + neg[:v if len(gold) < 3 else min(v, 1)]
        idx = list(range(len(rows)))
        if v: rnd.shuffle(idx)
        new = {old + 1: idx.index(old) + 1 for old in range(len(gold))}
        t = re.sub(r"\[(\d)\]", lambda m: f"[{new[int(m.group(1))]}]", ans)
        add("tinh-huong", ask_messages(s, [rows[i] for i in idx], 700), t)

# 2. Hỏi đáp có căn cứ, dựng song song: mỗi việc tự tìm thêm căn cứ nhiễu bằng chính bộ tra cứu thật
LEAD = ["Theo {l} [{i}]:", "Vấn đề này được quy định tại {l} [{i}]:", "Căn cứ {l} [{i}]:"]
QTY = re.compile(r"(?<![\d/.,-])\d+(?:[.,]\d+)*(?:\s*\([^)]{2,20}\))?\s*(?:%|phần trăm|ngày làm việc|ngày|tháng|năm|giờ|tuổi|đồng|triệu đồng|lần|người|m2|km/h|km)(?!\w)(?! \d)", re.I)
ASKQ = re.compile(r"bao nhiêu|bao lâu|mấy|thời hạn|mức nào|tối đa|tối thiểu", re.I)
LIMIT = 900  # bằng độ dài mỗi căn cứ khi chạy thật (prompts.context)
sq = lambda t: re.sub(r"\s+", " ", t).strip()


def sample(kind, q, g, answer, nneg, r):
    """answer(i) -> lời giải khi căn cứ đúng mang số i (nhiều căn cứ: danh sách số). Trả None nếu lời giải có số liệu không nằm trong căn cứ."""
    gold = g if isinstance(g, list) else [g]; ids = {(x["number"], x["article"]) for x in gold}
    rows = gold + ([x for x in ix.search(q, 6) if (x["number"], x["article"]) not in ids and f"{x['number']}:{x['article']}" not in held][:nneg] if nneg else [])
    r.shuffle(rows); n = [rows.index(x) + 1 for x in gold]; t = answer(n if isinstance(g, list) else n[0])
    seen = [{**x, "text": focus(x["text"], q, LIMIT)} for x in rows]
    if not t or [w for w in core.check(t, seen, q)]: return None
    return {"kind": kind, "messages": ask_messages(q, rows, LIMIT) + [{"role": "assistant", "content": t.strip()}]}


def j_quote(q, g, lines, r):
    """Trích đúng những dòng trả lời câu hỏi, KHÔNG nói về hiệu lực: tình trạng hiệu lực do core.ask lấy từ dữ liệu, dạy model nói thì nó tự chế ngày. Dòng nào không hiện trong căn cứ rút gọn thì bỏ cả mẫu, tránh dạy model đoán."""
    text = g["text"].split("\n"); vis = set(focus(g["text"], q, LIMIT).split("\n"))
    pick = [text[i] for i in lines if i < len(text)]
    if not pick or any(x not in vis for x in pick) or not 60 <= sum(map(len, pick)) <= 800: return None
    body = "\n".join("> " + x for x in pick); nums = {sq(m[0]) for x in pick for m in QTY.finditer(x)}
    short = f" **{nums.pop()}**." if len(nums) == 1 and ASKQ.search(q) else ""  # nêu nguồn trước, con số sau: nêu số trước thì model hay dừng mà quên dẫn nguồn
    lead = r.choice(LEAD)
    return sample("trich-dan", q, g, lambda i: lead.format(l=label(g), i=i) + short + "\n\n" + body, r.choice([1, 2, 3, 3, 3]), r)  # chạy thật có 4 căn cứ


def j_agency(q, gold, ans, r):
    """Lời trả lời của bộ, ngành cho người dân: gắn số căn cứ ở cuối câu viện dẫn Điều đó lần đầu."""
    ans = re.sub(r"\s*\((?:đã )?(?:được )?(?:sửa đổi|bổ sung|thay thế|đính chính)[^()]*\)", "", ans)  # số hiệu văn bản sửa đổi không có trong căn cứ
    ans = re.sub(r",? ngày \d{1,2}(?:/| tháng )\d{1,2}(?:/| năm )\d{4}(?: của (?:Chính phủ|Quốc hội|Bộ trưởng Bộ [^,;.]{3,40}|Bộ [^,;.]{3,40}?)(?= quy định| hướng dẫn| về|[,;.]))?", "", ans)

    def answer(ns):
        t = ans
        for g, i in sorted(zip(gold, ns), key=lambda z: z[0]["article"]):
            m = re.search(rf"Điều {g['article']}\b", t)
            if not m: return None
            e = re.search(r"[.:;,](?=\s|$)|\n|$", t[m.end():]); k = m.end() + e.start()
            t = t[:k] + f" [{i}]" + t[k:]
        return t
    return sample("cong-dan", q, gold, answer, r.choice([1, 2, 3, 3]) if len(gold) == 1 else r.choice([1, 2]), r)


def j_def(term, line, g, r):
    q = r.choice(["{t} là gì?", "Thế nào là {t}?", "Pháp luật định nghĩa {t} như thế nào?", "Khái niệm {t} được hiểu thế nào?"]).format(t=term[0].lower() + term[1:])
    if line not in focus(g["text"], q, LIMIT).split("\n"): return None
    d = re.sub(r"^\d+[a-zđ]?\.\s*", "", line)
    return sample("dinh-nghia", q[0].upper() + q[1:], g, lambda i: f"Theo {label(g)} [{i}]:\n\n**{d[:len(term)]}**{d[len(term):]}", r.choice([1, 2, 3, 3]), r)


def j_proc(g, r):
    name = g["doc"].replace("Thủ tục: ", ""); body = g["text"].split("\n")[2:]; t = g["title"].split(" (phần")[0]
    ask = {"Trình tự thực hiện": ["Trình tự thực hiện thủ tục {n}?", "Tôi muốn làm thủ tục {n} thì qua những bước nào?"], "Thành phần hồ sơ": ["Hồ sơ {n} gồm những giấy tờ gì?", "Làm thủ tục {n} cần chuẩn bị giấy tờ gì?"],
           "Thời hạn, cách nộp và phí": ["Thủ tục {n} mất bao lâu và lệ phí bao nhiêu?", "Nộp hồ sơ {n} ở đâu, bao lâu có kết quả?"], "Yêu cầu, điều kiện và kết quả": ["Điều kiện để {n} là gì?"]}.get(t)
    if not ask: return None
    q = r.choice(ask).format(n=name[0].lower() + name[1:])
    if any(x not in focus(g["text"], q, LIMIT).split("\n") for x in body): return None
    return sample("thu-tuc", q, g, lambda i: f"Theo {name[0].lower() + name[1:]} trên Cổng Dịch vụ công quốc gia (mã {g['number']}) [{i}]:\n\n".replace("Theo ", "Theo thủ tục ", 1) + "\n".join("> " + x for x in body), r.choice([1, 2, 3]), r)


UNIT = " Bảng trích không ghi đơn vị tính; hãy mở bảng gốc để xem đơn vị trước khi dùng."  # cổng số liệu không trả đơn vị qua API


def j_stat(g, r):
    L = [x for x in g["text"].split("\n")[2:] if x.count(";") >= 2 and ": " in x]
    if not L: return None
    x = r.choice(L); head, cells = x.rsplit(": ", 1); c = [z.rsplit(" ", 1) for z in cells.split("; ")]; c = [z for z in c if len(z) == 2 and re.search(r"(19|20)\d\d$", z[0])]
    if not c: return None
    y, v = r.choice(c); t = re.sub(r"\s*(phân theo|chia theo).*$", "", g["title"]).strip("* ")
    q = f"{t} của {head} năm {y.replace('Sơ bộ ', '')} là bao nhiêu?"
    if x not in focus(g["text"], q, LIMIT).split("\n"): return None
    return sample("so-lieu", q, g, lambda i: f"Theo số liệu Cục Thống kê, bảng \"{t}\" [{i}]: **{v}**{' (số sơ bộ)' if 'Sơ bộ' in y else ''}.{UNIT}", r.choice([1, 2]), r)


def j_refuse(q, gold, r):
    law = [x for x in ix.search(q, 40, per_doc=2) if x["number"] != gold.split(":")[0]][-4:]
    if len(law) < 3 or len(set(query_terms(q)) & set(index_text(" ".join(x["text"] for x in law)).split())) > .6 * len(set(query_terms(q))): return None
    law = law[:r.choice([3, 4, 4])]; names = "; ".join(f"[{i}] quy định về {x['title'][0].lower() + x['title'][1:]}" if x["title"] else f"[{i}] là {label(x)}" for i, x in enumerate(law, 1))
    t = f"{REFUSE} {names}. Các căn cứ này không trực tiếp quy định vấn đề được hỏi.\n\nBạn nên tra thêm văn bản chuyên ngành hoặc hỏi luật sư trước khi quyết định."
    return {"kind": "tu-choi", "messages": ask_messages(q, law, LIMIT) + [{"role": "assistant", "content": t}]}


def job(z):
    global ix
    if os.getpid() != job.pid: ix, job.pid = Index(a.db, fast=True), os.getpid()  # mỗi tiến trình mở kết nối riêng
    f, args, seed = z
    try: return f(*args, random.Random(seed))
    except (AssertionError, IndexError): return None


job.pid = os.getpid()


def collect(kind, jobs, want):
    """Chạy tới khi đủ số mẫu; in tỷ lệ mẫu bị loại để biết bộ lọc có quá chặt không."""
    if not want: return
    got, tried = [], 0
    with Pool() as p:
        for x in p.imap(job, ((f, args, rnd.random()) for f, args in jobs), chunksize=8):
            tried += 1
            if x: got.append(x)
            if tried % 1000 == 0: print(" ", kind, tried, len(got), flush=True)
            if len(got) >= want: p.terminate(); break
    print(f"{kind}: {len(got)} mẫu / {tried} ứng viên", flush=True); out.extend(got)


def one_row(ref):  # Điều dài bị tách nhiều mục trong kho thì bỏ: số dòng trong gov-qa tính trên toàn Điều
    n, k = ref.split(":"); r = [dict(x) for x in ix.c.execute("SELECT * FROM art WHERE number=? AND article=? AND type NOT IN ('HiTechCloud','Văn bản hợp nhất')", (n, k))]
    return r[0] if len(r) == 1 and ref not in held and updates.state(r[0]) == "con" and not r[0]["status"].startswith("Cần kiểm tra") else None


QA = [r for r in read_rows(f"{R}/data/gov/gov-qa.jsonl.xz") if r["ref"] not in held and r["dong"]]
rnd.shuffle(QA); per = {}


def spread(rows, k):
    for r in rows:  # mỗi Điều tối đa k câu, để phủ được nhiều luật
        per[r["ref"]] = per.get(r["ref"], 0) + 1
        if per[r["ref"]] <= k: yield r


collect("trich-dan", ((j_quote, (r["q"], g, r["dong"])) for r in spread(QA, 1) if (g := one_row(r["ref"]))), a.n_trich)
CP = f"{R}/data/gov/gov-qa-cp.jsonl.xz"
if os.path.exists(CP):
    rows = [r for r in read_rows(CP) if r.get("refs") and len(r["a"]) <= 1500 and len(r["q"]) <= 900]; rows.sort(key=lambda r: r["date"], reverse=True)
    collect("cong-dan", ((j_agency, (r["q"], g, r["a"])) for r in rows if 1 <= len(r["refs"]) <= 3 and all(g := [one_row(x) for x in r["refs"]])), a.n_cong_dan)
D = []
for g in map(dict, ix.c.execute("SELECT * FROM art WHERE title LIKE '%iải thích từ ngữ%' AND type IN ('Luật','Bộ luật','Nghị định','Thông tư')")):
    if updates.state(g) != "con" or f"{g['number']}:{g['article']}" in held: continue
    for l in g["text"].split("\n")[1:]:
        m = re.match(r"^\d+[a-zđ]?\.\s*([^:.;]{4,70}?) (?:là|bao gồm|được hiểu là) ", l)
        if m and 60 < len(l) < 700: D.append((m[1], l, g))
rnd.shuffle(D); collect("dinh-nghia", ((j_def, x) for x in D), a.n_dinh_nghia)
P = [dict(r) for r in ix.c.execute("SELECT * FROM art WHERE type='Thủ tục hành chính' AND length(text) BETWEEN 150 AND 1100 AND length(doc) < 160")]
rnd.shuffle(P); collect("thu-tuc", ((j_proc, (g,)) for g in P), a.n_thu_tuc)
P = [dict(r) for r in ix.c.execute("SELECT * FROM art WHERE type='Số liệu thống kê'")] * 3
rnd.shuffle(P); collect("so-lieu", ((j_stat, (g,)) for g in P), a.n_so_lieu)

# 3. Văn bản HiTechCloud
rows = [dict(r) for r in ix.c.execute("SELECT * FROM art WHERE type='HiTechCloud' AND length(text) BETWEEN 250 AND 800 AND length(title) BETWEEN 12 AND 90 AND text NOT LIKE '%[%' AND text NOT LIKE '%|%'")]
rnd.shuffle(rows)
for g in rows[:a.n_hitechcloud]:
    q = f"HiTechCloud quy định thế nào về {g['title'][0].lower() + g['title'][1:]}?"
    x = sample("hitechcloud", q, g, lambda i: f"Theo {label(g)} [{i}]:\n\n" + "\n".join("> " + t for t in g["text"].split("\n")[1:]), 1, rnd)
    if x: out.append(x)

# 4. Từ chối: căn cứ cùng lĩnh vực nhưng không chứa câu trả lời, hoặc câu hỏi ngoài phạm vi. Giữ ít: nhiều mẫu từ chối làm model từ chối oan
collect("tu-choi", ((j_refuse, (r["q"], r["ref"])) for r in QA[::-1]), a.n_tu_choi)
OFF = """Thời tiết Hà Nội cuối tuần này thế nào?|Giá vàng hôm nay bao nhiêu?|Đội nào sẽ vô địch bóng đá năm nay?|Cách nấu phở bò ngon?|Nên mua cổ phiếu nào tuần này?|Viết giúp tôi bài thơ về mùa thu.
Tỷ giá đô la tuần tới tăng hay giảm?|Làm sao để giảm cân nhanh?|Phim nào đang chiếu rạp hay nhất?|Dịch giúp tôi câu này sang tiếng Anh.|Kể một câu chuyện cười đi.|Hôm nay tôi nên mặc gì?
Mua điện thoại nào tốt trong tầm giá 10 triệu?|Làm bánh mì tại nhà cần nướng bao nhiêu phút?|Cách trồng hoa hồng trong chậu?|Nên học tiếng Nhật hay tiếng Hàn trước?|Bài hát nào đang được nghe nhiều nhất?
Cách cài Windows trên máy tính cũ?|Viết công thức Excel cộng một cột.|Laptop bị nóng thì phải làm sao?|Chó con mấy tháng thì cai sữa?|Cây kim tiền bị vàng lá xử lý thế nào?|Mỗi ngày nên uống bao nhiêu nước?
Đau đầu nên uống thuốc gì?|Chạy bộ buổi sáng hay buổi tối tốt hơn?|Khoảng cách từ Trái Đất đến Sao Mộc là bao nhiêu?|Ai là người phát minh ra bóng đèn?|Đỉnh núi cao nhất thế giới cao bao nhiêu mét?
Thủ đô của Úc là thành phố nào?|Quán cà phê nào đẹp ở Hội An?|Từ Huế vào Nha Trang đi tàu hay máy bay tiện hơn?|Đi biển Phú Quốc mùa nào ít mưa?|Người yêu giận thì nên nhắn gì?|Tên hay cho bé gái sinh năm nay?
Xổ số miền Nam chiều nay ra số mấy?|Cung Bảo Bình tháng này may mắn không?|Mơ thấy rắn là điềm gì?|Giá xăng tuần sau tăng hay giảm?|Đồng Ethereum có nên mua lúc này không?|Giá nhà ở quận 7 sang năm thế nào?
Cách chơi cờ vua cho người mới?|Ca sĩ nào vừa ra album mới?|Tóm tắt truyện Dế Mèn phiêu lưu ký.|Giải phương trình x bình phương trừ 4 bằng 0.|Viết hàm JavaScript đảo ngược chuỗi.|Máy giặt kêu to khi vắt là bị gì?
Lệ phí cấp hộ chiếu cho người ngoài hành tinh là bao nhiêu?|Nuôi rồng trong chung cư bị phạt bao nhiêu tiền?|Đăng ký quyền sử dụng đất trên Sao Kim làm ở đâu?|Thời hạn cấp bằng lái cỗ máy thời gian là mấy ngày?
Cưỡi kỳ lân vượt đèn đỏ bị phạt thế nào?|Kết hôn với nhân vật hoạt hình cần giấy tờ gì?|Thuế thu nhập của ma cà rồng tính thế nào?|Bảo hiểm xã hội cho phù thủy đóng bao nhiêu phần trăm?"""
for q in OFF.replace("\n", "|").split("|"):  # căn cứ lấy bằng chính bộ tra cứu: khi chạy thật câu lạc đề vẫn kèm đủ 4 Điều trông có vẻ gần
    law = [x for x in ix.search(q, 6) if f"{x['number']}:{x['article']}" not in held][:4]
    for _ in range(3):
        rnd.shuffle(law)
        add("tu-choi", ask_messages(q, law, LIMIT), f"{REFUSE} Các căn cứ được cung cấp không liên quan đến câu hỏi này. Tôi chỉ hỗ trợ vấn đề pháp lý và hợp đồng.")

# 6. Soạn điều khoản
KINDS = ["hợp đồng cung cấp dịch vụ cloud", "hợp đồng phát triển phần mềm", "hợp đồng thuê máy chủ", "hợp đồng mua bán thiết bị", "hợp đồng dịch vụ bảo trì", "hợp đồng tư vấn", "hợp đồng hợp tác kinh doanh"]
ASK = ["Soạn điều khoản {t} cho {k}.", "Viết giúp tôi điều khoản {t}.", "Cho tôi mẫu điều khoản về {t} trong {k}.", "Draft điều khoản {t}, có căn cứ pháp luật.", "Tôi cần điều khoản {t} chặt chẽ."]
SPECIAL = {"thu-viec", "cham-dut-lao-dong", "bao-mat-lao-dong", "lai-suat-vay", "thue-van-phong", "gop-von", "uy-quyen", "nguoi-tieu-dung", "giao-hang"}
for c in C.load():
    base = "; ".join(f"Điều {b.split(':')[1]} {art(b)['doc']} ({b.split(':')[0]})" for b in c["basis"])
    ans = f"**{c['title']}**\n\n{c['body']}\n\n**Căn cứ:** {base}."
    if c["notes"]: ans += "\n\n**Lưu ý:** " + " ".join(c["notes"])
    tt = c["title"][0].lower() + c["title"][1:] if not c["title"].startswith("SLA") else c["title"]
    for p in rnd.sample(ASK, 4):
        s = p.format(t=rnd.choice([tt, c["keywords"][0]]), k=rnd.choice(KINDS))
        if c["id"] in SPECIAL: s = s.split(" cho hợp đồng")[0].split(" trong hợp đồng")[0].rstrip(".") + "."
        add("soan-thao", plain_messages(s), ans)

# 7. Rà soát điều khoản có lỗi
BAD = [
    "Bên nào vi phạm hợp đồng phải chịu phạt {x}% tổng giá trị hợp đồng.", "Trường hợp giao hàng chậm, Bên B chịu phạt {x}% giá trị phần hàng giao chậm.",
    "Chậm thanh toán chịu lãi {y}%/tháng trên số tiền chậm trả.", "Tranh chấp được giải quyết tại Trọng tài thương mại hoặc Tòa án có thẩm quyền.",
    "Bên A có quyền đơn phương thay đổi nội dung hợp đồng bất cứ lúc nào mà không cần thông báo.", "Bên B không chịu trách nhiệm nào đối với mọi thiệt hại của Bên A.",
    "Hợp đồng lao động: thời gian thử việc {z} tháng, lương thử việc bằng {w}% lương chính thức.", "Người lao động đi trễ bị phạt tiền 100.000 đồng mỗi lần."]
for b in BAD:
    for v in range(4):
        s = b.format(x=rnd.choice([10, 12, 15, 20, 30]), y=rnd.choice([2, "2,5", 3, 4]), z=rnd.choice([3, 4, 6]), w=rnd.choice([70, 75, 80]))
        F = [f for f in C.review(s) if f["level"] != "thiếu"]
        assert F, s
        t = "\n\n".join(f"{i}. **Vấn đề:** {f['issue']}\n   **Căn cứ:** " + "; ".join(f"Điều {x.split(':')[1]} {art(x)['doc']}" for x in f["basis"]) + f".\n   **Đề xuất:** {f['fix']}" for i, f in enumerate(F, 1))
        add("ra-soat", plain_messages(rnd.choice(["Rà soát điều khoản sau:\n\"{s}\"", "Điều khoản này có rủi ro gì?\n\"{s}\"", "Kiểm tra giúp tôi: \"{s}\""]).format(s=s)), t)

rnd.shuffle(out)
with (lzma.open if a.out.endswith(".xz") else open)(a.out, "wt", encoding="utf-8") as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
from collections import Counter
print(len(out), Counter(r["kind"] for r in out), sum(len(m["content"]) for r in out for m in r["messages"]) // 1000, "nghìn ký tự")
