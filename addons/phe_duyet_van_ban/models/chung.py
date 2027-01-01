"""Hằng số và hàm dùng chung."""
import re

from odoo.exceptions import AccessError

GROUP_VAN_THU = "phe_duyet_van_ban.group_van_thu"
GROUP_NGUOI_DUYET = "phe_duyet_van_ban.group_nguoi_duyet"
GROUP_TRUONG = "phe_duyet_van_ban.group_truong_don_vi"
GROUP_NHAN_SU = "phe_duyet_van_ban.group_quan_ly_nhan_su"


def chuan_hoa(value):
    """Bỏ khoảng trắng thừa, không phân biệt hoa thường."""
    return re.sub(r"\s+", " ", (value or "").strip()).casefold()


def la_quan_tri(env):
    return env.su or env.user.has_group("base.group_system")


def bat_buoc_nhom(env, group, message):
    if not la_quan_tri(env) and not env.user.has_group(group):
        raise AccessError(message)


def ma_viec_tu_ma_qd(ma_qd):
    """QD17A -> CV17A; mã khác -> CV-<mã>."""
    ma = (ma_qd or "").strip().upper()
    return "CV" + ma[2:] if ma.startswith("QD") and len(ma) > 2 else "CV-" + ma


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


def mo_ban_ghi(model, res_id, name):
    return {
        "type": "ir.actions.act_window",
        "name": name,
        "res_model": model,
        "res_id": res_id,
        "view_mode": "form",
        "views": [(False, "form")],
        "target": "current",
    }
