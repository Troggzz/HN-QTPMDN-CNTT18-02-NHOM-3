from datetime import date, timedelta

from odoo import api, fields, models


class VbDashboard(models.TransientModel):
    _name = "vb.dashboard"
    _description = "Bảng điều khiển văn bản đến"

    name = fields.Char(default="Bảng điều khiển văn bản đến", readonly=True)
    tu_ngay = fields.Date(string="Từ ngày duyệt", default=lambda self: date.today() - timedelta(days=30))
    den_ngay = fields.Date(string="Đến ngày duyệt", default=fields.Date.context_today)
    nguoi_phu_trach_id = fields.Many2one("res.users", string="Người phụ trách")
    so_cho_chuyen = fields.Integer(string="Quyết định chờ chuyển", compute="_compute_so_lieu")
    so_da_giao = fields.Integer(string="Quyết định đã giao", compute="_compute_so_lieu")
    so_tra_lai = fields.Integer(string="Phiên bản bị trả lại", compute="_compute_so_lieu")
    thong_diep = fields.Char(string="Tình trạng dữ liệu", compute="_compute_so_lieu")

    def _domain_quyet_dinh(self, state=None):
        domain = []
        if state:
            domain.append(("state", "=", state))
        if self.tu_ngay:
            domain.append(("ngay_duyet", ">=", fields.Datetime.to_datetime(self.tu_ngay)))
        if self.den_ngay:
            # Lấy trọn ngày kết thúc.
            domain.append(
                ("ngay_duyet", "<", fields.Datetime.to_datetime(self.den_ngay + timedelta(days=1)))
            )
        if self.nguoi_phu_trach_id:
            domain.append(("nguoi_phu_trach_id", "=", self.nguoi_phu_trach_id.id))
        return domain

    @api.depends("tu_ngay", "den_ngay", "nguoi_phu_trach_id")
    def _compute_so_lieu(self):
        Decision = self.env["vb.quyet.dinh"]
        Version = self.env["vb.den.version"]
        for record in self:
            record.so_cho_chuyen = Decision.search_count(record._domain_quyet_dinh("cho_chuyen"))
            record.so_da_giao = Decision.search_count(record._domain_quyet_dinh("da_giao"))
            version_domain = [("state", "=", "tra_lai")]
            if record.nguoi_phu_trach_id:
                version_domain.append(("nguoi_phu_trach_id", "=", record.nguoi_phu_trach_id.id))
            record.so_tra_lai = Version.search_count(version_domain)
            total = record.so_cho_chuyen + record.so_da_giao
            record.thong_diep = (
                "Chưa đủ dữ liệu" if total == 0 else f"Có {total} quyết định trong kỳ lọc."
            )

    def action_mo_cho_chuyen(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Quyết định chờ chuyển",
            "res_model": "vb.quyet.dinh",
            "view_mode": "list,form,pivot,graph",
            "domain": self._domain_quyet_dinh("cho_chuyen"),
            "target": "current",
        }

    def action_mo_da_giao(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Quyết định đã giao",
            "res_model": "vb.quyet.dinh",
            "view_mode": "list,form,pivot,graph",
            "domain": self._domain_quyet_dinh("da_giao"),
            "target": "current",
        }

    def action_mo_tra_lai(self):
        self.ensure_one()
        domain = [("state", "=", "tra_lai")]
        if self.nguoi_phu_trach_id:
            domain.append(("nguoi_phu_trach_id", "=", self.nguoi_phu_trach_id.id))
        return {
            "type": "ir.actions.act_window",
            "name": "Phiên bản bị trả lại",
            "res_model": "vb.den.version",
            "view_mode": "list,form",
            "domain": domain,
            "target": "current",
        }
