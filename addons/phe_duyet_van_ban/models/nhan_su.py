"""Mở rộng phân hệ Nhân sự: ai là trưởng đơn vị và đăng nhập bằng tài khoản nào."""
from odoo import api, fields, models


class NhanVien(models.Model):
    _inherit = "nhan_vien"

    user_id = fields.Many2one("res.users", string="Tài khoản đăng nhập", index=True, copy=False)

    _moi_tai_khoan_mot_nhan_vien = models.Constraint(
        "UNIQUE(user_id)", "Một tài khoản chỉ gắn với một nhân viên."
    )


class DonVi(models.Model):
    _inherit = "don_vi"

    truong_don_vi_id = fields.Many2one("nhan_vien", string="Trưởng đơn vị")
    tinh_trang_nhan = fields.Selection(
        [
            ("san_sang", "Nhận được việc"),
            ("thieu_truong", "Thiếu trưởng đơn vị"),
            ("thieu_tai_khoan", "Trưởng chưa có tài khoản"),
        ],
        string="Thẩm quyền tiếp nhận",
        compute="_compute_tinh_trang_nhan",
    )

    @api.depends("truong_don_vi_id.user_id")
    def _compute_tinh_trang_nhan(self):
        for record in self:
            if not record.truong_don_vi_id:
                record.tinh_trang_nhan = "thieu_truong"
            elif not record.truong_don_vi_id.user_id:
                record.tinh_trang_nhan = "thieu_tai_khoan"
            else:
                record.tinh_trang_nhan = "san_sang"
