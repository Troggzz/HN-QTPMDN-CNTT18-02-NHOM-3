"""Đo AI và đối chứng 'dò tên phòng + ngày cuối' trên 30 mẫu. Chạy bằng odoo shell:

    ./odoo-bin.py shell -c odoo-wsl.conf < addons/phe_duyet_van_ban/scripts/danh_gia_ai.py

Gọi đúng hàm trich_xuat mà màn hình dùng. Đặt CHI_DOI_CHUNG=1 để bỏ qua AI.
Kết quả chi tiết ghi vào ket_qua_ai.json. Không dùng 30 mẫu này để chỉnh prompt.
"""
import json
import hashlib
import time
import os
import re
from datetime import date, datetime, timezone

from odoo.tools import file_open

tep_mau = os.environ.get("MAU_AI", "phe_duyet_van_ban/data/mau_ai_30.json")
with file_open(tep_mau, "rb") as f:
    raw = f.read()
    du_lieu = json.loads(raw)
ma_bam = hashlib.sha256(raw).hexdigest()
with file_open("phe_duyet_van_ban/models/ai.py", "rb") as f:
    ma_bam_ma_ai = hashlib.sha256(f.read()).hexdigest()
bat_dau_luc = datetime.now(timezone.utc).isoformat()
with file_open("phe_duyet_van_ban/data/dien_dat_tuong_duong.json") as f:
    tuong_duong = json.load(f)


def gon(value):
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold().strip(" .")


def doi_chung(text):
    vi_tri = {p: gon(text).find(gon(p)) for p in du_lieu["ds_phong"]}
    co = [p for p in vi_tri if vi_tri[p] >= 0]
    ngay = re.findall(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    han = None
    if ngay:
        d, m, y = map(int, ngay[-1])
        han = date(y, m, d).isoformat()
    return {"don_vi": min(co, key=vi_tri.get) if co else "", "han": han}


def cham(kq, dap_an):
    hd = gon(kq.get("hanh_dong"))
    diem = {
        "hanh_dong": hd in [gon(v) for v in [dap_an["hanh_dong"], *tuong_duong.get(dap_an["hanh_dong"], [])]],
        "doi_tuong": all(gon(k) in gon(kq.get("doi_tuong")) for k in dap_an["tu_khoa_doi_tuong"]),
        "don_vi": gon(kq.get("don_vi")) == gon(dap_an["don_vi"]),
        "han": (kq.get("han") or None) == dap_an["han"],
    }
    diem["ca_bon"] = all(diem.values())
    return diem


chi_dc = os.environ.get("CHI_DOI_CHUNG") == "1"
Ai = env["phe_duyet.ai"]
rows = []
for mau in du_lieu["mau"]:
    text, dap_an = mau["noi_dung"], mau["dap_an"]
    bat_dau = time.monotonic()
    row = {"id": mau["id"], "dap_an": dap_an, "doi_chung": cham(doi_chung(text), dap_an)}
    if not chi_dc:
        try:
            kq = Ai.trich_xuat(text, du_lieu.get("nam", 2026), du_lieu["ds_phong"])
            han, canh_bao = Ai.kiem_tra_can_cu(text, kq, du_lieu.get("nam", 2026))
            kq["han"] = han.isoformat() if han else None  # chấm đúng cái màn hình hiển thị
            row.update(ai=cham(kq, dap_an), ai_tho=cham(json.loads(kq["goc"]), dap_an),
                       ai_goc=kq["goc"], ket_qua_hien_thi={
                k: kq.get(k) for k in ("hanh_dong", "doi_tuong", "don_vi", "han", "cau_nguon")},
                canh_bao=canh_bao, cau_nguon_dung=gon(kq.get("cau_nguon")) == gon(dap_an["cau_nguon"]))
        except Exception as error:
            row.update(ai={k: False for k in ("hanh_dong", "doi_tuong", "don_vi", "han", "ca_bon")}, loi=str(error))
    row["giay"] = round(time.monotonic() - bat_dau, 3)
    rows.append(row)
    print(f"Mẫu {mau['id']}: {row.get('ai', row['doi_chung'])}", flush=True)

tong_hop = {}
for ten in ("doi_chung",) if chi_dc else ("doi_chung", "ai", "ai_tho"):
    tong = {k: sum(r.get(ten, {}).get(k, False) for r in rows)
            for k in ("hanh_dong", "doi_tuong", "don_vi", "han", "ca_bon")}
    tong_hop[ten] = tong
    print(ten, " | ".join(f"{k} {v}/{len(rows)}" for k, v in tong.items()))
loi = sum("loi" in r for r in rows)
if loi:
    print(f"CẢNH BÁO: {loi} mẫu gọi AI bị lỗi, số đo AI chưa hợp lệ.")
with open(os.environ.get("KET_QUA_AI", "ket_qua_ai.json"), "w", encoding="utf-8") as f:
    json.dump({"mo_hinh": None if chi_dc else Ai._cau_hinh()[1],
               "tep_mau": tep_mau, "sha256_mau": ma_bam,
               "sha256_ma_ai": ma_bam_ma_ai, "bat_dau_utc": bat_dau_luc,
               "ket_thuc_utc": datetime.now(timezone.utc).isoformat(),
               "tong_hop": tong_hop,
               "so_cau_nguon_dung": sum(r.get("cau_nguon_dung", False) for r in rows),
               "so_mau": len(rows), "so_loi": loi, "chi_tiet": rows}, f,
              ensure_ascii=False, indent=1)

if loi:
    raise SystemExit("Có lỗi gọi AI; không công nhận đây là lần đo hoàn chỉnh.")
