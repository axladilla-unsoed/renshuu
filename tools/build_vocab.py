"""Bangun data/vocab.json dari OpenJLPT N5 + terjemahan ID (tools/translations/*.tsv).

Bagian Jepang (kata, bacaan, kanji, contoh kalimat) diambil apa adanya dari OpenJLPT.
Bentuk -masu/kasual dibuat deterministik (tools/vocab_lib.py). Romaji dibuat otomatis dari kana.
Terjemahan ID (arti, alternatif, kategori, kalimat contoh) ditulis manual per batch kategori di tools/translations/.
Format TSV: index_openjlpt <TAB> kategori <TAB> arti <TAB> alternatif;dipisah;titik-koma <TAB> terjemahan contoh

Pemakaian: python3 tools/build_vocab.py   (unduh n5.json ke tools/cache bila belum ada)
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
    for i, e in enumerate(n5):
        t = tr[i]
        fm = V.forms(e)
        ex, flag, rok = V.pick_example(e)
        example = None
        if ex:
            fur = ex.get('furigana') or ex['ja']
            example = dict(ja=ex['ja'], romaji=V.sentence_romaji(fur) if rok else '', en=ex['en'], id=t['exid'],
                           tatoeba=ex.get('tatoeba_id'))
        if flag:
            flags.append((e['word'], flag))
        kanji = e['word'] if any(V.is_kanji(c) for c in e['word']) else ''
        entry = dict(
            id=e['id'], word=fm['word'], kanji=kanji, romaji=fm['romaji'], casual=fm['casual'], wordCasual=fm['wordCasual'],
            meaning=t['meaning'], altMeanings=t['altMeanings'], en='; '.join(e['meanings']),
            type=fm['type'], pos=e['pos'], category=t['category'], example=example,
            writeKana=e['reading'], writeRomaji=V.reading_romaji(e['reading']),
            source=f"OpenJLPT N5 (JMdict {e['jmdict_id']})" + (f", Tatoeba #{ex.get('tatoeba_id')}" if ex and ex.get('tatoeba_id') else ''),
            datasetRomaji=e['romaji'],
        )
        if e['reading'] in NOTES:
            entry['note'] = NOTES[e['reading']]
        if flag:
            entry['exampleNote'] = flag
        out.append(entry)
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, 'data', 'vocab.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('kosakata', len(out), 'catatan contoh', len(flags))


if __name__ == '__main__':
    main()
