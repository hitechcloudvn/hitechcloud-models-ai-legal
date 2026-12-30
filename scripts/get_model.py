"""Tải các phần GGUF của một model từ bản phát hành mới nhất có model đó: get_model.py <1.7b|4b> [thư mục]"""
import hashlib, json, os, sys, urllib.request
API = "https://api.github.com/repos/hitechcloudvn/hitechcloud-models-ai-legal/releases?per_page=100"


def pick(releases, name):
    """Bản phát hành mới nhất có tệp GGUF của model; bản chỉ cập nhật dữ liệu thì bỏ qua."""
    for r in releases:
        a = {x["name"]: x["browser_download_url"] for x in r["assets"]}
        g = sorted(k for k in a if k.startswith(f"hitechcloud-legal-{name}-Q4_K_M") and k.endswith(".gguf"))
        sums = a.get(f"SHA256SUMS-{name}") or a.get("SHA256SUMS")
        if g and sums and not r["draft"]: return r["tag_name"], {k: a[k] for k in g}, sums
    sys.exit(f"chưa có bản phát hành nào chứa model {name}")


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()


def main(name, out="models"):
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    tag, files, sums = pick(json.load(urllib.request.urlopen(urllib.request.Request(API, headers={"Authorization": f"Bearer {tok}"} if tok else {}))), name)
    want = {n.lstrip("*"): h for h, n in (l.split() for l in urllib.request.urlopen(sums).read().decode().splitlines() if l.strip())}
    for f, url in files.items():
        p = os.path.join(out, f)
        if os.path.exists(p) and digest(p) == want[f]: print(f, "đã có"); continue
        print(f"tải {f} ({tag})...", flush=True); h = hashlib.sha256()
        with urllib.request.urlopen(url) as r, open(p + ".tmp", "wb") as o:
            while b := r.read(1 << 22): o.write(b); h.update(b)
        if h.hexdigest() != want[f]: os.remove(p + ".tmp"); sys.exit(f"{f}: sai SHA256, hãy tải lại")
        os.replace(p + ".tmp", p)
    print("xong:", ", ".join(files))


if __name__ == "__main__":
    main(*sys.argv[1:])
