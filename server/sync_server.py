#!/usr/bin/env python3
"""Renshū sync server: menyimpan dan menggabungkan progress antar perangkat.

Python 3 stdlib saja. Tanpa autentikasi (basic_auth di Caddy), jadi hanya bind ke loopback.

Env:
  RENSHUU_PORT  port (default 8097)
  RENSHUU_DATA  direktori data (default /srv/renshuu-data)
  RENSHUU_HOST  host bind (default 127.0.0.1, sebaiknya tidak diubah)

Endpoint:
  GET  /api/health    -> {"ok": true}
  GET  /api/progress  -> state lengkap
  POST /api/sync      body = state klien -> server menggabungkan, menyimpan, mengembalikan state gabungan

State: {"schema": 1, "resetAt": <ms>, "items": {<key>: {"updatedAt": <ms>, "data": <json>}}}
Aturan gabung (sama persis dengan klien, lihat src/js/01-store.js):
  resetAt = max kedua sisi; per key ambil item dengan updatedAt lebih besar (seri: sisi pertama,
  di server = data tersimpan); lalu buang item yang updatedAt < resetAt.
"""
import json
import os
import shutil
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCHEMA = 1
MAX_BODY = 2 * 1024 * 1024
KEEP_BACKUPS = 14
MAX_KEY_LEN = 200


class BadState(ValueError):
    pass


def empty_state():
    return {'schema': SCHEMA, 'resetAt': 0, 'items': {}}


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v >= 0


def validate_state(obj):
    """Kembalikan state bersih {schema, resetAt, items} atau lempar BadState."""
    if not isinstance(obj, dict):
        raise BadState('state harus objek JSON')
    if obj.get('schema') != SCHEMA:
        raise BadState('schema harus %d' % SCHEMA)
    reset_at = obj.get('resetAt', 0)
    if not _is_num(reset_at):
        raise BadState('resetAt harus angka >= 0')
    items = obj.get('items')
    if not isinstance(items, dict):
        raise BadState('items harus objek')
    clean = {}
    for key, it in items.items():
        if not isinstance(key, str) or not key or len(key) > MAX_KEY_LEN:
            raise BadState('key item tidak valid')
        if not isinstance(it, dict) or not _is_num(it.get('updatedAt')) or 'data' not in it:
            raise BadState('item %r harus {updatedAt, data}' % key[:40])
        clean[key] = {'updatedAt': it['updatedAt'], 'data': it['data']}
    return {'schema': SCHEMA, 'resetAt': reset_at, 'items': clean}


def merge_states(a, b):
    """Gabung dua state. Seri updatedAt -> item dari a dipertahankan."""
    reset_at = max(a.get('resetAt', 0), b.get('resetAt', 0))
    items = dict(a['items'])
    for key, it in b['items'].items():
        cur = items.get(key)
        if cur is None or it['updatedAt'] > cur['updatedAt']:
            items[key] = it
    items = {k: v for k, v in items.items() if v['updatedAt'] >= reset_at}
    return {'schema': SCHEMA, 'resetAt': reset_at, 'items': items}


def log(msg):
    sys.stderr.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg))
    sys.stderr.flush()


class Store:
    def __init__(self, data_dir):
        self.dir = data_dir
        self.path = os.path.join(data_dir, 'progress.json')
        self.backup_dir = os.path.join(data_dir, 'backups')
        self.lock = threading.Lock()
        os.makedirs(self.backup_dir, exist_ok=True)
        self.state = self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return empty_state()
        try:
            with open(self.path, encoding='utf-8') as f:
                return validate_state(json.load(f))
        except (ValueError, OSError) as e:
            aside = self.path + '.corrupt-%d' % int(time.time())
            os.replace(self.path, aside)
            log('progress.json rusak (%s), dipindah ke %s, mulai kosong' % (e, aside))
            return empty_state()

    @staticmethod
    def _write_atomic(path, obj):
        tmp = '%s.tmp-%d-%d' % (path, os.getpid(), threading.get_ident())
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)

    def _backup(self, new_state, today=None):
        """Salinan harian: progress-YYYY-MM-DD.json = state sebelum perubahan pertama hari itu."""
        today = today or time.strftime('%Y-%m-%d')
        dest = os.path.join(self.backup_dir, 'progress-%s.json' % today)
        if not os.path.exists(dest):
            if os.path.exists(self.path):
                tmp = dest + '.tmp'
                shutil.copyfile(self.path, tmp)
                os.replace(tmp, dest)
            else:
                self._write_atomic(dest, new_state)
        files = sorted(f for f in os.listdir(self.backup_dir)
                       if f.startswith('progress-') and f.endswith('.json'))
        for old in files[:-KEEP_BACKUPS]:
            try:
                os.remove(os.path.join(self.backup_dir, old))
            except OSError:
                pass

    def get(self):
        with self.lock:
            return self.state

    def sync(self, incoming):
        with self.lock:
            merged = merge_states(self.state, incoming)
            if merged != self.state or not os.path.exists(self.path):
                self._backup(merged)
                self._write_atomic(self.path, merged)
                self.state = merged
            return self.state


class Handler(BaseHTTPRequestHandler):
    server_version = 'RenshuuSync/1'
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *args):
        log('%s %s' % (self.address_string(), fmt % args))

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _route(self):
        return self.path.split('?', 1)[0].rstrip('/')

    def do_GET(self):
        p = self._route()
        if p == '/api/health':
            self._send(200, {'ok': True})
        elif p == '/api/progress':
            self._send(200, self.server.store.get())
        elif p == '/api/sync':
            self._send(405, {'error': 'gunakan POST'})
        else:
            self._send(404, {'error': 'tidak ditemukan'})

    def do_POST(self):
        p = self._route()
        if p != '/api/sync':
            self._send(404 if p not in ('/api/health', '/api/progress') else 405, {'error': 'tidak ditemukan'})
            return
        try:
            length = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            length = -1
        if length < 0:
            self.close_connection = True
            self._send(400, {'error': 'Content-Length tidak valid'})
            return
        if length > MAX_BODY:
            self.close_connection = True
            if length <= 8 * MAX_BODY:  # buang body supaya klien sempat membaca respons
                left = length
                while left > 0:
                    chunk = self.rfile.read(min(65536, left))
                    if not chunk:
                        break
                    left -= len(chunk)
            self._send(413, {'error': 'body lebih dari 2 MB'})
            return
        raw = self.rfile.read(length)
        try:
            incoming = validate_state(json.loads(raw.decode('utf-8')))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send(400, {'error': 'JSON tidak valid'})
            return
        except BadState as e:
            self._send(400, {'error': str(e)})
            return
        try:
            merged = self.server.store.sync(incoming)
        except OSError as e:
            log('gagal menyimpan: %s' % e)
            self._send(500, {'error': 'gagal menyimpan'})
            return
        self._send(200, merged)


class SyncHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128  # default 5 terlalu kecil untuk banyak sync bersamaan
    store = None


def make_server(data_dir, port, host='127.0.0.1'):
    srv = SyncHTTPServer((host, port), Handler)
    srv.store = Store(data_dir)
    return srv


def main():
    port = int(os.environ.get('RENSHUU_PORT', '8097'))
    data_dir = os.environ.get('RENSHUU_DATA', '/srv/renshuu-data')
    host = os.environ.get('RENSHUU_HOST', '127.0.0.1')
    srv = make_server(data_dir, port, host)
    log('renshuu sync di http://%s:%d, data %s' % (host, port, data_dir))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == '__main__':
    main()
