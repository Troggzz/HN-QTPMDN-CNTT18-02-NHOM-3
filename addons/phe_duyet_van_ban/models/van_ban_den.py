"""Mở rộng sổ văn bản đến của phân hệ Văn bản."""
import json

from odoo import api, fields, models
from odoo.exceptions import UserError

from .chung import GROUP_VAN_THU, bat_buoc_nhom, chuan_hoa, la_quan_tri, mo_ban_ghi

TRUONG_DINH_DANH = {"noi_gui_den", "so_hieu_van_ban", "nam", "ngay_ky"}
TRUONG_LUU_VET = {"so_van_ban_den", "ten_van_ban", "so_hieu_van_ban", "noi_gui_den",
                  "nam", "ngay_ky", "ngay_nhan"}


class VanBanDen(models.Model):
    _inherit = "van_ban_den"

    ngay_ky = fields.Date(string="Ngày ký")
    ngay_nhan = fields.Date(string="Ngày nhận", default=fields.Date.context_today)
    nam = fields.Integer(string="Năm", default=lambda self: fields.Date.context_today(self).year)
    phien_ban_ids = fields.One2many("phe_duyet.phien_ban", "van_ban_id", string="Các phiên bản")
    # Khóa chống trùng. Bỏ trống (NULL) khi thiếu nơi gửi để không chặn dữ liệu cũ.
    khoa_trung = fields.Char(compute="_compute_khoa_trung", store=True, index=True)

    _khong_trung = models.Constraint(
        "UNIQUE(khoa_trung)", "Văn bản đã đăng ký: trùng nơi gửi, số hiệu và năm."
    )

    @api.depends("noi_gui_den", "so_hieu_van_ban", "nam")
    def _compute_khoa_trung(self):
        for record in self:
            noi_gui = chuan_hoa(record.noi_gui_den)
            so_hieu = chuan_hoa(record.so_hieu_van_ban)
            record.khoa_trung = f"{noi_gui}|{so_hieu}|{record.nam}" if noi_gui and so_hieu else False

    def _ghi_lich_su(self, action, old, new):
        self.ensure_one()
        self.env["phe_duyet.lich_su"].sudo().create({
            "van_ban_id": self.id,
            "nguoi_id": self.env.uid,
            "hanh_dong": action,
            "gia_tri_cu": json.dumps(old, ensure_ascii=False, default=str),
            "gia_tri_moi": json.dumps(new, ensure_ascii=False, default=str),
        })

    @api.model_create_multi
    def create(self, vals_list):
        bat_buoc_nhom(self.env, GROUP_VAN_THU, "Chỉ văn thư được đăng ký văn bản đến.")
        records = super().create(vals_list)
        for record in records:
            record._ghi_lich_su(
                "Đăng ký văn bản", {}, {f: str(record[f] or "") for f in sorted(TRUONG_LUU_VET)}
            )
        return records

    def write(self, vals):
        bat_buoc_nhom(self.env, GROUP_VAN_THU, "Chỉ văn thư được sửa sổ văn bản.")
        if TRUONG_DINH_DANH.intersection(vals) and not la_quan_tri(self.env):
            if any(v.trang_thai != "nhap" for v in self.sudo().phien_ban_ids):
                raise UserError(
                    "Không sửa số hiệu, nơi gửi, năm, ngày ký sau khi đã trình duyệt. "
                    "Hãy nộp bản bổ sung nếu nội dung công văn thay đổi."
                )
        tracked = TRUONG_LUU_VET.intersection(vals)
        old = {r.id: {f: str(r[f] or "") for f in tracked} for r in self}
        result = super().write(vals)
        for record in self:
            new = {f: str(record[f] or "") for f in tracked}
            if new != old[record.id]:
                record._ghi_lich_su("Sửa sổ văn bản", old[record.id], new)
        return result

    def action_tao_phien_ban(self):
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_VAN_THU, "Chỉ văn thư được nộp phiên bản.")
        version = self.env["phe_duyet.phien_ban"].create({"van_ban_id": self.id})
        return mo_ban_ghi("phe_duyet.phien_ban", version.id, version.name)
