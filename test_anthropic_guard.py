import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stderr
from io import StringIO

from novel_webui import app_factory


class GuardTest(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.app = app_factory(Path(root.name))
        self.log = StringIO()

    def request(self, peer, path="/", agent="", forwarded=""):
        status = []
        env = {"REMOTE_ADDR": peer, "PATH_INFO": path, "HTTP_USER_AGENT": agent,
               "HTTP_X_FORWARDED_FOR": forwarded}
        with redirect_stderr(self.log):
            body = b"".join(self.app(env, lambda s, h: status.append(s)))
        return status[0], body

    def test_block(self):
        for peer in ("216.73.219.255", "::ffff:34.162.230.222", "153.61.208.192",
                     "160.79.111.255", "153.61.223.255"):
            self.assertEqual(self.request(peer, "/novel/private", forwarded="127.0.0.1")[0], "403 Forbidden")
        for agent in ("claudebot", "Claude-SearchBot", "Claude-User", "Claude-Agent"):
            self.assertEqual(self.request("::1", agent=agent)[0], "403 Forbidden")
        self.assertIn("total=9 counts={'crawler_ip': 3, 'shared_ip': 2, 'agent_only': 4}", self.log.getvalue())

    def test_allow(self):
        for peer in ("127.0.0.1", "::1", "216.73.220.0", "160.79.112.0", "153.61.224.0"):
            self.assertEqual(self.request(peer, forwarded="216.73.216.1")[0], "200 OK")
        status, body = self.request("216.73.216.1", "/robots.txt", "ClaudeBot")
        self.assertEqual(status, "200 OK")
        self.assertEqual(body.count(b"Disallow: /"), 4)
        self.assertEqual(self.log.getvalue(), "")
