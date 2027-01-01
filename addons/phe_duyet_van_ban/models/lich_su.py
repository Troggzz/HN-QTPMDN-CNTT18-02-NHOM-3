"""Lịch sử xử lý: ai làm, lúc nào, lý do, giá trị cũ và mới. Không sửa, không xóa."""
from odoo import api, fields, models
from odoo.exceptions import AccessError

from .chung import la_quan_tri


class LichSu(models.Model):
    _name = "phe_duyet.lich_su"
    _description = "Lịch sử xử lý văn bản đến"
    _order = "id desc"

    van_ban_id = fields.Many2one("van_ban_den", string="Văn bản", index=True, ondelete="restrict")
    phien_ban_id = fields.Many2one("phe_duyet.phien_ban", string="Phiên bản", index=True,
                                   ondelete="restrict")
    nguoi_id = fields.Many2one("res.users", string="Người thực hiện", required=True)
    thoi_diem = fields.Datetime(string="Thời điểm", required=True, default=fields.Datetime.now)
    hanh_dong = fields.Char(string="Hành động", required=True)
    ly_do = fields.Text(string="Lý do")
    gia_tri_cu = fields.Text(string="Giá trị cũ")
    gia_tri_moi = fields.Text(string="Giá trị mới")

    @api.model_create_multi
    def create(self, vals_list):
        if not la_quan_tri(self.env):
            raise AccessError("Lịch sử chỉ do hệ thống ghi.")
        return super().create(vals_list)

    def write(self, vals):
        raise AccessError("Không sửa lịch sử xử lý.")

    def unlink(self):
        if not la_quan_tri(self.env):
            raise AccessError("Không xóa lịch sử xử lý.")
        return super().unlink()
