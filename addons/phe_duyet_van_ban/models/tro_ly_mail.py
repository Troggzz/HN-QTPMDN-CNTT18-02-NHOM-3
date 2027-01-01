"""Thay tour emoji bằng trợ lý, chỉ trong chat riêng với bot của người dùng đề tài."""
from markupsafe import Markup

from odoo import models
from odoo.tools import html2plaintext

from .tro_ly import VAI_TRO


class ResUsers(models.Model):
    _inherit = "res.users"

    def _dt17_dung_tro_ly(self):
        self.ensure_one()
        user = self.with_user(self.id).sudo(False)
        return bool(user.active and not user.share and any(user.has_group(g) for g, *_ in VAI_TRO))

    def _dt17_tat_huong_dan(self):
        self.ensure_one()
        if self._dt17_dung_tro_ly() and self.odoobot_state != "disabled":
            # Narrow sudo: only current user's technical onboarding state, never role/data permissions.
            self.sudo().write({"odoobot_state": "disabled", "odoobot_failed": False})
            user = self.with_user(self.id).sudo(False)
            bot = user.env.ref("base.partner_root")
            channels = user.env["discuss.channel"].search([
                ("channel_type", "=", "chat"), ("channel_member_ids.partner_id", "=", user.partner_id.id),
                ("channel_member_ids.partner_id", "=", bot.id),
            ])
            for channel in channels:
                if (len(channel.channel_member_ids) == 2
                        and set(channel.channel_member_ids.partner_id.ids) == {user.partner_id.id, bot.id}):
                    # Unpin this bot chat once; do not delete messages or touch any other conversations.
                    channel.action_unfollow()

    def _on_webclient_bootstrap(self):
        self._dt17_tat_huong_dan()
        return super()._on_webclient_bootstrap()

    def _init_odoobot(self):
        if self._dt17_dung_tro_ly():
            self._dt17_tat_huong_dan()
            return False
        return super()._init_odoobot()


class MailBot(models.AbstractModel):
    _inherit = "mail.bot"

    def _get_answer(self, channel, body, message, command=False):
        user = self.env.user.with_user(self.env.uid).sudo(False)
        if not user._dt17_dung_tro_ly():
            return super()._get_answer(channel, body, message, command=command)
        # Never post the private assistant context in a group, channel or another user's chat.
        current = channel.with_user(user).sudo(False)
        current.check_access("read")
        bot = user.env.ref("base.partner_root")
        if (current.channel_type != "chat"
                or len(current.channel_member_ids) != 2
                or set(current.channel_member_ids.partner_id.ids) != {user.partner_id.id, bot.id}
                or (message and message.author_id != user.partner_id)):
            return False
        if command and command != "help":
            return False
        question = "hướng dẫn" if command else html2plaintext(str(message.body or "")).strip()
        if not question:
            return Markup("Bạn hãy nhập câu hỏi bằng tiếng Việt. Trợ lý không đọc tệp đính kèm trong chat.")
        if len(question) > 1500:
            return Markup("Câu hỏi quá dài. Bạn hãy gửi tối đa 1.500 ký tự mỗi lần.")
        result = self.env["phe_duyet.tro_ly"].with_user(user).sudo(False).hoi(question)
        # Escape all model/user/record text. Newlines are the only generated HTML.
        text = result["tra_loi"] + "\n\n" + result["du_lieu"]
        return Markup("<br/>").join(Markup.escape(line) for line in text.splitlines())
