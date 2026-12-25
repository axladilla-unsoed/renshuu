"""Uji sync_server.py: python3 -m unittest server/test_sync_server.py"""
import http.client
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sync_server  # noqa: E402


def st(items, reset_at=0):
    return {'schema': 1, 'resetAt': reset_at,
            'items': {k: {'updatedAt': t, 'data': d} for k, (t, d) in items.items()}}


class ServerCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='renshuu-test-')
        self.srv = sync_server.make_server(self.dir, 0)
        self.port = self.srv.server_address[1]
        self.th = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.th.start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        shutil.rmtree(self.dir, ignore_errors=True)

    def req(self, method, path, body=None, raw=None, headers=None):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        h = {'Content-Type': 'application/json'}
        h.update(headers or {})
        c.request(method, path, body=data, headers=h)
        r = c.getresponse()
        out = r.read()
        c.close()
        return r.status, (json.loads(out) if out else None)

    def sync(self, state):
        return self.req('POST', '/api/sync', state)


class TestSync(ServerCase):
    def test_health_and_empty(self):
        self.assertEqual(self.req('GET', '/api/health'), (200, {'ok': True}))
        code, s = self.req('GET', '/api/progress')
        self.assertEqual(code, 200)
        self.assertEqual(s, {'schema': 1, 'resetAt': 0, 'items': {}})
        self.assertEqual(self.req('GET', '/nope')[0], 404)

    def test_merge_latest_wins(self):
        a = st({'read:あ': (100, {'box': 1}), 'read:い': (300, {'box': 3}), 'settings': (50, {'tol': 1})})
        code, m = self.sync(a)
        self.assertEqual(code, 200)
        b = st({'read:あ': (200, {'box': 2}), 'read:い': (250, {'box': 9}), 'write:か': (210, {'box': 1})})
        code, m = self.sync(b)
        self.assertEqual(code, 200)
        self.assertEqual(m['items']['read:あ'], {'updatedAt': 200, 'data': {'box': 2}})
        self.assertEqual(m['items']['read:い'], {'updatedAt': 300, 'data': {'box': 3}})
        self.assertIn('write:か', m['items'])
        self.assertIn('settings', m['items'])
        # tersimpan ke disk dan tetap ada setelah server dimuat ulang
        on_disk = json.load(open(os.path.join(self.dir, 'progress.json'), encoding='utf-8'))
        self.assertEqual(on_disk, m)
        self.assertEqual(sync_server.Store(self.dir).get(), m)
        self.assertEqual(self.req('GET', '/api/progress')[1], m)

    def test_tie_keeps_stored(self):
        self.sync(st({'k': (100, 'server')}))
        _, m = self.sync(st({'k': (100, 'klien')}))
        self.assertEqual(m['items']['k']['data'], 'server')

    def test_reset_tombstone(self):
        self.sync(st({'read:あ': (100, {'box': 4}), 'vocab:1': (150, {'box': 2})}))
        # perangkat A reset pada t=500, settings dicap ulang saat reset
        _, m = self.sync(st({'settings': (500, {'tol': 1})}, reset_at=500))
        self.assertEqual(m['resetAt'], 500)
        self.assertEqual(set(m['items']), {'settings'})
        # perangkat B masih punya data lama + satu jawaban baru setelah reset
        _, m = self.sync(st({'read:あ': (120, {'box': 5}), 'read:う': (600, {'box': 1})}, reset_at=0))
        self.assertEqual(m['resetAt'], 500)
        self.assertEqual(set(m['items']), {'settings', 'read:う'})

    def test_concurrent_posts(self):
        errors = []

        def worker(i):
            try:
                code, _ = self.sync(st({'read:%d' % i: (1000 + i, {'n': i}), 'shared': (1000 + i, i)}))
                if code != 200:
                    errors.append(code)
            except Exception as e:  # noqa: BLE001
                errors.append(repr(e))

        ths = [threading.Thread(target=worker, args=(i,)) for i in range(30)]
        [t.start() for t in ths]
        [t.join() for t in ths]
        self.assertEqual(errors, [])
        _, m = self.req('GET', '/api/progress')
        self.assertEqual(len([k for k in m['items'] if k.startswith('read:')]), 30)
        self.assertEqual(m['items']['shared']['data'], 29)
        on_disk = json.load(open(os.path.join(self.dir, 'progress.json'), encoding='utf-8'))
        self.assertEqual(on_disk, m)
        self.assertFalse([f for f in os.listdir(self.dir) if '.tmp' in f])

    def test_413(self):
        big = json.dumps(st({'x': (1, 'a' * (2 * 1024 * 1024 + 10))})).encode()
        code, body = self.req('POST', '/api/sync', raw=big)
        self.assertEqual(code, 413)
        self.assertEqual(self.req('GET', '/api/health')[0], 200)
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'progress.json')))

    def test_400(self):
        bad = [b'{not json', b'[]', json.dumps({'schema': 2, 'resetAt': 0, 'items': {}}).encode(),
               json.dumps({'schema': 1, 'resetAt': -1, 'items': {}}).encode(),
               json.dumps({'schema': 1, 'resetAt': 0, 'items': []}).encode(),
               json.dumps({'schema': 1, 'resetAt': 0, 'items': {'a': {'data': 1}}}).encode(),
               json.dumps({'schema': 1, 'resetAt': 0, 'items': {'a': {'updatedAt': 'x', 'data': 1}}}).encode(),
               json.dumps({'schema': 1, 'resetAt': 0, 'items': {'a': {'updatedAt': 1}}}).encode(),
               b'\xff\xfe']
        for raw in bad:
            code, body = self.req('POST', '/api/sync', raw=raw)
            self.assertEqual(code, 400, raw[:40])
            self.assertIn('error', body)
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'progress.json')))

    def test_backup_rotation(self):
        bdir = os.path.join(self.dir, 'backups')
        for d in range(1, 17):  # 16 cadangan lama
            with open(os.path.join(bdir, 'progress-2026-01-%02d.json' % d), 'w') as f:
                f.write('{}')
        self.sync(st({'a': (1, 1)}))
        today = 'progress-%s.json' % time.strftime('%Y-%m-%d')
        files = sorted(os.listdir(bdir))
        self.assertEqual(len(files), 14)
        self.assertIn(today, files)
        self.assertNotIn('progress-2026-01-01.json', files)
        self.assertIn('progress-2026-01-16.json', files)
        # cadangan hari ini = state sebelum perubahan pertama hari itu, tidak ditimpa sync berikutnya
        first = json.load(open(os.path.join(bdir, today)))
        self.sync(st({'b': (2, 2)}))
        self.assertEqual(json.load(open(os.path.join(bdir, today))), first)
        self.assertEqual(len(os.listdir(bdir)), 14)


class TestMergeUnit(unittest.TestCase):
    def test_merge_symmetry_of_union(self):
        a = st({'x': (1, 'a'), 'y': (5, 'a')})
        b = st({'x': (2, 'b'), 'z': (3, 'b')}, reset_at=2)
        m = sync_server.merge_states(a, b)
        self.assertEqual(m['resetAt'], 2)
        self.assertEqual({k: v['data'] for k, v in m['items'].items()}, {'x': 'b', 'y': 'a', 'z': 'b'})
        m2 = sync_server.merge_states(b, a)
        self.assertEqual(m, m2)


if __name__ == '__main__':
    unittest.main()
