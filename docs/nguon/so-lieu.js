// Số liệu dùng chung cho hình, PDF và slide: đọc từ kho, không gõ tay.
const fs = require("fs"), path = require("path"), R = path.join(__dirname, "../..");
const J = p => JSON.parse(fs.readFileSync(path.join(R, p))), M = J("data/manifest.json"), T = J("data/thong-ke.json").kho;
const muc = re => Object.entries(M.tep).filter(([k]) => re.test(k)).reduce((a, [, v]) => a + v.muc, 0);
const S = module.exports = {
  phienBan: fs.readFileSync(path.join(R, "VERSION"), "utf8").trim(), muc: M.tong_muc,
  vanBan: Object.values(T).reduce((a, x) => a + x.van_ban, 0), vanBanTrungUong: T["van-ban-phap-luat"].van_ban, mucTrungUong: T["van-ban-phap-luat"].muc,
  vanBanDiaPhuong: T["dia-phuong"].van_ban, vanBanHetHieuLuc: T["het-hieu-luc"].van_ban, thuTuc: 4075, bangSoLieu: 127, dieuKhoanMau: 34,  // ba số cuối: đếm khi dựng kho (build_gov.py), không có trong manifest
  hoiDap: muc(/gov-qa\.jsonl/), traLoiBoNganh: muc(/gov-qa-cp/), mauHuanLuyen: muc(/^sft/),
  manHinh: [["showcase-hoi-dap", 'python -m hitechcloud_legal ask "Người lao động thử việc được trả ít nhất bao nhiêu phần trăm lương của công việc đó?"', "ask-thu-viec.txt"],
    ["showcase-tu-choi", 'python -m hitechcloud_legal ask "Cách trồng rau sạch trên sân thượng?"', "ask-tu-choi.txt"],
    ["showcase-ra-soat", "python -m hitechcloud_legal review hop-dong-mau.txt", "review.txt", 16],
    ["showcase-tra-cuu", 'python -m hitechcloud_legal search "hồ sơ đăng ký kết hôn"', "search.txt", 12],
    ["showcase-soan-thao", 'python -m hitechcloud_legal draft "điều khoản bảo mật thông tin"', "draft.txt", 12]],
};
S.bo = [["Văn bản trung ương", muc(/van-ban-phap-luat/), "luật, nghị định, thông tư đang dùng"], ["Văn bản địa phương", muc(/dia-phuong/), "nghị quyết, quyết định của tỉnh, thành"], ["Văn bản hết hiệu lực", muc(/het-hieu-luc/), "để tra quy định cũ"],
  ["Hỏi đáp gắn điều luật", S.hoiDap, "câu hỏi kèm số hiệu Điều trả lời"], ["Thủ tục hành chính", muc(/gov-proc/), "trình tự, hồ sơ, thời hạn, phí"], ["Trả lời của bộ, ngành", S.traLoiBoNganh, "hỏi đáp trên Cổng Chính phủ"],
  ["Văn bản HiTechCloud", muc(/hitechcloud-cong-bo/), "điều khoản, chính sách đã công bố"]];
// điểm: cộng hai bộ qa_eval và qa_mo_rong
const diem = (ten, tep) => { const p = path.join(R, "eval", tep); if (!fs.existsSync(p)) return null; const o = { ten, dung_y: [0, 0], trich_dung_dieu: [0, 0], tu_choi_dung: [0, 0], giay: 0, so_la: 0 }, H = J("eval/" + tep).tong_hop; if (!H["qa_mo_rong.jsonl"]) return null;
  for (const r of Object.values(H)) { for (const k of ["dung_y", "trich_dung_dieu", "tu_choi_dung"]) r[k].split("/").forEach((x, i) => o[k][i] += +x); o.so_la += r.cau_co_so_la || 0; } return o; };
const model = [diem("v1.0.0 (1.7B)", "ket-qua-v1.0.0-kho-moi.json"), diem("1.7B v2.0.0", "ket-qua-hitechcloud-legal-1.7b.json"), diem("4B", "ket-qua-hitechcloud-legal-4b.json")].filter(Boolean);
if (model.length > 1) S.diem = { model, tieuDe: "Điểm trên 89 câu hỏi, cùng kho dữ liệu", moTa: "81 câu pháp luật và 8 câu ngoài phạm vi. Số câu ngoài phạm vi ít nên cột cuối chỉ để tham khảo.", nguon: "Nguồn: eval/ket-qua-*.json, bộ câu hỏi qa_eval và qa_mo_rong. Mỗi model trả lời từng câu một lần, chấm bằng từ khoá và số hiệu Điều." };
