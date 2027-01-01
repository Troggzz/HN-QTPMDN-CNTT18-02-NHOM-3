"""Phiên bản công văn: mỗi lần trả sửa hoặc bổ sung là một bản mới, bản cũ bị khóa."""
import base64
import io
import json
from datetime import date

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .chung import (
    GROUP_NGUOI_DUYET, GROUP_VAN_THU, bat_buoc_nhom, la_quan_tri, thong_bao,
)

TRUONG_NHAP = {"tep", "tep_ten", "noi_dung", "ly_do_cap_nhat", "ma_tra_cuu"}
TRUONG_CHO_DUYET = {"cong_viec", "don_vi_id", "han", "ly_do_tra", "ly_do_cap_nhat",
                    "ma_qd_du_kien", "ma_tra_cuu"}
TRUONG_LUU_VET = {"tep", "tep_ten", "noi_dung", "trang_thai", "ly_do_tra", "cong_viec",
                  "don_vi_id", "han", "ma_qd_du_kien"}


class PhienBan(models.Model):
    _name = "phe_duyet.phien_ban"
    _description = "Phiên bản văn bản đến"
    _order = "id desc"

    name = fields.Char(string="Hồ sơ", compute="_compute_name", store=True)
    van_ban_id = fields.Many2one("van_ban_den", string="Văn bản", required=True,
                                 ondelete="restrict", index=True)
    so_ban = fields.Integer(string="Bản số", readonly=True)
    tep = fields.Binary(string="Tệp gốc PDF", attachment=True, copy=False)
    tep_ten = fields.Char(string="Tên tệp")
    noi_dung = fields.Text(string="Nội dung công văn")
    trang_thai = fields.Selection(
        [("nhap", "Nháp"), ("cho_duyet", "Chờ duyệt"),
         ("tra_lai", "Bị trả lại"), ("da_duyet", "Đã duyệt")],
        string="Trạng thái", default="nhap", required=True, readonly=True, index=True,
    )
    ly_do_tra = fields.Text(string="Lý do trả lại")
    ly_do_cap_nhat = fields.Char(string="Lý do cập nhật")

    so_hieu_van_ban = fields.Char(related="van_ban_id.so_hieu_van_ban", store=True)
    noi_gui_den = fields.Char(related="van_ban_id.noi_gui_den", store=True)
    ngay_ky = fields.Date(related="van_ban_id.ngay_ky", store=True)
    ngay_nhan = fields.Date(related="van_ban_id.ngay_nhan", store=True)

    # Quyết định cuối của con người. Nhiệm vụ chỉ lấy từ ba trường này.
    cong_viec = fields.Char(string="Công việc")
    don_vi_id = fields.Many2one("don_vi", string="Đơn vị nhận", index=True)
    han = fields.Date(string="Hạn hoàn thành")
    han_hien_thi = fields.Char(string="Hạn", compute="_compute_han_hien_thi")
    nguoi_nhan_id = fields.Many2one("res.users", string="Người nhận việc",
                                    compute="_compute_nguoi_nhan")
    nguoi_duyet_id = fields.Many2one("res.users", string="Người duyệt", readonly=True)
    ngay_duyet = fields.Datetime(string="Thời điểm duyệt", readonly=True)
    nguoi_tra_id = fields.Many2one("res.users", string="Người trả lại", readonly=True)
    ngay_tra = fields.Datetime(string="Thời điểm trả lại", readonly=True)
    duoc_sua_quyet_dinh = fields.Boolean(compute="_compute_duoc_sua_quyet_dinh")

    @api.depends_context("uid")
    def _compute_duoc_sua_quyet_dinh(self):
        """Chỉ phục vụ giao diện; write/action vẫn tự kiểm tra quyền máy chủ."""
        allowed = la_quan_tri(self.env) or self.env.user.has_group(GROUP_NGUOI_DUYET)
        for record in self:
            record.duoc_sua_quyet_dinh = allowed

    ma_qd_du_kien = fields.Char(string="Mã quyết định", help="Để trống để hệ thống tự sinh.")
    ma_tra_cuu = fields.Char(string="Mã quyết định cần tra/áp dụng")
    quyet_dinh_ids = fields.One2many("phe_duyet.quyet_dinh", "phien_ban_id", string="Quyết định")
    lich_su_ids = fields.One2many("phe_duyet.lich_su", "phien_ban_id", string="Lịch sử")

    _trung_so_ban = models.Constraint(
        "UNIQUE(van_ban_id, so_ban)", "Một văn bản không có hai phiên bản cùng số."
    )

    @api.depends("so_hieu_van_ban", "so_ban")
    def _compute_name(self):
        for record in self:
            record.name = f"{record.so_hieu_van_ban or 'Văn bản'} - bản {record.so_ban or ''}"

    @api.depends("han")
    def _compute_han_hien_thi(self):
        for record in self:
            record.han_hien_thi = record.han.strftime("%d/%m/%Y") if record.han else "chưa có hạn"

    @api.depends("don_vi_id.truong_don_vi_id.user_id")
    def _compute_nguoi_nhan(self):
        for record in self:
            record.nguoi_nhan_id = record.sudo().don_vi_id.truong_don_vi_id.user_id

    @api.model_create_multi
    def create(self, vals_list):
        bat_buoc_nhom(self.env, GROUP_VAN_THU, "Chỉ văn thư được nộp phiên bản.")
        cho_phep = {"van_ban_id", "tep", "tep_ten", "noi_dung", "ly_do_cap_nhat"}
        for vals in vals_list:
            if not la_quan_tri(self.env) and set(vals) - cho_phep:
                raise AccessError("Không được tự đặt trạng thái hoặc kết quả duyệt khi tạo phiên bản.")
            document_id = vals.get("van_ban_id")
            if not document_id:
                raise ValidationError("Phiên bản phải thuộc một văn bản.")
            # Khóa dòng văn bản để hai người không cùng sinh một số bản.
            self.env.cr.execute("SELECT id FROM van_ban_den WHERE id = %s FOR UPDATE", (document_id,))
            self.env.cr.execute(
                "SELECT COALESCE(MAX(so_ban), 0) + 1 FROM phe_duyet_phien_ban WHERE van_ban_id = %s",
                (document_id,),
            )
            vals["so_ban"] = self.env.cr.fetchone()[0]
        records = super().create(vals_list)
        for record in records:
            record._ghi_lich_su("Tạo phiên bản", {}, {"so_ban": record.so_ban})
        return records

    def _gia_tri(self, name):
        value = self[name]
        if name == "tep":
            return self.tep_ten or ("có tệp" if value else "")
        if hasattr(value, "display_name"):
            return value.sudo().display_name or ""
        if isinstance(value, date):
            return value.isoformat()
        value = value or ""
        return value[:500] if isinstance(value, str) else value

    def _kiem_tra_quyen_sua(self, vals):
        names = set(vals)
        if names <= {"ma_tra_cuu"}:
            return
        for record in self:
            if record.trang_thai == "da_duyet":
                raise UserError("Phiên bản đã duyệt bị khóa; không sửa quyết định cũ.")
            if record.trang_thai == "tra_lai":
                raise UserError("Phiên bản bị trả lại bị khóa; hãy nộp bản bổ sung.")
            if record.trang_thai == "nhap":
                if not self.env.user.has_group(GROUP_VAN_THU) or not names <= TRUONG_NHAP:
                    raise AccessError("Bản nháp: chỉ văn thư sửa tệp và nội dung.")
            elif not self.env.user.has_group(GROUP_NGUOI_DUYET) or not names <= TRUONG_CHO_DUYET:
                raise AccessError("Bản chờ duyệt: chỉ người duyệt sửa việc, đơn vị, hạn, lý do.")

    def write(self, vals):
        # Cờ nội bộ chỉ có tác dụng với lệnh sudo() của máy chủ, không tin context từ RPC.
        noi_bo = la_quan_tri(self.env)
        if not noi_bo:
            self._kiem_tra_quyen_sua(vals)
        tracked = TRUONG_LUU_VET.intersection(vals)
        old = {r.id: {f: r._gia_tri(f) for f in tracked} for r in self}
        result = super().write(vals)
        action = self.env.context.get("pd_hanh_dong") or "Cập nhật phiên bản"
        reason = vals.get("ly_do_cap_nhat") or vals.get("ly_do_tra") or ""
        for record in self:
            new = {f: record._gia_tri(f) for f in tracked}
            if new != old[record.id]:
                record._ghi_lich_su(action, old[record.id], new, reason)
        return result

    def _ghi_he_thong(self, vals, action):
        """Ghi sau khi phương thức gọi đã tự kiểm tra quyền và trạng thái."""
        return self.sudo().with_context(pd_hanh_dong=action).write(vals)

    def _ghi_lich_su(self, action, old, new, reason=""):
        self.ensure_one()
        self.env["phe_duyet.lich_su"].sudo().create({
            "van_ban_id": self.van_ban_id.id,
            "phien_ban_id": self.id,
            "nguoi_id": self.env.uid,
            "hanh_dong": action,
            "ly_do": reason,
            "gia_tri_cu": json.dumps(old, ensure_ascii=False, default=str),
            "gia_tri_moi": json.dumps(new, ensure_ascii=False, default=str),
        })

    # ---------------- PDF ----------------
    def _lay_bytes_tep(self):
        self.ensure_one()
        value = self.tep
        if not value:
            return b""
        content = getattr(value, "content", None)  # Odoo 20: BinaryValue
        if isinstance(content, bytes):
            return content
        return base64.b64decode(value)

    def _trich_text_pdf(self):
        data = self._lay_bytes_tep()
        if not data.startswith(b"%PDF"):
            raise UserError("Cần tệp PDF hợp lệ.")
        from pypdf import PdfReader
        try:
            text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
        except Exception as error:
            raise UserError(f"Không đọc được PDF: {error}") from error
        if not text.strip():
            raise UserError("PDF không có lớp chữ; hãy nhập nội dung bằng tay.")
        return text.strip()

    def action_doc_pdf(self):
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_VAN_THU, "Chỉ văn thư được đọc PDF vào hồ sơ.")
        if self.trang_thai != "nhap":
            raise UserError("Chỉ đọc PDF vào hồ sơ khi còn nháp.")
        text = self._trich_text_pdf()
        self._ghi_he_thong({"noi_dung": text}, "Đọc PDF")
        return thong_bao("Đọc PDF xong", f"Đã trích {len(text)} ký tự.")

    def action_trinh_duyet(self):
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_VAN_THU, "Chỉ văn thư được trình duyệt.")
        if self.trang_thai != "nhap":
            raise UserError("Chỉ trình duyệt bản nháp.")
        if not (self.noi_dung or "").strip():
            if not self.tep:
                raise UserError("Cần tệp gốc hoặc nội dung công văn trước khi trình.")
            self._ghi_he_thong({"noi_dung": self._trich_text_pdf()}, "Đọc PDF khi trình")
        self._ghi_he_thong({"trang_thai": "cho_duyet"}, "Trình duyệt")
        return thong_bao("Đã trình duyệt", f"{self.name} đang chờ duyệt.")
