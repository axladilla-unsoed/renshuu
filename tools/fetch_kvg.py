"""Unduh SVG KanjiVG untuk semua kana (+ karakter kana tambahan di bacaan kosakata) ke tools/cache/kvg/."""
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from kana import kana_list  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'tools', 'cache', 'kvg')
URL = 'https://raw.githubusercontent.com/KanjiVG/kanjivg/master/kanji/%05x.svg'


def chars_needed():
    chars = set()
    for k in kana_list():
        chars.update(k['char'])
    n5 = os.path.join(ROOT, 'tools', 'cache', 'n5.json')
    if os.path.exists(n5):
        for e in json.load(open(n5, encoding='utf-8')):
            for c in e['reading']:
                if 'ぁ' <= c <= 'ヺ' or c == 'ー':
                    chars.add(c)
    return sorted(chars)


def fetch(ch):
    path = os.path.join(CACHE, '%05x.svg' % ord(ch))
    if os.path.exists(path) and os.path.getsize(path) > 200:
        return open(path, encoding='utf-8').read()
    with urllib.request.urlopen(URL % ord(ch), timeout=30) as r:
        data = r.read().decode('utf-8')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(data)
    return data


def strokes(ch):
    return re.findall(r'<path[^>]*\sd="([^"]+)"', fetch(ch))


if __name__ == '__main__':
    os.makedirs(CACHE, exist_ok=True)
    out, missing = {}, []
    for ch in chars_needed():
        try:
            s = strokes(ch)
            if not s:
                missing.append(ch)
            out[ch] = s
        except Exception as ex:  # noqa: BLE001
            missing.append(ch)
            print('gagal', ch, ex)
    json.dump(out, open(os.path.join(ROOT, 'tools', 'cache', 'kvg.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('karakter', len(out), 'goresan', sum(len(v) for v in out.values()), 'hilang', missing)
