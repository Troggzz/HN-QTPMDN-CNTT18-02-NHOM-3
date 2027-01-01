"""Trả lại, phê duyệt, chuyển việc và chống tạo trùng."""
import re

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

from .chung import (
    GROUP_NGUOI_DUYET, GROUP_VAN_THU, bat_buoc_nhom, la_quan_tri, ma_viec_tu_ma_qd,
    mo_ban_ghi, thong_bao,
)


class PhienBanPheDuyet(models.Model):
    _inherit = "phe_duyet.phien_ban"

    trang_thai_chuyen = fields.Selection(
        [("chua_co", "Chưa có quyết định"), ("cho_chuyen", "Chờ chuyển"), ("da_giao", "Đã giao")],
        string="Chuyển việc", compute="_compute_trang_thai_chuyen", store=True,
    )
    ma_qd = fields.Char(string="Mã QĐ đã gửi", related="quyet_dinh_ids.ma_qd", store=True)
    task_id = fields.Many2one("project.task", string="Nhiệm vụ", related="quyet_dinh_ids.task_id")
    ma_viec = fields.Char(string="Mã công việc", related="quyet_dinh_ids.ma_viec", store=True)

    @api.depends("quyet_dinh_ids.trang_thai")
    def _compute_trang_thai_chuyen(self):
        for record in self:
            record.trang_thai_chuyen = record.quyet_dinh_ids[:1].trang_thai or "chua_co"

    def action_tra_lai(self):
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_NGUOI_DUYET, "Chỉ người duyệt được trả lại.")
        if self.trang_thai != "cho_duyet":
            raise UserError("Chỉ trả lại hồ sơ đang chờ duyệt.")
        if not (self.ly_do_tra or "").strip():
            raise UserError("Phải nhập lý do trả lại.")
        self._ghi_he_thong(
            {"trang_thai": "tra_lai", "nguoi_tra_id": self.env.uid,
             "ngay_tra": fields.Datetime.now()},
            "Trả lại",
        )
        return thong_bao("Đã trả lại", "Chưa tạo nhiệm vụ. Văn thư nộp bản bổ sung để trình lại.")

    def action_duyet(self, ma_qd=None):
        """Duyệt đúng phiên bản này. Truyền mã (test/RPC) thì trả về dict kết quả."""
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_NGUOI_DUYET, "Chỉ người duyệt được phê duyệt.")
        if not la_quan_tri(self.env) and self.env.user.has_group(GROUP_VAN_THU):
            raise AccessError("Người lập/văn thư không được tự duyệt, kể cả khi được gắn cả hai vai trò.")
        tra_dict = ma_qd is not None
        ma = (ma_qd or self.ma_qd_du_kien or "").strip().upper()
        ma = ma or f"QD-{self.van_ban_id.id}-V{self.so_ban}"
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{1,63}", ma):
            raise UserError("Mã quyết định chỉ gồm chữ không dấu, số, '-' hoặc '_'.")

        # Hai phiên cùng duyệt: phiên sau chờ ở khóa dòng, gặp lỗi tuần tự hóa,
        # Odoo tự chạy lại và khi đó thấy quyết định của phiên trước.
        self.env.cr.execute(
            "SELECT id FROM phe_duyet_phien_ban WHERE id = %s FOR UPDATE", (self.id,))

        Decision = self.env["phe_duyet.quyet_dinh"].sudo()
        cu = Decision.search([("ma_qd", "=", ma)], limit=1)
        if cu:
            if cu.phien_ban_id.id != self.id:
                raise UserError(f"Mã {ma} thuộc phiên bản khác; không áp quyết định cũ sang bản này.")
            return cu._chuyen_va_tra_ket_qua(tra_dict)
        cu = Decision.search([("phien_ban_id", "=", self.id)], limit=1)
        if cu:
            raise UserError(f"Phiên bản này đã có quyết định {cu.ma_qd}; hãy gửi lại đúng mã đó.")
        if self.trang_thai != "cho_duyet":
            raise UserError("Chỉ duyệt hồ sơ đang chờ duyệt.")
        if self.so_ban < max(self.van_ban_id.sudo().phien_ban_ids.mapped("so_ban")):
            raise UserError("Đã có bản bổ sung mới hơn; hãy duyệt bản mới nhất.")

        if not (self.cong_viec or "").strip():
            raise UserError("Chưa xác nhận công việc.")
        don_vi = self.don_vi_id.sudo()
        if not don_vi:
            raise UserError("Chưa chọn đơn vị nhận.")
        if not don_vi.truong_don_vi_id:
            raise UserError(f"Đơn vị {don_vi.ten_don_vi} chưa có trưởng đơn vị; cần bổ sung.")
        nguoi_nhan = don_vi.truong_don_vi_id.user_id
        if not nguoi_nhan:
            raise UserError("Trưởng đơn vị chưa gắn tài khoản đăng nhập; cần bổ sung.")

        if not nguoi_nhan.active or nguoi_nhan.share:
            raise UserError("Tài khoản trưởng đơn vị bị khóa hoặc không phải người dùng nội bộ; cần bổ sung.")
        now = fields.Datetime.now()
        decision = Decision.create({
            "ma_qd": ma,
            "phien_ban_id": self.id,
            "cong_viec": self.cong_viec,
            "don_vi_id": don_vi.id,
            "han": self.han,
            "cau_nguon": self.ai_cau_nguon,
            "nguoi_nhan_id": nguoi_nhan.id,
            "nguoi_duyet_id": self.env.uid,
            "ngay_duyet": now,
        })
        self._ghi_he_thong(
            {"trang_thai": "da_duyet", "nguoi_duyet_id": self.env.uid, "ngay_duyet": now},
            f"Phê duyệt ({ma})",
        )
        self._ghi_quyet_dinh_cuoi_vao_nhat_ky_ai()
        return decision._chuyen_va_tra_ket_qua(tra_dict)

    def _quyet_dinh_cua_ma(self, ma_qd):
        self.ensure_one()
        ma = (ma_qd or self.ma_tra_cuu or self.ma_qd or "").strip().upper()
        if not ma:
            raise UserError("Hãy nhập mã quyết định, ví dụ QD17A.")
        decision = self.env["phe_duyet.quyet_dinh"].sudo().search([("ma_qd", "=", ma)], limit=1)
        if not decision:
            raise UserError(f"Không tìm thấy quyết định {ma}.")
        return decision

    def action_gui_lai(self, ma_qd=None):
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_NGUOI_DUYET, "Chỉ người duyệt được gửi lại quyết định.")
        decision = self._quyet_dinh_cua_ma(ma_qd)
        if decision.phien_ban_id.id != self.id:
            raise UserError("Quyết định này thuộc phiên bản khác; bị chặn áp dụng.")
        return decision._chuyen_va_tra_ket_qua(ma_qd is not None)

    def action_tra_cuu_ma(self, ma_qd=None):
        self.ensure_one()
        decision = self._quyet_dinh_cua_ma(ma_qd)
        if not (la_quan_tri(self.env) or self.env.user.has_group(GROUP_VAN_THU)
                or self.env.user.has_group(GROUP_NGUOI_DUYET)
                or decision.nguoi_nhan_id.id == self.env.uid):
            raise AccessError("Tài khoản này không được tra quyết định đó.")
        if ma_qd is not None:
            return decision._ket_qua()
        return mo_ban_ghi("phe_duyet.quyet_dinh", decision.id, f"Quyết định {decision.ma_qd}")


class QuyetDinh(models.Model):
    _name = "phe_duyet.quyet_dinh"
    _description = "Quyết định phê duyệt và chuyển việc"
    _order = "id desc"
    _rec_name = "ma_qd"

    ma_qd = fields.Char(string="Mã quyết định", required=True, readonly=True)
    phien_ban_id = fields.Many2one("phe_duyet.phien_ban", string="Công văn đã duyệt",
                                   required=True, readonly=True, ondelete="restrict")
    cong_viec = fields.Char(string="Công việc", readonly=True)
    don_vi_id = fields.Many2one("don_vi", string="Đơn vị nhận", readonly=True)
    nguoi_nhan_id = fields.Many2one("res.users", string="Người nhận", readonly=True, index=True)
    han = fields.Date(string="Hạn hoàn thành", readonly=True)
    han_hien_thi = fields.Char(string="Hạn", compute="_compute_han_hien_thi")
    cau_nguon = fields.Text(string="Câu nguồn", readonly=True)
    nguoi_duyet_id = fields.Many2one("res.users", string="Người duyệt", readonly=True)
    ngay_duyet = fields.Datetime(string="Thời điểm duyệt", readonly=True, index=True)
    trang_thai = fields.Selection(
        [("cho_chuyen", "Chờ chuyển"), ("da_giao", "Đã giao")],
        string="Trạng thái", default="cho_chuyen", required=True, readonly=True, index=True,
    )
    task_id = fields.Many2one("project.task", string="Nhiệm vụ", readonly=True)
    ma_viec = fields.Char(string="Mã công việc", readonly=True)
    ngay_giao = fields.Datetime(string="Thời điểm giao", readonly=True)
    loi_chuyen = fields.Text(string="Lỗi chuyển việc gần nhất", readonly=True)
    qua_han = fields.Boolean(string="Quá hạn", compute="_compute_qua_han")
    so_hieu_van_ban = fields.Char(related="phien_ban_id.so_hieu_van_ban", store=True)
    so_ban = fields.Integer(related="phien_ban_id.so_ban", store=True)

    _ma_qd_duy_nhat = models.Constraint("UNIQUE(ma_qd)", "Mã quyết định đã tồn tại.")
    _mot_qd_moi_ban = models.Constraint(
        "UNIQUE(phien_ban_id)", "Mỗi phiên bản chỉ có một quyết định.")
    _ma_viec_duy_nhat = models.Constraint("UNIQUE(ma_viec)", "Mã công việc đã tồn tại.")

    @api.depends("han")
    def _compute_han_hien_thi(self):
        for record in self:
            record.han_hien_thi = record.han.strftime("%d/%m/%Y") if record.han else "chưa có hạn"

    @api.depends("han", "task_id.state")
    def _compute_qua_han(self):
        today = fields.Date.context_today(self)
        for record in self:
            xong = record.sudo().task_id.state in ("1_done", "1_canceled")
            record.qua_han = bool(record.han and record.han < today and not xong)

    @api.model_create_multi
    def create(self, vals_list):
        if not la_quan_tri(self.env):
            raise AccessError("Quyết định chỉ được tạo bằng nút Duyệt.")
        return super().create(vals_list)

    def write(self, vals):
        if not la_quan_tri(self.env):
            raise AccessError("Không sửa trực tiếp quyết định; hãy dùng nút chuyển lại.")
        return super().write(vals)

    def _ket_qua(self):
        self.ensure_one()
        return {
            "ma_qd": self.ma_qd,
            "trang_thai": self.trang_thai,
            "task_id": self.task_id.id,
            "ma_viec": self.ma_viec or False,
            "phien_ban_id": self.phien_ban_id.id,
            "nguoi_nhan_id": self.nguoi_nhan_id.id,
            "han": self.han.isoformat() if self.han else False,
        }

    def _tao_nhiem_vu(self):
        self.ensure_one()
        if self.phien_ban_id.trang_thai != "da_duyet":
            raise UserError("Phiên bản chưa được duyệt; không tạo nhiệm vụ.")
        Task = self.env["project.task"].sudo()
        task = Task.search([("quyet_dinh_id", "=", self.id)], limit=1)
        if task:
            return task
        project = self.env.ref("phe_duyet_van_ban.du_an_van_ban_den").sudo()
        version = self.phien_ban_id
        return Task.create({
            "name": self.cong_viec,
            "project_id": project.id,
            "user_ids": [(6, 0, [self.nguoi_nhan_id.id])],
            "date_deadline": self.han or False,
            "description": (
                f"Công văn {version.so_hieu_van_ban} - {version.noi_gui_den}, bản {version.so_ban}. "
                f"Quyết định {self.ma_qd}. Hạn: {self.han_hien_thi}."
            ),
            "quyet_dinh_id": self.id,
            "ma_viec": ma_viec_tu_ma_qd(self.ma_qd),
        })

    def _chuyen_va_tra_ket_qua(self, tra_dict=False):
        """Chuyển quyết định thành nhiệm vụ. Gọi lại bao nhiêu lần cũng chỉ có một nhiệm vụ."""
        self.ensure_one()
        decision = self.sudo()
        self.env.cr.execute(
            "SELECT id FROM phe_duyet_quyet_dinh WHERE id = %s FOR UPDATE", (self.id,))
        decision.invalidate_recordset(["task_id", "ma_viec", "trang_thai"])
        params = self.env["ir.config_parameter"].sudo()
        moi_tao = False
        if not decision.task_id:
            mo_phong_loi = params.get_bool("phe_duyet.mo_phong_loi_tao_viec")
            if mo_phong_loi:
                params.set_bool("phe_duyet.mo_phong_loi_tao_viec", False)
            try:
                with self.env.cr.savepoint():
                    if mo_phong_loi:
                        raise RuntimeError("Mô phỏng lỗi trước khi ghi nhiệm vụ.")
                    task = decision._tao_nhiem_vu()
                    decision.write({
                        "task_id": task.id, "ma_viec": task.ma_viec, "trang_thai": "da_giao",
                        "ngay_giao": fields.Datetime.now(), "loi_chuyen": False,
                    })
                    decision.phien_ban_id._ghi_lich_su(
                        "Tạo nhiệm vụ", {}, {"ma_qd": decision.ma_qd, "ma_viec": task.ma_viec})
                moi_tao = True
            except Exception as error:
                # Quyết định vẫn "chờ chuyển" để bấm chuyển lại.
                decision.write({"loi_chuyen": str(error)})
                decision.phien_ban_id._ghi_lich_su(
                    "Lỗi tạo nhiệm vụ", {}, {"loi": str(error)}, decision.ma_qd)
                if tra_dict:
                    return dict(decision._ket_qua(), loi=str(error))
                return thong_bao(
                    "Đã duyệt nhưng chưa giao được việc",
                    f"Quyết định {decision.ma_qd} đang chờ chuyển. {error}", "warning", True)

        if moi_tao and params.get_bool("phe_duyet.mo_phong_mat_phan_hoi"):
            params.set_bool("phe_duyet.mo_phong_mat_phan_hoi", False)
            if tra_dict:
                return {"ma_qd": decision.ma_qd, "trang_thai": "mat_phan_hoi",
                        "task_id": False, "ma_viec": False}
            return thong_bao(
                "Mất phản hồi (mô phỏng)",
                f"Hãy tra theo mã {decision.ma_qd} trước khi gửi lại.", "warning", True)
        if tra_dict:
            return decision._ket_qua()
        return mo_ban_ghi("phe_duyet.quyet_dinh", self.id, f"Quyết định {decision.ma_qd}")

    def action_chuyen_lai(self):
        self.ensure_one()
        bat_buoc_nhom(self.env, GROUP_NGUOI_DUYET, "Chỉ người duyệt được chuyển lại.")
        return self._chuyen_va_tra_ket_qua(False)

    def action_mo_phien_ban(self):
        self.ensure_one()
        return mo_ban_ghi("phe_duyet.phien_ban", self.phien_ban_id.id, self.phien_ban_id.name)

    def action_mo_nhiem_vu(self):
        self.ensure_one()
        if not self.task_id:
            raise UserError("Quyết định đang chờ chuyển, chưa có nhiệm vụ.")
        return mo_ban_ghi("project.task", self.task_id.id, self.ma_viec)
