"""Pilih 3-4 contoh kalimat per kata N5 -> tools/cache/examples_select.json (dibaca tools/build_vocab.py).

Urutan sumber (SPEC.md bagian contoh kosakata):
 1. Tatoeba dari seluruh OpenJLPT (contoh N5..N1 digabung) yang memuat kata, furigana lengkap, terpendek dulu.
 2. Tatoeba yang furigananya dilengkapi deterministik dari kamus bacaan dataset (tools/examples_lib.py).
 3. Tatoeba milik kata itu sendiri (contoh N5-nya) yang romajinya tetap tidak bisa dibuat -> romaji AI (ditandai).
 4. Kalimat buatan AI berhuruf kana saja (tools/examples_ai/*.tsv), ditandai.
Contoh yang sekarang dipakai (terjemahan ID sudah ada) didahulukan bila lolos tahap 1 atau 2.

Indeks dibangun sekali (Corpus: satu string gabungan, find per pola), status furigana di-cache di
tools/cache/examples_pool.json. Pemakaian: python3 tools/select_examples.py  (beberapa detik)
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import examples_lib as X  # noqa: E402
import vocab_lib as V  # noqa: E402

CACHE = os.path.join(HERE, 'cache')
POOL_CACHE = os.path.join(CACHE, 'examples_pool.json')
OUT = os.path.join(CACHE, 'examples_select.json')
# kalimat yang lolos pencocokan otomatis tetapi memakai kata lain yang bunyinya sama (ditinjau manual)
KANA_OK = {'温い', '賑やか'}
EXCLUDE = {('そこ', 'そこ知らずの相場だ。'), ('そば', 'すぐそこでそばを立ち食いしてきた。')}


def build_pool(levels):
    src = [os.path.join(CACHE, lv + '.json') for lv in X.LEVELS] + [os.path.join(HERE, 'examples_lib.py')]
    stamp = max(os.path.getmtime(p) for p in src)
    if os.path.exists(POOL_CACHE) and os.path.getmtime(POOL_CACHE) > stamp:
        return json.load(open(POOL_CACHE, encoding='utf-8'))
    pool = X.pool_from(levels)
    rd = X.ReadingDict(levels, pool)
    for s in pool:
        f = s.get('furigana') or s['ja']
        if V.furigana_ok(f):
            s['status'], s['full'] = 'complete', f
        else:
            g = X.fill_furigana(s, rd)
            s['status'], s['full'] = ('filled', g) if g else ('none', f)
    json.dump(pool, open(POOL_CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    return pool


def main():
    t0 = time.time()
    levels = X.load_all()
    n5 = levels['n5']
    pool = build_pool(levels)
    t1 = time.time()
    parsed = [X.parse(s['full']) for s in pool]
    corpus = X.Corpus([p[1] for p in parsed])
    by_tid = {s.get('tatoeba_id'): i for i, s in enumerate(pool) if s.get('tatoeba_id')}
    readings = {}
    for e in n5:
        readings.setdefault(e['reading'], set()).add(e['word'])
    rank = {'complete': 0, 'filled': 1}
    out = {}
    for e in n5:
        pats = X._patterns(e)
        # kata berkanji: hanya cocok lewat kanji (bacaan dicek) atau kana >= 3 huruf untuk kata benda;
        # stem kana pendek (あく, かす, き) terlalu sering bagian kata lain
        # pengecualian: bentuk kana tercantum di other_forms, atau kata di KANA_OK, dan bukan homofon
        kana_alt = any(f and all(V.is_hira(c) for c in f) for f in e.get('other_forms') or [])
        adj3 = e['word'] in KANA_OK  # ditinjau manual: bentuk kananya tidak bentrok dengan kata lain
        homo = any(V.is_kanji(c) for c in e['word']) and not ((kana_alt or adj3) and len(readings[e['reading']]) == 1)
        cand = set()
        for p in pats:
            cand |= corpus.find(p[0])
        if any(V.is_kanji(c) for c in e['word']) and len(e['reading']) >= 3:
            cand |= corpus.find(e['reading'])
        hits = [i for i in cand if X.contains(e, pool[i]['full'], pats, parsed[i], kana_ok=not homo)]
        hits = [i for i in hits if (e['reading'], pool[i]['ja']) not in EXCLUDE and not X.bang(pool[i])]
        ok = [i for i in hits if pool[i]['status'] in rank]
        ex0, _, _ = V.pick_example(e)  # contoh yang dipakai sebelumnya (terjemahan ID-nya sudah ada)
        first = by_tid.get(ex0.get('tatoeba_id')) if ex0 else None
        ok.sort(key=lambda i: (X.bang(pool[i]), rank[pool[i]['status']], len(pool[i]['ja']), pool[i].get('tatoeba_id') or 0))
        chosen, seen = [], set()
        if first is not None and first in ok:
            chosen.append(first)
        for i in ok:
            if len(chosen) >= X.TARGET:
                break
            if i not in chosen and pool[i]['ja'] not in seen:
                chosen.append(i)
            seen.add(pool[i]['ja'])
        # contoh lama yang romajinya tidak bisa dibuat: tetap dipertahankan bila kurang dari 3 (romaji AI)
        own = [x.get('tatoeba_id') for x in e.get('examples') or []]
        if len(chosen) < X.TARGET:
            for i in sorted([by_tid[t] for t in own if t in by_tid and by_tid[t] in hits and by_tid[t] not in chosen],
                            key=lambda i: (i != first, len(pool[i]['ja']))):
                if len(chosen) >= X.TARGET:
                    break
                chosen.append(i)
        out[e['id']] = [dict(tatoeba=pool[i].get('tatoeba_id'), ja=pool[i]['ja'], furigana=pool[i]['full'], en=pool[i]['en'],
                             status=pool[i]['status'], level=pool[i]['level']) for i in chosen]
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    from collections import Counter
    st = Counter(x['status'] for v in out.values() for x in v)
    nc = Counter(min(len(v), 3) for v in out.values())
    print(f'pool {len(pool)} (lengkap {sum(s["status"]=="complete" for s in pool)}, dilengkapi {sum(s["status"]=="filled" for s in pool)}, '
          f'tidak {sum(s["status"]=="none" for s in pool)}); waktu pool {t1-t0:.1f}s, cocok {time.time()-t1:.1f}s')
    print('contoh terpilih per status', dict(st), 'kata per jumlah contoh Tatoeba', dict(sorted(nc.items())))


if __name__ == '__main__':
    main()
