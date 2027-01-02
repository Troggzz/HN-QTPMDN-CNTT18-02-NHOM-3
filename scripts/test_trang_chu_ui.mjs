// Run: node --test scripts/test_trang_chu_ui.mjs
// Exercises the actual component's startup/retry logic, not Owl rendering.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import test from "node:test";

const source = fs.readFileSync(new URL("../addons/phe_duyet_van_ban/static/src/home/trang_chu.js", import.meta.url), "utf8")
    .replace(/^import .*;\r?$/gm, "").replace(/^export /gm, "");

function fixture(call) {
    let start;
    const context = vm.createContext({
        Component: class {},
        proxy: (value) => value,
        onWillStart: (callback) => { start = callback; },
        useService: (name) => {
            if (name === "orm") {
                return { call };
            }
            assert.equal(name, "action");
            return {};
        },
        registry: { category: () => ({ add() {} }) },
    });
    vm.runInContext(source + "\nthis.Subject = VbTrangChu;", context);
    const component = new context.Subject();
    component.setup();
    return { component, start: () => start() };
}

function deferred() {
    let resolve;
    let reject;
    const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
    return { promise, resolve, reject };
}

const home = { ten: "Tài khoản thử", vai_tro: [] };

test("startup does not block rendering while the home request is pending", async () => {
    const request = deferred();
    const f = fixture((model, method, args) => {
        assert.equal(model, "phe_duyet.trang_chu");
        assert.equal(method, "lay_du_lieu");
        assert.equal(args.length, 0);
        return request.promise;
    });
    const hookResult = f.start();
    assert.equal(hookResult, undefined, "Owl must be able to render the loading state before RPC finishes");
    assert.equal(f.component.state.dangTai, true);
    assert.equal(f.component.state.data, null);
    request.resolve(home);
    // The VM and fixture use separate Promise realms; drain their microtasks.
    await new Promise(setImmediate);
    assert.equal(f.component.state.data, home);
    assert.equal(f.component.state.dangTai, false);
});

test("home network failure becomes a retryable state without exposing internal details", async () => {
    const f = fixture(async () => { throw new Error("PRIVATE-server-debug-information"); });
    await f.component.taiDuLieu();
    assert.equal(f.component.state.data, null);
    assert.equal(f.component.state.dangTai, false);
    assert.match(f.component.state.loiTai, /thử lại/i);
    assert.doesNotMatch(f.component.state.loiTai, /PRIVATE|debug|Error/);
});

test("an explicit retry recovers authorized data and clears the failure", async () => {
    let calls = 0;
    const f = fixture(async () => {
        if (++calls === 1) {
            throw new Error("offline");
        }
        return home;
    });
    await f.component.taiDuLieu();
    assert.ok(f.component.state.loiTai);
    await f.component.taiDuLieu();
    assert.equal(calls, 2);
    assert.equal(f.component.state.data, home);
    assert.equal(f.component.state.loiTai, "");
    assert.equal(f.component.state.dangTai, false);
});

test("repeated retries cannot start parallel home requests", async () => {
    const request = deferred();
    let calls = 0;
    const f = fixture(() => { calls++; return request.promise; });
    const first = f.component.taiDuLieu();
    await f.component.taiDuLieu();
    assert.equal(calls, 1);
    assert.equal(f.component.state.dangTai, true);
    request.resolve(home);
    await first;
    assert.equal(f.component.state.data, home);
    assert.equal(f.component.state.dangTai, false);
});

test("failed reloading cannot leave stale role data visible", async () => {
    const request = deferred();
    const f = fixture(() => request.promise);
    f.component.state.data = home;
    const result = f.component.taiDuLieu();
    assert.equal(f.component.state.data, null);
    request.reject(new Error("permission or connection failure"));
    await result;
    assert.equal(f.component.state.data, null);
    assert.ok(f.component.state.loiTai);
});

test("an account with no role is valid data, not a transport error", async () => {
    const f = fixture(async () => home);
    await f.component.taiDuLieu();
    assert.equal(f.component.state.data, home);
    assert.equal(f.component.state.loiTai, "");
});

test("missing or invalid top-level role data produces an explicit error instead of a broken render", async () => {
    for (const response of [null, false, {}, { ten: "Thử", vai_tro: null }, { vai_tro: {} }]) {
        const f = fixture(async () => response);
        await f.component.taiDuLieu();
        assert.equal(f.component.state.data, null);
        assert.equal(f.component.state.dangTai, false);
        assert.ok(f.component.state.loiTai);
    }
});
