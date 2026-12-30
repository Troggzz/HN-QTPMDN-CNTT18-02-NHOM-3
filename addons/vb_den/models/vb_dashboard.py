from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models


class VbDashboard(models.TransientModel):
    _name = "vb.dashboard"
    _description = "Bảng điều khiển văn bản đến"

    def _moc_utc(self, ngay):
        """00:00 của ngày theo múi giờ người dùng, đổi sang UTC để lọc Datetime."""
        tz = pytz.timezone(self.env.user.tz or "Asia/Ho_Chi_Minh")
        local = tz.localize(datetime.combine(fields.Date.to_date(ngay), time.min))
        return local.astimezone(pytz.utc).replace(tzinfo=None)

    def _domain_ky(self, field_name, tu_ngay, den_ngay):
        domain = []
        if tu_ngay:
            domain.append((field_name, ">=", self._moc_utc(tu_ngay)))
        if den_ngay:
            # Lấy trọn ngày kết thúc.
            ngay_sau = fields.Date.to_date(den_ngay) + timedelta(days=1)
            domain.append((field_name, "<", self._moc_utc(ngay_sau)))
        return domain

    @api.model
    def lay_du_lieu(self, tu_ngay=False, den_ngay=False, nguoi_phu_trach_id=False):
        """Số liệu cho bảng điều khiển. Quyền đọc và record rule của người dùng vẫn áp dụng."""
        Decision = self.env["vb.quyet.dinh"]
        Version = self.env["vb.den.version"]
        theo_nguoi = [("nguoi_phu_trach_id", "=", nguoi_phu_trach_id)] if nguoi_phu_trach_id else []
        ky_duyet = self._domain_ky("ngay_duyet", tu_ngay, den_ngay) + theo_nguoi
        domains = {
            # Chờ duyệt là tồn đọng hiện tại nên không lọc theo kỳ.
            "cho_duyet": [("state", "=", "cho_duyet")] + theo_nguoi,
            "cho_chuyen": [("state", "=", "cho_chuyen")] + ky_duyet,
            "da_giao": [("state", "=", "da_giao")] + ky_duyet,
            "tra_lai": [("state", "=", "tra_lai")]
            + self._domain_ky("ngay_tra", tu_ngay, den_ngay) + theo_nguoi,
        }
        decisions = Decision.search(ky_duyet)
        qua_han = decisions.filtered("qua_han")
        domains["qua_han"] = [("id", "in", qua_han.ids)]
        counts = {
            key: (Version if key in ("cho_duyet", "tra_lai") else Decision).search_count(domain)
            for key, domain in domains.items()
        }

        don_vi = {}
        for decision in decisions:
            key = decision.don_vi_id.id
            row = don_vi.setdefault(
                key, {"id": key, "ten": decision.don_vi_id.sudo().name, "so": 0}
            )
            row["so"] += 1

        return {
            "so_lieu": counts,
            "domains": {key: self._domain_json(value) for key, value in domains.items()},
            "tong": len(decisions),
            "don_vi": sorted(don_vi.values(), key=lambda row: -row["so"])[:8],
            "gan_day": [
                {
                    "id": d.id,
                    "ma": d.ma,
                    "viec": d.viec_snapshot,
                    "don_vi": d.don_vi_id.sudo().name,
                    "han": d.han_hien_thi,
                    "state": d.state,
                    "qua_han": d.qua_han,
                }
                for d in decisions[:6]
            ],
            "nguoi": [
                {"id": user.id, "ten": user.name}
                for user in Decision.search([]).sudo().mapped("nguoi_phu_trach_id")
            ],
        }

    @staticmethod
    def _domain_json(domain):
        return [
            [name, op, fields.Datetime.to_string(value) if isinstance(value, datetime) else value]
            for name, op, value in domain
        ]
