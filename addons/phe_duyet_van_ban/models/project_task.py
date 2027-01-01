"""Mở rộng phân hệ Công việc: liên kết quyết định nguồn và mã công việc."""
from odoo import api, fields, models
from odoo.exceptions import AccessError

from .chung import la_quan_tri, mo_ban_ghi

TRUONG_LIEN_KET = {"quyet_dinh_id", "ma_viec"}
TRUONG_QUYET_DINH = {"name", "project_id", "parent_id", "user_ids", "date_deadline"}


class ProjectTask(models.Model):
    _inherit = "project.task"

    quyet_dinh_id = fields.Many2one("phe_duyet.quyet_dinh", string="Quyết định nguồn",
                                    readonly=True, copy=False, ondelete="restrict")
    ma_viec = fields.Char(string="Mã công việc", readonly=True, copy=False)
    phien_ban_id = fields.Many2one(related="quyet_dinh_id.phien_ban_id", string="Công văn nguồn")

    _mot_viec_moi_quyet_dinh = models.Constraint(
        "UNIQUE(quyet_dinh_id)", "Mỗi quyết định chỉ tạo một nhiệm vụ.")
    _ma_viec_duy_nhat = models.Constraint("UNIQUE(ma_viec)", "Mã công việc đã tồn tại.")

    def _chan_sua_lien_ket(self, vals):
        if TRUONG_LIEN_KET.intersection(vals) and not la_quan_tri(self.env):
            raise AccessError("Không sửa trực tiếp liên kết công văn trên nhiệm vụ.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._chan_sua_lien_ket(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._chan_sua_lien_ket(vals)
        if (not la_quan_tri(self.env) and TRUONG_QUYET_DINH.intersection(vals)
                and any(self.mapped("quyet_dinh_id"))):
            raise AccessError("Không đổi nội dung giao việc, người nhận hoặc hạn đã chốt trong quyết định.")
        return super().write(vals)

    def unlink(self):
        if not la_quan_tri(self.env) and any(self.mapped("quyet_dinh_id")):
            raise AccessError("Không xóa nhiệm vụ được sinh từ quyết định phê duyệt.")
        return super().unlink()

    def action_mo_cong_van(self):
        self.ensure_one()
        return mo_ban_ghi("phe_duyet.phien_ban", self.phien_ban_id.id, self.phien_ban_id.name)
