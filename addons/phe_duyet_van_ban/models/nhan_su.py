"""Mở rộng phân hệ Nhân sự: ai là trưởng đơn vị và đăng nhập bằng tài khoản nào."""
from odoo import api, fields, models
from odoo.exceptions import UserError

from .chung import GROUP_NGUOI_DUYET, GROUP_NHAN_SU, GROUP_TRUONG, GROUP_VAN_THU, bat_buoc_nhom


class NhanVien(models.Model):
    _inherit = "nhan_vien"

    user_id = fields.Many2one("res.users", string="Tài khoản đăng nhập", index=True, copy=False)

    la_nguoi_duyet = fields.Boolean(
        string="Người duyệt văn bản", compute="_compute_la_nguoi_duyet",
        inverse="_inverse_la_nguoi_duyet",
    )

    @api.depends("user_id.group_ids")
    def _compute_la_nguoi_duyet(self):
        group = self.env.ref(GROUP_NGUOI_DUYET)
        for record in self:
            record.la_nguoi_duyet = group in record.user_id.sudo().group_ids

    def _inverse_la_nguoi_duyet(self):
        bat_buoc_nhom(self.env, GROUP_NHAN_SU, "Chỉ Quản lý nhân sự được gắn người duyệt.")
        group = self.env.ref(GROUP_NGUOI_DUYET)
        for record in self:
            user = record.user_id.sudo()
            if not record.la_nguoi_duyet:
                if user:
                    user.write({"group_ids": [(3, group.id)]})
                continue
            if not user:
                raise UserError("Chọn tài khoản đăng nhập trước khi gắn người duyệt.")
            if user.has_group(GROUP_VAN_THU):
                raise UserError("Văn thư là người lập hồ sơ nên không được làm người duyệt.")
            user.write({"group_ids": [(4, group.id)]})

    def _cap_quyen_truong_don_vi(self):
        """Trưởng đơn vị phải có nhóm này mới thấy việc được giao."""
        users = self.env["don_vi"].sudo().search(
            [("truong_don_vi_id", "in", self.ids)]).truong_don_vi_id.user_id
        if users:
            users.sudo().write({"group_ids": [(4, self.env.ref(GROUP_TRUONG).id)]})

    def write(self, vals):
        result = super().write(vals)
        if "user_id" in vals:
            self._cap_quyen_truong_don_vi()
        return result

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
            ("khong_hop_le", "Tài khoản bị khóa hoặc không phải người dùng nội bộ"),
        ],
        string="Thẩm quyền tiếp nhận",
        compute="_compute_tinh_trang_nhan",
    )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records.truong_don_vi_id._cap_quyen_truong_don_vi()
        return records

    def write(self, vals):
        result = super().write(vals)
        if "truong_don_vi_id" in vals:
            self.truong_don_vi_id._cap_quyen_truong_don_vi()
        return result

    @api.depends("truong_don_vi_id.user_id", "truong_don_vi_id.user_id.active",
                 "truong_don_vi_id.user_id.share")
    def _compute_tinh_trang_nhan(self):
        for record in self:
            if not record.truong_don_vi_id:
                record.tinh_trang_nhan = "thieu_truong"
            elif not record.truong_don_vi_id.user_id:
                record.tinh_trang_nhan = "thieu_tai_khoan"
            elif not record.truong_don_vi_id.user_id.active or record.truong_don_vi_id.user_id.share:
                record.tinh_trang_nhan = "khong_hop_le"
            else:
                record.tinh_trang_nhan = "san_sang"
