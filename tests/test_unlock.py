"""Offline regression checks. No live endpoints or account data."""
import contextlib
import io
import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import unlock


class DetectionTests(unittest.TestCase):
    def test_signals(self):
        samples = [
            ("google",302,"https://www.google.com.hk/?pref=hkredirect","","疑似送中"),
            ("google",302,"https://www.google.com/sorry/index","","需验证"),
            ("claude",403,"","<title>Just a moment...</title>","需验证"),
            ("openai",403,"",'{"code":"unsupported_country_region_territory"}',"地区限制"),
            ("openai",401,"","Missing bearer authentication","需密钥"),
            ("yt",200,"",'"GL":"JP" Plans starting from ¥100/month',"有报价"),
            ("yt",200,"","YouTube Premium is not available in your country","地区限制"),
            ("nf1",200,"",'"metaData":{"isAvailable":false}',"片目不可用"),
            ("nf2",200,"",'"metaData":{"isAvailable":true}',"片目可用"),
            ("nf3",200,"","<title>Watch Friends</title>","未判定"),
            ("bbc",200,"","<script>not available in your region</script><title>BBC</title>","仅网页"),
            ("tubi",200,"","not available in your region","地区提示"),
            ("chatgpt",403,"","Forbidden","拒绝访问"),
        ]
        for k, code, url, body, status in samples:
            with self.subTest(site=k, code=code, status=status):
                self.assertEqual(unlock.classify(k, code, url, body, 0)[0], status)

    def test_catalog(self):
        self.assertEqual(len(unlock.SITES), 67)
        for group, _, url in unlock.SITES.values():
            self.assertIn(group, unlock.GROUPS)
            self.assertTrue(url.startswith("https://"))

    def test_no_proxy_fallback(self):
        args = SimpleNamespace(timeout=3, ip="4")
        failed = SimpleNamespace(stdout=b"\n000\t0.012\thttps://example.com/\t",returncode=7)
        with patch("unlock.subprocess.run", return_value=failed) as run:
            response = unlock.fetch("https://example.com/", unlock.WARP, args)
            self.assertEqual(response[-1], 7)
            self.assertEqual(run.call_count, 1)
            argv = run.call_args[0][0]
            self.assertEqual(argv[argv.index("--proxy")+1], unlock.WARP)
            self.assertEqual(argv[argv.index("--noproxy")+1], "")
            self.assertNotIn("-4", argv)

    def test_compare_json_privacy(self):
        def simulate(url, proxy, args, follow=True):
            if "cdn-cgi" in url:
                return 200, 12, url, "ip=192.0.2.1\nloc=JP\ncolo=NRT\nwarp=off\n", 0
            return 200, 20, url, "<title>Google</title>", 0
        argv = ["unlock.py","--compare","--only","google","--json","-","--mask-ip","--quiet"]
        with patch.object(sys,"argv",argv), patch("unlock.fetch",side_effect=simulate):
            data=io.StringIO()
            with contextlib.redirect_stdout(data):
                self.assertEqual(unlock.main(),0)
            self.assertNotIn("192.0.2.1",data.getvalue())
            self.assertEqual(len(json.loads(data.getvalue())["routes"]),2)


if __name__=="__main__":
    unittest.main()
