"""Phần Người C làm trước, chạy ngoài Odoo: đọc PDF, trích việc/đơn vị/hạn, đối chứng.

Chạy thử ngay (chỉ dùng cách đối chứng, không cần mô hình AI):
    python trich_ngoai_odoo.py
Đọc PDF:
    python trich_ngoai_odoo.py --pdf cong_van.pdf
Gọi AI qua Ollama cục bộ (mặc định tạm, đổi bằng biến môi trường):
    OLLAMA_MODEL=<tên mô hình> python trich_ngoai_odoo.py --ai
    OLLAMA_URL mặc định http://localhost:11434
"""
import argparse
import json
import os
import re
import urllib.request
from datetime import datetime

DS_PHONG_MAC_DINH = [
    "Phòng Kế hoạch", "Phòng Tài chính", "Phòng Nhân sự", "Phòng Kỹ thuật",
    "Phòng Hành chính", "Phòng Đào tạo", "Phòng Kinh doanh", "Phòng Pháp chế",
]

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


def doc_pdf(duong_dan):
    """Đọc chữ từ PDF có lớp chữ bằng pypdf."""
    from pypdf import PdfReader

    reader = PdfReader(duong_dan)
    return "\n".join((trang.extract_text() or "") for trang in reader.pages).strip()


def _chuan_hoa(kq, noi_dung, ds_phong):
    """Chuẩn hóa kết quả mô hình và đánh dấu cần kiểm tra khi có điểm đáng ngờ."""
    viec = (kq.get("viec") or "").strip() or None
    don_vi = (kq.get("don_vi") or "").strip() or None
    han = (kq.get("han") or "").strip() or None
    cau_nguon = (kq.get("cau_nguon") or "").strip() or None
    can_kiem_tra = False
    if don_vi is not None and don_vi not in ds_phong:
        can_kiem_tra = True
    if han is not None:
        try:
            datetime.strptime(han, "%Y-%m-%d")
        except ValueError:
            han, can_kiem_tra = None, True
    if cau_nguon:
        gon = lambda s: re.sub(r"\s+", " ", s).strip().lower()
        if gon(cau_nguon) not in gon(noi_dung):
            can_kiem_tra = True
    else:
        can_kiem_tra = True
    return {"viec": viec, "don_vi": don_vi, "han": han,
            "cau_nguon": cau_nguon, "can_kiem_tra": can_kiem_tra}


def goi_ollama(noi_dung, ds_phong):
    """Gọi mô hình qua Ollama cục bộ, trả dict JSON thô. Lỗi thì ném RuntimeError."""
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    model = os.environ.get("OLLAMA_MODEL", "")
    if not model:
        raise RuntimeError("Chưa đặt OLLAMA_MODEL (tên mô hình Ollama của nhóm).")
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
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        raise RuntimeError(f"Không gọi được Ollama tại {url}: {e}") from e
    try:
        return json.loads(data["message"]["content"])
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise RuntimeError(f"Mô hình trả về không phải JSON hợp lệ: {e}") from e


def trich(noi_dung, ds_phong, goi_mo_hinh=goi_ollama):
    """Trích bằng AI: trả dict viec/don_vi/han/cau_nguon/can_kiem_tra."""
    return _chuan_hoa(goi_mo_hinh(noi_dung, ds_phong), noi_dung, ds_phong)


def trich_doi_chung(noi_dung, ds_phong):
    """Cách đối chứng đơn giản: phòng nhắc đầu tiên + ngày cuối cùng trong văn bản.

    Không trích được viec (để None) — đó là điểm yếu cố ý để so với AI.
    """
    don_vi, vi_tri = None, None
    for phong in ds_phong:
        i = noi_dung.lower().find(phong.lower())
        if i >= 0 and (vi_tri is None or i < vi_tri):
            don_vi, vi_tri = phong, i
    han, cau_nguon = None, None
    for m in re.finditer(r"(\d{1,2})/(\d{1,2})/(\d{4})", noi_dung):
        ngay, thang, nam = (int(x) for x in m.groups())
        try:
            han = datetime(nam, thang, ngay).strftime("%Y-%m-%d")
        except ValueError:
            continue
        dau = max(noi_dung.rfind(".", 0, m.start()), noi_dung.rfind("\n", 0, m.start())) + 1
        cuoi = noi_dung.find(".", m.end())
        cau_nguon = noi_dung[dau:cuoi + 1 if cuoi >= 0 else len(noi_dung)].strip()
    return {"viec": None, "don_vi": don_vi, "han": han,
            "cau_nguon": cau_nguon, "can_kiem_tra": cau_nguon is None}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Trích việc/đơn vị/hạn từ công văn (ngoài Odoo)")
    ap.add_argument("--pdf", help="Đường dẫn file PDF có lớp chữ")
    ap.add_argument("--ai", action="store_true", help="Gọi AI qua Ollama thay vì đối chứng")
    args = ap.parse_args()
    if args.pdf:
        noi_dung = doc_pdf(args.pdf)
    else:
        noi_dung = ("Công văn VB17 ký ngày 05/03/2026. Đề nghị Phòng Kế hoạch "
                    "nộp báo cáo chậm nhất ngày 15/03/2026. Họp ngày 20/03/2026.")
    ket_qua = trich(noi_dung, DS_PHONG_MAC_DINH) if args.ai else trich_doi_chung(noi_dung, DS_PHONG_MAC_DINH)
    print(json.dumps(ket_qua, ensure_ascii=False, indent=2))
