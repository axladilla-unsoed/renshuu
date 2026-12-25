"""Bangun data/vocab.json dari OpenJLPT N5 + terjemahan ID (tools/translations/*.tsv).

Bagian Jepang (kata, bacaan, kanji, contoh kalimat) diambil apa adanya dari OpenJLPT.
Bentuk -masu/kasual dibuat deterministik (tools/vocab_lib.py). Romaji dibuat otomatis dari kana.
Terjemahan ID (arti, alternatif, kategori, kalimat contoh) ditulis manual per batch kategori di tools/translations/.
Format TSV: index_openjlpt <TAB> kategori <TAB> arti <TAB> alternatif;dipisah;titik-koma <TAB> terjemahan contoh

Contoh kalimat (3-4 per kata, field `examples`): dipilih tools/select_examples.py (Tatoeba dari seluruh OpenJLPT,
lalu furigana dilengkapi dari kamus bacaan), sisanya kalimat kana buatan AI dari tools/examples_ai/*.tsv.
Terjemahan ID contoh Tatoeba tambahan: tools/translations/examples/*.tsv. Romaji AI: tools/examples_ai/romaji.tsv.

Pemakaian: python3 tools/build_vocab.py   (unduh n5..n1.json ke tools/cache bila belum ada)
"""
import glob
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import vocab_lib as V  # noqa: E402
import examples_lib as X  # noqa: E402
import select_examples  # noqa: E402
from kana import kana_to_romaji  # noqa: E402

N5_URL = 'https://raw.githubusercontent.com/evanclan/OpenJLPT/main/data/json/vocab/n5.json'
CATS = ['greeting', 'number', 'time', 'people', 'body', 'food', 'place', 'verb', 'adjective', 'question',
        'demonstrative', 'adverb', 'other']
# catatan untuk entri yang arti Inggrisnya di OpenJLPT jelas tidak cocok dengan kata/contohnya
NOTES = {
    'せっけん': 'Arti Inggris di OpenJLPT tertulis "economy", padahal せっけん (石鹸) dan kalimat contohnya berarti sabun. Arti Indonesia mengikuti kalimat contoh',
}


def load_n5():
    p = os.path.join(HERE, 'cache', 'n5.json')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(N5_URL, p)
    return json.load(open(p, encoding='utf-8'))


def load_translations():
    rows = {}
    for f in sorted(glob.glob(os.path.join(HERE, 'translations', '*.tsv'))):
        for line in open(f, encoding='utf-8').read().split('\n'):
            if not line.strip():
                continue
            idx, cat, meaning, alts, exid = line.split('\t')
            rows[int(idx)] = dict(category=cat, meaning=meaning.strip(),
                                  altMeanings=[a.strip() for a in alts.split(';') if a.strip()],
                                  exid=exid.strip(), batch=os.path.basename(f))
    return rows


def main():
    n5 = load_n5()
    tr = load_translations()
    V.WORDS.update(e['reading'] for e in n5 if len(e['reading']) >= 2 and all(V.is_hira(c) for c in e['reading']))
    V.WORDS.update(['わたし', 'かれ', 'かのじょ', 'そう', 'それら', 'これら', 'あれら', 'わたしたち', 'あなたたち', 'ぼく'])
    out, flags = [], []
    # terjemahan ID per id Tatoeba: contoh lama (tools/translations/*.tsv kolom 5) + tools/translations/examples/
    ex_id = {}
    for i, e in enumerate(n5):
        ex0, _, _ = V.pick_example(e)
        if ex0 and ex0.get('tatoeba_id'):
            ex_id[ex0['tatoeba_id']] = tr[i]['exid']
    ex_id.update(X.load_ex_translations())
    select_examples.main()
    sel = json.load(open(select_examples.OUT, encoding='utf-8'))
    ai_rows = X.load_ai()
    ai_romaji = X.load_ai_romaji()
    stats = dict(tatoeba_complete=0, tatoeba_filled=0, tatoeba_ai_romaji=0, ai=0)
    seen_ai = set()
    ids = {e['id'] for e in n5}
    for k in ai_rows:
        if k not in ids:
            raise SystemExit(f'tools/examples_ai: id kosakata tidak dikenal {k}')
    for i, e in enumerate(n5):
        t = tr[i]
        fm = V.forms(e)
        exs = []
        for x in sel[e['id']]:
            tid = x['tatoeba']
            if x['status'] == 'none':
                if tid not in ai_romaji:
                    raise SystemExit(f'romaji AI belum ada untuk Tatoeba #{tid}: {x["ja"]} (tools/examples_ai/romaji.tsv)')
                ro, rai = ai_romaji[tid], True
                stats['tatoeba_ai_romaji'] += 1
            else:
                ro, rai = V.sentence_romaji(x['furigana']), False
                stats['tatoeba_' + x['status']] += 1
            if tid not in ex_id:
                raise SystemExit(f'terjemahan ID belum ada untuk Tatoeba #{tid}: {x["en"]} (tools/translations/examples/)')
            exs.append(dict(ja=x['ja'], romaji=ro, en=x['en'], id=ex_id[tid], source='tatoeba', romajiAI=rai, tatoeba=tid,
                            **({'filled': True} if x['status'] == 'filled' else {})))
        for row in ai_rows.get(e['id'], []):
            if len(exs) >= X.MAX_EX:
                break
            if len(exs) >= X.TARGET:
                break  # AI hanya pengisi sampai 3
            probs = X.check_ai_row(e, row)
            disp = X.ai_display(row['ja'])
            if disp in seen_ai or any(disp.replace(' ', '') == x['ja'] for x in exs):
                probs.append('kalimat ganda')
            seen_ai.add(disp)
            if probs:
                raise SystemExit(f'{row["file"]}:{row["line"]}: ' + '; '.join(probs))
            exs.append(dict(ja=X.ai_display(row['ja']), romaji=X.ai_romaji(row['ja']), en=row['en'], id=row['id'], source='ai', romajiAI=False))
            stats['ai'] += 1
        flag = None if exs else 'tidak ada contoh'
        if flag:
            flags.append((e['word'], flag))
        kanji = e['word'] if any(V.is_kanji(c) for c in e['word']) else ''
        entry = dict(
            id=e['id'], word=fm['word'], kanji=kanji, romaji=fm['romaji'], casual=fm['casual'], wordCasual=fm['wordCasual'],
            meaning=t['meaning'], altMeanings=t['altMeanings'], en='; '.join(e['meanings']),
            type=fm['type'], pos=e['pos'], category=t['category'], examples=exs,
            writeKana=e['reading'], writeRomaji=V.reading_romaji(e['reading']),
            source=f"OpenJLPT N5 (JMdict {e['jmdict_id']})",
            datasetRomaji=e['romaji'],
        )
        if e['reading'] in NOTES:
            entry['note'] = NOTES[e['reading']]
        if flag:
            entry['exampleNote'] = flag
        out.append(entry)
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, 'data', 'vocab.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(stats, open(os.path.join(ROOT, 'data', 'examples_stats.json'), 'w'), indent=1)
    print('kosakata', len(out), 'contoh', sum(len(v['examples']) for v in out), stats)


if __name__ == '__main__':
    main()
