"""Chạy đo trên 30 mẫu: cách đối chứng luôn chạy; thêm --ai để đo cả AI.

    python chay_do.py          # chỉ đối chứng
    python chay_do.py --ai     # đối chứng + AI (cần OLLAMA_MODEL)
Chấm: don_vi và han khớp đúng; viec đúng khi chứa đủ từ khóa đáp án.
"""
import argparse
import json
import os

from trich_ngoai_odoo import trich, trich_doi_chung


def cham(kq, dap_an):
    viec_dung = bool(kq.get("viec")) and all(
        tu.lower() in kq["viec"].lower() for tu in dap_an["tu_khoa_viec"])
    return {
        "viec": viec_dung,
        "don_vi": kq.get("don_vi") == dap_an["don_vi"],
        "han": kq.get("han") == dap_an["han"],
        "ca_ba": viec_dung and kq.get("don_vi") == dap_an["don_vi"] and kq.get("han") == dap_an["han"],
    }


def do(ten, ham, du_lieu):
    tong = {"viec": 0, "don_vi": 0, "han": 0, "ca_ba": 0}
    for mau in du_lieu["mau"]:
        diem = cham(ham(mau["noi_dung"], du_lieu["ds_phong"]), mau["dap_an"])
        for khoa in tong:
            tong[khoa] += diem[khoa]
    n = len(du_lieu["mau"])
    print(f"{ten}: việc {tong['viec']}/{n}, đơn vị {tong['don_vi']}/{n}, "
          f"hạn {tong['han']}/{n}, đúng cả ba {tong['ca_ba']}/{n} ({tong['ca_ba'] / n:.0%})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Đo AI và đối chứng trên 30 mẫu")
    ap.add_argument("--ai", action="store_true", help="Đo thêm AI qua Ollama")
    args = ap.parse_args()
    duong_dan = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mau_cong_van.json")
    with open(duong_dan, encoding="utf-8") as f:
        du_lieu = json.load(f)
    do("Đối chứng", trich_doi_chung, du_lieu)
    if args.ai:
        do("AI       ", trich, du_lieu)
