#!/usr/bin/env python3
"""Nghiệm thu qua HTTP thật; CHỈ dùng DB test_*, tự tạo dữ liệu demo và server riêng.

venv/bin/python addons/phe_duyet_van_ban/scripts/nghiem_thu.py \
    --db test_phe_duyet_qa_20270101 --allow-reset --output /tmp/nghiem-thu.json
Không dùng tài khoản/mật khẩu thật. Dừng riêng server do script tạo khi kết thúc.
"""
import argparse
import base64
import concurrent.futures
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
PB = "phe_duyet.phien_ban"


class RpcError(RuntimeError):
    def __init__(self, data):
        self.kind = data.get("name", "")
        super().__init__(data.get("message", "RPC error"))


class Session:
    def __init__(self, url, db, login, password):
        self.url = url
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.uid = self.rpc("/web/session/authenticate", {"db": db, "login": login, "password": password})["uid"]
        assert self.uid, login

    def rpc(self, path, params):
        req = urllib.request.Request(self.url + path, json.dumps({"jsonrpc": "2.0", "params": params}).encode(),
                                     {"Content-Type": "application/json"})
        with self.opener.open(req, timeout=180) as response:
            result = json.load(response)
        if "error" in result:
            raise RpcError(result["error"].get("data", {}))
        return result["result"]

    def call(self, model, method, args, **kwargs):
        return self.rpc("/web/dataset/call_kw", {"model": model, "method": method, "args": args, "kwargs": kwargs})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--config", default="odoo-wsl.conf")
    parser.add_argument("--port", type=int, default=8071)
    parser.add_argument("--allow-reset", action="store_true")
    parser.add_argument("--output", default="/tmp/nghiem-thu.json")
    args = parser.parse_args()
    if not args.allow_reset or not args.db.startswith("test_"):
        parser.error("Chỉ cho phép DB test_* với --allow-reset; script đặt lại VB17.")
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", args.port))  # Không chiếm hoặc dừng server đang có.
    os.chdir(ROOT)
    password = secrets.token_urlsafe(28)
    child_env = dict(os.environ, MAT_KHAU=password)
    base = [sys.executable, "odoo-bin.py", "shell", "-c", args.config, "-d", args.db, "--no-http"]
    report = {"database": args.db, "checks": [], "transport": "HTTP JSON-RPC + direct attachment URL"}

    def shell(code):
        result = subprocess.run(base, input=code, text=True, env=child_env, capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr[-1800:])

    def reset(first=False):
        shell(("" if first else "__import__('os').environ.pop('MAT_KHAU', None); ") + "exec(compile(open('addons/phe_duyet_van_ban/scripts/du_lieu_mau.py').read(), 'du_lieu_mau.py', 'exec'))")

    def flag(name):
        shell(f"env['ir.config_parameter'].sudo().set_bool('phe_duyet.{name}', True); env.cr.commit()")

    def check(label, condition):
        if not condition:
            raise AssertionError(label)
        report["checks"].append({"name": label, "passed": True})
        print("PASS", label, flush=True)

    reset(first=True)
    shell("u=env['res.users'].search([('login','=','qa_ngoai')]); "
          "u=u or env['res.users'].create({'login':'qa_ngoai','name':'QA ngoài phân hệ'}); "
          "u.password=__import__('os').environ['MAT_KHAU']; env.cr.commit()")
    log = open(str(Path(args.output).with_suffix('.server.log')), 'w')
    server = subprocess.Popen([sys.executable, 'odoo-bin.py', '-c', args.config, '-d', args.db,
                               '--http-port', str(args.port), '--http-interface', '127.0.0.1',
                               '--max-cron-threads', '0'], stdout=log, stderr=log)
    try:
        url = f"http://127.0.0.1:{args.port}"
        for _ in range(90):
            if server.poll() is not None:
                raise RuntimeError("Server nghiệm thu dừng; xem server.log")
            try:
                urllib.request.urlopen(url + '/web/login', timeout=2).close()
                break
            except (OSError, urllib.error.URLError):
                time.sleep(1)
        else:
            raise TimeoutError("Không khởi động được server nghiệm thu")

        def session(login):
            return Session(url, args.db, login, password)

        vt, nd, tr, outsider = map(session, ('vanthu', 'nguoiduyet', 'truongkehoach', 'qa_ngoai'))
        dept = nd.call('don_vi', 'search', [[('ma_don_vi', '=', 'KH')]])[0]

        def current():
            return nd.call(PB, 'search', [[('so_hieu_van_ban', '=', 'VB17'), ('trang_thai', '=', 'cho_duyet')]])[0]

        def prepare(version):
            nd.call(PB, 'write', [[version], {'cong_viec': 'nộp báo cáo', 'don_vi_id': dept, 'han': '2026-03-15'}])

        def supplement(old):
            doc = vt.call(PB, 'read', [[old], ['van_ban_id']])[0]['van_ban_id'][0]
            v = vt.call('van_ban_den', 'action_tao_phien_ban', [[doc]])['res_id']
            pdf = base64.b64encode((ROOT / 'addons/phe_duyet_van_ban/data/mau_pdf/VB17_ban_2_sua_noi_dung.pdf').read_bytes()).decode()
            vt.call(PB, 'write', [[v], {'tep': pdf, 'tep_ten': 'VB17-ban-2.pdf',
                                       'noi_dung': 'Phòng Kế hoạch nộp báo cáo chậm nhất ngày 15/03/2026.'}])
            vt.call(PB, 'action_trinh_duyet', [[v]])
            return v

        # Ca A: trả bản 1, duyệt đúng bản 2 và mở nguồn đúng vai trò.
        v1 = current()
        nd.call(PB, 'write', [[v1], {'ly_do_tra': 'Bổ sung phụ lục theo đề'}])
        nd.call(PB, 'action_tra_lai', [[v1]])
        check('A: trả bản 1 chưa tạo nhiệm vụ', nd.call('project.task', 'search_count', [[('ma_viec', '=', 'CV17')]]) == 0)
        v2 = supplement(v1)
        prepare(v2)
        result = nd.call(PB, 'action_duyet', [[v2]], ma_qd='QD17')
        task = tr.call('project.task', 'read', [[result['task_id']], ['ma_viec','phien_ban_id','user_ids','date_deadline']])[0]
        check('A: QD17 -> CV17 đúng bản 2, người nhận và hạn', task['ma_viec']=='CV17' and task['phien_ban_id'][0]==v2 and tr.uid in task['user_ids'] and task['date_deadline'].startswith('2026-03-15'))
        action = tr.call('project.task', 'action_mo_cong_van', [[result['task_id']]])
        check('A: mở đúng công văn đã duyệt', action['res_id']==v2 and bool(tr.call(PB, 'read', [[v2], ['noi_dung']])))
        path = f'/web/content?model={PB}&id={v2}&field=tep&download=true'
        with tr.opener.open(url+path, timeout=20) as response:
            check('Tệp trực tiếp: người nhận đọc được PDF', response.read().startswith(b'%PDF'))
        try:
            outsider.opener.open(url+path, timeout=20).close()
        except urllib.error.HTTPError as error:
            check('Tệp trực tiếp: tài khoản ngoài bị từ chối', error.code in (403,404))
        else:
            raise AssertionError('Tài khoản ngoài mở được tệp')

        # Ca B riêng: tạo việc nhưng mất phản hồi, tra trước khi gửi lại.
        reset()
        v1=current(); prepare(v1); flag('mo_phong_mat_phan_hoi')
        lost=nd.call(PB,'action_duyet',[[v1]],ma_qd='QD17A')
        check('B: mất phản hồi sau ghi không trả mã việc', lost['trang_thai']=='mat_phan_hoi' and not lost['ma_viec'])
        found=nd.call(PB,'action_tra_cuu_ma',[[v1]],ma_qd='QD17A')
        check('B: tra QD17A tìm lại CV17A', found['ma_viec']=='CV17A')
        peers=[session('nguoiduyet'),session('nguoiduyet')]
        barrier=threading.Barrier(2)
        def retry(peer):
            barrier.wait(timeout=30)
            return peer.call(PB,'action_gui_lai',[[v1]],ma_qd='QD17A')
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(retry,peers))
        check('B: hai phiên gửi lại trả cùng CV17A', all(r['task_id']==found['task_id'] and r['ma_viec']=='CV17A' for r in results))
        check('B: chỉ một nhiệm vụ', nd.call('project.task','search_count',[[('ma_viec','=','CV17A')]])==1)
        v2=supplement(v1)
        for method in ('action_gui_lai','action_duyet'):
            try:
                nd.call(PB,method,[[v2]],ma_qd='QD17A')
            except RpcError as error:
                check(f'B: {method} chặn mã cũ trên bản 2', error.kind.endswith('UserError'))
            else:
                raise AssertionError('Áp được quyết định bản 1 sang bản 2')

        # Lỗi trước ghi: chờ chuyển -> chuyển lại, dashboard và danh sách khớp.
        reset(); v1=current(); prepare(v1); flag('mo_phong_loi_tao_viec')
        waiting=nd.call(PB,'action_duyet',[[v1]],ma_qd='QD-RETRY')
        check('C: lỗi trước ghi giữ Chờ chuyển', waiting['trang_thai']=='cho_chuyen' and not waiting['task_id'])
        dash=nd.call('phe_duyet.bang_dieu_khien','lay_du_lieu',[],nguoi_phu_trach_id=tr.uid)
        check('C: dashboard chờ chuyển và danh sách cùng bằng 1', dash['so_lieu']['cho_chuyen']==1 and nd.call('phe_duyet.quyet_dinh','search_count',[dash['domains']['cho_chuyen']])==1)
        nd.call(PB,'action_gui_lai',[[v1]],ma_qd='QD-RETRY')
        nd.call(PB,'action_gui_lai',[[v1]],ma_qd='QD-RETRY')
        dash=nd.call('phe_duyet.bang_dieu_khien','lay_du_lieu',[])
        check('C: sau chuyển lại hết chờ, vẫn chỉ một việc', dash['so_lieu']['cho_chuyen']==0 and nd.call('project.task','search_count',[[('ma_viec','=','CV-RETRY')]])==1)
        report['passed']=True
    finally:
        server.terminate()
        try:
            server.wait(timeout=20)
        except subprocess.TimeoutExpired:
            server.kill(); server.wait(timeout=10)
        log.close()
        Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('ALL_ACCEPTANCE_CHECKS_PASSED',len(report['checks']),flush=True)


if __name__ == '__main__':
    main()
