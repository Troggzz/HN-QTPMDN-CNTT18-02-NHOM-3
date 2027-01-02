// Run: node --test scripts/test_tro_ly_ui.mjs
// Component-level checks against the actual source; not a browser/Owl integration test.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import test from "node:test";

const addon = new URL("../addons/phe_duyet_van_ban/", import.meta.url);
const source = fs.readFileSync(new URL("static/src/home/trang_chu.js", addon), "utf8")
    .replace(/^import .*;\r?$/gm, "").replace(/^export /gm, "");

function fixture(call) {
    const context = vm.createContext({
        Component: class {},
        registry: { category: () => ({ add() {} }) },
    });
    vm.runInContext(source + "\nthis.Subject = VbTrangChu;", context);
    const component = new context.Subject();
    component.state = { cauHoi: "Tôi có chức năng gì?", dangGui: false, traLoi: null, loi: "" };
    component.orm = { call };
    let prevented = 0;
    return { component, event: { preventDefault() { prevented++; } }, prevented: () => prevented };
}

test("blank input never calls the server", async () => {
    const f = fixture(() => assert.fail("Unexpected RPC"));
    f.component.state.cauHoi = " \n ";
    await f.component.hoiTroLy(f.event);
    assert.equal(f.prevented(), 1);
    assert.equal(f.component.state.dangGui, false);
});

test("pending request locks submission and ignores a second submit", async () => {
    let finish;
    let calls = 0;
    const f = fixture((model, method, args) => {
        calls++;
        assert.equal(model, "phe_duyet.tro_ly");
        assert.equal(method, "hoi");
        assert.deepEqual(Array.from(args), ["Tôi có chức năng gì?"]);
        return new Promise(resolve => { finish = resolve; });
    });
    f.component.state.loi = "Lỗi cũ";
    f.component.state.traLoi = { tra_loi: "Câu trả lời cũ" };
    const pending = f.component.hoiTroLy(f.event);
    assert.equal(f.component.state.dangGui, true);
    assert.equal(f.component.state.loi, "");
    assert.equal(f.component.state.traLoi, null);
    await f.component.hoiTroLy(f.event);
    assert.equal(calls, 1);
    const answer = { che_do: "huong_dan", tra_loi: "Hướng dẫn" };
    finish(answer);
    await pending;
    assert.equal(f.component.state.dangGui, false);
    assert.equal(f.component.state.traLoi, answer);
});

test("RPC failure unlocks the form and allows retry", async () => {
    let calls = 0;
    const f = fixture(async () => {
        if (++calls === 1) throw new Error("Connection lost");
        return { che_do: "huong_dan", tra_loi: "Thử lại thành công" };
    });
    await f.component.hoiTroLy(f.event);
    assert.equal(f.component.state.dangGui, false);
    assert.match(f.component.state.loi, /kiểm tra kết nối/);
    assert.equal(f.component.state.traLoi, null);
    await f.component.hoiTroLy(f.event);
    assert.equal(calls, 2);
    assert.equal(f.component.state.loi, "");
    assert.equal(f.component.state.traLoi.tra_loi, "Thử lại thành công");
});

test("fallback is preserved rather than relabeled as AI", async () => {
    const answer = { che_do: "du_phong", tra_loi: "Không phải AI", du_lieu: "Số liệu" };
    const f = fixture(async () => answer);
    await f.component.hoiTroLy(f.event);
    assert.equal(f.component.state.traLoi, answer);
    assert.equal(f.component.state.dangGui, false);
});

test("fixed templates preserve their distinct mode and have an explicit non-AI label", async () => {
    const answer = { che_do: "mau_co_dinh", tra_loi: "Mẫu tham khảo cố định (không phải AI).", du_lieu: "Số liệu" };
    const f = fixture(async () => answer);
    await f.component.hoiTroLy(f.event);
    assert.equal(f.component.state.traLoi, answer);
    const template = fs.readFileSync(new URL("static/src/home/trang_chu.xml", addon), "utf8");
    assert.match(template, /t-elif="this.state.traLoi.che_do === 'mau_co_dinh'"/);
    assert.match(template, /Mẫu tham khảo cố định — không phải AI/);
});

test("source data keeps a distinct non-AI mode and honest followup-list label", async () => {
    const answer = { che_do: "du_lieu", tra_loi: "Dữ liệu hiện tại, không phải AI.", du_lieu: "Số liệu" };
    const f = fixture(async () => answer);
    await f.component.hoiTroLy(f.event);
    assert.equal(f.component.state.traLoi, answer);
    const template = fs.readFileSync(new URL("static/src/home/trang_chu.xml", addon), "utf8");
    assert.match(template, /t-elif="this.state.traLoi.che_do === 'du_lieu'"/);
    assert.match(template, /Dữ liệu theo quyền — không phải AI/);
    assert.match(template, /Xem số liệu và danh sách theo dõi trong quyền của tôi/);
});

test("template escapes replies and binds proxy input without t-model", () => {
    const template = fs.readFileSync(new URL("static/src/home/trang_chu.xml", addon), "utf8");
    assert.doesNotMatch(template, /t-model=|t-raw=/);
    assert.match(template, /t-on-input=/);
    for (const field of ["tra_loi", "du_lieu"]) {
        assert.ok(template.includes(`t-out="this.state.traLoi.${field}"`));
    }
    assert.match(template, /Chế độ dự phòng — hướng dẫn cố định, không phải AI/);
    assert.match(template, /t-att-disabled="this.state.dangGui"/);
    assert.match(template, /aria-live="polite"/);
});

test("assistant defines its own button color outside the role panels", () => {
    const css = fs.readFileSync(new URL("static/src/css/phe_duyet.css", addon), "utf8");
    assert.match(css, /\.vb-assistant\s*\{[^}]*--vb-r:\s*#[0-9a-f]{6}/i);
});
