import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from server import toss

LIST = {"key": "S/0/2", "sig": "2027-01-04", "list": ["000001", "000002"], "names": {}, "red": ["000009"]}


class Micro(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        auth = self.headers.get("Authorization")
        Micro.seen.append(auth)
        if auth:                                   # 만료된 토큰
            self.send_response(401)
            self.end_headers()
            return
        b = json.dumps(LIST).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


class ExpiredTokenTest(unittest.TestCase):
    def test_expired_github_token_still_reads_the_morning_list(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Micro)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        home = tempfile.mkdtemp()
        open(f"{home}/token", "w").write("github_pat_expired")
        Micro.seen.clear()
        with patch.object(toss, "D", home), patch.object(toss, "log"), \
                patch.object(toss, "MICRO", f"http://127.0.0.1:{srv.server_address[1]}/micro"), \
                patch.dict("os.environ", {"HQ_MICRO_AUTH": "1"}), \
                patch.object(toss.urllib.request, "urlopen", wraps=toss.urllib.request.urlopen) as get:
            lst, names, sig, red = toss.micro_list({"list": "S/0/2"})
        self.assertEqual((lst, sig, red), (["000001", "000002"], "2027-01-04", {"000009"}))
        self.assertEqual(Micro.seen, ["Bearer github_pat_expired", None])   # 토큰으로 한 번, 없이 한 번
        self.assertFalse(any("smallcap.json" in str(c.args[0]) for c in get.call_args_list))  # 앱 목록으로 안 떨어짐


if __name__ == "__main__":
    unittest.main()
