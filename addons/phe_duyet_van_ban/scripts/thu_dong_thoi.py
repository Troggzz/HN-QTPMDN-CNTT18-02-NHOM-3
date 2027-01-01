#!/usr/bin/env python3
"""Hai phiên đăng nhập cùng duyệt một hồ sơ với mã QD17A. Chạy sau du_lieu_mau.py:

    MAT_KHAU='mật-khẩu-demo' python3 thu_dong_thoi.py --db ttdn_odoo20
"""
import argparse
import http.cookiejar
import json
import os
import threading
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://127.0.0.1:8069")
parser.add_argument("--db", default="ttdn_odoo20")
args = parser.parse_args()


def phien():
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def goi(path, params):
        body = json.dumps({"jsonrpc": "2.0", "params": params}).encode()
        request = urllib.request.Request(
            args.url + path, body, {"Content-Type": "application/json"})
        with opener.open(request, timeout=60) as response:
            data = json.load(response)
        if "error" in data:
            raise RuntimeError(data["error"]["data"]["message"])
        return data["result"]

    goi("/web/session/authenticate",
        {"db": args.db, "login": "nguoiduyet", "password": os.environ["MAT_KHAU"]})

    def call(model, method, a, kw=None):
        return goi("/web/dataset/call_kw",
                   {"model": model, "method": method, "args": a, "kwargs": kw or {}})

    return call


a, b = phien(), phien()
PB = "phe_duyet.phien_ban"
ids = a(PB, "search", [[("so_hieu_van_ban", "=", "VB17"), ("trang_thai", "=", "cho_duyet")]])
if not ids:
    raise SystemExit("Không có bản VB17 chờ duyệt. Chạy du_lieu_mau.py để đặt lại.")
don_vi = a("don_vi", "search", [[("ma_don_vi", "=", "KH")]])[0]
a(PB, "write", [ids, {"cong_viec": "nộp báo cáo", "don_vi_id": don_vi, "han": "2026-03-15"}])

cong = threading.Barrier(2)
ket_qua = [None, None]


def duyet(i, call):
    cong.wait()
    try:
        ket_qua[i] = call(PB, "action_duyet", [ids[:1]], {"ma_qd": "QD17A"})
    except Exception as error:
        ket_qua[i] = {"loi": str(error)}


luong = [threading.Thread(target=duyet, args=(i, c)) for i, c in enumerate((a, b))]
for t in luong:
    t.start()
for t in luong:
    t.join()
so_viec = a("project.task", "search_count", [[("ma_viec", "=", "CV17A")]])
for i, r in enumerate(ket_qua, 1):
    print(f"Phiên {i}: {r.get('ma_viec') or r}")
print(f"Số nhiệm vụ CV17A: {so_viec}")
ok = so_viec == 1 and all(r.get("ma_viec") == "CV17A" for r in ket_qua)
print("ĐẠT" if ok else "KHÔNG ĐẠT")
raise SystemExit(0 if ok else 1)
