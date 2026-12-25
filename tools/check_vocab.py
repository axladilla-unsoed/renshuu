"""Cek data/vocab.json -> review/vocab-report.md + data/vocab.checked.json (hanya entri yang lolos).

Cek: (1) duplikat word/romaji, (2) konsistensi register, (3) kelengkapan field,
(4) konjugasi -masu diuji ulang dengan implementasi independen + daftar pengecualian,
(5) romaji hasil konversi vs romaji OpenJLPT, (6) daftar entri ragu untuk ditinjau.
Pemakaian: python3 tools/check_vocab.py
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from kana import kana_to_romaji  # noqa: E402

CATS = ['greeting', 'number', 'time', 'people', 'body', 'food', 'place', 'verb', 'adjective', 'question',
        'demonstrative', 'adverb', 'other']
CAT_ID = {'greeting': 'Salam dan ungkapan', 'number': 'Angka', 'time': 'Waktu', 'people': 'Orang', 'body': 'Tubuh dan kesehatan',
          'food': 'Makanan dan minuman', 'place': 'Tempat', 'verb': 'Kata kerja', 'adjective': 'Kata sifat', 'question': 'Kata tanya',
          'demonstrative': 'Kata tunjuk', 'adverb': 'Kata keterangan', 'other': 'Benda dan lainnya'}
# pengecualian eksplisit: bentuk kamus -> -masu yang wajib
EXCEPTIONS = {'する': 'します', 'くる': 'きます', 'いく': 'いきます', 'ある': 'あります', 'コピーする': 'コピーします'}
EXC_TABLE = dict(EXCEPTIONS, いる='います')  # いる (居る, ichidan) ikut diperiksa di tabel
# verba godan berakhiran -iru/-eru (mirip ichidan) -> wajib ...ります
GODAN_RU_LOOKALIKE = {'いる(要る)': ('要る', 'いります'), 'きる(切る)': ('切る', 'きります'), 'かえる(帰る)': ('帰る', 'かえります'),
                      'はいる': ('入る', 'はいります'), 'はしる': ('走る', 'はしります'), 'しる': ('知る', 'しります')}
U_TO_I = dict(zip('うくぐすつぬぶむる', 'いきぎしちにびみり'))
# arti Inggris OpenJLPT yang janggal/terlalu sempit -> perlu ditinjau user
SUSPECT_EN = {'せっけん': 'EN "economy" tidak cocok dengan kata dan contohnya (sabun)',
              'あげる': 'EN hanya "to give"; contoh memakai arti mengangkat',
              'あつい': 'tiga homofon (厚い, 暑い, 熱い); EN 厚い memuat "kind; deep"',
              'すぐ': 'EN memuat arti yang jarang dipakai (honest; upright)',
              'ごちそうさま': 'EN "feast" kurang tepat, artinya ucapan sesudah makan',
              'はんぶん': 'EN "half minute" janggal, artinya separuh',
              'かかる': 'EN "to take time or money"; contoh memakai arti menyalakan mesin',
              'たて': 'EN "length; height"; contoh tentang ujung ke ujung'}


def independent_masu(reading, pos):
    if reading in EXCEPTIONS:
        return EXCEPTIONS[reading]
    if reading.endswith('する'):
        return reading[:-2] + 'します'
    if 'v1' in pos:
        return reading[:-1] + 'ます'
    if any(p.startswith('v5') for p in pos):
        return reading[:-1] + U_TO_I[reading[-1]] + 'ます'
    if 'vk' in pos:
        return 'きます'
    return None


def norm(s):
    return re.sub(r'[\s\-\']', '', s.lower())


def main():
    vocab = json.load(open(os.path.join(ROOT, 'data', 'vocab.json'), encoding='utf-8'))
    errors = collections.defaultdict(list)  # id -> [msg]
    fatal = []  # contoh kurang/tidak lengkap: build gagal
    warn = []
    doubt = []

    # (3) kelengkapan
    for v in vocab:
        for f in ('id', 'word', 'romaji', 'meaning', 'en', 'type', 'category', 'writeKana', 'writeRomaji', 'source'):
            if not v.get(f):
                errors[v['id']].append(f'field {f} kosong')
        if v.get('category') not in CATS:
            errors[v['id']].append(f'kategori tidak dikenal: {v.get("category")}')
        if 'altMeanings' not in v or not isinstance(v['altMeanings'], list):
            errors[v['id']].append('altMeanings bukan list')
        exs = v.get('examples') or []
        if len(exs) < 3:
            fatal.append(f"{v['writeKana']}: hanya {len(exs)} contoh (minimal 3)")
        if len(exs) > 4:
            fatal.append(f"{v['writeKana']}: {len(exs)} contoh (maksimal 4)")
        for k, ex in enumerate(exs, 1):
            for f in ('ja', 'romaji', 'en', 'id'):
                if not ex.get(f):
                    fatal.append(f"{v['writeKana']}: contoh {k} field {f} kosong")
            if ex.get('source') not in ('tatoeba', 'ai'):
                fatal.append(f"{v['writeKana']}: contoh {k} sumber tidak dikenal")
            if '!' in (ex.get('id') or '') + (ex.get('en') or '') or '！' in ex.get('ja', ''):
                warn.append(f"{v['writeKana']}: contoh {k} memakai tanda seru")
        if v['type'] in ('verb', 'adjective') and not (v.get('casual') and v.get('wordCasual')):
            errors[v['id']].append('bentuk kasual kosong')
        if v['type'] not in ('verb', 'adjective') and (v.get('casual') or v.get('wordCasual')):
            errors[v['id']].append('kata non-verba/adjektiva punya bentuk kasual')

    # (2) konsistensi register
    for v in vocab:
        if v['type'] == 'verb':
            if not v['romaji'].endswith('masu') or not v['word'].endswith('ます'):
                errors[v['id']].append(f'verba bukan bentuk -masu: {v["romaji"]}')
            if v['wordCasual'] != v['writeKana'] or v['casual'].endswith('masu'):
                errors[v['id']].append(f'kasual verba bukan bentuk kamus: {v["casual"]}')
            if not v['casual'][-1:] == 'u':
                errors[v['id']].append(f'kasual verba tidak berakhiran -u: {v["casual"]}')
        if v['type'] == 'adjective':
            if not v['romaji'].endswith(' desu'):
                errors[v['id']].append(f'adjektiva sopan tanpa desu: {v["romaji"]}')
            if v['casual'].endswith('desu'):
                errors[v['id']].append('adjektiva kasual memakai desu')
            if v['wordCasual'].endswith('だ') != v['casual'].endswith(' da'):
                errors[v['id']].append('kana dan romaji kasual tidak sejalan')
        if v['type'] not in ('verb',) and v['romaji'].endswith('masu') and v['type'] != 'phrase':
            errors[v['id']].append('bentuk -masu pada non-verba')

    # (4) konjugasi diuji ulang
    masu_checked = 0
    for v in vocab:
        if v['type'] != 'verb':
            continue
        exp = independent_masu(v['writeKana'], v['pos'])
        masu_checked += 1
        if exp != v['word']:
            errors[v['id']].append(f'-masu {v["word"]} berbeda dari uji ulang {exp}')
    exc_rows = []
    byk = collections.defaultdict(list)
    for v in vocab:
        byk[v['writeKana']].append(v)
    for dict_form, masu in EXC_TABLE.items():
        hits = [v for v in byk.get(dict_form, []) if v['type'] == 'verb']
        if dict_form == 'いる':
            hits = [v for v in hits if 'v1' in v['pos']]
        for v in hits:
            ok = v['word'] == masu
            exc_rows.append((dict_form, v['kanji'] or '-', v['word'], masu, ok))
            if not ok:
                errors[v['id']].append(f'pengecualian {dict_form}: {v["word"]} != {masu}')
    for label, (kanji, masu) in GODAN_RU_LOOKALIKE.items():
        hits = [v for v in vocab if v['kanji'] == kanji]
        for v in hits:
            ok = v['word'] == masu
            exc_rows.append((label, kanji, v['word'], masu, ok))
            if not ok:
                errors[v['id']].append(f'godan -ru {kanji}: {v["word"]} != {masu}')

    # (1) duplikat
    dup_word = {k: g for k, g in collections.Counter(v['word'] for v in vocab).items() if g > 1}
    dup_rom = {k: g for k, g in collections.Counter(v['romaji'] for v in vocab).items() if g > 1}
    hard_dup = []
    for w in dup_word:
        g = [v for v in vocab if v['word'] == w]
        if len({v['kanji'] for v in g}) < len(g):
            hard_dup.append(w)
            for v in g:
                errors[v['id']].append(f'duplikat persis: {w}')

    # (5) romaji
    rom_diff = []
    for v in vocab:
        mine = v['writeRomaji']
        if norm(mine) != norm(v.get('datasetRomaji', mine)):
            rom_diff.append((v['writeKana'], v.get('datasetRomaji'), mine))

    # (6) entri ragu
    by_meaning = collections.defaultdict(list)
    for v in vocab:
        by_meaning[v['meaning']].append(v)
    same_meaning = {m: g for m, g in by_meaning.items() if len(g) > 1}
    for v in vocab:
        if v['writeKana'] in SUSPECT_EN:
            doubt.append((v, SUSPECT_EN[v['writeKana']]))
        if v.get('exampleNote'):
            doubt.append((v, 'contoh: ' + v['exampleNote']))
        if '(' in v['en'] and 'humble' in v['en']:
            pass

    ok = [v for v in vocab if v['id'] not in errors]
    json.dump(ok, open(os.path.join(ROOT, 'data', 'vocab.checked.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

    cats = collections.Counter(v['category'] for v in ok)
    types = collections.Counter(v['type'] for v in ok)
    L = []
    L.append('# Laporan cek kosakata N5\n')
    L.append('Dibuat oleh `tools/check_vocab.py` dari `data/vocab.json` (sumber: OpenJLPT N5, CC BY-SA 4.0).\n')
    L.append('## Ringkasan\n')
    L.append(f'- Entri di sumber: **{len(vocab)}**')
    L.append(f'- Lolos semua cek dan disematkan di aplikasi: **{len(ok)}**')
    L.append(f'- Entri gagal cek: **{len(errors)}**')
    L.append(f'- Verba yang konjugasi -masu-nya diuji ulang: **{masu_checked}**')
    L.append(f'- Peringatan: {len(warn)}')
    L.append('')
    L.append('Per kategori: ' + ', '.join(f'{CAT_ID[c]} {cats[c]}' for c in CATS if cats[c]))
    L.append('')
    L.append('Per tipe: ' + ', '.join(f'{t} {n}' for t, n in sorted(types.items())))
    L.append('\n## (1) Duplikat\n')
    L.append(f'- Duplikat persis (kata dan kanji sama): {len(hard_dup)} {" ".join(hard_dup)}')
    L.append(f'- Homofon (bacaan sama, kanji berbeda, wajar dalam bahasa Jepang): {len(dup_word)} bentuk')
    for w in sorted(dup_word):
        g = [v for v in vocab if v['word'] == w]
        L.append(f'  - {w}: ' + ' · '.join(f'{v["kanji"] or "-"} ({v["meaning"]})' for v in g))
    L.append(f'- Romaji kembar: {len(dup_rom)} (sebagian besar homofon di atas)')
    L.append('\n## (2) Konsistensi register\n')
    L.append('- Verba: bentuk utama berakhiran -masu, kasual = bentuk kamus. Adjektiva-i: sopan "X desu", kasual "X". '
             'Adjektiva-na: sopan "X desu", kasual "X da". Kata benda tanpa bentuk kasual.')
    reg = [(vid, m) for vid, ms in errors.items() for m in ms if 'kasual' in m or 'masu' in m or 'desu' in m]
    L.append(f'- Pelanggaran: {len(reg)}')
    L.append('\n## (3) Kelengkapan field\n')
    comp = [(vid, m) for vid, ms in errors.items() for m in ms if 'kosong' in m or 'kategori' in m]
    L.append(f'- Field wajib kosong: {len(comp)}')
    allx = [(v, x) for v in vocab for x in v.get('examples') or []]
    n_by = collections.Counter(len(v.get('examples') or []) for v in vocab)
    L.append(f'- Kata dengan contoh kurang dari 3 atau contoh tanpa romaji/EN/ID: {len(fatal)} (build gagal bila lebih dari 0)')
    L.append('\n## (3b) Contoh kalimat\n')
    L.append(f'- Total contoh: **{len(allx)}**; kata dengan 3 contoh: {n_by[3]}, dengan 4 contoh: {n_by[4]}')
    L.append(f'- Tatoeba, furigana lengkap dari sumber: {sum(1 for v, x in allx if x["source"] == "tatoeba" and not x.get("filled") and not x["romajiAI"])}')
    L.append(f'- Tatoeba, furigana dilengkapi otomatis dari kamus bacaan dataset: {sum(1 for v, x in allx if x.get("filled"))}')
    L.append(f'- Tatoeba, romaji dibuat AI: {sum(1 for v, x in allx if x["romajiAI"])}')
    L.append(f'- Kalimat dibuat AI (kana saja): {sum(1 for v, x in allx if x["source"] == "ai")}')
    L.append('- Sumber: kalimat Tatoeba dari seluruh contoh OpenJLPT N5 sampai N1 yang memuat kata, terpendek dulu; '
             'kalimat bertanda seru tidak dipakai. Kalimat AI hanya mengisi kata yang kalimat Tatoeba-nya kurang dari 3.')
    L.append('\n### Kalimat dibuat AI\n')
    L.append('| Kata | Kalimat | Romaji | EN | ID |')
    L.append('|---|---|---|---|---|')
    for v, x in allx:
        if x['source'] == 'ai':
            L.append(f'| {v["writeKana"]} | {x["ja"]} | {x["romaji"]} | {x["en"]} | {x["id"]} |')
    L.append('\n### Romaji dibuat AI (kalimat Tatoeba)\n')
    L.append('| Kata | Tatoeba | Kalimat | Romaji |')
    L.append('|---|---|---|---|')
    for v, x in allx:
        if x['romajiAI']:
            L.append(f'| {v["writeKana"]} | #{x["tatoeba"]} | {x["ja"]} | {x["romaji"]} |')
    L.append('\n## (4) Konjugasi -masu vs daftar pengecualian\n')
    L.append('| Bentuk kamus | Kanji | Di data | Seharusnya | Hasil |')
    L.append('|---|---|---|---|---|')
    for a, b, c, dd, okk in exc_rows:
        L.append(f'| {a} | {b} | {c} | {dd} | {"lolos" if okk else "GAGAL"} |')
    L.append('\n## (5) Romaji hasil konversi vs romaji OpenJLPT\n')
    L.append(f'- Berbeda: {len(rom_diff)}')
    for a, b, c in rom_diff:
        L.append(f'  - {a}: OpenJLPT `{b}`, aplikasi `{c}`')
    L.append('\n## (6) Entri ragu untuk ditinjau\n')
    L.append('Arti Indonesia diterjemahkan dari arti Inggris OpenJLPT. Arti Inggris asli selalu tampil di aplikasi supaya bisa dibandingkan.\n')
    L.append('### Arti Inggris sumber janggal atau terlalu sempit\n')
    for v, why in doubt:
        if not why.startswith('contoh'):
            L.append(f'- {v["writeKana"]} ({v["kanji"] or "-"}): EN "{v["en"]}" → ID "{v["meaning"]}". {why}')
    L.append('\n### Arti Indonesia sama untuk beberapa kata (dibedakan lewat arti Inggris dan keterangan dalam kurung)\n')
    for m, g in sorted(same_meaning.items()):
        L.append(f'- "{m}": ' + ', '.join(f'{v["writeKana"]} (EN {v["en"]})' for v in g))
    L.append('\n### Contoh kalimat yang perlu diperhatikan\n')
    for v, why in doubt:
        if why.startswith('contoh'):
            L.append(f'- {v["writeKana"]}: {why[8:]}')
    L.append('\n### Batas romaji contoh\n')
    L.append('- Romaji kalimat Tatoeba dibuat otomatis dari furigana; romaji kalimat AI dari kana dengan batas partikel yang ditandai. Partikel は/へ/を dan spasi antarkata ditebak dengan aturan sederhana, jadi pemisahan kata bisa kurang tepat pada kalimat yang banyak hiragana.')
    if warn:
        L.append('\n## Peringatan\n')
        L.extend('- ' + w for w in warn)
    if fatal:
        L.append('\n## Contoh kalimat tidak lengkap (build gagal)\n')
        L.extend('- ' + f for f in fatal)
    if errors:
        L.append('\n## Entri gagal (tidak disematkan)\n')
        for vid, ms in errors.items():
            v = next(x for x in vocab if x['id'] == vid)
            L.append(f'- {v["writeKana"]}: ' + '; '.join(ms))
    os.makedirs(os.path.join(ROOT, 'review'), exist_ok=True)
    open(os.path.join(ROOT, 'review', 'vocab-report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(f'lolos {len(ok)}/{len(vocab)}, gagal {len(errors)}, homofon {len(dup_word)}, romaji beda {len(rom_diff)}, ragu {len(doubt)}')
    if fatal:
        print('GAGAL: contoh kalimat tidak lengkap:\n  ' + '\n  '.join(fatal[:20]))
        return 2
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
