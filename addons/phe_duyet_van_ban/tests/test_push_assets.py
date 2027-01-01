"""Check actual Odoo asset resolution and transpilation, not only the manifest."""
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBrowserPushAssets(TransactionCase):
    def test_push_override_is_compiled_after_mail_webclient(self):
        bundle = self.env['ir.qweb']._get_asset_bundle('web.assets_backend', css=False)
        urls = [asset.url for asset in bundle.javascripts]
        mail_url = '/mail/static/src/webclient/web/webclient.js'
        patch_url = '/phe_duyet_van_ban/static/src/js/disable_push.js'
        self.assertEqual(urls.count(patch_url), 1)
        self.assertGreater(urls.index(patch_url), urls.index(mail_url))
        asset = bundle.javascripts[urls.index(patch_url)]
        content = asset.minify()
        self.assertIn('@phe_duyet_van_ban/js/disable_push', content)
        self.assertIn('_subscribePush', content)
        self.assertNotIn('console.error(', content)
