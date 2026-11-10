"""A pretend "other house" for trying the team on one machine (phase 7 item 8), without opening anything to the
internet: listens on 127.0.0.1:8791 and passes every request to the Server on 127.0.0.1:8790 with the headers a
Cloudflare tunnel adds (X-Forwarded-For, CF-Connecting-IP), so the Server treats it exactly like a request from
another house (api.is_local is False: no owner rights, members and Workers need their keys). A small delay on
every request stands in for the trip over the internet.

    python scripts/far_house_proxy.py [--port 8791] [--to 8790] [--delay-ms 120]
"""

from __future__ import annotations

import argparse
import http.client
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOP = {"connection", "keep-alive", "proxy-connection", "transfer-encoding", "te", "trailer", "upgrade", "host",
       "content-length"}


def handler(to: int, delay: float):
    class Far(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _pass(self) -> None:
            time.sleep(delay)
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n) if n else None
            headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
            headers.update({"X-Forwarded-For": "198.51.100.8", "CF-Connecting-IP": "198.51.100.8",
                            "X-Forwarded-Proto": "https", "Host": f"127.0.0.1:{to}"})
            c = http.client.HTTPConnection("127.0.0.1", to, timeout=120)
            try:
                c.request(self.command, self.path, body=body, headers=headers)
                r = c.getresponse()
                data = r.read()
            except OSError as e:
                self.send_error(502, f"Server not answering ({e})")
                return
            finally:
                c.close()
            self.send_response(r.status, r.reason)
            for k, v in r.getheaders():
                if k.lower() not in HOP:
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_DELETE = do_OPTIONS = do_PATCH = _pass

        def log_message(self, fmt: str, *args) -> None:
            pass

    return Far


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8791)
    ap.add_argument("--to", type=int, default=8790)
    ap.add_argument("--delay-ms", type=float, default=120)
    a = ap.parse_args()
    s = ThreadingHTTPServer(("127.0.0.1", a.port), handler(a.to, a.delay_ms / 1000))
    s.daemon_threads = True
    print(f"far house on http://127.0.0.1:{a.port} -> 127.0.0.1:{a.to} (+{a.delay_ms:.0f} ms)", flush=True)
    s.serve_forever()


if __name__ == "__main__":
    main()
