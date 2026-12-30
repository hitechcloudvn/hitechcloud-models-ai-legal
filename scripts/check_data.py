#!/usr/bin/env python3
"""Kiểm dữ liệu trước khi train: khớp manifest, đúng khuôn, không lộ thông tin cá nhân, không lẫn đề chấm vào bộ huấn luyện."""
import glob, hashlib, json, lzma, os, re, sys, unicodedata
from concurrent.futures import ProcessPoolExecutor
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, R)
MOBILE = re.compile(r"(?<![\d./-])0[35789]\d{8}(?!\d)"); MAIL = re.compile(r"[\w.+-]+@(?:gmail|yahoo|hotmail|outlook)\.\w+")
NEED = {"corpus": ("number", "type", "doc", "text"), "mo-rong": ("number", "type", "doc", "text"), "gov/gov-qa.": ("q", "ref"), "gov/gov-qa-cp": ("q", "a", "org", "url"), "gov/": ("number", "type", "text", "url"), "sft": ("kind", "messages")}


def one(a):
    k, m = a; p = f"{R}/data/{k}"; e, n, pii = [], 0, 0
    if not os.path.exists(p): return [f"{k}: thiếu tệp"]
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != m["sha256"]: return [f"{k}: sai SHA256, chạy lại scripts/build_manifest.py"]
    need = next(v for q, v in NEED.items() if k.startswith(q))
    for l in lzma.open(p, "rt", encoding="utf-8"):
        n += 1; r = json.loads(l)
        if any(not r.get(f) for f in need): e.append(f"{k} dòng {n}: thiếu {[f for f in need if not r.get(f)]}")
        if any(isinstance(v, str) and not unicodedata.is_normalized("NFC", v) for v in r.values()): e.append(f"{k} dòng {n}: chưa chuẩn hoá Unicode NFC")
        if "hitechcloud" not in k and (MOBILE.search(l) or MAIL.search(l)): pii += 1
    if n != m["muc"]: e.append(f"{k}: {n} mục, manifest ghi {m['muc']}")
    if pii > max(3, n * 1e-4): e.append(f"{k}: {pii} dòng có số di động hoặc email cá nhân")
    return e[:5]


def leaks():
    """Điều dùng để chấm không được xuất hiện làm căn cứ đúng trong bộ huấn luyện."""
    gold = {g for f in glob.glob(f"{R}/eval/qa_*.jsonl") for l in open(f) for g in json.loads(l)["gold"]}
    ask = {json.loads(l)["q"].strip().lower() for f in glob.glob(f"{R}/eval/qa_*.jsonl") for l in open(f)}; e = []
    for i, l in enumerate(lzma.open(f"{R}/data/sft.jsonl.xz", "rt", encoding="utf-8")):
        r = json.loads(l); u = r["messages"][-2]["content"]
        if u.split("CÂU HỎI: ")[-1].strip().lower() in ask: e.append(f"sft dòng {i + 1}: trùng câu hỏi chấm điểm")
        if r["kind"] in ("trich-dan", "cong-dan", "dinh-nghia"):
            for c in re.findall(r"\[(\d+)\]", r["messages"][-1]["content"]):
                m = re.search(rf"^\[{c}\] .*?\(([^()\s]+)\), Điều (\w+)", u, re.M)
                if m and f"{m[1]}:{m[2]}" in gold: e.append(f"sft dòng {i + 1}: dạy đúng Điều dùng để chấm {m[1]}:{m[2]}")
    return e[:5]


if __name__ == "__main__":
    M = json.load(open(f"{R}/data/manifest.json"))["tep"]; F = {os.path.relpath(p, R + "/data") for p in glob.glob(f"{R}/data/**/*.jsonl.xz", recursive=True)}
    err = [f"{k}: chưa có trong manifest" for k in F - set(M)]
    with ProcessPoolExecutor() as ex:
        x = ex.submit(leaks)
        for e in ex.map(one, sorted(M.items(), key=lambda z: -z[1]["byte"])): err += e
        err += x.result()
    print("\n".join(err) or f"{len(M)} tệp, {sum(v['muc'] for v in M.values())} mục: đạt"); sys.exit(bool(err))
