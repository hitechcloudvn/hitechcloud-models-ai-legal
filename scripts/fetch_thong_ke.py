#!/usr/bin/env python3
"""GOV-STAT: bảng số liệu chính thức từ cổng PX-Web của Cục Thống kê (https://pxweb.nso.gov.vn).

    python scripts/fetch_thong_ke.py work/thong-ke.jsonl

Mỗi bảng được viết thành các dòng "chỉ tiêu: năm giá trị; năm giá trị", giữ nguyên số và đơn vị của nguồn.
"""
import html, itertools, json, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

H, B = "https://pxweb.nso.gov.vn", "https://pxweb.nso.gov.vn/api/v1/vi/"
CELLS, CHUNK = 40000, 3500


def call(url, body=None, tries=4):
    for i in range(tries):
        try:
            r = urllib.request.Request(url, json.dumps(body).encode() if body else None, {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
            return urllib.request.urlopen(r, timeout=60).read().decode("utf-8-sig")
        except urllib.error.HTTPError as e:
            if e.code in (400, 403): raise  # 404 cũng phải thử lại: cổng có nhiều máy chủ, có máy thiếu dữ liệu
            err = e
        except Exception as e:
            err = e
        time.sleep(1.5)
    raise err


def tables(path):
    try:
        for x in json.loads(call(B + urllib.parse.quote(path) + "/")):
            if x["type"] == "l": yield from tables(path + "/" + x["id"])
            else: yield path, x
    except Exception as e:
        print("bỏ mục", path, e, flush=True)


def one(a):
    path, x = a
    url = B + urllib.parse.quote(path + "/" + x["id"])
    try:
        meta = json.loads(call(url))
        V, n = meta["variables"], 1
        for v in V: n *= len(v["values"])
        q = []
        if n > CELLS:  # bảng quá lớn: lấy các kỳ gần nhất
            t = max(V, key=lambda v: (bool(v.get("time")) or bool(re.search("năm|tháng|quý|kỳ", v["text"], re.I)), len(v["values"])))
            q = [{"code": t["code"], "selection": {"filter": "item", "values": t["values"][-max(1, CELLS * len(t["values"]) // n):]}}]
        d = json.loads(call(url, {"query": q, "response": {"format": "json-stat"}}))["dataset"]  # cổng chạy PxWeb cũ, chưa có json-stat2
    except Exception as e:
        print("bỏ bảng", path, x["id"], str(e)[:80], flush=True); return []
    dims = [[d["dimension"][k]["category"]["label"][c] for c in sorted(d["dimension"][k]["category"]["index"], key=d["dimension"][k]["category"]["index"].get)]
            if isinstance(d["dimension"][k]["category"].get("index"), dict) else list(d["dimension"][k]["category"]["label"].values()) for k in d["dimension"]["id"]]
    vals, last, lines, i = d["value"], len(dims) - 1, [], 0
    get = (lambda j: vals.get(str(j))) if isinstance(vals, dict) else (lambda j: vals[j])
    for head in itertools.product(*dims[:last]):
        cells = [(c, get(i + j)) for j, c in enumerate(dims[last])]; i += len(dims[last])
        s = "; ".join(f"{c} {str(round(v, 3) if isinstance(v, float) else v).replace('.', ',')}" for c, v in cells if v is not None)
        if s: lines.append(" – ".join(re.sub(r"\s+", " ", h).strip() for h in head) + (": " if head else "") + s)
    title = re.sub(r"\s+", " ", html.unescape(d.get("label") or meta["title"])).strip()
    out, buf = [], []
    for l in lines + [None]:
        if buf and (l is None or sum(map(len, buf)) + len(l) > CHUNK):
            out.append(buf); buf = []
        if l: buf.append(l)
    upd = next((u[:10] for u in (x.get("updated"), d.get("updated")) if u and u[:4] != "9999"), "")
    return [{"doc_id": f"nso-{path}/{x['id']}", "number": x["id"].replace(".px", ""), "type": "Số liệu thống kê", "doc": f"Số liệu thống kê: {title}", "issued": upd, "effective": "", "status": f"Số liệu Cục Thống kê, cập nhật {upd or 'không rõ'}",
             "article": "", "title": title + (f" (phần {k + 1}/{len(out)})" if len(out) > 1 else ""), "text": f"{title}\nLĩnh vực: {path}\n" + "\n".join(b),
             "url": f"{H}/pxweb/vi/{urllib.parse.quote(path)}/", "org": "Cục Thống kê"} for k, b in enumerate(out)]


def main(dst):
    names = {x["dbid"] for _ in range(6) for x in json.loads(call(B))}
    names |= {urllib.parse.unquote(m).strip("/") for m in re.findall(r'href="/pxweb/vi/([^/"?]+)/', call(H + "/"))}
    names = {d for d in names if not re.match(r"[A-Za-z ,&]+$", d)}  # bỏ các mục tiếng Anh trùng nội dung
    with ThreadPoolExecutor(6) as ex:
        T = [t for r in ex.map(lambda d: list(tables(d)), sorted(names)) for t in r]
    print(len(names), "nhóm,", len(T), "bảng", flush=True)
    n, seen = 0, set()
    with ThreadPoolExecutor(4) as ex, open(dst, "w") as f:
        for rows in ex.map(one, T):
            for r in rows:
                if r["text"] in seen: continue
                seen.add(r["text"]); n += 1
                f.write(json.dumps({**r, "collected": date.today().isoformat()}, ensure_ascii=False) + "\n")
    print(n, "mục", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
