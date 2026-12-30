from odoo import api, fields, models
from odoo.exceptions import AccessError


class ProjectTask(models.Model):
    _inherit = "project.task"

    vb_version_id = fields.Many2one(
        "vb.den.version", string="Phiên bản công văn", readonly=True, index=True, copy=False
    )
    vb_quyet_dinh_id = fields.Many2one(
        "vb.quyet.dinh", string="Quyết định phê duyệt", readonly=True, index=True, copy=False
    )
    vb_ma_quyet_dinh = fields.Char(string="Mã quyết định", readonly=True, index=True, copy=False)
    vb_ma_cong_viec = fields.Char(string="Mã công việc văn bản đến", readonly=True, index=True, copy=False)

    _vb_ma_cong_viec_duy_nhat = models.Constraint(
        "UNIQUE(vb_ma_cong_viec)",
        "Mã công việc văn bản đến đã tồn tại.",
    )
    _vb_mot_task_moi_quyet_dinh = models.Constraint(
        "UNIQUE(vb_quyet_dinh_id)",
        "Mỗi quyết định chỉ tạo một nhiệm vụ.",
    )

    def _kiem_tra_sua_truong_vb(self, vals):
        vb_fields = {"vb_version_id", "vb_quyet_dinh_id", "vb_ma_quyet_dinh", "vb_ma_cong_viec"}
        if vb_fields.intersection(vals) and not self.env.context.get("vb_internal") and not self.env.su:
            raise AccessError("Không sửa trực tiếp liên kết công văn trên nhiệm vụ.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._kiem_tra_sua_truong_vb(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._kiem_tra_sua_truong_vb(vals)
        return super().write(vals)
