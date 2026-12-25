"""Bangun index.html (satu file mandiri) dari src/ + data, lalu dist/ (PWA, artefak deploy).

Pemakaian: python3 tools/build_data.py
- kana: tools/kana.py (211 bentuk)
- goresan: tools/cache/kvg.json (dibuat tools/fetch_kvg.py dari KanjiVG)
- kosakata: data/vocab.json (dibuat tools/build_vocab.py, lolos tools/check_vocab.py); bila belum ada -> []
  Pipeline kosakata dijalankan dulu: build_vocab -> check_vocab. Build berhenti bila check_vocab menemukan kata dengan
  kurang dari 3 contoh atau contoh tanpa romaji/EN/ID. Lewati dengan --no-vocab (memakai data/vocab.checked.json lama).
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from kana import kana_list  # noqa: E402
import build_dist  # noqa: E402


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def main():
    if '--no-vocab' not in sys.argv:
        import build_vocab
        import check_vocab
        build_vocab.main()
        if check_vocab.main() == 2:
            raise SystemExit('build dibatalkan: contoh kalimat kosakata tidak lengkap (lihat review/vocab-report.md)')
    kana = kana_list()
    kvg_all = json.load(open(os.path.join(HERE, 'cache', 'kvg.json'), encoding='utf-8'))
    vpath = os.path.join(ROOT, 'data', 'vocab.checked.json')  # hanya entri yang lolos tools/check_vocab.py
    vocab = json.load(open(vpath, encoding='utf-8')) if os.path.exists(vpath) else []
    for v in vocab:
        v.pop('datasetRomaji', None)
        for x in v.get('examples') or []:
            x.pop('filled', None)  # hanya untuk laporan
    need = set()
    for k in kana:
        need.update(k['char'])
    for v in vocab:
        need.update(c for c in v.get('writeKana', '') if c in kvg_all)
    missing = sorted(c for c in need if c not in kvg_all or not kvg_all[c])
    if missing:
        raise SystemExit('goresan hilang: ' + ''.join(missing))
    kvg = {c: kvg_all[c] for c in sorted(need)}
    data = ('const KANA=' + json.dumps(kana, ensure_ascii=False, separators=(',', ':')) + ';\n'
            + 'const KVG=' + json.dumps(kvg, ensure_ascii=False, separators=(',', ':')) + ';\n'
            + 'const VOCAB=' + json.dumps(vocab, ensure_ascii=False, separators=(',', ':')) + ';\n')
    css = read(os.path.join(ROOT, 'src', 'style.css'))
    screens = '\n'.join(read(p) for p in sorted(glob.glob(os.path.join(ROOT, 'src', 'screens', '*.html'))))
    js = '\n'.join(read(p) for p in sorted(glob.glob(os.path.join(ROOT, 'src', 'js', '*.js'))))
    html = read(os.path.join(ROOT, 'src', 'template.html'))
    for key, val in (('/*@CSS@*/', css), ('<!--@SCREENS@-->', screens), ('/*@DATA@*/', data), ('/*@JS@*/', js)):
        assert key in html, key
        html = html.replace(key, val)
    out = os.path.join(ROOT, 'index.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'index.html: {len(html.encode()) // 1024} KB, kana {len(kana)}, karakter goresan {len(kvg)}, '
          f'jumlah goresan {sum(len(v) for v in kvg.values())}, kosakata {len(vocab)}')
    build_dist.build(html)


if __name__ == '__main__':
    main()
