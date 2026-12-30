// Vẽ toàn bộ hình trong docs/hinh từ số liệu trong kho và kết quả chạy thật (docs/nguon/ket-qua-that).
//   node docs/nguon/tao-hinh.js            (cần playwright)
const fs = require("fs"), path = require("path"), { chromium } = require("playwright");
const R = path.join(__dirname, "../.."), OUT = path.join(R, "docs/hinh"), J = p => JSON.parse(fs.readFileSync(path.join(R, p)));
const S = require("./so-lieu.js"), vn = n => n.toLocaleString("vi-VN"), esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const CSS = `*{box-sizing:border-box;margin:0}body{font-family:Inter,sans-serif;color:#0d1f33;background:#fff;-webkit-font-smoothing:antialiased}
.f{padding:48px 56px;background:#fff}h1{font-size:30px;letter-spacing:-.02em;line-height:1.25}h1+p{color:#4d6076;font-size:18px;margin:8px 0 32px;line-height:1.5}
.src{color:#5d7086;font-size:14px;margin-top:28px;line-height:1.5}`;
const P = {};  // tên hình -> [rộng, html]

P["bia"] = [1280, `<style>.b{width:1280px;height:640px;background:#06182b;color:#fff;padding:72px 80px;display:flex;flex-direction:column;justify-content:space-between}
.b h1{font-size:76px;letter-spacing:-.035em;line-height:1.05}.b h2{font-weight:400;font-size:29px;color:#b9d3ee;line-height:1.45;margin-top:22px;max-width:900px}.k{display:flex;gap:56px}.k b{display:block;font-size:42px;letter-spacing:-.02em;color:#f2b84b}.k span{font-size:19px;color:#b9d3ee}
.t{font-size:22px;font-weight:600;color:#7db8f2}</style><div class=b><div class=t>HiTechCloud</div><div><h1>HiTechCloud Legal</h1><h2>Trợ lý AI tiếng Việt về pháp luật và hợp đồng. Chạy trên CPU, ngay trên máy của bạn, kèm điều luật để bạn mở ra kiểm tra.</h2></div>
<div class=k><div><b>${vn(S.vanBan)}</b><span>văn bản pháp luật</span></div><div><b>${vn(S.thuTuc)}</b><span>thủ tục hành chính</span></div><div><b>${vn(S.muc)}</b><span>mục dữ liệu mở</span></div></div></div>`];

const step = (n, t, d, hot) => `<div class="s ${hot ? "h" : ""}"><i>${n}</i><b>${t}</b><p>${d}</p></div>`, arr = `<svg width=30 height=20 viewBox="0 0 30 20"><path d="M1 10h25M19 3l8 7-8 7" fill=none stroke="#0a66c2" stroke-width=2.5 /></svg>`;
const FLOW = `<style>.w{display:flex;align-items:stretch;gap:12px}.w>svg{align-self:center;flex:none}.s{flex:1;background:#e6f1fb;border-radius:14px;padding:22px 20px}.s.h{background:#0a66c2;color:#fff}.s i{font-style:normal;font-weight:700;font-size:15px;color:#0a66c2}.s.h i{color:#cfe5fb}
.s b{display:block;font-size:20px;margin:8px 0;line-height:1.3}.s p{font-size:16px;line-height:1.5;color:#33475c}.s.h p{color:#e6f1fb}</style>`;
P["cach-hoat-dong"] = [1360, `${FLOW}<div class=f><h1>Tìm luật trước, trả lời sau, rồi tự kiểm tra</h1><p>Điều luật nằm trong kho dữ liệu, không nằm trong trí nhớ của model. Cập nhật luật không cần huấn luyện lại.</p><div class=w>
${step("Bước 1", "Câu hỏi", "Hỏi bằng tiếng Việt thường ngày, không cần biết số hiệu văn bản.")}${arr}${step("Bước 2", "Tra cứu", `Tìm 4 Điều sát nhất trong ${vn(S.mucTrungUong)} mục, ưu tiên văn bản đang có hiệu lực.`)}${arr}${step("Bước 3", "Model trả lời", "Chỉ dựa trên 4 Điều đó, ghi số căn cứ như [1].", 1)}${arr}${step("Bước 4", "Tự kiểm tra", "Cảnh báo trích dẫn không tồn tại, con số lạ. Hiệu lực lấy từ dữ liệu.")}</div></div>`];

const bars = (rows, max, unit = "") => `<div class=bars>${rows.map(([n, v, d]) => `<div class=l><b>${n}</b><small>${d}</small></div><div class=t><div style="width:${Math.max(v / max * 86, .4)}%"></div><span>${vn(v)}${unit}</span></div>`).join("")}</div>`;
const BAR = `<style>.bars{display:grid;grid-template-columns:330px 1fr;gap:16px 20px;align-items:center}.l b{display:block;font-size:18px;font-weight:600}.l small{font-size:15px;color:#4d6076}.t{display:flex;align-items:center;gap:12px;border-left:1px solid #c6d3e0;height:40px}.t div{background:#0a66c2;height:22px;border-radius:0 4px 4px 0}.t span{font-size:17px;font-weight:600;white-space:nowrap}</style>`;
P["du-lieu"] = [1360, `${BAR}<div class=f><h1>${vn(S.muc)} mục dữ liệu, phần lớn là điều luật</h1><p>Mỗi mục là một Điều, một phần thủ tục, một bảng số liệu hoặc một cặp hỏi đáp.</p>${bars(S.bo, Math.max(...S.bo.map(x => x[1])))}
<p class=src>Nguồn: data/manifest.json, data/thong-ke.json. Văn bản địa phương và văn bản hết hiệu lực là phần tuỳ chọn, mặc định không đưa vào tra cứu.</p></div>`];

if (S.diem && S.diem.model.length > 1) {
  const met = [["dung_y", "Trả lời đúng ý"], ["trich_dung_dieu", "Dẫn đúng điều luật"], ["tu_choi_dung", "Từ chối đúng câu ngoài phạm vi"]], C = ["#0a66c2", "#eb8a1f", "#00a383"];
  P["danh-gia"] = [1360, `<style>.g{display:grid;grid-template-columns:repeat(3,1fr);gap:40px}.g h3{font-size:19px;margin-bottom:16px}.r{margin-bottom:14px}.r small{font-size:15px;color:#33475c}.r div{display:flex;align-items:center;gap:10px;border-left:1px solid #c6d3e0;height:30px}.r i{display:block;height:20px;border-radius:0 4px 4px 0}.r b{font-size:16px;white-space:nowrap}</style>
  <div class=f><h1>${S.diem.tieuDe}</h1><p>${S.diem.moTa}</p><div class=g>${met.map(([k, t]) => `<div><h3>${t}</h3>${S.diem.model.map((m, i) => { const [x, n] = m[k]; return `<div class=r><small>${m.ten}</small><div><i style="width:${Math.max(x / n * 66, .5)}%;background:${C[i]}"></i><b>${x}/${n} (${Math.round(x / n * 100)}%)</b></div></div>`; }).join("")}</div>`).join("")}</div><p class=src>${S.diem.nguon}</p></div>`];
}

P["tu-dong-phat-hanh"] = [1360, `${FLOW}<div class=f><h1>Model chỉ được phát hành khi qua cổng chấm điểm</h1><p>GitHub Actions chạy từng model riêng: model nào đạt thì công bố model đó.</p><div class=w>
${step("1", "Kiểm dữ liệu", `Đối chiếu ${vn(S.muc)} mục với mã SHA256, tìm dữ liệu cá nhân lọt vào.`)}${arr}${step("2", "Học tiếp", "Học thêm từ adapter đang có, trên máy miễn phí của GitHub.")}${arr}${step("3", "Đóng gói", "Gộp với model nền, nén còn 4 bit để chạy trên CPU.")}${arr}${step("4", "Chấm điểm", "89 câu hỏi: đúng ý, dẫn đúng điều, từ chối đúng, không có số liệu lạ.", 1)}${arr}${step("5", "Phát hành", "Đạt mọi ngưỡng mới công bố, kèm điểm và mã kiểm tra.")}</div></div>`];

// Ảnh chụp kết quả chạy thật: đọc nguyên văn từ tệp, chỉ tô đậm và cắt bớt phần cuối
const term = (cmd, file, lines) => {
  const all = fs.readFileSync(path.join(__dirname, "ket-qua-that", file), "utf8").trimEnd().split("\n"), t = all.slice(0, lines || all.length);
  const f = t.map(l => { let x = esc(l); if (/^\d+\. \[CAO\]/.test(l)) x = `<b class=r>${x}</b>`; else if (/^\d+\. \[/.test(l)) x = `<b class=y>${x}</b>`; else if (/^🔔/.test(l.trim())) x = `<span class=y>${x}</span>`; else if (/^\[\d+\] /.test(l)) x = `<b>${x}</b>`; else if (/^\s*\[\d+\] /.test(l) || /^\s*Căn cứ/.test(l)) x = `<span class=c>${x}</span>`; else if (/^⚠/.test(l)) x = `<span class=r>${x}</span>`; return x.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>"); }).join("\n");
  return `<style>.o{background:#e6f1fb;padding:36px}.x{background:#0b1e33;border-radius:14px;padding:26px 32px 30px;color:#dbe7f3}.x .p{font:600 18px "JetBrains Mono","DejaVu Sans Mono",monospace;color:#7db8f2;margin-bottom:18px;line-height:1.5}.x pre{font:16px/1.65 Inter,sans-serif;white-space:pre-wrap;overflow-wrap:anywhere}.x b{color:#fff}.x .r{color:#ff9d94}.x .y{color:#f2c063}.x .c{color:#9cc9f5}</style>
  <div class=o><div class=x><div class=p>$ ${esc(cmd)}</div><pre>${f}${t.length < all.length ? '\n<span class=c>(còn nữa)</span>' : ""}</pre></div></div>`;
};
for (const [n, cmd, file, l] of S.manHinh) if (fs.existsSync(path.join(__dirname, "ket-qua-that", file))) P[n] = [1200, term(cmd, file, l)];

(async () => {
  const b = await chromium.launch(), pick = process.argv.slice(2); fs.mkdirSync(OUT, { recursive: true });
  await Promise.all(Object.entries(P).filter(([n]) => !pick.length || pick.includes(n)).map(async ([n, [w, h]]) => {
    const p = await b.newPage({ viewport: { width: w, height: 400 }, deviceScaleFactor: n === "bia" ? 1 : 1.5 });
    await p.setContent(`<!doctype html><meta charset=utf8><style>${CSS}</style><body>${h}`); await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: `${OUT}/${n}.png`, fullPage: true }); console.log(n);
  })); await b.close();
})();
