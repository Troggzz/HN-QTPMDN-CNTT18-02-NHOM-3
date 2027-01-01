"""Trang chủ theo vai trò. Mọi số liệu đọc bằng quyền của người đang đăng nhập."""
from odoo import api, fields, models

from .chung import GROUP_NGUOI_DUYET, GROUP_NHAN_SU, GROUP_TRUONG, GROUP_VAN_THU

XONG = ["1_done", "1_canceled"]


class TrangChu(models.AbstractModel):
    _name = "phe_duyet.trang_chu"
    _description = "Trang chủ theo vai trò"

    @api.model
    def lay_du_lieu(self):
        user = self.env.user
        vai_tro = [
            getattr(self, method)() for group, method in (
                (GROUP_VAN_THU, "_van_thu"), (GROUP_NGUOI_DUYET, "_nguoi_duyet"),
                (GROUP_TRUONG, "_truong_don_vi"), (GROUP_NHAN_SU, "_nhan_su"),
            ) if user.has_group(group)
        ]
        return {"ten": user.name, "vai_tro": vai_tro}

    def _the(self, ten, model, domain, icon, mau):
        return {"ten": ten, "model": model, "domain": domain, "icon": icon, "mau": mau,
                "so": self.env[model].search_count(domain)}

    def _viec(self, record, tieu_de, phu, nhan, mau):
        return {"model": record._name, "id": record.id, "tieu_de": tieu_de,
                "phu": phu, "nhan": nhan, "mau": mau}

    def _ho_so(self, record, nhan, mau):
        phu = "%s · bản %s · %s" % (record.so_hieu_van_ban, record.so_ban, record.noi_gui_den or "")
        return self._viec(record, record.cong_viec or record.name, phu, nhan, mau)

    def _van_thu(self):
        model = "phe_duyet.phien_ban"
        nhap = [("trang_thai", "=", "nhap")]
        tra = [("trang_thai", "=", "tra_lai")]
        viec = [self._ho_so(r, "Nháp, chưa trình", "slate") for r in self.env[model].search(nhap, limit=5)]
        # Chỉ nhắc hồ sơ bị trả mà chưa có bản bổ sung.
        for ban in self.env[model].search(tra):
            if ban.so_ban == max(ban.van_ban_id.phien_ban_ids.mapped("so_ban")):
                viec.append(self._ho_so(ban, "Bị trả, cần bổ sung", "red"))
        return {
            "ma": "van_thu", "ten": "Văn thư", "icon": "description",
            "mo_ta": "Đăng ký công văn, đính kèm tệp gốc và trình duyệt.",
            "buoc": ["Đăng ký công văn", "Nộp phiên bản", "Trình duyệt"],
            "nut": {"ten": "Đăng ký công văn mới", "model": "van_ban_den"},
            "the": [
                self._the("Công văn trong sổ", "van_ban_den", [], "description", "blue"),
                self._the("Bản nháp", model, nhap, "edit", "slate"),
                self._the("Đang chờ duyệt", model, [("trang_thai", "=", "cho_duyet")], "hourglass_empty", "amber"),
                self._the("Bị trả lại", model, tra, "undo", "red"),
            ],
            "viec": viec[:6],
        }

    def _nguoi_duyet(self):
        ban, qd = "phe_duyet.phien_ban", "phe_duyet.quyet_dinh"
        cho = [("trang_thai", "=", "cho_duyet")]
        chuyen = [("trang_thai", "=", "cho_chuyen")]
        qua_han = self.env[qd].search([]).filtered("qua_han")
        viec = [self._ho_so(r, "Chờ duyệt", "blue") for r in self.env[ban].search(cho, limit=5)]
        viec += [
            self._viec(r, r.cong_viec, "%s · %s" % (r.ma_qd, r.so_hieu_van_ban), "Chờ chuyển", "amber")
            for r in self.env[qd].search(chuyen, limit=3)
        ]
        return {
            "ma": "nguoi_duyet", "ten": "Người duyệt", "icon": "check",
            "mo_ta": "Đối chiếu căn cứ, chọn đơn vị nhận rồi duyệt hoặc trả lại.",
            "buoc": ["Xem công văn", "Kiểm tra gợi ý AI", "Duyệt hoặc trả lại"],
            "nut": False,
            "the": [
                self._the("Chờ duyệt", ban, cho, "hourglass_empty", "blue"),
                self._the("Chờ chuyển", qd, chuyen, "sync_alt", "amber"),
                self._the("Đã giao", qd, [("trang_thai", "=", "da_giao")], "check", "green"),
                self._the("Quá hạn", qd, [("id", "in", qua_han.ids)], "warning", "red"),
            ],
            "viec": viec,
        }

    def _truong_don_vi(self):
        model = "project.task"
        cua_toi = [("quyet_dinh_id", "!=", False), ("user_ids", "in", self.env.uid)]
        mo = cua_toi + [("state", "not in", XONG)]
        hom_nay = fields.Date.to_string(fields.Date.context_today(self))
        viec = []
        for task in self.env[model].search(mo, order="date_deadline, id", limit=6):
            han = task.date_deadline and fields.Datetime.context_timestamp(self, task.date_deadline).date()
            tre = han and han < fields.Date.context_today(self)
            viec.append(self._viec(
                task, task.name, "%s · hạn %s" % (task.ma_viec, han.strftime("%d/%m/%Y") if han else "chưa có"),
                "Quá hạn" if tre else "Đang làm", "red" if tre else "blue"))
        return {
            "ma": "truong_don_vi", "ten": "Trưởng đơn vị", "icon": "sync_alt",
            "mo_ta": "Nhận nhiệm vụ đã duyệt và mở công văn nguồn.",
            "buoc": ["Nhận nhiệm vụ", "Mở công văn nguồn", "Hoàn thành đúng hạn"],
            "nut": False,
            "the": [
                self._the("Đang thực hiện", model, mo, "hourglass_empty", "blue"),
                self._the("Quá hạn", model, mo + [("date_deadline", "<", hom_nay)], "warning", "red"),
                self._the("Chưa có hạn", model, mo + [("date_deadline", "=", False)], "edit", "slate"),
                self._the("Đã xong", model, cua_toi + [("state", "=", "1_done")], "check", "green"),
            ],
            "viec": viec,
        }

    def _nhan_su(self):
        don_vi = self.env["don_vi"].search([])
        san_sang = don_vi.filtered(lambda d: d.tinh_trang_nhan == "san_sang")
        khuyet = don_vi - san_sang
        duyet = self.env["nhan_vien"].search([]).filtered("la_nguoi_duyet")
        chua_tk = [("user_id", "=", False)]
        nhan = dict(self.env["don_vi"]._fields["tinh_trang_nhan"]._description_selection(self.env))
        return {
            "ma": "nhan_su", "ten": "Quản lý nhân sự", "icon": "edit",
            "mo_ta": "Gắn người duyệt và trưởng đơn vị nhận việc.",
            "buoc": ["Gắn tài khoản", "Chọn trưởng đơn vị", "Chọn người duyệt"],
            "nut": False,
            "the": [
                self._the("Đơn vị nhận được việc", "don_vi", [("id", "in", san_sang.ids)], "check", "green"),
                self._the("Đơn vị khuyết người", "don_vi", [("id", "in", khuyet.ids)], "warning", "red"),
                self._the("Người duyệt", "nhan_vien", [("id", "in", duyet.ids)], "edit", "blue"),
                self._the("Nhân viên chưa có tài khoản", "nhan_vien", chua_tk, "hourglass_empty", "slate"),
            ],
            "viec": [self._viec(d, d.ten_don_vi, d.ma_don_vi, nhan[d.tinh_trang_nhan], "red") for d in khuyet[:6]],
        }
