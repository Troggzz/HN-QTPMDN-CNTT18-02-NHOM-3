import base64
import io
import json
import re
import unicodedata
import urllib.error
import urllib.request
from datetime import date, datetime

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


GROUP_VAN_THU = "vb_den.group_vb_van_thu"
GROUP_NGUOI_DUYET = "vb_den.group_vb_nguoi_duyet"
GROUP_TRUONG = "vb_den.group_vb_truong_don_vi"


def chuan_hoa_chuoi(value):
    """Chuẩn hóa để so trùng/so khớp: bỏ khoảng trắng thừa, không phân biệt hoa thường."""
    return re.sub(r"\s+", " ", (value or "").strip()).casefold()


def bo_dau(value):
    value = unicodedata.normalize("NFD", value or "")
    value = "".join(char for char in value if unicodedata.category(char) != "Mn")
    return value.replace("đ", "d").replace("Đ", "D")


def ma_cong_viec_tu_ma_quyet_dinh(ma_quyet_dinh):
    """QD17A -> CV17A; mã khác -> CV-<mã>. Hàm này chỉ tạo mã hiển thị duy nhất."""
    ma = (ma_quyet_dinh or "").strip().upper()
    if ma.startswith("QD") and len(ma) > 2:
        return "CV" + ma[2:]
    return "CV-" + ma


def thong_bao(title, message, kind="success", sticky=False):
    return {
        "type": "ir.actions.client",
        "tag": "display_notification",
        "params": {
            "title": title,
            "message": message,
            "type": kind,
            "sticky": sticky,
            "next": {"type": "ir.actions.act_window_close"},
        },
    }


def mo_ban_ghi(model, record_id, name):
    return {
        "type": "ir.actions.act_window",
        "name": name,
        "res_model": model,
        "res_id": record_id,
        "view_mode": "form",
        "target": "current",
    }


class VbDen(models.Model):
    _name = "vb.den"
    _description = "Sổ văn bản đến"
    _order = "ngay_nhan desc, id desc"

    name = fields.Char(string="Tên hiển thị", compute="_compute_name", store=True)
    so_hieu = fields.Char(string="Số văn bản", required=True, index=True)
    co_quan = fields.Char(string="Cơ quan gửi", required=True, index=True)
    nam = fields.Integer(string="Năm", required=True, default=lambda self: date.today().year)
    ngay_ky = fields.Date(string="Ngày ký")
    ngay_nhan = fields.Date(string="Ngày nhận", required=True, default=fields.Date.context_today)
    version_ids = fields.One2many("vb.den.version", "van_ban_id", string="Các phiên bản")

    so_hieu_chuan = fields.Char(compute="_compute_khoa_trung", store=True, index=True)
    co_quan_chuan = fields.Char(compute="_compute_khoa_trung", store=True, index=True)

    _trung_van_ban = models.Constraint(
        "UNIQUE(co_quan_chuan, so_hieu_chuan, nam)",
        "Văn bản đã tồn tại: trùng cơ quan gửi + số văn bản + năm.",
    )
    _nam_hop_le = models.Constraint(
        "CHECK(nam >= 1900 AND nam <= 2200)",
        "Năm văn bản không hợp lệ.",
    )

    @api.depends("so_hieu", "co_quan", "nam")
    def _compute_name(self):
        for record in self:
            record.name = f"{record.so_hieu or ''} - {record.co_quan or ''} ({record.nam or ''})"

    @api.depends("so_hieu", "co_quan")
    def _compute_khoa_trung(self):
        for record in self:
            record.so_hieu_chuan = chuan_hoa_chuoi(record.so_hieu)
            record.co_quan_chuan = chuan_hoa_chuoi(record.co_quan)

    def _la_quan_tri(self):
        return self.env.su or self.env.user.has_group("base.group_system")

    def _ghi_lich_su_so(self, action, old_values, new_values):
        self.ensure_one()
        self.env["vb.lich.su"].sudo().with_context(vb_internal=True).create(
            {
                "van_ban_id": self.id,
                "nguoi_id": self.env.user.id,
                "thoi_diem": fields.Datetime.now(),
                "hanh_dong": action,
                "gia_tri_cu": json.dumps(old_values or {}, ensure_ascii=False, default=str),
                "gia_tri_moi": json.dumps(new_values or {}, ensure_ascii=False, default=str),
            }
        )

    @api.model_create_multi
    def create(self, vals_list):
        if not self._la_quan_tri() and not self.env.user.has_group(GROUP_VAN_THU):
            raise AccessError("Chỉ văn thư mới được đăng ký văn bản đến.")
        records = super().create(vals_list)
        for record in records:
            record._ghi_lich_su_so(
                "Đăng ký văn bản",
                {},
                {
                    "so_hieu": record.so_hieu,
                    "co_quan": record.co_quan,
                    "nam": record.nam,
                    "ngay_ky": record.ngay_ky.isoformat() if record.ngay_ky else "",
                    "ngay_nhan": record.ngay_nhan.isoformat() if record.ngay_nhan else "",
                },
            )
        return records

    def write(self, vals):
        if not self._la_quan_tri() and not self.env.user.has_group(GROUP_VAN_THU):
            raise AccessError("Chỉ văn thư mới được sửa sổ văn bản.")
        identity_fields = {"so_hieu", "co_quan", "nam", "ngay_ky"}
        if identity_fields.intersection(vals) and not self._la_quan_tri():
            for record in self:
                if record.version_ids.filtered(lambda version: version.state != "nhap"):
                    raise UserError(
                        "Không sửa số/cơ quan/năm/ngày ký sau khi đã trình duyệt. "
                        "Hãy tạo phiên bản bổ sung nếu nội dung công văn thay đổi."
                    )
        tracked = {"so_hieu", "co_quan", "nam", "ngay_ky", "ngay_nhan"}
        old_values = {
            record.id: {field: str(record[field] or "") for field in tracked.intersection(vals)}
            for record in self
        }
        result = super().write(vals)
        for record in self:
            new_values = {
                field: str(record[field] or "") for field in tracked.intersection(vals)
            }
            if old_values.get(record.id) != new_values:
                record._ghi_lich_su_so("Cập nhật sổ văn bản", old_values.get(record.id, {}), new_values)
        return result

    def action_tao_phien_ban_moi(self):
        self.ensure_one()
        if not self._la_quan_tri() and not self.env.user.has_group(GROUP_VAN_THU):
            raise AccessError("Chỉ văn thư mới được tạo phiên bản bổ sung.")
        version = self.env["vb.den.version"].create({"van_ban_id": self.id})
        return mo_ban_ghi("vb.den.version", version.id, "Phiên bản bổ sung")


class VbDenVersion(models.Model):
    _name = "vb.den.version"
    _description = "Phiên bản văn bản đến"
    _order = "van_ban_id, so_ban"

    name = fields.Char(string="Tên hiển thị", compute="_compute_name", store=True)
    van_ban_id = fields.Many2one("vb.den", string="Văn bản", required=True, ondelete="restrict", index=True)
    so_ban = fields.Integer(string="Phiên bản số", required=True, readonly=True)
    tep = fields.Binary(string="Tệp gốc PDF", attachment=True)
    tep_ten = fields.Char(string="Tên tệp")
    noi_dung = fields.Text(string="Nội dung trích từ PDF")
    state = fields.Selection(
        [
            ("nhap", "Nháp"),
            ("cho_duyet", "Chờ duyệt"),
            ("da_duyet", "Đã duyệt"),
            ("tra_lai", "Bị trả lại"),
        ],
        string="Trạng thái",
        default="nhap",
        required=True,
        index=True,
    )
    ly_do_tra = fields.Text(string="Lý do trả lại")
    ly_do_cap_nhat = fields.Char(string="Lý do cập nhật")

    # Ba trường dưới đây là quyết định cuối của con người. Task chỉ lấy từ đây.
    viec = fields.Char(string="Việc đã xác nhận")
    don_vi_id = fields.Many2one("hr.department", string="Đơn vị nhận đã xác nhận", index=True)
    han = fields.Date(string="Hạn đã xác nhận")
    han_hien_thi = fields.Char(string="Hạn", compute="_compute_han_hien_thi")
    nguoi_phu_trach_id = fields.Many2one(
        "res.users",
        string="Trưởng đơn vị (tài khoản)",
        compute="_compute_nguoi_phu_trach",
        store=True,
    )

    nguoi_duyet_id = fields.Many2one("res.users", string="Người duyệt", readonly=True)
    ngay_duyet = fields.Datetime(string="Thời điểm duyệt", readonly=True)
    nguoi_tra_id = fields.Many2one("res.users", string="Người trả lại", readonly=True)
    ngay_tra = fields.Datetime(string="Thời điểm trả lại", readonly=True)
    nguoi_xac_nhan_cuoi_id = fields.Many2one("res.users", string="Người xác nhận cuối", readonly=True)
    ngay_xac_nhan_cuoi = fields.Datetime(string="Thời điểm xác nhận cuối", readonly=True)

    ma_quyet_dinh_du_kien = fields.Char(
        string="Mã quyết định dự kiến",
        help="Nhập trước khi duyệt, ví dụ QD17A. Để trống thì hệ thống tự sinh mã duy nhất.",
    )
    ma_quyet_dinh_da_gui = fields.Char(string="Mã quyết định đã gửi", readonly=True, index=True)
    ma_tra_cuu = fields.Char(string="Mã quyết định cần tra/áp dụng")
    task_id = fields.Many2one("project.task", string="Nhiệm vụ đã tạo", readonly=True)
    ma_cong_viec = fields.Char(string="Mã công việc", readonly=True, index=True)
    trang_thai_chuyen = fields.Selection(
        [("chua_co", "Chưa có quyết định"), ("cho_chuyen", "Chờ chuyển"), ("da_giao", "Đã giao")],
        string="Trạng thái chuyển việc",
        compute="_compute_trang_thai_chuyen",
        store=True,
    )

    # AI chỉ được ghi vào nhóm trường ai_*; không ghi thẳng vào viec/don_vi_id/han.
    ai_viec = fields.Char(string="AI: việc", readonly=True)
    ai_don_vi_id = fields.Many2one("hr.department", string="AI: đơn vị khớp trong Odoo", readonly=True)
    ai_don_vi_text = fields.Char(string="AI: đơn vị (nguyên văn)", readonly=True)
    ai_han = fields.Date(string="AI: hạn", readonly=True)
    ai_cau_nguon = fields.Text(string="AI: câu nguồn", readonly=True)
    ai_dau_vao = fields.Text(string="AI: đầu vào đã gửi", readonly=True)
    ai_ket_qua_goc = fields.Text(string="AI: kết quả gốc", readonly=True)
    ai_mo_hinh = fields.Char(string="AI: mô hình", readonly=True)
    ai_thoi_gian = fields.Datetime(string="AI: thời điểm chạy", readonly=True)
    ai_trang_thai = fields.Selection(
        [
            ("chua_chay", "Chưa chạy"),
            ("thanh_cong", "Chạy thành công, chờ xác nhận"),
            ("da_chap_nhan", "Đã chấp nhận"),
            ("bo_qua", "Đã bỏ qua"),
            ("loi", "Lỗi, nhập tay"),
        ],
        string="AI: trạng thái",
        default="chua_chay",
        readonly=True,
    )
    ai_nguoi_xac_nhan_id = fields.Many2one("res.users", string="AI: người xác nhận", readonly=True)
    ai_ngay_xac_nhan = fields.Datetime(string="AI: thời điểm xác nhận", readonly=True)

    so_hieu = fields.Char(related="van_ban_id.so_hieu", string="Số văn bản", store=True, readonly=True)
    co_quan = fields.Char(related="van_ban_id.co_quan", string="Cơ quan gửi", store=True, readonly=True)
    ngay_ky = fields.Date(related="van_ban_id.ngay_ky", string="Ngày ký", store=True, readonly=True)
    ngay_nhan = fields.Date(related="van_ban_id.ngay_nhan", string="Ngày nhận", store=True, readonly=True)
    quyet_dinh_ids = fields.One2many("vb.quyet.dinh", "version_id", string="Quyết định")
    lich_su_ids = fields.One2many("vb.lich.su", "version_id", string="Lịch sử")

    _trung_phien_ban = models.Constraint(
        "UNIQUE(van_ban_id, so_ban)",
        "Mỗi văn bản không được có hai phiên bản cùng số.",
    )

    @api.depends("so_hieu", "so_ban")
    def _compute_name(self):
        for record in self:
            record.name = f"{record.so_hieu or 'Văn bản'} - bản {record.so_ban or ''}"

    @api.depends("han")
    def _compute_han_hien_thi(self):
        for record in self:
            record.han_hien_thi = record.han.strftime("%d/%m/%Y") if record.han else "chưa có hạn"

    @api.depends("don_vi_id.manager_id.user_id")
    def _compute_nguoi_phu_trach(self):
        for record in self:
            record.nguoi_phu_trach_id = record.don_vi_id.manager_id.user_id

    @api.depends("quyet_dinh_ids.state")
    def _compute_trang_thai_chuyen(self):
        for record in self:
            decision = record.quyet_dinh_ids[:1]
            record.trang_thai_chuyen = decision.state if decision else "chua_co"

    def _la_quan_tri(self):
        return self.env.su or self.env.user.has_group("base.group_system")

    def _la_noi_bo(self):
        return bool(self.env.context.get("vb_internal")) or self._la_quan_tri()

    def _bat_buoc_nhom(self, group_xmlid, message):
        if not self._la_quan_tri() and not self.env.user.has_group(group_xmlid):
            raise AccessError(message)

    @api.model_create_multi
    def create(self, vals_list):
        if not self._la_noi_bo() and not self.env.user.has_group(GROUP_VAN_THU):
            raise AccessError("Chỉ văn thư mới được tạo phiên bản văn bản.")
        for vals in vals_list:
            if not self._la_noi_bo():
                forbidden = {
                    "state", "viec", "don_vi_id", "han", "nguoi_duyet_id", "ngay_duyet",
                    "ai_viec", "ai_don_vi_id", "ai_han", "task_id", "ma_cong_viec",
                }
                if forbidden.intersection(vals):
                    raise AccessError("Không được tự đặt trạng thái/kết quả duyệt/AI khi tạo phiên bản.")
                vals["state"] = "nhap"
            document_id = vals.get("van_ban_id")
            if not document_id:
                raise ValidationError("Phiên bản phải thuộc một văn bản.")
            # Khóa dòng văn bản để hai văn thư không cùng sinh một số bản.
            self.env.cr.execute("SELECT id FROM vb_den WHERE id = %s FOR UPDATE", (document_id,))
            self.env.cr.execute(
                "SELECT COALESCE(MAX(so_ban), 0) + 1 FROM vb_den_version WHERE van_ban_id = %s",
                (document_id,),
            )
            vals["so_ban"] = self.env.cr.fetchone()[0]
        records = super().create(vals_list)
        for record in records:
            record._ghi_lich_su("Tạo phiên bản", {}, {"so_ban": record.so_ban, "state": record.state})
        return records

    def _gia_tri_hien_thi(self, field_name):
        value = self[field_name]
        if field_name == "tep":
            return self.tep_ten or ("có tệp" if value else "")
        if hasattr(value, "display_name"):
            return value.display_name or ""
        if isinstance(value, (date, datetime)):
            return value.isoformat()
        value = value or ""
        if isinstance(value, str) and len(value) > 500:
            return value[:500] + f"... [tổng {len(value)} ký tự]"
        return value

    def write(self, vals):
        tracked = {
            "tep", "tep_ten", "noi_dung", "state", "ly_do_tra", "viec", "don_vi_id", "han",
            "ma_quyet_dinh_du_kien", "ai_viec", "ai_don_vi_id", "ai_han", "ai_trang_thai",
            "ma_quyet_dinh_da_gui", "task_id", "ma_cong_viec",
        }
        old_values = {
            record.id: {field: record._gia_tri_hien_thi(field) for field in tracked.intersection(vals)}
            for record in self
        }

        if not self._la_noi_bo():
            self._kiem_tra_quyen_sua(vals)

        result = super().write(vals)

        # Người duyệt sửa tay việc/đơn vị/hạn cũng là một lần xác nhận cuối.
        if (
            not self._la_noi_bo()
            and {"viec", "don_vi_id", "han"}.intersection(vals)
            and self.env.user.has_group(GROUP_NGUOI_DUYET)
        ):
            super(VbDenVersion, self.with_context(vb_internal=True)).write(
                {
                    "nguoi_xac_nhan_cuoi_id": self.env.user.id,
                    "ngay_xac_nhan_cuoi": fields.Datetime.now(),
                }
            )

        action = self.env.context.get("vb_audit_action") or "Cập nhật phiên bản"
        reason = self.env.context.get("vb_audit_reason") or vals.get("ly_do_cap_nhat") or vals.get("ly_do_tra") or ""
        for record in self:
            new_values = {
                field: record._gia_tri_hien_thi(field) for field in tracked.intersection(vals)
            }
            if old_values.get(record.id) != new_values:
                record._ghi_lich_su(action, old_values.get(record.id, {}), new_values, reason)
        return result

    def _kiem_tra_quyen_sua(self, vals):
        fields_to_write = set(vals)
        van_thu_fields = {"tep", "tep_ten", "noi_dung", "ly_do_cap_nhat", "ma_tra_cuu"}
        nguoi_duyet_fields = {
            "viec", "don_vi_id", "han", "ly_do_tra", "ly_do_cap_nhat",
            "ma_quyet_dinh_du_kien", "ma_tra_cuu",
        }
        if fields_to_write.issubset({"ma_tra_cuu"}):
            return
        for record in self:
            if record.state == "da_duyet":
                raise UserError("Phiên bản đã duyệt bị khóa; không sửa quyết định cũ.")
            if record.state == "tra_lai":
                raise UserError("Phiên bản bị trả lại bị khóa; hãy tạo phiên bản bổ sung mới.")
            if record.state == "nhap":
                if not self.env.user.has_group(GROUP_VAN_THU) or not fields_to_write.issubset(van_thu_fields):
                    raise AccessError("Ở trạng thái nháp, văn thư chỉ sửa tệp/nội dung.")
            elif record.state == "cho_duyet":
                if not self.env.user.has_group(GROUP_NGUOI_DUYET) or not fields_to_write.issubset(nguoi_duyet_fields):
                    raise AccessError("Ở trạng thái chờ duyệt, người duyệt chỉ sửa việc/đơn vị/hạn/lý do trả.")
            else:
                raise AccessError("Trạng thái hiện tại không cho sửa trực tiếp.")

    def _ghi_lich_su(self, action, old_values, new_values, reason=""):
        self.ensure_one()
        self.env["vb.lich.su"].sudo().with_context(vb_internal=True).create(
            {
                "van_ban_id": self.van_ban_id.id,
                "version_id": self.id,
                "nguoi_id": self.env.context.get("vb_actor_id") or self.env.user.id,
                "thoi_diem": fields.Datetime.now(),
                "hanh_dong": action,
                "ly_do": reason or "",
                "gia_tri_cu": json.dumps(old_values or {}, ensure_ascii=False, default=str),
                "gia_tri_moi": json.dumps(new_values or {}, ensure_ascii=False, default=str),
            }
        )

    def _ghi_noi_bo(self, vals, action, reason=""):
        return self.with_context(
            vb_internal=True,
            vb_audit_action=action,
            vb_audit_reason=reason,
            vb_actor_id=self.env.context.get("vb_actor_id") or self.env.user.id,
        ).write(vals)

    # ------------------------------------------------------------------
    # PDF và AI (phần C)
    # ------------------------------------------------------------------
    def _lay_bytes_tep(self):
        self.ensure_one()
        value = self.tep
        if not value:
            return b""
        # Odoo 20: Binary trả BinaryValue có .content là bytes.
        content = getattr(value, "content", None)
        if isinstance(content, bytes):
            return content
        if isinstance(value, bytes):
            # Tương thích dữ liệu cũ/API: bytes thường là base64.
            try:
                return base64.b64decode(value, validate=True)
            except Exception:
                return value
        if isinstance(value, str):
            return base64.b64decode(value)
        return b""

    def _trich_text_pdf(self):
        self.ensure_one()
        pdf_bytes = self._lay_bytes_tep()
        if not pdf_bytes:
            raise UserError("Chưa có tệp PDF để đọc.")
        if not pdf_bytes.startswith(b"%PDF"):
            raise UserError("Tệp gốc không phải PDF hợp lệ.")
        try:
            from pypdf import PdfReader
        except ImportError as error:
            raise UserError(
                "Máy chủ Odoo chưa cài pypdf. Cài bằng: python -m pip install pypdf"
            ) from error
        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        except Exception as error:
            raise UserError(f"Không đọc được PDF: {error}") from error
        if not text:
            raise UserError("PDF không có lớp chữ trích được; cần nhập nội dung tay hoặc OCR ở bước sau.")
        return text

    def action_doc_pdf(self):
        self.ensure_one()
        if self.state not in ("nhap", "cho_duyet"):
            raise UserError("Chỉ đọc PDF khi bản đang nháp hoặc chờ duyệt.")
        if self.state == "nhap":
            self._bat_buoc_nhom(GROUP_VAN_THU, "Chỉ văn thư được đọc PDF ở bản nháp.")
        else:
            self._bat_buoc_nhom(GROUP_NGUOI_DUYET, "Chỉ người duyệt được đọc lại PDF khi chờ duyệt.")
        text = self._trich_text_pdf()
        self._ghi_noi_bo({"noi_dung": text}, "Đọc PDF bằng pypdf")
        return thong_bao("Đọc PDF xong", f"Đã trích {len(text)} ký tự vào ô nội dung.")

    def _tham_so(self):
        return self.env["ir.config_parameter"].sudo()

    def _goi_ai_ollama(self, text, departments):
        params = self._tham_so()
        base_url = params.get_str("vb_den.ai_url", "http://127.0.0.1:11434").rstrip("/")
        model = params.get_str("vb_den.ai_model", "qwen2.5:3b-instruct")
        timeout = params.get_int("vb_den.ai_timeout", 60) or 60
        department_names = [department.name for department in departments]
        prompt = f"""
Bạn trích xuất nhiệm vụ từ một công văn tiếng Việt. Chỉ dùng thông tin trong công văn.
Trả về đúng một JSON object, không markdown, gồm:
{{"viec": "...", "don_vi": "...", "han": "YYYY-MM-DD hoặc null", "cau_nguon": "..."}}

Quy tắc bắt buộc:
- viec: cụm hành động + đối tượng, chép gần nguyên văn từ câu nguồn, ví dụ "nộp báo cáo".
- don_vi: đơn vị được giao việc; ưu tiên khớp một tên trong danh sách {department_names}.
- han: chỉ lấy ngày khi câu nguồn nói rõ hạn/chậm nhất/trước ngày/hoàn thành trước.
  Không lấy ngày ký, ngày họp, ngày ban hành, ngày diễn ra sự kiện làm hạn.
  Nếu công văn không nêu hạn rõ ràng thì han phải là null.
- Nếu ngày hạn chỉ có DD/MM, dùng năm của ngày ký {self.ngay_ky or 'không rõ'}; nếu không có ngày ký dùng năm {date.today().year}.
- cau_nguon: chép nguyên văn đúng một câu chứa việc, đơn vị và hạn (nếu có).
- Không tự bịa việc, đơn vị hoặc ngày.

Số văn bản: {self.so_hieu}
Ngày ký: {self.ngay_ky or 'không rõ'}
Ngày nhận: {self.ngay_nhan or 'không rõ'}
Nội dung công văn:
---
{text[:12000]}
---
""".strip()
        payload = {
            "model": model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": "Bạn là bộ trích xuất dữ liệu chính xác, chỉ trả JSON."},
                {"role": "user", "content": prompt},
            ],
        }
        request = urllib.request.Request(
            base_url + "/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw_response = response.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise UserError(
                f"Không gọi được Ollama tại {base_url} với mô hình {model}: {error}. "
                "Hãy kiểm tra Ollama đã chạy và đã tải mô hình, hoặc nhập tay."
            ) from error
        try:
            outer = json.loads(raw_response)
            content = outer["message"]["content"]
            result = json.loads(content)
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise UserError("AI trả về không đúng JSON; hãy chạy lại hoặc nhập tay.") from error
        return model, prompt, content, result

    def _kiem_tra_ket_qua_ai(self, text, result, departments):
        if not isinstance(result, dict):
            raise UserError("Kết quả AI không phải JSON object.")
        viec = str(result.get("viec") or "").strip()
        don_vi_text = str(result.get("don_vi") or "").strip()
        cau_nguon = str(result.get("cau_nguon") or "").strip()
        if not viec or not don_vi_text or not cau_nguon:
            raise UserError("AI thiếu viec/don_vi/cau_nguon; không ghi kết quả chưa đủ căn cứ.")
        if chuan_hoa_chuoi(cau_nguon) not in chuan_hoa_chuoi(text):
            raise UserError("Câu nguồn AI đưa ra không nằm trong công văn; từ chối kết quả để tránh bịa.")

        department = departments.filtered(
            lambda item: chuan_hoa_chuoi(item.name) == chuan_hoa_chuoi(don_vi_text)
        )[:1]
        if not department:
            department = departments.filtered(
                lambda item: chuan_hoa_chuoi(item.name) in chuan_hoa_chuoi(don_vi_text)
                or chuan_hoa_chuoi(don_vi_text) in chuan_hoa_chuoi(item.name)
            )[:1]

        han = False
        han_raw = result.get("han")
        if han_raw:
            han_text = str(han_raw).strip()
            parsed = None
            for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
                try:
                    parsed = datetime.strptime(han_text, fmt).date()
                    break
                except ValueError:
                    pass
            if not parsed:
                match = re.fullmatch(r"(\d{1,2})/(\d{1,2})", han_text)
                if match:
                    year = self.ngay_ky.year if self.ngay_ky else date.today().year
                    try:
                        parsed = date(year, int(match.group(2)), int(match.group(1)))
                    except ValueError:
                        parsed = None
            if not parsed:
                raise UserError("AI trả hạn không đúng định dạng ngày; từ chối ghi hạn.")
            # Hạn phải xuất hiện thật trong câu nguồn, tránh lấy ngày ký/ngày họp ở câu khác.
            day_month_patterns = [
                rf"\b{parsed.day:02d}/{parsed.month:02d}(?:/{parsed.year})?\b",
                rf"\b{parsed.day}/{parsed.month}(?:/{parsed.year})?\b",
                rf"ngày\s+{parsed.day}\s+tháng\s+{parsed.month}(?:\s+năm\s+{parsed.year})?",
            ]
            if not any(re.search(pattern, cau_nguon, flags=re.IGNORECASE) for pattern in day_month_patterns):
                raise UserError("Ngày hạn AI đưa ra không xuất hiện trong câu nguồn; từ chối ghi hạn.")
            han = parsed
        return viec, don_vi_text, department, han, cau_nguon

    def action_chay_ai(self):
        self.ensure_one()
        if self.state not in ("nhap", "cho_duyet"):
            raise UserError("Chỉ chạy AI khi bản đang nháp hoặc chờ duyệt.")
        if self.state == "nhap":
            self._bat_buoc_nhom(GROUP_VAN_THU, "Chỉ văn thư được chạy AI ở bản nháp.")
        else:
            self._bat_buoc_nhom(GROUP_NGUOI_DUYET, "Chỉ người duyệt được chạy lại AI khi chờ duyệt.")
        if not (self.noi_dung or "").strip() and self.tep:
            self._ghi_noi_bo({"noi_dung": self._trich_text_pdf()}, "Đọc PDF trước khi chạy AI")
        text = (self.noi_dung or "").strip()
        if not text:
            raise UserError("Chưa có nội dung công văn để AI đọc.")
        departments = self.env["hr.department"].sudo().search([])
        model_name = self._tham_so().get_str("vb_den.ai_model", "qwen2.5:3b-instruct")
        try:
            model_name, prompt, raw_result, result = self._goi_ai_ollama(text, departments)
            viec, don_vi_text, department, han, cau_nguon = self._kiem_tra_ket_qua_ai(
                text, result, departments
            )
        except Exception as error:
            # Ghi lỗi rồi trả thông báo, không raise để trạng thái lỗi không bị rollback.
            self._ghi_noi_bo(
                {
                    "ai_dau_vao": text,
                    "ai_ket_qua_goc": f"LỖI: {error}",
                    "ai_mo_hinh": model_name,
                    "ai_thoi_gian": fields.Datetime.now(),
                    "ai_trang_thai": "loi",
                    "ai_nguoi_xac_nhan_id": False,
                    "ai_ngay_xac_nhan": False,
                },
                "AI chạy lỗi",
                str(error),
            )
            return thong_bao(
                "AI lỗi, chuyển nhập tay",
                str(error),
                kind="warning",
                sticky=True,
            )
        self._ghi_noi_bo(
            {
                "ai_viec": viec,
                "ai_don_vi_text": don_vi_text,
                "ai_don_vi_id": department.id if department else False,
                "ai_han": han,
                "ai_cau_nguon": cau_nguon,
                "ai_dau_vao": prompt,
                "ai_ket_qua_goc": raw_result,
                "ai_mo_hinh": model_name,
                "ai_thoi_gian": fields.Datetime.now(),
                "ai_trang_thai": "thanh_cong",
                "ai_nguoi_xac_nhan_id": False,
                "ai_ngay_xac_nhan": False,
            },
            "AI trích xuất",
        )
        message = "AI đã trích xong. Người duyệt kiểm tra câu nguồn rồi chấp nhận hoặc sửa."
        if not department:
            message += f" Đơn vị '{don_vi_text}' chưa khớp phòng nào trong Odoo."
        if not han:
            message += " Hạn: chưa có hạn."
        return thong_bao("AI trích xong", message)

    def action_chap_nhan_ai(self):
        self.ensure_one()
        self._bat_buoc_nhom(GROUP_NGUOI_DUYET, "Chỉ người duyệt được chấp nhận kết quả AI.")
        if self.state != "cho_duyet":
            raise UserError("Chỉ chấp nhận AI khi phiên bản đang chờ duyệt.")
        if self.ai_trang_thai != "thanh_cong" or not self.ai_viec:
            raise UserError("Chưa có kết quả AI hợp lệ để chấp nhận.")
        if not self.ai_don_vi_id:
            raise UserError("Đơn vị AI trích chưa khớp phòng trong Odoo; hãy chọn đơn vị tay.")
        now = fields.Datetime.now()
        self._ghi_noi_bo(
            {
                "viec": self.ai_viec,
                "don_vi_id": self.ai_don_vi_id.id,
                "han": self.ai_han or False,
                "ai_trang_thai": "da_chap_nhan",
                "ai_nguoi_xac_nhan_id": self.env.user.id,
                "ai_ngay_xac_nhan": now,
                "nguoi_xac_nhan_cuoi_id": self.env.user.id,
                "ngay_xac_nhan_cuoi": now,
            },
            "Chấp nhận kết quả AI",
        )
        return thong_bao("Đã chấp nhận AI", "Việc/đơn vị/hạn đã xác nhận đã được điền từ AI.")

    def action_bo_qua_ai(self):
        self.ensure_one()
        self._bat_buoc_nhom(GROUP_NGUOI_DUYET, "Chỉ người duyệt được bỏ qua kết quả AI.")
        if self.state != "cho_duyet":
            raise UserError("Chỉ bỏ qua AI khi phiên bản đang chờ duyệt.")
        now = fields.Datetime.now()
        self._ghi_noi_bo(
            {
                "ai_trang_thai": "bo_qua",
                "ai_nguoi_xac_nhan_id": self.env.user.id,
                "ai_ngay_xac_nhan": now,
            },
            "Bỏ qua kết quả AI",
        )
        return thong_bao("Đã bỏ qua AI", "Hãy nhập/sửa việc, đơn vị và hạn bằng tay.")

    # ------------------------------------------------------------------
    # Trình, trả lại, duyệt (phần B)
    # ------------------------------------------------------------------
    def action_trinh_duyet(self):
        self.ensure_one()
        self._bat_buoc_nhom(GROUP_VAN_THU, "Chỉ văn thư được trình duyệt.")
        if self.state != "nhap":
            raise UserError("Chỉ trình duyệt phiên bản đang nháp.")
        if not self.tep and not (self.noi_dung or "").strip():
            raise UserError("Cần tệp gốc hoặc nội dung công văn trước khi trình duyệt.")
        if self.tep and not (self.noi_dung or "").strip():
            self._ghi_noi_bo({"noi_dung": self._trich_text_pdf()}, "Đọc PDF khi trình duyệt")
        self._ghi_noi_bo({"state": "cho_duyet"}, "Trình duyệt")
        return thong_bao("Đã trình duyệt", f"{self.name} đang chờ duyệt.")

    def action_tra_lai(self):
        self.ensure_one()
        self._bat_buoc_nhom(GROUP_NGUOI_DUYET, "Chỉ người duyệt được trả lại văn bản.")
        if self.state != "cho_duyet":
            raise UserError("Chỉ trả lại phiên bản đang chờ duyệt.")
        if not (self.ly_do_tra or "").strip():
            raise UserError("Phải nhập lý do trả lại.")
        self._ghi_noi_bo(
            {
                "state": "tra_lai",
                "nguoi_tra_id": self.env.user.id,
                "ngay_tra": fields.Datetime.now(),
            },
            "Trả lại văn bản",
            self.ly_do_tra,
        )
        return thong_bao("Đã trả lại", "Chưa tạo nhiệm vụ. Văn thư tạo bản bổ sung mới để gửi lại.")

    def _khoa_chong_trung(self, ma_quyet_dinh):
        # Hai phiên cùng mã phải xếp hàng tại đây; phiên sau sẽ thấy quyết định của phiên trước.
        self.env.cr.execute(
            "SELECT pg_advisory_xact_lock(hashtext(%s))",
            (f"vb_den:{ma_quyet_dinh}",),
        )
        self.env.cr.execute(
            "SELECT pg_advisory_xact_lock(hashtext(%s))",
            (f"vb_den_version:{self.id}",),
        )

    def _kiem_tra_du_dieu_kien_duyet(self):
        self.ensure_one()
        if not (self.viec or "").strip():
            raise UserError("Chưa có việc đã xác nhận; không duyệt.")
        if not self.don_vi_id:
            raise UserError("Chưa chọn đơn vị nhận; không duyệt.")
        manager = self.don_vi_id.manager_id
        if not manager:
            raise UserError(f"Đơn vị {self.don_vi_id.name} chưa có trưởng đơn vị; chặn duyệt.")
        if not manager.user_id:
            raise UserError(
                f"Trưởng đơn vị {manager.name} chưa liên kết tài khoản Odoo; chặn duyệt."
            )
        return manager.user_id

    def action_duyet(self, ma_quyet_dinh=None):
        """Duyệt đúng phiên bản này.

        Nếu gọi từ giao diện (không truyền mã) thì trả action mở task/thông báo.
        Nếu gọi từ test/RPC và truyền mã thì trả dict để kiểm tra mã task.
        """
        self.ensure_one()
        self._bat_buoc_nhom(GROUP_NGUOI_DUYET, "Chỉ người duyệt được phê duyệt.")
        return_dict = ma_quyet_dinh is not None
        ma = (ma_quyet_dinh or self.ma_quyet_dinh_du_kien or "").strip().upper()
        if not ma:
            ma = f"QD-{self.van_ban_id.id}-V{self.so_ban}-{self.id}"
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{1,63}", ma):
            raise UserError("Mã quyết định chỉ gồm chữ không dấu, số, dấu gạch ngang/gạch dưới.")

        self._khoa_chong_trung(ma)
        Decision = self.env["vb.quyet.dinh"].sudo()
        decision_by_code = Decision.search([("ma", "=", ma)], limit=1)
        if decision_by_code:
            if decision_by_code.version_id.id != self.id:
                raise UserError(
                    f"Mã {ma} thuộc phiên bản khác; không áp quyết định cũ sang bản này."
                )
            return decision_by_code._chuyen_va_tra_ket_qua(return_dict=return_dict)

        decision_by_version = Decision.search([("version_id", "=", self.id)], limit=1)
        if decision_by_version:
            raise UserError(
                f"Phiên bản này đã có quyết định {decision_by_version.ma}; "
                "hãy gửi lại đúng mã đó, không tạo quyết định thứ hai."
            )
        if self.state != "cho_duyet":
            raise UserError("Chỉ duyệt phiên bản đang chờ duyệt.")

        responsible_user = self._kiem_tra_du_dieu_kien_duyet()
        now = fields.Datetime.now()
        decision = Decision.with_context(vb_internal=True).create(
            {
                "ma": ma,
                "version_id": self.id,
                "state": "cho_chuyen",
                "viec_snapshot": self.viec,
                "don_vi_id": self.don_vi_id.id,
                "han_snapshot": self.han or False,
                "nguoi_phu_trach_id": responsible_user.id,
                "nguoi_duyet_id": self.env.user.id,
                "ngay_duyet": now,
            }
        )
        self._ghi_noi_bo(
            {
                "state": "da_duyet",
                "nguoi_duyet_id": self.env.user.id,
                "ngay_duyet": now,
                "ma_quyet_dinh_da_gui": ma,
                "nguoi_xac_nhan_cuoi_id": self.env.user.id,
                "ngay_xac_nhan_cuoi": now,
            },
            "Phê duyệt",
            f"Mã quyết định {ma}",
        )
        return decision._chuyen_va_tra_ket_qua(return_dict=return_dict)

    def action_gui_lai_quyet_dinh(self, ma_quyet_dinh=None):
        self.ensure_one()
        self._bat_buoc_nhom(GROUP_NGUOI_DUYET, "Chỉ người duyệt được gửi lại quyết định.")
        ma = (ma_quyet_dinh or self.ma_quyet_dinh_da_gui or self.ma_tra_cuu or "").strip().upper()
        if not ma:
            raise UserError("Chưa có mã quyết định để gửi lại.")
        decision = self.env["vb.quyet.dinh"].sudo().search([("ma", "=", ma)], limit=1)
        if not decision:
            raise UserError(f"Không tìm thấy quyết định {ma}.")
        if decision.version_id.id != self.id:
            raise UserError("Quyết định này thuộc phiên bản khác; bị chặn áp dụng.")
        return decision._chuyen_va_tra_ket_qua(return_dict=ma_quyet_dinh is not None)

    def action_ap_quyet_dinh_cu(self, ma_quyet_dinh=None):
        """Dùng để kiểm thử rõ ràng: quyết định của bản 1 không áp được cho bản 2."""
        return self.action_gui_lai_quyet_dinh(ma_quyet_dinh=ma_quyet_dinh)

    def action_tra_cuu_ma(self, ma_quyet_dinh=None):
        self.ensure_one()
        ma = (ma_quyet_dinh or self.ma_tra_cuu or self.ma_quyet_dinh_da_gui or "").strip().upper()
        if not ma:
            raise UserError("Hãy nhập mã quyết định cần tra, ví dụ QD17A.")
        decision = self.env["vb.quyet.dinh"].sudo().search([("ma", "=", ma)], limit=1)
        if not decision:
            raise UserError(f"Không tìm thấy quyết định {ma}.")
        if not (
            self._la_quan_tri()
            or self.env.user.has_group(GROUP_VAN_THU)
            or self.env.user.has_group(GROUP_NGUOI_DUYET)
            or decision.nguoi_phu_trach_id.id == self.env.user.id
        ):
            raise AccessError("Tài khoản này không được tra quyết định đó.")
        if ma_quyet_dinh is not None:
            return decision._thong_tin_tra_ve()
        return mo_ban_ghi("vb.quyet.dinh", decision.id, f"Quyết định {ma}")


class VbQuyetDinh(models.Model):
    _name = "vb.quyet.dinh"
    _description = "Quyết định phê duyệt và chuyển việc"
    _order = "ngay_duyet desc, id desc"

    name = fields.Char(string="Tên hiển thị", compute="_compute_name", store=True)
    ma = fields.Char(string="Mã quyết định", required=True, readonly=True, index=True)
    version_id = fields.Many2one(
        "vb.den.version", string="Phiên bản đã duyệt", required=True, readonly=True, ondelete="restrict", index=True
    )
    task_id = fields.Many2one("project.task", string="Nhiệm vụ", readonly=True)
    ma_cong_viec = fields.Char(string="Mã công việc", readonly=True, index=True)
    state = fields.Selection(
        [("cho_chuyen", "Chờ chuyển"), ("da_giao", "Đã giao")],
        string="Trạng thái",
        default="cho_chuyen",
        required=True,
        readonly=True,
        index=True,
    )
    viec_snapshot = fields.Char(string="Việc tại thời điểm duyệt", readonly=True)
    don_vi_id = fields.Many2one("hr.department", string="Đơn vị nhận", readonly=True, index=True)
    han_snapshot = fields.Date(string="Hạn tại thời điểm duyệt", readonly=True)
    han_hien_thi = fields.Char(string="Hạn", compute="_compute_han_hien_thi")
    nguoi_phu_trach_id = fields.Many2one("res.users", string="Người phụ trách", readonly=True, index=True)
    qua_han = fields.Boolean(string="Quá hạn", compute="_compute_qua_han")
    nguoi_duyet_id = fields.Many2one("res.users", string="Người duyệt", readonly=True)
    ngay_duyet = fields.Datetime(string="Thời điểm duyệt", readonly=True, index=True)
    ngay_giao = fields.Datetime(string="Thời điểm giao việc", readonly=True)
    loi_chuyen_cuoi = fields.Text(string="Lỗi chuyển việc gần nhất", readonly=True)

    so_hieu = fields.Char(related="version_id.so_hieu", string="Số văn bản", store=True, readonly=True)
    co_quan = fields.Char(related="version_id.co_quan", string="Cơ quan gửi", store=True, readonly=True)
    so_ban = fields.Integer(related="version_id.so_ban", string="Phiên bản", store=True, readonly=True)

    _ma_duy_nhat = models.Constraint("UNIQUE(ma)", "Mã quyết định đã tồn tại.")
    _mot_quyet_dinh_moi_ban = models.Constraint(
        "UNIQUE(version_id)", "Mỗi phiên bản chỉ có một quyết định."
    )
    _ma_cong_viec_duy_nhat = models.Constraint(
        "UNIQUE(ma_cong_viec)", "Mã công việc đã tồn tại."
    )

    @api.depends("ma", "so_hieu", "so_ban")
    def _compute_name(self):
        for record in self:
            record.name = f"{record.ma or ''} - {record.so_hieu or ''} bản {record.so_ban or ''}"

    @api.depends("han_snapshot")
    def _compute_han_hien_thi(self):
        for record in self:
            record.han_hien_thi = (
                record.han_snapshot.strftime("%d/%m/%Y") if record.han_snapshot else "chưa có hạn"
            )

    @api.depends("han_snapshot", "task_id.state")
    def _compute_qua_han(self):
        today = fields.Date.context_today(self)
        for record in self:
            # sudo: văn thư xem quyết định nhưng không có quyền đọc project.task.
            xong = record.sudo().task_id.state in ("1_done", "1_canceled")
            record.qua_han = bool(record.han_snapshot and record.han_snapshot < today and not xong)

    def _la_quan_tri(self):
        return self.env.su or self.env.user.has_group("base.group_system")

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get("vb_internal") and not self._la_quan_tri():
            raise AccessError("Quyết định chỉ được tạo bằng nút Duyệt.")
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.context.get("vb_internal") and not self._la_quan_tri():
            raise AccessError("Không sửa trực tiếp quyết định; hãy dùng nút chuyển lại.")
        return super().write(vals)

    def _thong_tin_tra_ve(self):
        self.ensure_one()
        return {
            "ma_quyet_dinh": self.ma,
            "trang_thai": self.state,
            "task_id": self.task_id.id if self.task_id else False,
            "ma_cong_viec": self.ma_cong_viec or False,
            "version_id": self.version_id.id,
            "so_ban": self.version_id.so_ban,
            "nguoi_phu_trach_id": self.nguoi_phu_trach_id.id,
            "han": self.han_snapshot.isoformat() if self.han_snapshot else False,
        }

    def _tao_task(self, simulate_error=False):
        self.ensure_one()
        version = self.version_id
        if version.state != "da_duyet":
            raise UserError("Phiên bản chưa được duyệt; không tạo nhiệm vụ.")
        if not self.nguoi_phu_trach_id:
            raise UserError("Quyết định thiếu người phụ trách; không tạo nhiệm vụ.")
        if simulate_error:
            raise RuntimeError("Mô phỏng lỗi khi tạo nhiệm vụ.")

        existing_task = self.env["project.task"].sudo().search(
            [("vb_quyet_dinh_id", "=", self.id)], limit=1
        )
        if existing_task:
            return existing_task, existing_task.vb_ma_cong_viec or ma_cong_viec_tu_ma_quyet_dinh(self.ma)

        project = self.env["project.project"].sudo().search([("name", "=", "Văn bản đến")], limit=1)
        if not project:
            project = self.env["project.project"].sudo().create({"name": "Văn bản đến"})

        ma_cong_viec = ma_cong_viec_tu_ma_quyet_dinh(self.ma)
        description = "\n".join(
            [
                f"Công văn: {version.so_hieu} - {version.co_quan}, bản {version.so_ban}",
                f"Mã quyết định: {self.ma}",
                f"Mã công việc: {ma_cong_viec}",
                f"Đơn vị nhận: {self.don_vi_id.name}",
                f"Hạn: {self.han_hien_thi}",
                f"Câu nguồn AI/người duyệt kiểm tra: {version.ai_cau_nguon or 'Nhập tay, không có câu nguồn AI'}",
            ]
        )
        task = self.env["project.task"].sudo().with_context(vb_internal=True).create(
            {
                "name": self.viec_snapshot,
                "project_id": project.id,
                "user_ids": [(6, 0, [self.nguoi_phu_trach_id.id])],
                "date_deadline": self.han_snapshot or False,
                "description": description,
                "vb_version_id": version.id,
                "vb_quyet_dinh_id": self.id,
                "vb_ma_quyet_dinh": self.ma,
                "vb_ma_cong_viec": ma_cong_viec,
            }
        )
        return task, ma_cong_viec

    def _chuyen_va_tra_ket_qua(self, return_dict=False):
        self.ensure_one()
        if not self.env.context.get("vb_actor_id"):
            self = self.with_context(vb_actor_id=self.nguoi_duyet_id.id)
        # Khóa lại theo mã để hai phiên đồng thời không cùng tạo task.
        self.env.cr.execute(
            "SELECT pg_advisory_xact_lock(hashtext(%s))",
            (f"vb_den:{self.ma}",),
        )
        self.invalidate_recordset(["task_id", "ma_cong_viec", "state"])
        newly_created = False
        if not self.task_id:
            params = self.env["ir.config_parameter"].sudo()
            simulate_task_error = params.get_bool("vb_den.simulate_task_error", False)
            if simulate_task_error:
                # Tắt cờ ngoài savepoint; nếu tắt trong savepoint rồi lỗi, rollback sẽ bật lại cờ.
                params.set_bool("vb_den.simulate_task_error", False)
            try:
                with self.env.cr.savepoint():
                    task, ma_cong_viec = self._tao_task(simulate_error=simulate_task_error)
                    self.with_context(vb_internal=True).write(
                        {
                            "task_id": task.id,
                            "ma_cong_viec": ma_cong_viec,
                            "state": "da_giao",
                            "ngay_giao": fields.Datetime.now(),
                            "loi_chuyen_cuoi": False,
                        }
                    )
                    self.version_id._ghi_noi_bo(
                        {"task_id": task.id, "ma_cong_viec": ma_cong_viec},
                        "Tạo nhiệm vụ",
                        f"Mã quyết định {self.ma}, mã công việc {ma_cong_viec}",
                    )
                newly_created = True
            except Exception as error:
                # Quyết định vẫn ở cho_chuyen để bấm chuyển lại; không tạo task thứ hai.
                self.with_context(vb_internal=True).write(
                    {"state": "cho_chuyen", "loi_chuyen_cuoi": str(error)}
                )
                self.version_id._ghi_lich_su(
                    "Lỗi tạo nhiệm vụ, chờ chuyển lại",
                    {"state": "cho_chuyen"},
                    {"state": "cho_chuyen", "loi": str(error)},
                    f"Mã quyết định {self.ma}",
                )
                if return_dict:
                    result = self._thong_tin_tra_ve()
                    result["loi"] = str(error)
                    return result
                return thong_bao(
                    "Đã duyệt nhưng chưa giao được việc",
                    f"Quyết định {self.ma} đang chờ chuyển. Lỗi: {error}. Hãy bấm Chuyển lại.",
                    kind="warning",
                    sticky=True,
                )

        params = self.env["ir.config_parameter"].sudo()
        if newly_created and params.get_bool("vb_den.simulate_lost_response", False):
            # Tắt cờ trước khi trả lỗi mô phỏng để lần tra/gửi lại nhận được mã task cũ.
            params.set_bool("vb_den.simulate_lost_response", False)
            if return_dict:
                return {
                    "ma_quyet_dinh": self.ma,
                    "trang_thai": "mat_phan_hoi_mo_phong",
                    "task_id": False,
                    "ma_cong_viec": False,
                }
            return thong_bao(
                "Mô phỏng mất phản hồi",
                f"Không hiển thị kết quả của quyết định {self.ma}. "
                "Hãy tra theo mã quyết định trước khi gửi lại.",
                kind="warning",
                sticky=True,
            )

        if return_dict:
            return self._thong_tin_tra_ve()
        return mo_ban_ghi("project.task", self.task_id.id, f"Nhiệm vụ {self.ma_cong_viec}")

    def action_chuyen_lai(self):
        self.ensure_one()
        if not self.env.user.has_group(GROUP_NGUOI_DUYET) and not self._la_quan_tri():
            raise AccessError("Chỉ người duyệt được chuyển lại quyết định.")
        return self._chuyen_va_tra_ket_qua(return_dict=False)

    def action_mo_phien_ban(self):
        self.ensure_one()
        return mo_ban_ghi("vb.den.version", self.version_id.id, self.version_id.name)

    def action_mo_task(self):
        self.ensure_one()
        if not self.task_id:
            raise UserError("Quyết định đang chờ chuyển, chưa có nhiệm vụ.")
        return mo_ban_ghi("project.task", self.task_id.id, f"Nhiệm vụ {self.ma_cong_viec}")


class VbLichSu(models.Model):
    _name = "vb.lich.su"
    _description = "Lịch sử xử lý văn bản đến"
    _order = "thoi_diem desc, id desc"

    van_ban_id = fields.Many2one("vb.den", string="Văn bản", index=True, ondelete="restrict")
    version_id = fields.Many2one("vb.den.version", string="Phiên bản", index=True, ondelete="restrict")
    nguoi_id = fields.Many2one("res.users", string="Người thực hiện", required=True, readonly=True)
    thoi_diem = fields.Datetime(string="Thời điểm", required=True, readonly=True, index=True)
    hanh_dong = fields.Char(string="Hành động", required=True, readonly=True)
    ly_do = fields.Text(string="Lý do", readonly=True)
    gia_tri_cu = fields.Text(string="Giá trị cũ", readonly=True)
    gia_tri_moi = fields.Text(string="Giá trị mới", readonly=True)

    def _la_quan_tri(self):
        return self.env.su or self.env.user.has_group("base.group_system")

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get("vb_internal") and not self._la_quan_tri():
            raise AccessError("Lịch sử chỉ do hệ thống ghi.")
        return super().create(vals_list)

    def write(self, vals):
        if not self._la_quan_tri():
            raise AccessError("Không sửa lịch sử xử lý.")
        return super().write(vals)

    def unlink(self):
        if not self._la_quan_tri():
            raise AccessError("Không xóa lịch sử xử lý.")
        return super().unlink()
