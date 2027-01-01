// Run with: node --test scripts/test_odoo_push.mjs
// Exercises the real Odoo patch utility and mail WebClient patch, without a DB.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import test from "node:test";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const addon = path.join(root, "addons/phe_duyet_van_ban");
const extension = path.join(addon, "static/src/js/disable_push.js");
const mailAsset = "mail/static/src/webclient/web/webclient.js";
const extensionAsset = "phe_duyet_van_ban/static/src/js/disable_push.js";

function load(context, relativePath) {
    const source = fs.readFileSync(path.join(root, relativePath), "utf8")
        .replace(/^import .*;\r?$/gm, "")
        .replace(/^export /gm, "");
    vm.runInContext(source, context, { filename: relativePath });
}

async function fixture({ permission = "granted", enableExtension = true } = {}) {
    const state = { subscriptions: 0, toasts: [], rpc: 0, events: [], permissionChange: null };
    const permissionStatus = {
        addEventListener(name, callback) { state.permissionChange = callback; },
        removeEventListener() {},
    };
    const navigator = {
        brave: { isBrave: async () => true },
        permissions: { query: async () => permissionStatus },
        serviceWorker: { getRegistration: async () => ({ pushManager: {
            getSubscription: async () => null,
            subscribe: async () => {
                state.subscriptions++;
                throw new Error("Registration failed - push service error");
            },
        } }) },
    };
    const notification = { add: (...args) => state.toasts.push(args) };
    const orm = { call: async () => { state.rpc++; return "AA"; } };
    class WebClient {
        constructor() {
            this.env = { bus: { addEventListener: (event, callback) => state.events.push({ event, callback }) } };
            this.serviceWorkerIsActivated = Promise.resolve();
        }
        setup() {}
    }
    const context = vm.createContext({
        WebClient, navigator,
        browser: { navigator, Notification: { permission }, localStorage: { getItem: () => null } },
        useService: name => ({ notification, orm })[name],
        onWillDestroy() {}, _t: value => value,
        console: { warn() {} }, atob: value => Buffer.from(value, "base64").toString("binary"),
    });
    load(context, "addons/web/static/src/core/utils/patch.js");
    load(context, `addons/${mailAsset}`);
    if (enableExtension && fs.existsSync(extension)) {
        load(context, path.relative(root, extension));
    }
    const client = new WebClient();
    client.setup();
    await Promise.resolve();
    return { client, state, notification };
}

test("baseline reproduces both Brave push warnings without the extension", async () => {
    const { client, state } = await fixture({ enableExtension: false });
    await client._subscribePush();
    assert.equal(state.subscriptions, 1);
    assert.equal(state.toasts.length, 2);
});

test("granted notification permission does not register a startup push listener", async () => {
    const { client, state } = await fixture();
    assert.equal(client._canSendNativeNotification, false);
    assert.equal(state.events.length, 0);
});

test("direct or retry subscription calls do not contact push services or display warnings", async () => {
    const { client, state } = await fixture();
    await client._subscribePush();
    await client._subscribePush(2);
    assert.equal(state.subscriptions, 0);
    assert.equal(state.rpc, 0);
    assert.equal(state.toasts.length, 0);
});

test("permission changes cannot re-enable push; normal Odoo notifications still work", async () => {
    for (const permission of ["granted", "denied", "default"]) {
        const { client, state, notification } = await fixture({ permission });
        await state.permissionChange();
        await client._subscribePush();
        assert.equal(state.subscriptions, 0);
        assert.equal(state.toasts.length, 0);
        notification.add("Saved", { type: "success" });
        assert.equal(state.toasts.length, 1);
    }
});

test("the addon manifest loads the extension explicitly after the mail patch", () => {
    const manifestPath = path.join(addon, "__manifest__.py");
    const python = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
    const manifest = fs.existsSync(manifestPath) ? JSON.parse(execFileSync(python, [
        "-X", "utf8", "-c", "import ast,json,sys; print(json.dumps(ast.literal_eval(open(sys.argv[1],encoding='utf-8').read())))",
        manifestPath,
    ], { encoding: "utf8" })) : { assets: {} };
    assert.ok((manifest.assets["web.assets_backend"] || []).some(item =>
        Array.isArray(item) && item[0] === "after" && item[1] === mailAsset && item[2] === extensionAsset));
});
