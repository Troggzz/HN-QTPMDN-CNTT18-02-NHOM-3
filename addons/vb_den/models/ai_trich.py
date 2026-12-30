"""Người C: AI trích việc/đơn vị/hạn cho vb.den.version.

Chỉ ghi vào trường ai_*; người duyệt xác nhận mới chép sang viec/don_vi_id/han.
Cấu hình đọc từ ir.config_parameter do Người A khai trong data:
vb_den.ai_url, vb_den.ai_model, vb_den.ai_timeout.
"""
import base64
import io
import json
import re
import urllib.request
from datetime import datetime

from odoo import fields, models
from odoo.exceptions import UserError

PROMPT = """Bạn trích thông tin giao việc từ một công văn tiếng Việt.
Chỉ trả về JSON đúng dạng: {"viec": "...", "don_vi": "...", "han": "YYYY-MM-DD" hoặc null, "cau_nguon": "..."}
Quy tắc:
- viec: việc phải làm (hành động + đối tượng), ngắn gọn.
- don_vi: chọn đúng một tên trong danh sách phòng được cho; không chắc thì để null.
- han: hạn hoàn thành/nộp việc. Không nêu hạn thì null. KHÔNG lấy ngày ký, ngày nhận, ngày họp, ngày khai giảng/kết thúc sự kiện làm hạn. Nếu văn bản sửa/gia hạn, lấy hạn cuối cùng còn hiệu lực.
- cau_nguon: chép nguyên văn câu trong công văn chứa việc và hạn.
Danh sách phòng: {ds_phong}
Công văn:
{noi_dung}"""


class VbDenVersionAi(models.Model):
    _inherit = "vb.den.version"

    ai_can_kiem_tra = fields.Boolean(string="AI cần kiểm tra", readonly=True)
    ai_quyet_dinh = fields.Selection(
        [("chua_xac_nhan", "Chưa xác nhận"), ("chap_nhan", "Chấp nhận"),
         ("sua", "Đã sửa"), ("bo_qua", "Bỏ qua")],
        string="Quyết định với AI", default="chua_xac_nhan", readonly=True)
    ai_nguoi_xac_nhan_id = fields.Many2one(
        "res.users", string="Người xác nhận AI", readonly=True)
    ai_loi = fields.Text(string="Lỗi AI", readonly=True)

    # ---------- đọc nội dung ----------
    def _lay_noi_dung(self):
        self.ensure_one()
        if self.noi_dung:
            return self.noi_dung
        if not self.tep:
            raise UserError("Chưa có nội dung và chưa đính kèm tệp PDF.")
        try:
            from pypdf import PdfReader
        except ImportError as e:
            raise UserError("Chưa cài thư viện pypdf trên máy chủ Odoo.") from e
        try:
            reader = PdfReader(io.BytesIO(base64.b64decode(self.tep)))
            text = "\n".join((t.extract_text() or "") for t in reader.pages).strip()
        except Exception as e:
            raise UserError(f"Không đọc được tệp PDF: {e}") from e
        if not text:
            raise UserError("PDF không có lớp chữ, hãy nhập nội dung bằng tay.")
        self.noi_dung = text
        return text

    # ---------- gọi mô hình ----------
    def _goi_mo_hinh(self, noi_dung, ds_phong):
        param = self.env["ir.config_parameter"].sudo()
        url = (param.get_param("vb_den.ai_url") or "http://127.0.0.1:11434").rstrip("/")
        model = param.get_param("vb_den.ai_model") or "qwen2.5:3b-instruct"
        timeout = int(param.get_param("vb_den.ai_timeout") or 60)
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": PROMPT.format(
                ds_phong=", ".join(ds_phong), noi_dung=noi_dung)}],
            "stream": False,
            "format": "json",
        }
        req = urllib.request.Request(
            url + "/api/chat", data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        goc = data["message"]["content"]
        return goc, json.loads(goc)

    def _chuan_hoa(self, kq, noi_dung, phong_theo_ten):
        viec = (kq.get("viec") or "").strip() or False
        ten_don_vi = (kq.get("don_vi") or "").strip() or False
        han = (kq.get("han") or "").strip() or False
        cau_nguon = (kq.get("cau_nguon") or "").strip() or False
        can_kiem_tra = False
        don_vi = phong_theo_ten.get(ten_don_vi) if ten_don_vi else False
        if ten_don_vi and not don_vi:
            can_kiem_tra = True
        if han:
            try:
                datetime.strptime(han, "%Y-%m-%d")
            except ValueError:
                han, can_kiem_tra = False, True
        if cau_nguon:
            gon = lambda s: re.sub(r"\s+", " ", s).strip().lower()
            if gon(cau_nguon) not in gon(noi_dung):
                can_kiem_tra = True
        else:
            can_kiem_tra = True
        return {
            "ai_viec": viec,
            "ai_don_vi_id": don_vi.id if don_vi else False,
            "ai_han": han,
            "ai_cau_nguon": cau_nguon,
            "ai_can_kiem_tra": can_kiem_tra,
        }

    # ---------- nút bấm ----------
    def action_chay_ai(self):
        self.ensure_one()
        noi_dung = self._lay_noi_dung()
        cac_phong = self.env["hr.department"].search([])
        phong_theo_ten = {p.name: p for p in cac_phong}
        try:
            goc, kq = self._goi_mo_hinh(noi_dung, list(phong_theo_ten))
        except Exception as e:
            # AI lỗi: ghi lại lỗi, giữ nguyên dữ liệu để nhập tay, không mất gì.
            self.write({"ai_loi": str(e), "ai_can_kiem_tra": True,
                        "ai_quyet_dinh": "chua_xac_nhan"})
            return {"type": "ir.actions.client", "tag": "display_notification",
                    "params": {"type": "warning", "sticky": True,
                               "message": f"AI lỗi, hãy nhập tay: {e}"}}
        vals = self._chuan_hoa(kq, noi_dung, phong_theo_ten)
        vals.update({"ai_ket_qua_goc": goc, "ai_loi": False,
                     "ai_quyet_dinh": "chua_xac_nhan",
                     "ai_nguoi_xac_nhan_id": False})
        self.write(vals)
        return {"type": "ir.actions.client", "tag": "display_notification",
                "params": {"type": "success",
                           "message": "AI đã trích xong, kiểm tra rồi bấm Xác nhận AI."}}

    def action_xac_nhan_ai(self):
        self.ensure_one()
        if not (self.ai_viec or self.ai_don_vi_id or self.ai_han):
            raise UserError("Chưa có kết quả AI để xác nhận, hãy bấm Chạy AI trước.")
        # Trường đã nhập/sửa tay thì giữ nguyên; ô trống mới lấy từ AI.
        viec = self.viec or self.ai_viec
        don_vi = self.don_vi_id or self.ai_don_vi_id
        han = self.han or self.ai_han
        da_sua = (viec != self.ai_viec or don_vi != self.ai_don_vi_id
                  or han != self.ai_han)
        self.write({
            "viec": viec, "don_vi_id": don_vi.id if don_vi else False,
            "han": han,
            "ai_quyet_dinh": "sua" if da_sua else "chap_nhan",
            "ai_nguoi_xac_nhan_id": self.env.uid,
        })
        return True

    def action_bo_qua_ai(self):
        self.ensure_one()
        self.write({"ai_quyet_dinh": "bo_qua",
                    "ai_nguoi_xac_nhan_id": self.env.uid})
        return True
