#!/usr/bin/env python3
"""Thu thập từ các cổng thông tin nhà nước (*.gov.vn, *.chinhphu.vn). Tôn trọng robots.txt, chạy lại là tiếp tục.

    python scripts/fetch_gov.py hoidap work/hoidap-cp.jsonl          # Cổng TTĐT Chính phủ: bộ, ngành trả lời người dân
    python scripts/fetch_gov.py thue   work/thue.jsonl               # Thủ tục hành chính thuế (dichvucong.gdt.gov.vn)
    python scripts/fetch_gov.py cong   work/cong-gov.jsonl [số trang mỗi cổng]  # các cổng khác: hỏi đáp, thủ tục, chức năng nhiệm vụ

Cổng nào chặn truy cập tự động (403, "Request Rejected") thì bỏ qua và ghi vào danh mục, không tìm cách vượt.
"""
import html, http.cookiejar, json, os, re, sys, threading, time, unicodedata, urllib.parse, urllib.request, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from datetime import date

UA = "Mozilla/5.0 (compatible; vn-legal-corpus)"
CP = "https://chinhsachonline.chinhphu.vn"
TAX = "https://dichvucong.gdt.gov.vn/tthc/homelogin"


def get(url, tries=3, timeout=30, opener=None, data=None, limit=3_000_000):
    for i in range(tries):
        try:
            r = (opener.open if opener else urllib.request.urlopen)(urllib.request.Request(url, data, {"User-Agent": UA}), timeout=timeout)
            b = r.read(limit); m = re.search(r"charset=([\w-]+)", r.headers.get("Content-Type", ""))
            return r.geturl(), b.decode(m[1] if m else "utf-8", "ignore")
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 410): raise
            err = e
        except Exception as e:
            err = e
        time.sleep(2 * (i + 1))
    raise err


def text(h):
    h = re.sub(r"<!--.*?-->|<(script|style|noscript|svg|select|form|nav|header|footer)\b.*?</\1>", " ", h, flags=re.S | re.I)
    h = re.sub(r"\s+", " ", h)
    h = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", " | ", h)
    h = re.sub(r"<(br|/p|/div|/li|/tr|/h\d|/ul|/table)[^>]*>", "\n", h, flags=re.I)
    t = unicodedata.normalize("NFC", html.unescape(re.sub(r"<[^>]+>", "", h))).replace("\xa0", " ").replace("\u200b", "")
    return "\n".join(x for x in (re.sub(r"[ \t]+", " ", l).strip() for l in t.split("\n")) if x)


def run(todo, one, dst, workers=8):
    """Tải song song, ghi từng dòng ngay khi xong; bỏ qua phần đã có."""
    done = {json.loads(l)["url"] for l in open(dst)} if os.path.exists(dst) else set()
    todo = [x for x in todo if x not in done]; n = err = 0; t0 = time.time()
    print(len(done), "đã có,", len(todo), "cần tải", flush=True)

    def safe(x):
        try: return one(x)
        except Exception as e: return e
    with ThreadPoolExecutor(workers) as ex, open(dst, "a") as f:
        for r in ex.map(safe, todo):
            if isinstance(r, dict): f.write(json.dumps({**r, "collected": date.today().isoformat()}, ensure_ascii=False) + "\n"); n += 1
            else: err += 1
            if (n + err) % 500 == 0: f.flush(); print(n, "được,", err, "lỗi/bỏ,", round((n + err) / (time.time() - t0), 1), "trang/giây", flush=True)
    print("xong:", n, "được,", err, "lỗi/bỏ", flush=True)


def hoidap(dst):
    lst = dst + ".list"
    if not os.path.exists(lst):
        side = set(re.findall(r'href="(/[a-z0-9-]+-\d{3,6}\.htm)"', get(CP + "/danh-sach-cau-hoi/trang-90000.htm")[1]))  # cột bên lặp lại ở mọi trang
        page = lambda p: [x for x in dict.fromkeys(re.findall(r'href="(/[a-z0-9-]+-\d{3,6}\.htm)"', get(f"{CP}/danh-sach-cau-hoi/trang-{p}.htm")[1])) if x not in side]
        out, p = dict.fromkeys(side), 1
        with ThreadPoolExecutor(8) as ex:
            while p < 5000:
                r = list(ex.map(page, range(p, p + 40)))
                for a in r: out.update(dict.fromkeys(a))
                p += 40
                if p % 200 == 1: print("trang", p, len(out), flush=True)
                if not any(r[-8:]): break
        json.dump(list(out), open(lst, "w"))

    def one(u):
        h = get(u)[1]
        g = lambda p: (re.search(p, h, re.S) or ["", ""])[1]
        q, a = text(g(r'<div class="detail__cquestion">(.*?)</div>')), text(g(r'<div class="detail__rcontent"[^>]*>(.*?)</div>\s*(?:</div>|<div)'))
        t = re.sub(r"^Hỏi:\s*", "", text(g(r'<h1 class="detail__title">(.*?)</h1>')))
        d = re.search(r"(\d\d)/(\d\d)/(\d{4})", g(r'<span class="time">(.*?)</span>'))
        if len(a) < 80: return None
        return {"url": u, "title": t, "q": q, "a": a, "date": f"{d[3]}-{d[2]}-{d[1]}" if d else ""}
    run([CP + x for x in json.load(open(lst))], one, dst)


def thue(dst):
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    h = get(TAX + "/tthc", opener=op)[1]; codes = {}
    find = lambda h: re.findall(r"chi-tiet-tthc\?maTTHC=([\w.%-]+)", h)
    codes.update(dict.fromkeys(find(h)))
    for p in range(2, 200):  # biểu mẫu tìm kiếm công khai của cổng, mỗi trang vài thủ tục
        tok = re.search(r'name="_csrf" value="([^"]+)"', h)
        try: b = get(TAX + "/tthc", opener=op, data=urllib.parse.urlencode({"_csrf": tok[1], "maTTHC": "", "maNghiepVu": "", "page": p}).encode())[1]
        except Exception as e: print("dừng ở trang", p, e); break
        new = [c for c in find(b) if c not in codes]; codes.update(dict.fromkeys(new))
        if not new: break
    print(len(codes), "thủ tục", flush=True)

    def one(u):
        t = text(get(u)[1]); i = t.find("\nMã thủ tục")
        if i < 0: return None
        s = t.rfind("\n", 0, i) + 1
        return {"url": u, "code": u.split("=")[-1], "title": t[s:i].strip(), "text": t[i + 1:]}
    run([f"{TAX}/chi-tiet-tthc?maTTHC={c}" for c in codes], one, dst, 4)


# ---- các cổng khác ----
HOSTS = """gdt.gov.vn chinhphu.vn moj.gov.vn mof.gov.vn mst.gov.vn www.bocongan.gov.vn bvhttdl.gov.vn mofa.gov.vn sbv.gov.vn thanhtra.gov.vn btgcp.gov.vn sav.gov.vn cov.gov.vn trav.gov.vn
dangkykinhdoanh.gov.vn drvn.gov.vn caa.gov.vn vnnic.vn kcb.vn vietnamtourism.gov.vn www.nchmf.gov.vn mae.gov.vn nso.gov.vn hochiminhcity.gov.vn danang.gov.vn hue.gov.vn cantho.gov.vn langson.gov.vn laichau.gov.vn
dienbien.gov.vn hatinh.gov.vn www.tuyenquang.gov.vn phutho.gov.vn hungyen.gov.vn www.quangtri.gov.vn quangngai.gov.vn daklak.gov.vn dongthap.gov.vn camau.gov.vn angiang.gov.vn""".split()
# chỉ lấy nội dung hành chính; tin bài, ảnh, quảng cáo không lấy
GOOD = re.compile(r"hoi-?dap|giai-?dap|tra-?loi|thu-?tuc|tthc|chuc-?nang|nhiem-?vu|co-?cau|to-?chuc|huong-?dan|quy-?trinh|dieu-?kien-?tu-?nhien|don-?vi-?hanh-?chinh|cau-?hoi|faq|gioi-?thieu", re.I)
GOODT = re.compile(r"hỏi đáp|hỏi - đáp|giải đáp|trả lời|thủ tục|chức năng|nhiệm vụ|cơ cấu tổ chức|hướng dẫn|quy trình|điều kiện tự nhiên|đơn vị hành chính|câu hỏi|giới thiệu", re.I)
BAD = re.compile(r"\.(jpe?g|png|gif|pdf|docx?|xlsx?|zip|rar|mp[34]|css|js|ico)(\?|$)|login|dang-nhap|rss|print|share|lang=en|/en(/|$)|javascript|mailto|video|album|lien-he", re.I)
VN = re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)


def main_text(h):
    """Phần thân trang: chuỗi dòng dài liền nhau, bỏ trình đơn."""
    L = text(h).split("\n"); best = cur = (0, 0, 0); score = 0; st = 0
    for i, l in enumerate(L):
        s = min(len(l), 600) - 45
        if score <= 0: score, st = 0, i
        score += s
        if score > best[0]: best = (score, st, i + 1)
    return "\n".join(L[best[1]:best[2]])


def cong(dst, per=250):
    per, lock, seen_text, found, stat = int(per), threading.Lock(), set(), set(), {}
    out = open(dst, "w")

    def site(host):
        s = stat[host] = {"trang": 0, "muc": 0, "ghi_chu": ""}
        base = f"https://{host}"
        try:
            rp = urllib.robotparser.RobotFileParser()
            try:
                rb = get(base + "/robots.txt", 1, 15)[1]; rp.parse(rb.splitlines() if "<" not in rb[:300] else [])
            except Exception: rp.parse([])
            url, h = get(base + "/", 2, 25)
        except Exception as e:
            s["ghi_chu"] = str(e)[:80]; return
        if "Request Rejected" in h[:600]: s["ghi_chu"] = "cổng từ chối truy cập tự động"; return
        queue, seen, t0, fails = [url], {url}, time.time(), 0
        while queue and s["trang"] < per and time.time() - t0 < 1500 and fails < 12:
            u = queue.pop(0)
            if u != url or s["trang"]:
                if not rp.can_fetch(UA, u): continue
                try: u, h = get(u, 1, 20); fails = 0
                except Exception: fails += 1; continue
                time.sleep(.3)
            s["trang"] += 1
            for a, t in re.findall(r'<a\b[^>]*?href="([^"#]+)"[^>]*>(.*?)</a>', h, re.S | re.I):
                v = urllib.parse.urljoin(u, html.unescape(a.strip())); p = urllib.parse.urlsplit(v)
                if p.scheme not in ("http", "https") or not p.netloc: continue
                if p.netloc.endswith(".gov.vn") and p.netloc != host: found.add(p.netloc.lower())
                if p.netloc != urllib.parse.urlsplit(url).netloc or BAD.search(v) or v in seen: continue
                if GOOD.search(p.path + "?" + p.query) or GOODT.search(html.unescape(re.sub("<[^>]+>", "", t))): seen.add(v); queue.append(v)
            b = main_text(h); ttl = text((re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I) or ["", ""])[1]).replace("\n", " ")
            if len(b) < 600 or len(VN.findall(b)) < .08 * len(b) or not (GOOD.search(u) or GOODT.search(ttl)): continue
            k = hash(b[:1500])
            with lock:
                if k in seen_text: continue
                seen_text.add(k); s["muc"] += 1
                out.write(json.dumps({"url": u, "host": host, "title": ttl, "text": b, "collected": date.today().isoformat()}, ensure_ascii=False) + "\n"); out.flush()
        print(host, s, flush=True)
    with ThreadPoolExecutor(16) as ex: list(ex.map(site, HOSTS))
    json.dump({"cong": stat, "ten_mien_gov_tim_thay": sorted(found)}, open(dst + ".danh-muc.json", "w"), ensure_ascii=False, indent=1)
    print("tổng", sum(s["muc"] for s in stat.values()), "mục,", len(found), "tên miền .gov.vn tìm thấy qua liên kết")


if __name__ == "__main__":
    {"hoidap": hoidap, "thue": thue, "cong": cong}[sys.argv[1]](*sys.argv[2:])
