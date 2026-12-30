// Tạo docs/HiTechCloud-Legal-gioi-thieu.pptx. Cần: pptxgenjs, react-icons, react, react-dom, sharp và hình trong docs/hinh.
//   APPLY_THEME=<đường dẫn apply_theme.js> node docs/nguon/tao-slide.js
const fs = require("fs"), path = require("path"), pptx = require("pptxgenjs"), React = require("react"), RS = require("react-dom/server"), sharp = require("sharp"), I = require("react-icons/lu");
const S = require("./so-lieu.js"), H = path.join(__dirname, "../hinh"), OUT = path.join(__dirname, "../HiTechCloud-Legal-gioi-thieu.pptx"), vn = n => n.toLocaleString("vi-VN");
const THEME = { name: "HiTechCloud Legal", headFontFace: "Arial", bodyFontFace: "Arial", colors: { dk1: "0D1F33", lt1: "FFFFFF", dk2: "06182B", lt2: "E6F1FB", accent1: "0A66C2", accent2: "EB8A1F", accent3: "00A383", accent4: "F2B84B", accent5: "4D6076", accent6: "B9D3EE", hlink: "0A66C2", folHlink: "4D6076" } };
const p = new pptx(); p.layout = "LAYOUT_WIDE"; p.theme = { headFontFace: "Arial", bodyFontFace: "Arial" }; p.title = "HiTechCloud Legal: giới thiệu dự án"; p.author = "HiTechCloud"; p.company = "HiTechCloud";
const C = p.SchemeColor, ph = (name, type, o, text = "") => ({ placeholder: { options: { name, type, margin: 0, ...o }, text } });
const foot = [{ text: { text: `HiTechCloud Legal v${S.phienBan}`, options: { x: .6, y: 6.98, w: 6, h: .3, fontSize: 10, color: C.accent5, margin: 0 } } }], num = { x: 12.2, y: 6.98, w: .55, h: .3, fontSize: 10, color: C.accent5, align: "right" };
const title = ph("title", "title", { x: .6, y: .5, w: 12.1, h: .95, fontSize: 34, bold: true, color: C.text1, align: "left", valign: "middle" });
p.defineSlideMaster({ title: "TOI", background: { color: C.text2 }, objects: [ph("title", "title", { x: .8, y: 1.7, w: 11.6, h: 1.5, fontSize: 60, bold: true, color: C.background1, align: "left", valign: "bottom" }), ph("body", "body", { x: .8, y: 3.4, w: 9.6, h: 1.2, fontSize: 22, color: C.accent6, align: "left", valign: "top" })] });
p.defineSlideMaster({ title: "KET", background: { color: C.text2 }, objects: [ph("title", "title", { x: .8, y: .6, w: 11.6, h: 1, fontSize: 44, bold: true, color: C.background1, align: "left", valign: "middle" }), ph("body", "body", { x: .8, y: 1.75, w: 11.2, h: .9, fontSize: 18, color: C.accent6, align: "left", valign: "top" })] });
p.defineSlideMaster({ title: "NOI_DUNG", background: { color: C.background1 }, objects: [title, ...foot], slideNumber: num });
p.defineSlideMaster({ title: "BIEU_DO", background: { color: C.background1 }, objects: [title, ph("chart", "chart", { x: .6, y: 1.65, w: 7.9, h: 5.1, color: C.text1 }), ph("body", "body", { x: 8.95, y: 1.75, w: 3.75, h: 4.9, fontSize: 16, color: C.text1, align: "left", valign: "top" }), ...foot], slideNumber: num });
const icon = async (n, color) => "image/png;base64," + (await sharp(Buffer.from(RS.renderToStaticMarkup(React.createElement(I[n], { color, size: "256" })))).png().toBuffer()).toString("base64");
const T = (s, t, x, y, w, h, o = {}) => s.addText(t, { isTextBox: true, x, y, w, h, margin: 0, fontSize: 15, color: C.text1, valign: "top", ...o });
const box = (s, x, y, w, h, name, fill = C.background2) => s.addShape(p.ShapeType.roundRect, { x, y, w, h, rectRadius: .12, fill: { color: fill }, line: { type: "none" }, objectName: name });
const dot = async (s, x, y, n, name) => { s.addShape(p.ShapeType.ellipse, { x, y, w: .7, h: .7, fill: { color: C.accent1 }, objectName: name + " nền" }); s.addImage({ data: await icon(n, "#FFFFFF"), x: x + .17, y: y + .17, w: .36, h: .36, altText: name, objectName: name }); };
const add = (m, sec, t, notes) => { const s = p.addSlide({ masterName: m, sectionTitle: sec }); s.addText(t, { placeholder: "title" }); s.addNotes(notes); return s; };
const list = a => a.map((t, i) => ({ text: t, options: { bullet: true, paraSpaceAfter: 10, breakLine: i < a.length - 1 } }));
const pic = (s, n, x, y, w, maxH, alt) => { const f = path.join(H, n + ".png"), b = fs.readFileSync(f), r = b.readUInt32BE(20) / b.readUInt32BE(16); let h = w * r; if (h > maxH) { w = maxH / r; h = maxH; } s.addImage({ path: f, x, y, w, h, altText: alt, objectName: n }); return h; };

(async () => {
  p.addSection({ title: "Tổng quan" });
  let s = add("TOI", "Tổng quan", "HiTechCloud Legal", "Giới thiệu ngắn: trợ lý AI tiếng Việt về pháp luật và hợp đồng, mã nguồn công khai, chạy trên máy của người dùng.");
  s.addText("Trợ lý AI tiếng Việt về pháp luật và hợp đồng. Chạy trên CPU, ngay trên máy của bạn, kèm điều luật để mở ra kiểm tra.", { placeholder: "body" });
  [[vn(S.vanBan), "văn bản pháp luật"], [vn(S.thuTuc), "thủ tục hành chính"], [vn(S.muc), "mục dữ liệu"]].forEach(([a, b], i) => { T(s, a, .8 + i * 3.4, 5.35, 3.2, .7, { fontSize: 36, bold: true, color: C.accent4 }); T(s, b, .8 + i * 3.4, 6.05, 3.2, .4, { fontSize: 16, color: C.accent6 }); });

  s = add("NOI_DUNG", "Tổng quan", "Ba rủi ro khi hỏi luật bằng AI và cách xử lý", "Ba rủi ro này là lý do dự án tách phần tra cứu luật ra khỏi model.");
  const risk = [["LuFileQuestion", "Bịa điều luật", "Model trả lời theo trí nhớ nên dễ chế số hiệu, con số.", "Chỉ trả lời theo điều luật vừa tra được. Trích dẫn hoặc con số lạ sẽ bị cảnh báo."], ["LuCalendarClock", "Dẫn luật đã cũ", "Luật đổi liên tục, model không biết.", "Kho luật nằm ngoài model và ghi tình trạng hiệu lực theo ngày bạn hỏi."], ["LuShieldAlert", "Lộ tài liệu", "Hợp đồng bị gửi lên dịch vụ bên ngoài.", "Chạy hoàn toàn trên máy của bạn, không cần GPU, không gửi dữ liệu ra ngoài."]];
  for (const [i, [ic, a, b, c]] of risk.entries()) { const x = .6 + i * 4.13; box(s, x, 1.75, 3.83, 4.8, "Thẻ " + a); await dot(s, x + .3, 2.05, ic, a); T(s, a, x + .3, 2.95, 3.2, .45, { fontSize: 22, bold: true }); T(s, b, x + .3, 3.45, 3.25, .85, { color: C.accent5 }); T(s, "Cách xử lý", x + .3, 4.5, 3.2, .3, { fontSize: 14, bold: true, color: C.accent1 }); T(s, c, x + .3, 4.85, 3.25, 1.5); }

  s = add("NOI_DUNG", "Tổng quan", "Tìm luật trước, trả lời sau, rồi tự kiểm tra", "Nhấn mạnh: cập nhật luật là cập nhật dữ liệu, không phải huấn luyện lại model.");
  const st = [["LuMessageCircleQuestion", "Câu hỏi", "Tiếng Việt thường ngày, không cần biết số hiệu văn bản."], ["LuSearch", "Tra cứu", `Tìm 4 Điều sát nhất trong ${vn(S.mucTrungUong)} mục, ưu tiên văn bản đang có hiệu lực.`], ["LuBrain", "Model trả lời", "Dựa trên 4 Điều đó, ghi số căn cứ."], ["LuBadgeCheck", "Tự kiểm tra", "Soát trích dẫn và con số. Hiệu lực lấy từ dữ liệu."]];
  for (const [i, [ic, a, b]] of st.entries()) { const x = .6 + i * 3.14; box(s, x, 2, 2.68, 3.4, "Bước " + a); await dot(s, x + .25, 2.25, ic, a); T(s, `${i + 1}. ${a}`, x + .25, 3.15, 2.3, .4, { fontSize: 19, bold: true }); T(s, b, x + .25, 3.65, 2.2, 1.65); if (i < 3) s.addShape(p.ShapeType.rightArrow, { x: x + 2.76, y: 3.55, w: .3, h: .26, fill: { color: C.accent1 }, objectName: "Mũi tên " + (i + 1) }); }
  T(s, "Luật thay đổi thì chỉ cần cập nhật kho dữ liệu, không phải huấn luyện lại model.", .6, 5.85, 12, .4, { fontSize: 18, bold: true, color: C.accent1 });

  p.addSection({ title: "Dữ liệu" });
  s = add("BIEU_DO", "Dữ liệu", `Kho công khai ${vn(S.muc)} mục, phần lớn là điều luật`, "Số liệu lấy từ data/manifest.json. Văn bản địa phương và hết hiệu lực là phần tuỳ chọn.");
  const b = [...S.bo].reverse();
  s.addChart(p.charts.BAR, [{ name: "Số mục", labels: b.map(x => x[0]), values: b.map(x => x[1]) }], { placeholder: "chart", x: .6, y: 1.65, w: 7.9, h: 5.1, barDir: "bar", barGapWidthPct: 60, chartColors: [C.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '#"."000', dataLabelFontSize: 13, dataLabelColor: C.text1, dataLabelFontFace: "+mn-lt", catAxisLabelFontSize: 13, catAxisLabelColor: C.text1, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, showTitle: false, altText: "Biểu đồ số mục theo từng bộ dữ liệu" });
  s.addText(list([`${vn(S.vanBanTrungUong)} văn bản trung ương, đến hết Công báo ngày 30/12/2026`, "888 văn bản được ghép lời văn mới từ văn bản hợp nhất", `${vn(S.thuTuc)} thủ tục: trình tự, hồ sơ, thời hạn, phí`, "Mỗi tệp ghi rõ nguồn, giấy phép và mã kiểm tra", "Không vượt chặn các cổng từ chối máy thu thập"]), { placeholder: "body" });

  p.addSection({ title: "Dùng thử" });
  s = add("NOI_DUNG", "Dùng thử", "Bốn việc làm được ngay sau khi cài", "Ba trong bốn việc không cần model nên chạy được cả trên máy rất yếu.");
  const use = [["LuMessagesSquare", "Hỏi đáp", "ask", "Trả lời câu hỏi pháp luật, kèm điều luật và tình trạng hiệu lực."], ["LuSearch", "Tra cứu", "search", "Tìm điều luật theo ý, không cần model, có kết quả trong khoảng 2 giây."], ["LuFilePen", "Soạn điều khoản", "draft", `${S.dieuKhoanMau} điều khoản mẫu song hành với căn cứ pháp luật và lưu ý.`], ["LuFileSearch", "Rà hợp đồng", "review", "Chỉ ra mức phạt vượt trần, lãi suất quá hạn mức, điều khoản còn thiếu."]];
  for (const [i, [ic, a, cmd, d]] of use.entries()) { const x = .6 + (i % 2) * 6.2, y = 1.75 + Math.floor(i / 2) * 2.5; box(s, x, y, 5.9, 2.2, "Thẻ " + a); await dot(s, x + .3, y + .35, ic, a); T(s, [{ text: a, options: { bold: true, fontSize: 21 } }, { text: "   lệnh " + cmd, options: { fontSize: 14, color: C.accent1, bold: true } }], x + 1.3, y + .35, 4.3, .4); T(s, d, x + 1.3, y + .9, 4.3, 1.1, { fontSize: 16 }); }

  if (fs.existsSync(path.join(H, "showcase-hoi-dap.png"))) {
    s = add("NOI_DUNG", "Dùng thử", "Hỏi đáp: câu trả lời luôn kèm danh sách căn cứ", "Ảnh dựng từ kết quả chạy thật, nguyên văn ở docs/nguon/ket-qua-that/ask-thu-viec.txt.");
    pic(s, "showcase-hoi-dap", .6, 1.65, 8.2, 5.1, "Kết quả chạy thật của lệnh ask"); T(s, list(["Hỏi bằng câu thường ngày", "Câu trả lời trích nguyên văn điều luật, kèm số căn cứ", "Mỗi căn cứ có tên văn bản, Điều và tình trạng hiệu lực", "Có luật sắp thay đổi thì hiện 🔔"]), 9.15, 1.85, 3.55, 4.6, { fontSize: 16 });
  }
  s = add("NOI_DUNG", "Dùng thử", "Rà hợp đồng: chỉ ra rủi ro kèm căn cứ", "Hợp đồng mẫu tự soạn để minh hoạ. Kết quả rà soát là đầu ra thật của lệnh review.");
  pic(s, "showcase-ra-soat", .6, 1.65, 8.2, 5.1, "Kết quả chạy thật của lệnh review"); T(s, list(["Dùng quy tắc cố định, không phụ thuộc model nên kết quả ổn định", "Trích đúng câu có vấn đề", "Nêu điều luật và cách sửa", "Báo cả luật sắp thay đổi: trần phạt 8% bị bỏ từ 01/01/2028"]), 9.15, 1.85, 3.55, 4.6, { fontSize: 16 });

  p.addSection({ title: "Chất lượng" });
  if (S.diem) {
    const met = [["dung_y", "Đúng ý"], ["trich_dung_dieu", "Dẫn đúng điều luật"], ["tu_choi_dung", "Từ chối đúng"]], pct = x => Math.round(x[0] / x[1] * 100);
    s = add("BIEU_DO", "Chất lượng", S.diem.tieuDe, "Bộ câu hỏi công khai trong thư mục eval, ai cũng chấm lại được.");
    s.addChart(p.charts.BAR, S.diem.model.map(m => ({ name: m.ten, labels: met.map(x => x[1]), values: met.map(x => pct(m[x[0]])) })), { placeholder: "chart", x: .6, y: 1.65, w: 7.9, h: 5.1, barDir: "col", barGrouping: "clustered", barGapWidthPct: 70, chartColors: [C.accent1, C.accent2, C.accent3].slice(0, S.diem.model.length), showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"', dataLabelFontSize: 13, dataLabelColor: C.text1, dataLabelFontFace: "+mn-lt", catAxisLabelFontSize: 13, catAxisLabelColor: C.text1, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 100, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: S.diem.model.length > 1, legendPos: "t", legendFontSize: 13, legendColor: C.text1, legendFontFace: "+mn-lt", showTitle: false, altText: "Biểu đồ điểm của từng model" });
    s.addText(list(S.diem.model.map(m => `${m.ten}: đúng ý ${m.dung_y.join("/")}, dẫn đúng ${m.trich_dung_dieu.join("/")}, từ chối đúng ${m.tu_choi_dung.join("/")}`).concat(["Model giữ nguyên từ v1.0.0: các bản 1.7B học thêm đều trả lời kém hơn nên bị loại", "Điểm yếu lớn nhất: hay trả lời cả câu ngoài pháp luật", "Chấm bằng từ khoá và số hiệu Điều, chưa phải luật sư đánh giá"])), { placeholder: "body" });
  }
  s = add("NOI_DUNG", "Chất lượng", "Những điều cần biết trước khi dùng", "Nói thẳng giới hạn: công cụ hỗ trợ tra cứu, không thay luật sư.");
  const lim = [["LuTriangleAlert", "Vẫn có thể trả lời sai", "Model nhỏ, có lúc chọn nhầm điều luật và thường vẫn trả lời câu ngoài pháp luật thay vì từ chối."], ["LuFileX", "Kho chưa đủ mọi thứ", "Chưa có phụ lục, biểu mẫu, án lệ, bản án, công văn hướng dẫn."], ["LuClock", "Thủ tục có thể đã đổi", "Thủ tục hành chính lấy từ bản sao ngày 23/6/2026, phí và thời hạn cần kiểm lại."], ["LuScale", "Không thay luật sư", "Không dùng để tự động quyết định quyền lợi của ai, hay để tranh tụng."]];
  for (const [i, [ic, a, d]] of lim.entries()) { const y = 1.8 + i * 1.22; await dot(s, .6, y, ic, a); T(s, a, 1.65, y - .03, 10.8, .4, { fontSize: 20, bold: true }); T(s, d, 1.65, y + .39, 10.8, .4, { fontSize: 16, color: C.accent5 }); }

  s = add("NOI_DUNG", "Chất lượng", "Model chỉ được phát hành khi qua cổng chấm điểm", "Model nào đạt thì công bố model đó, không chờ nhau.");
  const ci = [["Kiểm dữ liệu", "Đối chiếu mã SHA256, tìm dữ liệu cá nhân"], ["Học tiếp", "Từ adapter đang có, trên máy của GitHub"], ["Đóng gói", "Gộp với model nền, nén 4 bit"], ["Chấm điểm", "89 câu hỏi, bốn ngưỡng"], ["Phát hành", "Kèm điểm và mã kiểm tra"]];
  ci.forEach(([a, d], i) => { const x = .6 + i * 2.47, hot = i === 3; box(s, x, 1.9, 2.22, 2.05, "Bước " + a, hot ? C.accent1 : C.background2); T(s, `${i + 1}. ${a}`, x + .2, 2.1, 1.9, .4, { fontSize: 17, bold: true, color: hot ? C.background1 : C.text1 }); T(s, d, x + .2, 2.6, 1.85, 1.2, { fontSize: 14, color: hot ? C.background1 : C.text1 }); });
  T(s, "Bốn ngưỡng bắt buộc, và không được kém v1.0.0", .6, 4.4, 11, .4, { fontSize: 20, bold: true });
  const cell = (t, o = {}) => ({ text: t, options: { fontSize: 15, color: C.text1, border: [{ type: "none" }, { type: "none" }, { type: "solid", pt: 1, color: "C6D3E0" }, { type: "none" }], margin: [.05, .1, .05, 0], ...o } }), hd = t => cell(t, { bold: true, color: C.accent5, fontSize: 14 });
  s.addTable([["Model", "Đúng ý", "Dẫn đúng điều", "Từ chối đúng", "Không có số liệu lạ"].map(hd), ["1.7B", "từ 60%", "từ 70%", "từ 50%", "từ 93% số câu"].map(t => cell(t)), ["4B", "từ 65%", "từ 75%", "từ 50%", "từ 93% số câu"].map(t => cell(t))], { x: .6, y: 4.95, w: 12.1, colW: [1.7, 2.3, 2.6, 2.5, 3], rowH: .45, objectName: "Bảng ngưỡng" });

  p.addSection({ title: "Bắt đầu" });
  s = p.addSlide({ masterName: "KET", sectionTitle: "Bắt đầu" }); s.addNotes("Kết thúc bằng lời mời dùng thử và góp ý trên GitHub.");
  s.addText("Dùng thử trong ba lệnh", { placeholder: "title" }); s.addText("Cần Python 3.10 trở lên và khoảng 8 GB đĩa trống. Bản 1.7B chạy được trên máy còn trống 3 GB RAM.", { placeholder: "body" });
  ["git clone https://github.com/hitechcloudvn/hitechcloud-models-ai-legal", "cd hitechcloud-models-ai-legal && scripts/get_model.sh 1.7b", "python -m hitechcloud_legal build-index"].forEach((t, i) => { box(s, .8, 2.95 + i * .85, 11.7, .68, "Lệnh " + (i + 1), C.text1); T(s, t, 1.1, 2.95 + i * .85, 11.2, .68, { fontSize: 17, color: C.background1, fontFace: "Courier New", valign: "middle" }); });
  T(s, "github.com/hitechcloudvn/hitechcloud-models-ai-legal", .8, 5.95, 11, .4, { fontSize: 18, bold: true, color: C.accent4, hyperlink: { url: "https://github.com/hitechcloudvn/hitechcloud-models-ai-legal" } });
  T(s, "Mã nguồn và trọng số LoRA: MIT + No Claude License (MITNC-1.0). Model nền Qwen3: Apache 2.0. Nguồn dữ liệu: xem NOTICE.", .8, 6.4, 11, .4, { fontSize: 15, color: C.accent6 });

  await p.writeFile({ fileName: OUT }); if (process.env.APPLY_THEME) await require(process.env.APPLY_THEME).applyTheme(OUT, THEME); console.log(OUT);
})();
