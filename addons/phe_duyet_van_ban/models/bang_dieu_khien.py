from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models


class BangDieuKhien(models.AbstractModel):
    _name = "phe_duyet.bang_dieu_khien"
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
        Decision = self.env["phe_duyet.quyet_dinh"]
        Version = self.env["phe_duyet.phien_ban"]
        theo_nguoi = [("nguoi_nhan_id", "=", nguoi_phu_trach_id)] if nguoi_phu_trach_id else []
        # Hồ sơ chưa duyệt chưa có người nhận: lọc theo đơn vị mà người đó làm trưởng.
        # Chỉ tra nội bộ danh sách ID đơn vị; không cấp quyền đọc hồ sơ nhân sự
        # cho người duyệt. Truy vấn Version/Decision bên dưới vẫn giữ ACL người dùng.
        theo_truong = []
        if nguoi_phu_trach_id:
            don_vi_ids = self.env["don_vi"].sudo().search([
                ("truong_don_vi_id.user_id", "=", nguoi_phu_trach_id),
            ]).ids
            theo_truong = [("don_vi_id", "in", don_vi_ids)]
        ky_duyet = self._domain_ky("ngay_duyet", tu_ngay, den_ngay) + theo_nguoi
        domains = {
            # Chờ duyệt là tồn đọng hiện tại nên không lọc theo kỳ.
            "cho_duyet": [("trang_thai", "=", "cho_duyet")] + theo_truong,
            "cho_chuyen": [("trang_thai", "=", "cho_chuyen")] + ky_duyet,
            "da_giao": [("trang_thai", "=", "da_giao")] + ky_duyet,
            "tra_lai": [("trang_thai", "=", "tra_lai")]
            + self._domain_ky("ngay_tra", tu_ngay, den_ngay) + theo_truong,
        }
        decisions = Decision.search(ky_duyet)
        qua_han = decisions.filtered("qua_han")
        domains["qua_han"] = [("id", "in", qua_han.ids)]
        counts = {
            key: (Version if key in ("cho_duyet", "tra_lai") else Decision).search_count(domain)
            for key, domain in domains.items()
        }

        domains["ho_so"] = self._domain_ky("create_date", tu_ngay, den_ngay) + theo_truong
        counts["ho_so"] = Version.search_count(domains["ho_so"])

        don_vi = {}
        for decision in decisions:
            key = decision.don_vi_id.id
            row = don_vi.setdefault(
                key, {"id": key, "ten": decision.don_vi_id.sudo().ten_don_vi, "so": 0}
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
                    "ma": d.ma_qd,
                    "viec": d.cong_viec,
                    "don_vi": d.don_vi_id.sudo().ten_don_vi,
                    "han": d.han_hien_thi,
                    "state": d.trang_thai,
                    "qua_han": d.qua_han,
                }
                for d in decisions[:6]
            ],
            "nguoi": [
                {"id": user.id, "ten": user.name}
                for user in Decision.search([]).sudo().mapped("nguoi_nhan_id")
            ],
        }

    @staticmethod
    def _domain_json(domain):
        return [
            [name, op, fields.Datetime.to_string(value) if isinstance(value, datetime) else value]
            for name, op, value in domain
        ]
