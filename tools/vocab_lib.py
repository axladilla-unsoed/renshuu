"""Pustaka kosakata: tipe, konjugasi -masu deterministik, pemilihan contoh Tatoeba, romaji dari furigana.

Semua bagian Jepang berasal dari OpenJLPT (data/json/vocab/n5.json). Tidak ada teks Jepang yang dikarang.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from kana import kana_to_romaji, to_hira  # noqa: E402

GODAN_I = {'う': 'い', 'く': 'き', 'ぐ': 'ぎ', 'す': 'し', 'つ': 'ち', 'ぬ': 'に', 'ぶ': 'び', 'む': 'み', 'る': 'り'}
# pengecualian eksplisit (bentuk kamus -> bentuk -masu)
IRREGULAR = {'する': 'します', 'くる': 'きます', 'いく': 'いきます', 'ある': 'あります'}

QUESTION = set('いつ いくら いくつ いかが どう どうして なぜ だれ なん どこ どちら どっち どなた どの どれ'.split())
DEMONSTR = set('これ それ あれ この その あの ここ そこ あそこ こちら そちら あちら こっち そっち あっち こんな'.split())


def is_hira(c):
    return 'ぁ' <= c <= 'ゖ'


def is_kata(c):
    return 'ァ' <= c <= 'ヺ' or c == 'ー'


def is_kanji(c):
    return '一' <= c <= '鿿' or c in '々〆ヶ'


def verb_class(e):
    pos = e['pos']
    r = e['reading']
    if 'vs-i' in pos or r == 'する':
        return 'suru'
    if 'vk' in pos:
        return 'kuru'
    if 'v5r-i' in pos:
        return 'aru'
    if 'v5k-s' in pos:
        return 'iku'
    for p in pos:
        if p == 'v1':
            return 'ichidan'
        if p.startswith('v5'):
            return 'godan'
    if 'vs' in pos and r.endswith('する'):
        return 'suru-compound'
    return None


def masu_form(reading, vclass):
    """Bentuk -masu (kana) dari bentuk kamus; deterministik dari kelas verba."""
    if reading in IRREGULAR and vclass in ('suru', 'kuru', 'iku', 'aru'):
        return IRREGULAR[reading]
    if vclass == 'suru-compound':
        return reading[:-2] + 'します'
    if vclass == 'ichidan':
        assert reading.endswith('る'), reading
        return reading[:-1] + 'ます'
    if vclass in ('godan', 'iku', 'aru'):
        return reading[:-1] + GODAN_I[reading[-1]] + 'ます'
    if vclass == 'kuru':
        return reading[:-2] + 'きます'
    if vclass == 'suru':
        return reading[:-2] + 'します'
    raise ValueError(reading)


def word_type(e):
    pos = e['pos']
    r = e['reading']
    if verb_class(e):
        return 'verb'
    if 'adj-i' in pos or 'adj-ix' in pos:
        return 'adjective-i'
    if pos[0] == 'adj-na' or (pos[0] == 'adj-f' and 'adj-na' in pos):
        return 'adjective-na'
    if r in QUESTION:
        return 'question-word'
    if pos[0] == 'adj-pn':
        return 'prenoun'
    if pos[0] in ('int', 'exp'):
        return 'phrase'
    if pos[0] == 'conj':
        return 'conjunction'
    if pos[0] == 'prt':
        return 'particle'
    if pos[0] == 'pn':
        return 'pronoun'
    if pos[0] in ('adv',):
        return 'adverb'
    return 'noun'


PHRASE_WA = {'こんにちは', 'こんばんは', 'では', 'それでは'}


def reading_romaji(r):
    """Romaji bacaan; partikel は di akhir ungkapan baku dibaca wa."""
    ro = kana_to_romaji(r)
    if r in PHRASE_WA and ro.endswith('ha'):
        ro = ro[:-2] + 'wa'
    return ro


def forms(e):
    """-> dict(word, romaji, wordCasual, casual, type)  (bentuk utama = sopan untuk verba/adj)."""
    r = e['reading']
    t = word_type(e)
    if t == 'verb':
        m = masu_form(r, verb_class(e))
        return dict(word=m, romaji=kana_to_romaji(m), wordCasual=r, casual=kana_to_romaji(r), type='verb')
    if t == 'adjective-i':
        return dict(word=r + 'です', romaji=kana_to_romaji(r) + ' desu', wordCasual=r, casual=kana_to_romaji(r), type='adjective')
    if t == 'adjective-na':
        return dict(word=r + 'です', romaji=kana_to_romaji(r) + ' desu', wordCasual=r + 'だ', casual=kana_to_romaji(r) + ' da', type='adjective')
    return dict(word=r, romaji=reading_romaji(r), wordCasual='', casual='', type=t)


# ---------- contoh kalimat ----------
def _contains(e, ja):
    cands = {e['word'], e['reading']} | set(e.get('other_forms') or [])
    t = word_type(e)
    if t in ('verb', 'adjective-i'):
        for c in list(cands):
            if len(c) >= 2 and not c.endswith('する'):
                stem = c[:-1]
                if any(is_kanji(x) for x in stem) or len(stem) >= 2:
                    cands.add(stem)
            elif c.endswith('する'):
                cands.add(c[:-2])
    for c in cands:
        if not c:
            continue
        for m in re.finditer(re.escape(c), ja):
            a, b = m.start(), m.end()
            if all(is_kata(x) for x in c):
                if (a > 0 and is_kata(ja[a - 1])) or (b < len(ja) and is_kata(ja[b])):
                    continue
            return True
    return False


def furigana_ok(f):
    plain = re.sub(r'\{[^|}]+\|[^}]+\}', '', f)
    return not any(is_kanji(c) for c in plain)


def pick_example(e):
    """Kalimat terpendek yang memuat kata. Prioritas: memuat kata + furigana lengkap > memuat kata tanpa furigana
    lengkap (romaji tidak dibuat) > furigana lengkap tapi tidak memuat kata. -> (example|None, flag|None, romaji_ok)"""
    ex = e.get('examples') or []
    if not ex:
        return None, 'tidak ada contoh di OpenJLPT', False

    def fo(x):
        return furigana_ok(x.get('furigana') or x['ja'])

    tiers = [
        ([x for x in ex if _contains(e, x['ja']) and fo(x)], None, True),
        ([x for x in ex if _contains(e, x['ja'])], 'furigana contoh tidak lengkap, romaji contoh tidak dibuat', False),
        ([x for x in ex if fo(x)], 'contoh tidak memuat kata secara harfiah', True),
        (ex, 'contoh tidak memuat kata dan furigana tidak lengkap', False),
    ]
    for pool, flag, rok in tiers:
        if pool:
            nobang = [x for x in pool if '！' not in x['ja'] and '!' not in x['ja']]
            best = min(nobang or pool, key=lambda x: (len(x['ja']), x.get('tatoeba_id', 0)))
            return best, flag, rok
    return None, 'tidak ada contoh', False


WORDS = set()  # kata hiragana yang dikenal (diisi build_vocab) untuk memisah partikel setelah kata hiragana


# ---------- romaji kalimat dari furigana ----------
PUNCT = {'。': '.', '、': ',', '？': '?', '！': '!', '「': '"', '」': '"', '『': '"', '』': '"', '・': ' ', '　': ' ', '（': '(', '）': ')', '：': ':', '…': '...', '〜': '~', '～': '~'}
SINGLE_PRT = set('がにでともの')
MULTI_PRT = ['でした', 'です', 'では', 'には', 'から', 'まで', 'より', 'ので', 'けど']
MULTI_ROMAJI = {'では': 'de wa', 'には': 'ni wa'}
NO_PRT_NEXT = set('っゃゅょー')  # partikel tidak pernah diikuti huruf kecil: 上がった = okurigana, bukan partikel が


def _segments(f):
    """-> list of (kind, text, reading): kind in kanji|kata|hira|punct|other"""
    segs = []
    i = 0
    while i < len(f):
        if f[i] == '{':
            j = f.index('}', i)
            base, rd = f[i + 1:j].split('|', 1)
            segs.append(('kanji', base, rd))
            i = j + 1
            continue
        c = f[i]
        if is_kata(c):
            j = i
            while j < len(f) and is_kata(f[j]):
                j += 1
            segs.append(('kata', f[i:j], f[i:j]))
            i = j
            continue
        if is_hira(c):
            segs.append(('hira', c, c))
        elif c in PUNCT:
            segs.append(('punct', c, PUNCT[c]))
        else:
            segs.append(('other', c, c))
        i += 1
    return segs


def sentence_romaji(f):
    segs = _segments(f)
    words = []  # list of [text_kana or literal, is_lit]
    cur = ''
    out = []

    def flush():
        nonlocal cur
        if cur:
            out.append(kana_to_romaji(cur))
            cur = ''

    n = len(segs)
    i = 0
    while i < n:
        kind, text, rd = segs[i]
        prev = segs[i - 1] if i else None
        if kind == 'punct' and text in '「『（':
            flush()
            out.append('\x00' + rd)
            i += 1
            continue
        if kind == 'punct':
            flush()
            if rd.strip():
                if out:
                    out[-1] = out[-1] + rd
                else:
                    out.append(rd)
            i += 1
            continue
        if kind == 'other':
            if text.isspace():
                flush()
            else:
                cur_is = cur
                flush()
                if out and cur_is == '' and prev and prev[0] == 'other' and not prev[1].isspace():
                    out[-1] += text
                else:
                    out.append(text)
            i += 1
            continue
        if kind in ('kanji', 'kata'):
            # batas kata: kanji/katakana setelah hiragana (kecuali awalan お/ご di awal kata)
            if prev and prev[0] == 'hira':
                pre_prev = segs[i - 2] if i >= 2 else None
                honor = prev[1] in 'おご' and (pre_prev is None or pre_prev[0] != 'hira' or len(cur) == 1)
                if not honor:
                    flush()
                elif len(cur) > 1 and any(cur[:-1].endswith(w) for w in WORDS if len(w) >= 2):
                    # このお菓子: kata hiragana yang dikenal + awalan お/ご -> pisah sebelum お
                    pre = cur[-1]
                    cur = cur[:-1]
                    flush()
                    cur = pre
            elif prev and prev[0] == 'kata' and kind == 'kanji':
                flush()
            cur += to_hira(rd) if kind == 'kanji' else rd
            i += 1
            continue
        # hiragana
        after_content = (prev is not None and prev[0] in ('kanji', 'kata')) or (
            prev is not None and prev[0] == 'hira' and len(cur) >= 2 and any(cur.endswith(w) for w in WORDS))
        rest = ''.join(s[1] for s in segs[i:i + 4] if s[0] == 'hira')
        nxt = segs[i + 1] if i + 1 < n else None
        nxt_nonhira = nxt is None or nxt[0] != 'hira'
        # partikel multi-karakter setelah kanji/katakana
        mp = next((m for m in MULTI_PRT if (after_content or (m in ('です', 'でした') and cur)) and ''.join(s[1] for s in segs[i:i + len(m)]) == m
                   and all(s[0] == 'hira' for s in segs[i:i + len(m)])), None)
        if mp:
            flush()
            out.append(MULTI_ROMAJI.get(mp) or kana_to_romaji(mp))
            i += len(mp)
            continue
        kanji_before = prev is not None and prev[0] in ('kanji', 'kata')
        if text == 'は' and cur in ('こんにち', 'こんばん'):
            cur += 'わ'
            i += 1
            continue
        if text == 'か' and nxt_nonhira and cur.endswith(('です', 'ます', 'でした', 'ました', 'ません')):
            flush()
            out.append('ka')
            i += 1
            continue
        if text == 'は' and ((len(cur) >= 2 and cur.endswith(('の', 'では', 'には', 'とは', 'から', 'まで', 'より')))
                            or (not cur and out and out[-1] in ('no', 'de', 'ni', 'to', 'kara', 'made', 'yori'))):
            flush()
            out.append('wa')
            i += 1
            continue
        if text == 'を' or (text == 'へ' and (kanji_before or (after_content and nxt_nonhira))) or (text == 'は' and (after_content or (prev and prev[0] == 'hira' and nxt_nonhira and cur))):
            flush()
            out.append({'を': 'o', 'は': 'wa', 'へ': 'e'}[text])
            i += 1
            continue
        if text in SINGLE_PRT and after_content and not (nxt and nxt[1][:1] in NO_PRT_NEXT):
            flush()
            out.append(kana_to_romaji(text))
            i += 1
            continue
        cur += text
        i += 1
    flush()
    s = ' '.join(x for x in out if x).replace('\x00 ', '').replace('\x00', '')
    s = re.sub(r'(["(]) ', r'\1', s).replace('""', '" "')
    s = re.sub(r'\s+([.,?!:)])', r'\1', s)
    s = re.sub(r'\s+', ' ', s).strip()
    k = 1 if s[:1] in '"(' else 0
    s = s[:k] + s[k:k + 1].upper() + s[k + 1:]
    return re.sub(r'([.?] )([a-z])', lambda m: m.group(1) + m.group(2).upper(), s)


def example_plain_kana(f):
    return ''.join(to_hira(rd) if k == 'kanji' else t for k, t, rd in _segments(f))
