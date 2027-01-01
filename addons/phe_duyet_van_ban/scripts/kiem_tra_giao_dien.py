#!/usr/bin/env python3
"""Kiểm tra bố cục đăng nhập thật bằng agent-browser, không đăng nhập/đổi dữ liệu.

python kiem_tra_giao_dien.py --url http://127.0.0.1:8069/web/login
Yêu cầu agent-browser và trình duyệt đã được cài. Dùng phiên riêng, tự đóng.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8069/web/login")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    binary = shutil.which("agent-browser")
    if not binary:
        parser.error("Cần cài agent-browser trước khi chạy.")
    session = "login-layout-" + uuid.uuid4().hex[:12]

    def browser(*command):
        process = subprocess.run(
            [binary, "--session", session, "--json", *command],
            capture_output=True, text=True, encoding="utf-8", timeout=90,
        )
        if process.returncode:
            raise RuntimeError(process.stderr or process.stdout)
        result = json.loads(process.stdout)
        if not result["success"]:
            raise RuntimeError(str(result.get("error")))
        return result.get("data", {})

    users = [
        {"login": "qa_planning", "name": "Trưởng Kế hoạch", "partnerId": 0, "userId": 100001},
        {"login": "qa_clerk", "name": "Văn thư", "partnerId": 0, "userId": 100002},
        {"login": "qa_approver", "name": "Người duyệt", "partnerId": 0, "userId": 100003},
        {"login": "qa_admin", "name": "Administrator", "partnerId": 0, "userId": 100004},
    ]
    measurements = """(() => {
        const form = [...document.querySelectorAll('.oe_login_form')]
            .find(e => e.getBoundingClientRect().width > 0);
        const rect = form.getBoundingClientRect();
        const brand = document.querySelector('.vb-brand');
        const branding = brand.getBoundingClientRect();
        return {width: rect.width, left: rect.left, right: rect.right,
            scroll: form.scrollWidth, client: form.clientWidth,
            pageScroll: document.documentElement.scrollWidth,
            viewport: innerWidth, brandRight: branding.right,
            mutedReadable: [...form.querySelectorAll('em.text-muted')].every(el => {
                const rgb = getComputedStyle(el).color.match(/[\\d.]+/g).map(Number);
                return rgb.slice(0, 3).reduce((a, b) => a + b, 0) / 3 >= 150
                    && (rgb[3] ?? 1) >= 0.9;
            }),
            brandVisible: getComputedStyle(brand).display !== 'none'};
    })()""".replace("\n", " ")
    try:
        browser("open", args.url)
        checks = 0
        for width, height in [(2560, 1440), (1920, 1080), (1775, 840),
                              (1366, 768), (1100, 768), (1024, 768),
                              (768, 1024), (390, 844), (320, 640)]:
            browser("set", "viewport", str(width), str(height))
            for mode, saved in [("form", []), ("saved-users", users)]:
                value = json.dumps(json.dumps(saved, ensure_ascii=False), ensure_ascii=False)
                browser("eval", f"localStorage.setItem('web.lastConnectedUser', {value})")
                browser("reload")
                selector = "form.oe_login_form:not(.d-none)" if mode == "form" else ".o_user_switch"
                browser("wait", selector)
                sizes = browser("eval", measurements)["result"]
                assert sizes["width"] >= min(300, width - 72), (width, mode, sizes)
                assert sizes["left"] >= 0 and sizes["right"] <= width + 1, (width, mode, sizes)
                assert sizes["scroll"] <= sizes["client"] + 1, (width, mode, sizes)
                assert sizes["pageScroll"] <= width + 1, (width, mode, sizes)
                assert sizes["mutedReadable"], (width, mode, "Unreadable separator text")
                if sizes["brandVisible"]:
                    assert sizes["brandRight"] < sizes["left"], (width, mode, sizes)
                if args.screenshots and width in (1775, 390):
                    args.screenshots.mkdir(parents=True, exist_ok=True)
                    browser("screenshot", str(args.screenshots / f"login-{width}-{mode}.png"))
                checks += 1
                print(f"PASS {width}x{height} {mode}: {sizes['width']:.0f}px", flush=True)

        browser("eval", "document.querySelector('.o_user_switch .list-group-item').click()")
        browser("wait", "form.oe_login_form:not(.d-none)")
        assert browser("eval", "document.querySelector('#login').value")["result"] == "qa_planning"
        browser("eval", "document.querySelector('.o_user_switch_btn').click()")
        browser("wait", ".o_user_switch")
        browser("wait", "body.vb-lamp-on")
        browser("click", ".vb-lamp-pull")
        assert not browser("eval", "document.body.classList.contains('vb-lamp-on')")["result"]
        browser("click", ".vb-lamp-pull")
        browser("wait", "body.vb-lamp-on")
        print(f"PASS {checks} layouts + account switching + lamp toggle", flush=True)
    finally:
        browser("close")


if __name__ == "__main__":
    main()
