/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const THE = [
    { key: "cho_duyet", ten: "Chờ duyệt", ghi_chu: "Tồn đọng hiện tại", icon: "hourglass_empty", mau: "blue", model: "vb.den.version" },
    { key: "cho_chuyen", ten: "Chờ chuyển", ghi_chu: "Đã duyệt, chưa có nhiệm vụ", icon: "sync_alt", mau: "amber", model: "vb.quyet.dinh" },
    { key: "da_giao", ten: "Đã giao", ghi_chu: "Đã tạo nhiệm vụ", icon: "check", mau: "green", model: "vb.quyet.dinh" },
    { key: "tra_lai", ten: "Bị trả lại", ghi_chu: "Cần bản bổ sung", icon: "undo", mau: "red", model: "vb.den.version" },
    { key: "qua_han", ten: "Quá hạn", ghi_chu: "Nhiệm vụ chưa xong", icon: "warning", mau: "purple", model: "vb.quyet.dinh" },
];

function isoNgay(date) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export class VbDashboard extends Component {
    static template = "vb_den.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.the = THE;
        const nay = new Date();
        const truoc = new Date(nay);
        truoc.setDate(nay.getDate() - 30);
        this.state = proxy({ tu: isoNgay(truoc), den: isoNgay(nay), nguoi: "", data: null });
        onWillStart(() => this.tai());
    }

    async tai() {
        this.state.data = await this.orm.call("vb.dashboard", "lay_du_lieu", [], {
            tu_ngay: this.state.tu || false,
            den_ngay: this.state.den || false,
            nguoi_phu_trach_id: Number(this.state.nguoi) || false,
        });
    }

    doiLoc(truong, ev) {
        this.state[truong] = ev.target.value;
        return this.tai();
    }

    phanTram(so) {
        const max = Math.max(1, ...this.state.data.don_vi.map((d) => d.so));
        return Math.round((so / max) * 100);
    }

    moDanhSach(the) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: the.ten,
            res_model: the.model,
            views: [[false, "list"], [false, "form"]],
            domain: this.state.data.domains[the.key],
        });
    }

    moQuyetDinh(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "vb.quyet.dinh",
            res_id: id,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("vb_den.dashboard", VbDashboard);
