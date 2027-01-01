/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { WebClient } from "@web/webclient/webclient";

// This project does not use browser push. Do not start a subscription that can
// fail on Brave or machines without a push service. In-app notifications and
// the mail bus are intentionally left untouched.
patch(WebClient.prototype, {
    get _canSendNativeNotification() {
        return false;
    },

    async _subscribePush() {
        // Also guard direct/retry callers, not just the startup permission check.
    },
});
