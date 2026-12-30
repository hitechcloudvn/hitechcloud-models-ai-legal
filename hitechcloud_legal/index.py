"""Chỉ mục BM25 trên SQLite FTS5: không cần GPU, không cần thư viện ngoài."""
import json
import lzma
import os
import re
import sqlite3
from multiprocessing import Pool

from . import updates
from .text import index_text, norm, query_terms, words

PRIOR = {"Hiến pháp": 1.12, "Bộ luật": 1.15, "Luật": 1.15, "Pháp lệnh": 1.05, "Nghị định": 1.0,
         "Nghị quyết": 1.0, "Văn bản hợp nhất": 0.75, "Thông tư": 0.9, "Thông tư liên tịch": 0.85, "Quyết định": 0.8,
         "Chỉ thị": 0.6, "Sắc lệnh": 0.6, "Sắc luật": 0.6, "HiTechCloud": 0.85,
         "Thủ tục hành chính": 0.75, "Trả lời của cơ quan nhà nước": 0.7, "Tài liệu cơ quan nhà nước": 0.6, "Số liệu thống kê": 0.4}
WEIGHTS = (3.0, 1.5, 1.0)  # tiêu đề Điều, tên văn bản, nội dung
STATE = {"con": 1.0, "chua": 0.6, "het": 0.4}  # ưu tiên quy định đang áp dụng hôm nay
FUTURE = re.compile(r"sắp tới|có hiệu lực|(?<!đổi )\bmới\b|sửa đổi|bãi bỏ|thay thế|\b20(2[6-9]|3\d)\b|(từ|sau) (ngày|tháng|năm)", re.I)
PROC = re.compile(r"thủ tục|hồ sơ|giấy tờ|lệ phí|nộp ở đâu|bao lâu|cấp lại|cấp đổi|đăng ký|xin cấp|xin giấy", re.I)
STAT = re.compile(r"số liệu|thống kê|tỷ lệ|tốc độ|chỉ số|sản lượng|dân số|bình quân|tổng số|tỉ lệ", re.I)
PLACE = re.compile(r"\b(?:tỉnh|thành phố|tp\.?)\s+(.+)$", re.I)
REF = re.compile(r"điều\s+(\d+[a-zđ]?)", re.I)


def read_rows(path):
    op = lzma.open if str(path).endswith(".xz") else open
    with op(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def _prep(line):
    r = json.loads(line)
    return r, (index_text(r.get("title", "")), index_text(r.get("doc", "")), index_text(r["text"]))


def _lines(paths):
    for p in paths:
        with (lzma.open if str(p).endswith(".xz") else open)(p, "rt", encoding="utf-8") as f:
            yield from (l for l in f if l.strip())


def build(paths, db):
    tmp = str(db) + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    c = sqlite3.connect(tmp)
    c.executescript("""PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
        CREATE TABLE art(id INTEGER PRIMARY KEY, number TEXT, type TEXT, doc TEXT, article TEXT, title TEXT,
                         text TEXT, issued TEXT, effective TEXT, status TEXT, url TEXT, expires TEXT, org TEXT);
        CREATE VIRTUAL TABLE fts USING fts5(title, doc, body, content='', tokenize="unicode61 remove_diacritics 0 tokenchars '_'");""")
    n = 0
    with Pool() as pool:  # tách từ là phần nặng nhất, chia đều cho các nhân
        for r, t in pool.imap(_prep, _lines(paths), chunksize=400):
            n += 1
            c.execute("INSERT INTO art VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (n, *[r.get(k, "") or "" for k in ("number", "type", "doc", "article", "title", "text",
                                                       "issued", "effective", "status", "url", "expires", "org")]))
            c.execute("INSERT INTO fts(rowid,title,doc,body) VALUES(?,?,?,?)", (n, *t))
    c.execute("CREATE INDEX art_no ON art(article)")
    c.execute("CREATE INDEX art_so ON art(number, article)")
    c.execute("INSERT INTO fts(fts) VALUES('optimize')")
    c.commit()
    c.close()
    os.replace(tmp, db)
    return n


class Index:
    def __init__(self, db, fast=False):
        if not os.path.exists(db):
            raise FileNotFoundError(f"Chưa có chỉ mục {db}. Chạy: python -m hitechcloud_legal build-index")
        self.c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, check_same_thread=False)
        self.c.row_factory = sqlite3.Row
        self.c.execute("CREATE VIRTUAL TABLE temp.vocab USING fts5vocab(main, fts, row)")
        self.fast = fast
        self.n = self.c.execute("SELECT max(id) FROM art").fetchone()[0] or 0

    def _match(self, terms):
        if len(terms) > 40 and self.n:  # câu hỏi kể lể dài: 40 từ hiếm nhất đã đủ phân biệt, tra nhanh hơn hẳn
            df = {t: (self.c.execute("SELECT doc FROM temp.vocab WHERE term=?", (t,)).fetchone() or [0])[0] for t in terms}
            terms = sorted((t for t in terms if df[t]), key=df.get)[:40] or terms[:40]
        full = " OR ".join(f'"{t}"' for t in terms)
        if not self.fast or self.n < 50000:
            return full
        # chế độ nhanh (khoảng 9 lần): chỉ xét Điều có ít nhất một từ hiếm; hit@1 giảm nhẹ nên chỉ dùng khi dựng dữ liệu
        rare = [t for t in terms if 0 < (self.c.execute("SELECT doc FROM temp.vocab WHERE term=?", (t,)).fetchone() or [0])[0] <= .03 * self.n]
        return "(" + " OR ".join(f'"{t}"' for t in rare) + f") AND ({full})" if len(rare) >= 3 else full

    def search(self, q, k=5, types=None, per_doc=3):
        """Trả về tối đa k Điều. Tham chiếu tường minh kiểu "Điều 301 Luật Thương mại" được ưu tiên tuyệt đối."""
        terms = query_terms(q)
        if not terms:
            return []
        match = self._match(terms)
        sql = ("SELECT a.*, -bm25(fts,?,?,?) AS s FROM fts JOIN art a ON a.id=fts.rowid WHERE fts MATCH ? "
               "ORDER BY bm25(fts,?,?,?) LIMIT 200")
        rows = [dict(r) for r in self.c.execute(sql, (*WEIGHTS, match, *WEIGHTS))]
        hits, future = self._explicit(q), bool(FUTURE.search(q))
        if future:  # hỏi về quy định sắp tới: lấy thêm riêng các văn bản chưa có hiệu lực
            have = {r["id"] for r in rows}
            rows += [dict(r) for r in self.c.execute(sql.replace("ORDER BY", "AND a.effective > ? ORDER BY").replace("200", "40"), (*WEIGHTS, match, updates.today(), *WEIGHTS)) if r["id"] not in have]
        # văn bản được gọi đúng tên hoặc số hiệu thì ưu tiên; luật mới trùng tên luật đang áp dụng chỉ lên trước khi hỏi về tương lai
        qw, ql = " " + " ".join(words(q)) + " ", q.lower()
        for r in rows:
            r["state"] = updates.state(r)
            r["named"] = r["type"] in ("Bộ luật", "Luật", "Pháp lệnh") and f" {' '.join(words(r['doc']))} " in qw
        current = {r["doc"].lower() for r in rows if r["named"] and r["state"] == "con"}
        for r in rows:
            s, named = r.pop("state"), r.pop("named")
            w = STATE[s]
            if s == "chua" and (future or named and r["doc"].lower() not in current):
                w = 1.4 if named else 1.0
            elif named and s == "con":
                w = 1.15
            if r["number"].lower() in ql:
                w = 2.5
            if r["type"] != "HiTechCloud" and r["issued"] < "2005" and r["number"].lower() not in ql:
                w *= 0.8  # nguồn hiếm khi đánh dấu hết hiệu lực cho văn bản quá cũ
            if r["status"].startswith("Cần kiểm tra"):
                w *= 0.8
            if r["type"] in ("Quyết định", "Nghị quyết", "Chỉ thị") and re.search("UBND|HĐND|nhân dân", r.get("org") or ""):
                g = PLACE.search(r.get("org"))  # văn bản địa phương chỉ áp dụng trong địa bàn: chỉ lên trước khi câu hỏi nhắc tới nơi đó
                w *= 1.3 if g and f" {' '.join(words(g[1]))} " in qw else 0.35
            if r["type"] == "Thủ tục hành chính" and PROC.search(q) or r["type"] == "Số liệu thống kê" and STAT.search(q):
                w *= 1.5
            r["score"] = r.pop("s") * PRIOR.get(r["type"], 1.0) * w
        rows.sort(key=lambda r: -r["score"])
        out, seen, count = [], set(), {}
        for r in hits + rows:
            doc = (r["number"], r["doc"])  # "15/2023/QĐ-UBND" có ở nhiều tỉnh
            key = (doc, r["article"], r["title"])
            if key in seen or (types and r["type"] not in types):
                continue
            if r not in hits and count.get(doc, 0) >= per_doc:
                continue
            seen.add(key)
            count[doc] = count.get(doc, 0) + 1
            out.append(r)
            if len(out) == k:
                break
        return out

    def with_amendments(self, q, rows):
        """Điều đứng đầu đã bị sửa (hoặc sắp bị sửa và câu hỏi hướng tới tương lai): chèn chính đoạn luật sửa nó, giữ nguyên số căn cứ."""
        k, out, new = len(rows), [], []
        for i, r in enumerate(rows):
            out.append(r)
            if i > 1 or len(new) == 2:
                continue
            for a in updates.auto()["amended"].get(r["number"], {}).get(str(r["article"]).lower(), [])[::-1]:
                if a["verb"] == "bãi bỏ" or a["from"] > updates.today() and not FUTURE.search(q):
                    continue
                m = re.match(r"(?:khoản (\S+) )?Điều (\S+) ", a["where"])
                hit = self.c.execute("SELECT * FROM art WHERE article=? AND number=? AND title LIKE ? LIMIT 1",
                                     (m[2], a["doc"], f"%(khoản {m[1]}%" if m[1] else "%")).fetchone()
                if hit and all(hit["id"] != x.get("id") for x in rows + new):
                    new.append(dict(hit, score=r["score"]))
                    out.append(new[-1])
                    break
        return out[:max(k, 2)] if new else rows

    def _explicit(self, q):
        nums = [m.lower() for m in REF.findall(norm(q))]
        if not nums:
            return []
        qw = " " + " ".join(words(q)) + " "
        found = []
        for num in dict.fromkeys(nums):
            for r in self.c.execute("SELECT * FROM art WHERE article=? COLLATE NOCASE", (num,)):
                name = " ".join(words(r["doc"]))
                if r["type"] in ("Bộ luật", "Luật", "Hiến pháp", "Pháp lệnh") and f" {name} " in qw or r["number"].lower() in q.lower():
                    found.append(dict(r, score=(1e3 + len(name)) * (1.1 if FUTURE.search(q) and updates.state(dict(r)) == "chua" else STATE[updates.state(dict(r))])))
        return sorted(found, key=lambda r: -r["score"])[:3]
