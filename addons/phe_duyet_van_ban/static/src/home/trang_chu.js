/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class VbTrangChu extends Component {
    static template = "phe_duyet_van_ban.TrangChu";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        const gio = new Date().getHours();
        this.chao = gio < 11 ? "Chào buổi sáng" : gio < 14 ? "Chào buổi trưa" : gio < 18 ? "Chào buổi chiều" : "Chào buổi tối";
        this.ngay = new Date().toLocaleDateString("vi-VN", { weekday: "long", day: "2-digit", month: "2-digit", year: "numeric" });
        this.state = proxy({ data: null });
        onWillStart(async () => {
            this.state.data = await this.orm.call("phe_duyet.trang_chu", "lay_du_lieu", []);
        });
    }

    mo(model, ten, domain) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            name: ten,
            res_model: model,
            views: [[false, "list"], [false, "form"]],
            domain,
        });
    }

    moBanGhi(model, id) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            res_model: model,
            res_id: id || false,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("phe_duyet_van_ban.trang_chu", VbTrangChu);
