#!/usr/bin/env python3
"""Gộp các nguồn thành kho cuối cùng. Nguồn đứng trước được ưu tiên khi trùng số hiệu + loại.

    python scripts/merge_corpus.py <thư mục build_corpus> <congbao.jsonl> [<bổ sung.jsonl> ...]

- Bản Công báo chỉ thay bản vbpl khi không thiếu Điều nào, nên lỗi tách không làm mất nội dung.
- Văn bản hợp nhất (nguồn Công báo) được dùng để cập nhật thẳng từng Điều của văn bản gốc, ghi ở trường "hop_nhat".
- Tình trạng hiệu lực luôn lấy theo vbpl (trang-thai.jsonl) nếu có, vì Công báo không ghi tình trạng.
Đầu ra: data/corpus/van-ban-phap-luat-NN.jsonl.xz, data/mo-rong/{dia-phuong,het-hieu-luc}-NN.jsonl.xz, data/thong-ke.json
"""
import glob, json, lzma, os, re, subprocess, sys, unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SHARD = 230_000_000  # byte JSON mỗi phần; nén còn khoảng 20-30 MB, dưới giới hạn 50 MB của GitHub


def norm(n):
    return re.sub(r"\s", "", re.sub(r"^0+(?=\d)", "", n.upper()))  # 08/2026/QH16 và 8/2026/QH16 là một


def key(r):
    k = (norm(r["number"]), {"Bộ luật": "Luật"}.get(r["type"], r["type"]))
    return k if re.search(r"/(19|20)\d\d/", r["number"]) else k + (r["issued"],)  # số không có năm thì lặp lại giữa các năm


def load(path):
    out = defaultdict(list)
    op = lzma.open if path.endswith(".xz") else open
    for r in map(json.loads, op(path, "rt")):
        r["number"] = re.sub(r"^\D+(?=\d)", "", r["number"]).strip()  # "Luật số: 118/2025/QH15"
        out[key(r)].append(r)
    return out


def arts(v):
    return len({(r["doc"], r["article"], r["title"] if not r["article"] else "") for r in v})


SECTOR = {  # nhãn bộ dữ liệu GOV-*, xét theo tên văn bản và cơ quan ban hành
    "GOV-EDU": r"giáo dục|đào tạo|học sinh|sinh viên|nhà giáo|giáo viên|trường học|đại học|học phí|học bổng|mầm non|dạy nghề|tuyển sinh",
    "GOV-ENV": r"môi trường|tài nguyên|khí tượng|thủy văn|biến đổi khí hậu|đa dạng sinh học|chất thải|khoáng sản|đất đai|lâm nghiệp|biển và hải đảo|quan trắc",
    "GOV-HEALTH": r"y tế|khám bệnh|chữa bệnh|bệnh viện|dược|thuốc|an toàn thực phẩm|phòng, chống dịch|dân số|mỹ phẩm|bảo hiểm y tế|tiêm chủng|trang thiết bị y",
    "GOV-FIN": r"tài chính|ngân sách|thuế|phí|lệ phí|hải quan|kho bạc|kế toán|kiểm toán|chứng khoán|bảo hiểm|ngân hàng|tín dụng|tiền tệ|ngoại hối|đầu tư công|tài sản công|nợ công|(?<!đánh )giá",
    "GOV-GEO": r"địa giới|đơn vị hành chính|đo đạc|bản đồ|địa danh|địa lý|thành lập (?:tỉnh|thành phố|quận|huyện|thị xã|phường|xã)|biên giới",
    "GOV-ADMIN": r"chức năng, nhiệm vụ|cơ cấu tổ chức|thủ tục hành chính|cải cách hành chính|cán bộ|công chức|viên chức|văn thư|biên chế|một cửa|chính quyền|dịch vụ công|chính phủ điện tử|chuyển đổi số",
}
SECTOR = {k: re.compile(rf"(?<!\w)(?:{v})(?!\w)", re.I) for k, v in SECTOR.items()}


def sectors(name):
    return ["GOV-LAW"] + [k for k, p in SECTOR.items() if p.search(name)]


def consolidate(docs, hn, n):
    """Thay lời văn từng Điều của văn bản gốc bằng lời văn trong bản hợp nhất mới nhất. Nghi ngờ khớp nhầm thì giữ nguyên bản gốc."""
    bag = lambda rs: Counter(re.findall(r"\w+", " ".join(r["text"] for r in rs).lower()))
    by = {}
    for v in hn.values():
        if v[0].get("base"):
            k = (norm(v[0]["base"]), {"Bộ luật": "Luật"}.get(v[0]["base_type"], v[0]["base_type"]))
            if k not in by or v[0]["issued"] > by[k][0]["issued"]: by[k] = v
    used = set()
    for k, v in by.items():
        if k not in docs or docs[k][0]["issued"] >= v[0]["issued"]:
            n["hợp nhất: không có văn bản gốc trong kho"] += 1; continue
        old, new, order = defaultdict(list), defaultdict(list), []
        main_doc = docs[k][0]["doc"]
        for r in docs[k]:
            if r["doc"] == main_doc and r["article"]:
                if r["article"] not in old: order.append(r["article"])
                old[r["article"]].append(r)
        for r in v: new[r["article"]].append(r)
        ok = 0
        for a in set(old) & set(new):
            x, y = bag(old[a]), bag(new[a]); ok += sum((x & y).values()) >= .5 * min(sum(x.values()), sum(y.values()))
        if len(set(old) & set(new)) < .6 * len(old) or ok < .8 * len(set(old) & set(new)):
            n["hợp nhất: không khớp văn bản gốc, giữ nguyên"] += 1; continue
        ref, out, done = f"{v[0]['number']} ngày {'/'.join(v[0]['issued'].split('-')[::-1])}", [], set()
        like = {f: docs[k][0][f] for f in ("doc_id", "number", "type", "doc", "issued", "effective", "status") if f in docs[k][0]}
        rows = lambda a: [{**like, **{f: r[f] for f in ("article", "title", "text")}, "url": r.get("url", ""), "hop_nhat": ref} for r in new[a]]
        num = lambda a: (int(re.match(r"\d+", a)[0]), a)
        for r in docs[k]:
            a = r["article"]
            if r["doc"] != main_doc or not a:
                out.append(r); continue
            if a in done: continue
            done.add(a)
            x, y = bag(old[a]), bag(new[a]) if a in new else Counter()
            same = sum((x & y).values())
            flat = lambda rs: re.sub(r"[\W_]+", "", " ".join(r["text"] for r in rs)).lower()
            if a not in new or x == y or flat(old[a]) == flat(new[a]) or same < .3 * min(sum(x.values()), sum(y.values())) or sum(y.values()) < .5 * sum(x.values()):
                out += old[a]; n["hợp nhất: Điều giữ nguyên"] += 1
            else:
                w = " ".join(r["text"] for r in old[a]).split()  # PDF đôi khi dính chữ ("lậpvới"): tách lại theo bản gốc
                glue = {p + q: f"{p} {q}" for p, q in zip(w, w[1:]) if len(p + q) > 5}; one = set(w)
                fix = lambda t: "\n".join(" ".join(glue.get(z, z) if z not in one else z for z in l.split(" ")) for l in t.split("\n"))
                out += [{**r, "text": fix(r["text"])} for r in rows(a)]; n["hợp nhất: Điều cập nhật lời văn"] += 1
            for b in sorted((b for b in new if b not in old and b not in done and num(b)[0] == num(a)[0]), key=num):  # Điều 33a chèn sau Điều 33
                done.add(b); out += rows(b); n["hợp nhất: Điều bổ sung mới"] += 1
        docs[k] = out; n["hợp nhất: văn bản đã cập nhật"] += 1
        used |= {id(w) for w in hn.values() if w[0].get("base") and (norm(w[0]["base"]), {"Bộ luật": "Luật"}.get(w[0]["base_type"], w[0]["base_type"])) == k}
    for z, w in hn.items():  # bản hợp nhất không ghép được thì để riêng cho tra cứu
        if id(w) not in used: docs.setdefault(z, w)


MAIL = re.compile(r"[\w.+-]+@(?:gmail|yahoo|hotmail|outlook)(?:\.com)?\.\w+")
MOBILE = re.compile(r"(?<![\d./-])0[35789]\d{8}(?!\d)")
# dấu tiếng Việt gõ rời (e + ̣) thành một ký tự, nếu không thì tra cứu không khớp; che email và số di động cá nhân
tidy = lambda s: MOBILE.sub("[SỐ ĐIỆN THOẠI]", MAIL.sub("[EMAIL]", unicodedata.normalize("NFC", s)))


def write(rows, stem, tag):
    """Ghi thẳng ra đĩa từng phần rồi nén bằng xz: không giữ hai bản dữ liệu trong RAM. Trả về (thống kê, các tệp cần nén)."""
    for p in glob.glob(stem + "*.jsonl*"):
        os.remove(p)
    paths, f, size, seen, n, chars, by = [], None, SHARD + 1, {}, 0, 0, Counter()
    for r in rows:
        r.pop("base", None); r.pop("base_type", None)
        t = r["doc"] + " " + r.get("org", "")
        if t not in tag: tag[t] = sectors(t)
        r["bo"] = tag[t]
        if size > SHARD:
            if f: f.close()
            paths.append(f"{stem}-{len(paths) + 1:02d}.jsonl"); f, size = open(paths[-1], "wb"), 0
        l = (json.dumps({k: tidy(v) if isinstance(v, str) else v for k, v in r.items() if v != "" or k in ("article", "title")}, ensure_ascii=False) + "\n").encode()
        f.write(l); size += len(l); n += 1; chars += len(r["text"]); by.update(r["bo"])
        seen[r["number"], r["type"], r["issued"], r.get("org", "")] = r["type"]
    f.close()
    return {"van_ban": len(seen), "muc": n, "trieu_ky_tu": round(chars / 1e6, 1), "theo_bo": dict(by.most_common()), "theo_loai": dict(Counter(seen.values()).most_common())}, paths


def pack(path):
    subprocess.run(["xz", "-f", f"-{os.environ.get('XZ_MUC', 9)}", "-T1", path], check=True)
    return os.path.basename(path) + ".xz", os.path.getsize(path + ".xz")


def main(kho, *extra):
    docs, n, state, hn = {}, Counter(), {}, {}
    for r in map(json.loads, open(f"{kho}/trang-thai.jsonl")):
        if r["tier"] != "dia-phuong":
            k = key(r)
            if k not in state or state[k]["tier"] == "het-hieu-luc":  # có bản ghi còn hiệu lực thì theo bản đó
                state[k] = r
    for s in (*extra, f"{kho}/trung-uong.jsonl"):
        for k, v in load(s).items():
            if v[0].get("base"):
                hn[k] = v; continue
            if k in docs:
                if arts(docs[k]) >= arts(v):
                    n["giữ bản ưu tiên"] += 1; continue
                n["bản ưu tiên thiếu Điều, dùng bản sau"] += 1
            docs[k] = v
    old = load(f"{kho}/het-hieu-luc.jsonl")
    for k in list(docs):
        z = state.get(k)
        if not z:
            n["không có trong vbpl"] += 1; continue
        for r in docs[k]:
            r["status"] = z["status"]
            for f in ("expires", "org"):
                if z.get(f): r[f] = z[f]
            r["effective"] = r["effective"] or z["effective"]
        if z["tier"] == "het-hieu-luc":
            n["chuyển sang hết hiệu lực"] += 1
            v = docs.pop(k)
            if k not in old or arts(v) > arts(old[k]): old[k] = v
    consolidate(docs, hn, n)
    stray = re.compile(r"(\n(Tiểu mục|Mục|Chương|CHƯƠNG|MỤC|TIỂU MỤC)\s+[IVXLC\d]+\.?)+$")  # tên chương, mục kế tiếp dính vào cuối Điều
    for v in docs.values():
        for r in v:
            if r["article"]: r["text"] = stray.sub("", r["text"])
    for v in docs.values():
        for r in v:  # tên văn bản viết hoa toàn bộ thì đưa về chữ thường
            m = re.match(r"^(Luật|Bộ luật|Pháp lệnh|[^:]+:) (.+)$", r["doc"])
            if m and m[2].isupper():
                t = m[2].lower(); r["doc"] = f"{m[1]} {t[:1].upper() + t[1:]}"
    os.makedirs(f"{R}/data/mo-rong", exist_ok=True)
    stat, jobs, tag = {}, [], {}
    for stem, d in (("corpus/van-ban-phap-luat", docs), ("mo-rong/het-hieu-luc", old), ("mo-rong/dia-phuong", None)):
        d = load(f"{kho}/dia-phuong.jsonl") if d is None else d
        stat[stem.split("/")[1]], p = write((r for k in sorted(d, key=str) for r in d.pop(k)), f"{R}/data/{stem}", tag); jobs += p
    with ThreadPoolExecutor(3) as ex:
        files = dict(ex.map(pack, jobs))
    json.dump({"kho": stat, "file": {k: round(v / 1e6, 1) for k, v in sorted(files.items())}}, open(f"{R}/data/thong-ke.json", "w"), ensure_ascii=False, indent=1)
    print(dict(n)); print(open(f"{R}/data/thong-ke.json").read())


if __name__ == "__main__":
    main(*sys.argv[1:])
