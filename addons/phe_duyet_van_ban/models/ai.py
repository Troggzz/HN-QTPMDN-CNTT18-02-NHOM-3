"""AI trích việc và nhật ký AI. Mô hình chỉ đề xuất; máy chủ kiểm tra căn cứ, người duyệt quyết."""
import json
import re
import urllib.request
from datetime import date

from odoo import api, fields, models
from odoo.exceptions import UserError

from .chung import GROUP_NGUOI_DUYET, bat_buoc_nhom, chuan_hoa, thong_bao

PROMPT = """Bạn trích một nhiệm vụ từ công văn tiếng Việt. Chỉ dùng thông tin trong công văn.
Trả đúng một JSON object:
{{"hanh_dong": "...", "doi_tuong": "...", "don_vi": "...", "han": "YYYY-MM-DD hoặc null", "cau_nguon": "..."}}
- hanh_dong: động từ chỉ việc phải làm (ví dụ "in").
- doi_tuong: đối tượng của hành động (ví dụ "tờ rơi").
- Nếu hạn đã được sửa hoặc gia hạn, lấy hạn còn hiệu lực và chép câu chứa hạn đó.
- don_vi: đơn vị được giao, ưu tiên khớp một tên trong {don_vi}.
- han: chỉ khi câu giao việc nêu rõ hạn. Không lấy ngày ký, ngày nhận, ngày họp, ngày sự kiện.
  Nếu hạn chỉ có ngày/tháng thì dùng năm {nam}. Không nêu hạn thì null.
- cau_nguon: chép nguyên văn đúng một câu giao việc.

Công văn:
---
{noi_dung}
---"""


class AiTrichXuat(models.AbstractModel):
    _name = "phe_duyet.ai"
    _description = "Gọi mô hình trích việc"

    @api.model
    def _cau_hinh(self):
        params = self.env["ir.config_parameter"].sudo()
        return (
            params.get_str("phe_duyet.ai_url", "http://127.0.0.1:11434").rstrip("/"),
            params.get_str("phe_duyet.ai_model", "qwen2.5:3b-instruct"),
            params.get_int("phe_duyet.ai_timeout", 60) or 60,
        )

    @api.model
    def _goi_mo_hinh(self, prompt):
        url, model, timeout = self._cau_hinh()
        body = {"model": model, "stream": False, "format": "json",
                "options": {"temperature": 0},
                "messages": [{"role": "user", "content": prompt}]}
        request = urllib.request.Request(
            url + "/api/chat", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode())["message"]["content"]

    @api.model
    def trich_xuat(self, noi_dung, nam=None, ds_don_vi=None):
        """Trả hanh_dong, doi_tuong, don_vi, han, cau_nguon, kèm đầu vào và kết quả gốc."""
        don_vi = ds_don_vi or self.env["don_vi"].sudo().search([]).mapped("ten_don_vi")
        prompt = PROMPT.format(don_vi=don_vi, nam=nam or date.today().year,
                               noi_dung=noi_dung[:12000])
        goc = self._goi_mo_hinh(prompt)
        data = json.loads(goc)
        if not isinstance(data, dict):
            raise ValueError("Mô hình không trả JSON object.")
        result = {key: str(data.get(key) or "").strip()
                  for key in ("hanh_dong", "doi_tuong", "don_vi", "cau_nguon")}
        result.update(han=data.get("han") or None, dau_vao=prompt, goc=goc)
        return result

    @api.model
    def kiem_tra_can_cu(self, noi_dung, result, nam=None):
        """Trả (hạn hợp lệ hoặc False, danh sách điểm cần kiểm tra)."""
        canh_bao = []
        cau = result.get("cau_nguon") or ""
        if not cau or chuan_hoa(cau) not in chuan_hoa(noi_dung):
            canh_bao.append("Câu nguồn không nằm trong công văn.")
        if not (result.get("hanh_dong") and result.get("don_vi")):
            canh_bao.append("Thiếu hành động hoặc đơn vị.")
        han = False
        if result.get("han"):
            try:
                value = date.fromisoformat(str(result["han"]))
            except ValueError:
                canh_bao.append("Hạn sai định dạng.")
            else:
                d, m, y = value.day, value.month, value.year
                patterns = (rf"\b0?{d}/0?{m}(?:/{y}\b|(?![/\d]))",
                            rf"ngày\s+0?{d}\s+tháng\s+0?{m}(?:\s+năm\s+{y})?")
                if any(re.search(p, cau, re.IGNORECASE) for p in patterns):
                    han = value
                else:
                    canh_bao.append("Hạn không xuất hiện trong câu nguồn nên đã để trống.")
        return han, canh_bao


class AiLog(models.Model):
    _name = "phe_duyet.ai_log"
    _description = "Nhật ký AI"
    _order = "id desc"

    phien_ban_id = fields.Many2one("phe_duyet.phien_ban", string="Hồ sơ", required=True,
                                   ondelete="cascade", index=True)
    thoi_diem = fields.Datetime(string="Thời điểm chạy", default=fields.Datetime.now)
    nguoi_chay_id = fields.Many2one("res.users", string="Người chạy")
    mo_hinh = fields.Char(string="Mô hình")
    dau_vao = fields.Text(string="Đầu vào")
    ket_qua_goc = fields.Text(string="Kết quả gốc")
    trang_thai = fields.Selection(
        [("goi_y", "Chờ xác nhận"), ("can_kiem_tra", "Cần kiểm tra"), ("loi", "Lỗi"),
         ("chap_nhan", "Đã chấp nhận"), ("sua", "Đã sửa"), ("bo_qua", "Đã bỏ qua")],
        string="Trạng thái")
    quyet_dinh_cuoi = fields.Text(string="Quyết định cuối")
    nguoi_xac_nhan_id = fields.Many2one("res.users", string="Người xác nhận")
    ngay_xac_nhan = fields.Datetime(string="Thời điểm xác nhận")


class PhienBanAi(models.Model):
    _inherit = "phe_duyet.phien_ban"

    ai_log_ids = fields.One2many("phe_duyet.ai_log", "phien_ban_id", string="Nhật ký AI")
    ai_trang_thai = fields.Selection(
        [("chua_chay", "Chưa chạy"), ("goi_y", "Chờ xác nhận"), ("can_kiem_tra", "Cần kiểm tra"),
         ("loi", "Lỗi, nhập tay"), ("chap_nhan", "Đã chấp nhận"), ("sua", "Đã sửa"),
         ("bo_qua", "Đã bỏ qua")],
        string="AI", default="chua_chay", readonly=True)
    ai_cong_viec = fields.Char(string="AI: công việc", readonly=True)
    ai_don_vi_text = fields.Char(string="AI: đơn vị", readonly=True)
    ai_don_vi_id = fields.Many2one("don_vi", string="AI: đơn vị khớp", readonly=True)
    ai_han = fields.Date(string="AI: hạn", readonly=True)
    ai_cau_nguon = fields.Text(string="AI: câu nguồn", readonly=True)
    ai_canh_bao = fields.Text(string="AI: cần kiểm tra", readonly=True)

    def action_chay_ai(self):
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_NGUOI_DUYET, "Chỉ người duyệt được chạy AI.")
        if self.trang_thai != "cho_duyet":
            raise UserError("Chỉ chạy AI cho hồ sơ đang chờ duyệt.")
        text = (self.noi_dung or "").strip()
        if not text:
            raise UserError("Chưa có nội dung công văn.")
        Ai = self.env["phe_duyet.ai"]
        log = {"phien_ban_id": self.id, "nguoi_chay_id": self.env.uid, "mo_hinh": Ai._cau_hinh()[1]}
        nam = self.ngay_ky.year if self.ngay_ky else None
        try:
            result = Ai.trich_xuat(text, nam)
            han, canh_bao = Ai.kiem_tra_can_cu(text, result, nam)
        except Exception as error:
            # Không raise: giữ dữ liệu đã lưu, ghi lỗi và cho nhập tay.
            self.env["phe_duyet.ai_log"].sudo().create(
                dict(log, dau_vao=text, ket_qua_goc=f"LỖI: {error}", trang_thai="loi"))
            self._ghi_he_thong({"ai_trang_thai": "loi"}, "AI lỗi")
            return thong_bao("AI lỗi, hãy nhập tay", str(error), "warning", True)

        departments = self.env["don_vi"].sudo().search([])
        department = departments.filtered(
            lambda d: chuan_hoa(d.ten_don_vi) == chuan_hoa(result["don_vi"]))[:1]
        if not department:
            canh_bao.append("Đơn vị chưa khớp danh mục.")
        trang_thai = "can_kiem_tra" if canh_bao else "goi_y"
        self.env["phe_duyet.ai_log"].sudo().create(
            dict(log, dau_vao=result["dau_vao"], ket_qua_goc=result["goc"], trang_thai=trang_thai))
        self._ghi_he_thong({
            "ai_trang_thai": trang_thai,
            "ai_cong_viec": f"{result['hanh_dong']} {result['doi_tuong']}".strip(),
            "ai_don_vi_text": result["don_vi"],
            "ai_don_vi_id": department.id,
            "ai_han": han,
            "ai_cau_nguon": result["cau_nguon"],
            "ai_canh_bao": "\n".join(canh_bao) or False,
        }, "AI trích xuất")
        return thong_bao("AI trích xong", "Đọc lại câu nguồn rồi chấp nhận, sửa hoặc bỏ qua.",
                         "warning" if canh_bao else "success")

    def _xac_nhan_ai(self, trang_thai, quyet_dinh_cuoi):
        now = fields.Datetime.now()
        self.ai_log_ids.sudo()[:1].write({
            "trang_thai": trang_thai, "quyet_dinh_cuoi": quyet_dinh_cuoi,
            "nguoi_xac_nhan_id": self.env.uid, "ngay_xac_nhan": now})
        self._ghi_he_thong({"ai_trang_thai": trang_thai}, "Xác nhận AI")

    def _mo_ta_quyet_dinh(self):
        return json.dumps({"cong_viec": self.cong_viec or "",
                           "don_vi": self.sudo().don_vi_id.ten_don_vi or "",
                           "han": self.han.isoformat() if self.han else None}, ensure_ascii=False)

    def action_chap_nhan_ai(self):
        """Điền gợi ý vào quyết định. Người duyệt vẫn sửa được trước khi duyệt."""
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_NGUOI_DUYET, "Chỉ người duyệt được xác nhận AI.")
        if self.trang_thai != "cho_duyet" or self.ai_trang_thai not in ("goi_y", "can_kiem_tra"):
            raise UserError("Không có gợi ý AI đang chờ xác nhận.")
        self._ghi_he_thong({
            "cong_viec": self.ai_cong_viec, "don_vi_id": self.ai_don_vi_id.id, "han": self.ai_han,
        }, "Chấp nhận gợi ý AI")
        self._xac_nhan_ai("chap_nhan", self._mo_ta_quyet_dinh())
        return thong_bao("Đã chấp nhận", "Đã điền gợi ý vào quyết định.")

    def action_bo_qua_ai(self):
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_NGUOI_DUYET, "Chỉ người duyệt được bỏ qua AI.")
        if self.trang_thai != "cho_duyet":
            raise UserError("Chỉ bỏ qua gợi ý của hồ sơ đang chờ duyệt.")
        self._xac_nhan_ai("bo_qua", False)
        return thong_bao("Đã bỏ qua AI", "Hãy nhập việc, đơn vị và hạn bằng tay.")

    def _ghi_quyet_dinh_cuoi_vao_nhat_ky_ai(self):
        """Khi duyệt: lưu quyết định cuối; khác gợi ý thì ghi là đã sửa."""
        self.ensure_one()
        if self.ai_trang_thai in ("chua_chay", "loi"):
            return
        giong = (chuan_hoa(self.cong_viec) == chuan_hoa(self.ai_cong_viec)
                 and self.don_vi_id == self.ai_don_vi_id and self.han == self.ai_han)
        if self.ai_trang_thai == "bo_qua":
            trang_thai = "bo_qua"
        else:
            trang_thai = "chap_nhan" if giong else "sua"
        self._xac_nhan_ai(trang_thai, self._mo_ta_quyet_dinh())
