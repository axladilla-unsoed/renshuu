#!/usr/bin/env python3
"""Server uji lokal: sajikan dist/ dan teruskan /api/* ke sync server (meniru Caddy).

  python3 server/sync_server.py  (RENSHUU_DATA=/tmp/x RENSHUU_PORT=8097)
  python3 tools/dev_server.py    (http://localhost:8099, env DEV_PORT, SYNC_PORT)
"""
import http.client
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')
SYNC_PORT = int(os.environ.get('SYNC_PORT', '8097'))


class H(SimpleHTTPRequestHandler):
    extensions_map = dict(SimpleHTTPRequestHandler.extensions_map,
                          **{'.webmanifest': 'application/manifest+json', '.js': 'text/javascript'})

    def end_headers(self):
        if not self.path.startswith('/api/'):
            self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def _proxy(self):
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n) if n else None
        try:
            c = http.client.HTTPConnection('127.0.0.1', SYNC_PORT, timeout=15)
            c.request(self.command, self.path, body=body,
                      headers={'Content-Type': self.headers.get('Content-Type', 'application/json')})
            r = c.getresponse()
            data = r.read()
        except OSError:
            self.send_response(502)
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        self.send_response(r.status)
        for k in ('Content-Type', 'Cache-Control'):
            if r.getheader(k):
                self.send_header(k, r.getheader(k))
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith('/api/'):
            return self._proxy()
        return super().do_GET()

    def do_POST(self):
        if self.path.startswith('/api/'):
            return self._proxy()
        self.send_error(405)


if __name__ == '__main__':
    port = int(os.environ.get('DEV_PORT', '8099'))
    srv = ThreadingHTTPServer(('127.0.0.1', port), partial(H, directory=DIST))
    print('dist/ di http://localhost:%d, /api -> 127.0.0.1:%d' % (port, SYNC_PORT), flush=True)
    srv.serve_forever()
