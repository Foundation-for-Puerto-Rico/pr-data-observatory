"""The security headers the site sends on every response (site/staticwebapp.config.json, docs/azure.md "Security headers").

Azure Static Web Apps already adds Strict-Transport-Security, X-Content-Type-Options, Referrer-Policy (same-origin) and X-XSS-Protection
to every response; the config adds the rest. Framing stays open on purpose: SHARE.md tells partners how to embed the pages.
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "site" / "staticwebapp.config.json").read_text(encoding="utf-8"))


class SecurityHeaders(unittest.TestCase):
    def setUp(self):
        self.h = CFG["globalHeaders"]

    def test_csp_blocks_plugins_and_base_and_form_hijacking(self):
        csp = {d.split()[0]: d.split()[1:] for d in (x.strip() for x in self.h["Content-Security-Policy"].split(";")) if d}
        self.assertEqual(csp["object-src"], ["'none'"])
        self.assertEqual(csp["base-uri"], ["'self'"])
        self.assertEqual(csp["form-action"], ["'self'"])

    def test_csp_leaves_framing_open_for_partner_embeds(self):
        self.assertNotIn("frame-ancestors", self.h["Content-Security-Policy"])
        self.assertNotIn("X-Frame-Options", self.h)

    def test_powerful_browser_features_are_off(self):
        pp = self.h["Permissions-Policy"]
        for feature in ("camera", "microphone", "geolocation", "payment", "usb"):
            self.assertIn(f"{feature}=()", pp)

    def test_no_page_asks_for_a_feature_the_policy_turns_off(self):
        for f in list((ROOT / "site").glob("*.html")) + list((ROOT / "site" / "js").rglob("*.js")):
            text = f.read_text(encoding="utf-8", errors="replace")
            for call in ("navigator.geolocation", "getUserMedia", "PaymentRequest", "navigator.usb"):
                self.assertNotIn(call, text, f"{f.relative_to(ROOT)} uses {call}: update Permissions-Policy in site/staticwebapp.config.json")


if __name__ == "__main__":
    unittest.main()
