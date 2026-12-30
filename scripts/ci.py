#!/usr/bin/env python3
"""Việc phụ cho GitHub Actions (chỉ dùng thư viện chuẩn).

    ci.py ma-tran                     -> ghi "matrix" (model sẽ chạy) vào $GITHUB_OUTPUT
    ci.py phien-ban                   -> ghi "tag" (phiên bản kế tiếp) và "da_co" vào $GITHUB_OUTPUT
    ci.py cham <model> <mới.json> [<cũ.json>]  -> kiểm cổng chất lượng, thoát mã 1 nếu không đạt
    ci.py tai <mẫu tên tệp> <thư mục> -> tải từ bản phát hành mới nhất có tệp đó
    ci.py ghi-chu <tag> <thư mục kết quả>      -> in ghi chú phát hành
"""
import glob, hashlib, json, os, re, subprocess, sys, tempfile
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
M = json.load(open(f"{R}/configs/models.json"))["models"]
MOC = f"{R}/eval/ket-qua-v1.0.0-kho-moi.json"


def out(k, v):
    print(k, "=", v)
    if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write(f"{k}={v}\n")


def matrix():
    gpu = os.environ.get("GPU_RUNNER", "").strip(); want = {x for x in re.split(r"[\s,]+", os.environ.get("CHON", "").lower()) if x}
    unknown = want - {m["ten"] for m in M}
    if unknown: sys.exit(f"không có model: {', '.join(sorted(unknown))}")
    a = [{**{k: v for k, v in m.items() if k != "nguong"}, "may": gpu if m["gpu"] else "ubuntu-latest"} for m in M if (gpu or not m["gpu"]) and (not want or m["ten"] in want)]
    if not a: sys.exit("các model đã chọn cần máy GPU: đặt biến GPU_RUNNER trong Settings > Variables")
    need = os.environ.get("CAN_ADAPTER", "")  # chưa có adapter trong kho thì dừng ngay, tránh phát hành model học dở hoặc học lại từ đầu
    miss = [m["ten"] for m in a if (need == "tat-ca" or need == "cpu" and not m["gpu"]) and not os.path.exists(f"{R}/models/adapter-{m['ten']}/adapter_config.json")]
    if miss: sys.exit(f"thiếu models/adapter-{', models/adapter-'.join(miss)}")
    out("matrix", json.dumps({"m": a}))


def version():
    v = open(f"{R}/VERSION").read().strip(); tags = set(subprocess.run(["git", "tag", "-l", "v*"], capture_output=True, text=True, cwd=R).stdout.split())
    out("da_co", str("v" + v in tags).lower())
    while "v" + v in tags:  # phiên bản đã phát hành thì tăng số cuối
        a = v.split("."); v = ".".join(a[:2] + [str(int(a[2]) + 1)])
    out("tag", "v" + v)


def fetch(pattern, dst):
    """Tải tệp từ bản phát hành mới nhất CÓ tệp đó (bản mới nhất có thể chỉ gồm một model). Không có thì thoát mã 1."""
    tags = json.loads(subprocess.run(["gh", "release", "list", "--limit", "50", "--exclude-drafts", "--json", "tagName"], capture_output=True, text=True, check=True).stdout)
    for t in tags:
        if not subprocess.run(["gh", "release", "download", t["tagName"], "--pattern", pattern, "--dir", dst, "--clobber"], capture_output=True).returncode:
            print(pattern, "từ", t["tagName"]); return
    sys.exit(f"chưa có {pattern} trong bản phát hành nào")


def unreleased(names=""):
    """Bỏ model mà adapter trong kho đã nằm trong bản phát hành: đưa adapter CI vừa phát hành về kho thì không phát hành lại lần nữa."""
    keep = []
    for n in filter(None, names.split(",")):
        with tempfile.TemporaryDirectory() as d:
            try: fetch(f"hitechcloud-legal-{n}-adapter.tar.gz", d); subprocess.run(["tar", "xzf", f"{d}/hitechcloud-legal-{n}-adapter.tar.gz", "-C", d], check=True)
            except SystemExit as e: print(e)  # model chưa từng phát hành
            if not same_adapter(d, f"{R}/models/adapter-{n}"): keep.append(n)
    out("ten", ",".join(keep))


def score(path):
    s = {"dung_y": [0, 0], "trich_dung_dieu": [0, 0], "tu_choi_dung": [0, 0]}
    odd = total = 0
    for r in json.load(open(path))["tong_hop"].values():
        for k in s:
            x, n = map(int, r[k].split("/")); s[k][0] += x; s[k][1] += n; total += n * (k != "trich_dung_dieu")
        odd += r.get("cau_co_so_la", 0)
    return {**{k: x / n if n else 1.0 for k, (x, n) in s.items()}, "khong_so_la": 1 - odd / total if total else 1.0}  # câu không có số liệu nằm ngoài căn cứ


def same_adapter(d, e):
    """Hai thư mục có cùng một adapter không: cùng SHA256 trọng số (tệp LFS chưa tải thì đọc mã trong con trỏ) và cùng cấu hình, trừ đường dẫn model nền."""
    if not all(os.path.exists(f"{x}/{f}") for x in (d, e) for f in ("adapter_model.safetensors", "adapter_config.json")): return False
    def key(x):
        b = open(f"{x}/adapter_model.safetensors", "rb").read(); c = json.load(open(f"{x}/adapter_config.json")); c.pop("base_model_name_or_path", None)
        return re.search(rb"oid sha256:(\w+)", b)[1].decode() if b.startswith(b"version https://git-lfs") else hashlib.sha256(b).hexdigest(), {k: sorted(v) if isinstance(v, list) else v for k, v in c.items()}
    return key(d) == key(e)


def grade(name, new, old=None):
    th, a = next(m["nguong"] for m in M if m["ten"] == name), score(new); bad = [f"{k} {a[k]:.0%} dưới ngưỡng {v:.0%}" for k, v in th.items() if a[k] < v]
    mean = lambda s: (2 * s["dung_y"] + s["trich_dung_dieu"]) / 3
    # mốc: điểm v1.0.0 trên cùng kho dữ liệu. Đạt ngưỡng mà kém mốc quá 2 điểm phần trăm (khoảng 2 câu) thì vẫn không phát hành
    # chính model v1.0.0 thì không so với nó: cùng trọng số mà mỗi máy trả lời lệch nhau vài câu, phép so chỉ còn đo sai số. Các ngưỡng cố định vẫn áp dụng
    if name == "1.7b" and same_adapter(os.environ.get("ADAPTER", ""), f"{R}/models/adapter"): print("đúng adapter v1.0.0: bỏ phép so với v1.0.0")
    elif mean(a) < mean(c := score(MOC)) - .02: bad.append(f"kém v1.0.0 ({mean(a):.1%} so với {mean(c):.1%})")
    if old and os.path.exists(old):
        b = score(old)
        print("bản cũ:", {k: f"{v:.0%}" for k, v in b.items()})
        if mean(a) <= mean(b): bad.append(f"không hơn bản đang có ({mean(a):.1%} so với {mean(b):.1%})")
    print(name, {k: f"{v:.0%}" for k, v in a.items()}); print("KHÔNG ĐẠT: " + "; ".join(bad) if bad else "ĐẠT")
    sys.exit(bool(bad))


def notes(tag, d):
    t = f"{R}/docs/phat-hanh-{tag}.md"; print(open(t).read() if os.path.exists(t) else f"# HiTechCloud Legal {tag}\n\nBản huấn luyện tiếp tự động từ bản trước, đã qua cổng chất lượng.")
    print("\n## Kết quả kiểm thử trên GitHub Actions\n\n| Model | Bộ câu hỏi | Đúng ý | Trích đúng Điều | Đọc hiểu khi tra đúng | Từ chối đúng | Giây mỗi câu |\n|---|---|---|---|---|---|---|")
    for f in sorted(glob.glob(f"{d}/**/ket-qua-*.json", recursive=True)):
        for b, r in json.load(open(f))["tong_hop"].items():
            print(f"| {os.path.basename(f)[8:-5]} | {b.replace('.jsonl', '')} | {r['dung_y']} | {r['trich_dung_dieu']} | {r['doc_hieu']} | {r['tu_choi_dung']} | {r['giay_moi_cau']} |")


if __name__ == "__main__":
    {"ma-tran": matrix, "phien-ban": version, "cham": grade, "ghi-chu": notes, "tai": fetch, "chua-phat-hanh": unreleased}[sys.argv[1]](*sys.argv[2:])
