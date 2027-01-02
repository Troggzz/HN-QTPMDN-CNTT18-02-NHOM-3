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
        this.state = proxy({ data: null, dangTai: false, loiTai: "", cauHoi: "", dangGui: false, traLoi: null, loi: "" });
        onWillStart(() => {
            // Render the loading state without waiting for the network. All RPC
            // failures are handled inside taiDuLieu, including on first load.
            this.taiDuLieu();
        });
    }

    async taiDuLieu() {
        if (this.state.dangTai) {
            return;
        }
        this.state.dangTai = true;
        this.state.loiTai = "";
        this.state.data = null;
        try {
            const data = await this.orm.call("phe_duyet.trang_chu", "lay_du_lieu", []);
            if (!data || !Array.isArray(data.vai_tro)) {
                throw new Error("Invalid home data");
            }
            this.state.data = data;
        } catch {
            this.state.loiTai = "Chưa tải được dữ liệu trang chủ. Bạn hãy kiểm tra kết nối hoặc quyền truy cập rồi thử lại.";
        } finally {
            this.state.dangTai = false;
        }
    }

    async hoiTroLy(ev) {
        ev.preventDefault();
        if (this.state.dangGui || !this.state.cauHoi.trim()) {
            return;
        }
        this.state.dangGui = true;
        this.state.loi = "";
        this.state.traLoi = null;
        try {
            this.state.traLoi = await this.orm.call("phe_duyet.tro_ly", "hoi", [this.state.cauHoi]);
        } catch {
            this.state.loi = "Chưa lấy được câu trả lời. Bạn hãy kiểm tra kết nối rồi thử lại.";
        } finally {
            this.state.dangGui = false;
        }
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
