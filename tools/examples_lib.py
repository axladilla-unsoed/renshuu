"""Contoh kalimat kosakata: 3-4 per kata.

Prioritas sumber (lihat SPEC.md 2.3):
 1. Kalimat Tatoeba dari SELURUH OpenJLPT (contoh N5 sampai N1) yang memuat kata dan furigananya lengkap, terpendek dulu.
 2. Kalimat Tatoeba yang furigananya bisa dilengkapi secara deterministik dari kamus bacaan yang dibangun dari
    dataset itu sendiri (kanji kosakata semua level -> bacaan + pasangan {kanji|bacaan} dari furigana yang ada),
    pencocokan terpanjang. Bila ada satu deret kanji yang tidak terselesaikan, kalimat tidak lolos tahap ini.
 3. Kalimat Tatoeba milik kata itu sendiri (contoh N5-nya) yang romajinya tetap tidak bisa dibuat: romaji ditulis
    AI (tools/examples_ai/romaji.tsv), ditandai.
 4. Bila masih kurang dari 3: kalimat buatan AI berhuruf kana saja (tools/examples_ai/*.tsv), ditandai.
"""
import collections
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kana import to_hira  # noqa: E402
import vocab_lib as V  # noqa: E402

LEVELS = ['n5', 'n4', 'n3', 'n2', 'n1']
URL = 'https://raw.githubusercontent.com/evanclan/OpenJLPT/main/data/json/vocab/{}.json'
TARGET = 3          # contoh per kata
MAX_EX = 4
AI_DIR = os.path.join(HERE, 'examples_ai')


def load_level(lv):
    p = os.path.join(HERE, 'cache', lv + '.json')
    if not os.path.exists(p):
        import urllib.request
        urllib.request.urlretrieve(URL.format(lv), p)
    return json.load(open(p, encoding='utf-8'))


def load_all():
    return {lv: load_level(lv) for lv in LEVELS}


# ---------- unit furigana ----------
BRACE = re.compile(r'\{([^|}]+)\|([^}]+)\}')


def units(f):
    """furigana -> [(surface, reading_hira, is_ruby)]; karakter di luar kurung = satu unit per karakter."""
    out = []
    i = 0
    while i < len(f):
        if f[i] == '{':
            j = f.index('}', i)
            b, r = f[i + 1:j].split('|', 1)
            out.append((b, to_hira(r), True))
            i = j + 1
        else:
            out.append((f[i], to_hira(f[i]), False))
            i += 1
    return out


# ---------- kamus bacaan ----------
def _strip_okuri(word, reading):
    """会う/あう -> [('会','あ')]; お茶/おちゃ -> [('茶','ちゃ')]; hanya untuk satu deret kanji."""
    runs = re.findall(r'[一-鿿々〆ヶ]+', word)
    if len(runs) != 1:
        return []
    run = runs[0]
    a = word.index(run)
    pre, post = word[:a], word[a + len(run):]
    r = to_hira(reading)
    if not (r.startswith(to_hira(pre)) and r.endswith(to_hira(post))):
        return []
    mid = r[len(pre):len(r) - len(post) if post else len(r)]
    return [(run, mid)] if mid else []


NUMERAL = set('一二三四五六七八九十百千万〇零')
DIGIT = re.compile(r'[0-9０-９]')


class ReadingDict:
    def __init__(self, levels, pool):
        self.ctx = collections.defaultdict(collections.Counter)   # (base, next) -> reading
        self.base = collections.defaultdict(collections.Counter)  # base -> reading
        for lv, ents in levels.items():
            for e in ents:
                for w in [e['word']] + list(e.get('other_forms') or []):
                    for run, rd in _strip_okuri(w, e['reading']):
                        self.base[run][rd] += 2
        for s in pool:
            f = s.get('furigana')
            if not f:
                continue
            for m in BRACE.finditer(f):
                b, r = m.group(1), to_hira(m.group(2))
                nxt = f[m.end():m.end() + 1]
                self.base[b][r] += 1
                if nxt and V.is_hira(nxt):
                    self.ctx[(b, nxt)][r] += 1
        self.maxlen = max(len(b) for b in self.base)

    @staticmethod
    def _dominant(cnt, share=0.8):
        if not cnt:
            return None
        (r, n), tot = cnt.most_common(1)[0], sum(cnt.values())
        return r if n / tot >= share else None

    def lookup(self, b, nxt):
        if len(b) == 1:
            # kanji tunggal: hanya dengan konteks okurigana yang sudah terlihat minimal 2 kali, angka tidak ditebak
            if b in NUMERAL or not nxt or sum(self.ctx[(b, nxt)].values()) < 2:
                return None
            return self._dominant(self.ctx[(b, nxt)], 0.85)
        if nxt and (b, nxt) in self.ctx:
            r = self._dominant(self.ctx[(b, nxt)])
            if r:
                return r
            return None  # konteks ada tapi bacaannya bercabang: jangan menebak
        return self._dominant(self.base.get(b))

    def read_run(self, run, nxt):
        """Pencocokan terpanjang dari kiri; potongan minimal 2 kanji bila deretnya lebih dari 1 kanji.
        -> [(base, reading)] atau None."""
        out, i = [], 0
        while i < len(run):
            for j in range(min(len(run), i + self.maxlen), i, -1):
                b = run[i:j]
                if len(b) == 1 and len(run) > 1:
                    continue  # kanji tunggal di dalam deret kanji biasanya dibaca on'yomi: jangan menebak
                r = self.lookup(b, nxt if j == len(run) else '')
                if r:
                    out.append((b, r))
                    i = j
                    break
            else:
                return None
        return out


def fill_furigana(s, rd):
    """-> furigana lengkap atau None. Kanji yang sudah berkurung dibiarkan."""
    f = s.get('furigana') or s['ja']
    parts = re.split(r'(\{[^}]+\})', f)
    out = []
    for k, p in enumerate(parts):
        if p.startswith('{'):
            out.append(p)
            continue
        pieces = re.split(r'([一-鿿々〆ヶ]+)', p)
        for q, x in enumerate(pieces):
            if q % 2 == 0:
                out.append(x)
                continue
            prv = pieces[q - 1][-1:] if pieces[q - 1] else (parts[k - 1][-1:] if k else '')
            if DIGIT.match(prv or ' '):
                return None
            nxt = (pieces[q + 1][:1] if q + 1 < len(pieces) else '') or (parts[k + 1][:1] if k + 1 < len(parts) else '')
            if nxt == '{':
                nxt = ''
            if DIGIT.match(nxt or ' '):
                return None
            res = rd.read_run(x, nxt)
            if res is None:
                return None
            out.extend('{%s|%s}' % pair for pair in res)
    return ''.join(out)


# ---------- pencocokan kata ----------
ICHI_FOLLOW = ['る', 'ます', 'ませ', 'まし', 'ない', 'なか', 'なく', 'た', 'て', 'れ', 'よう', 'られ', 'させ', 'ろ', 'たい', 'たく', 'たか', 'ず']
GODAN_ROW = {'う': 'わいうえおっ', 'く': 'かきくけこい', 'ぐ': 'がぎぐげごい', 'す': 'さしすせそ', 'つ': 'たちつてとっ',
             'ぬ': 'なにぬねのん', 'ぶ': 'ばびぶべぼん', 'む': 'まみむめもん', 'る': 'らりるれろっ'}
ADJ_FOLLOW = ['い', 'く', 'かっ', 'けれ', 'さ', 'そう', 'すぎ']
SURU_FOLLOW = ['し', 'す', 'さ', 'せ']
# ejaan umum yang tidak tercantum di other_forms OpenJLPT
EXTRA_FORMS = {'御飯': ['ご飯'], '昼御飯': ['昼ご飯'], '晩御飯': ['晩ご飯'], '眼鏡': ['めがね']}
PRE_OK = set('をにともがはでへやのて')
KANA_NEXT_OK = set('はがをにでともへやのかよねさだじ')
BAD_PREV = {'前': 'お', 'でも': 'の'}            # お前 (kamu), ので+もう
REQUIRE_PREV = {'は': 'を', 'では': '、。「」 ', 'でも': '、。「」 '}  # では/でも sebagai kata sambung: di awal kalimat/klausa                       # はく (memakai): hanya 'を はいて' dst., bukan はかない/はいたします
BAD_REST = {'はい': ('け', 'ら', 'り', 'っ', 'れ', 'て', 'た', 'か'), 'や': ('って来', 'ってき'), 'はし': ('っ', 'ご', 'ら', 'な', 'ま', 'た', 'て')}
# kata kana pendek yang sering muncul sebagai bagian kata lain: lanjutan yang ditolak
BAD_NEXT = {'あれ': 'ばるらまた', 'その': 'う', 'ここ': 'ろのら', 'どう': 'ぞもしかい', 'どれ': 'くほだ', 'いいえ': '', 'れい': 'ぞ'}


def _patterns(e):
    """-> list of (surface, reading_or_None, follow_list_or_None)."""
    t = V.word_type(e)
    vc = V.verb_class(e)
    forms = []
    for w in [e['word']] + list(e.get('other_forms') or []) + EXTRA_FORMS.get(e['word'], []):
        if w and w not in forms:
            forms.append(w)
    r = e['reading']
    if r not in forms:
        forms.append(r)
    if r in ('こんにちは', 'こんばんは'):
        forms = [r]  # 今日は/今晩は dalam kalimat biasanya berarti 'hari ini/malam ini + wa'
    pats = []
    for w in forms:
        has_k = any(V.is_kanji(c) for c in w)
        rd = r if has_k else None
        # bacaan selalu dicek: gabungan bacaan unit furigana pada potongan yang cocok harus sama dengan bacaan kata
        if t == 'verb':
            if vc in ('suru',):
                if not has_k:
                    pats.append(('す', None, ['る']))
                    pats.append(('し', None, ['ます', 'ました', 'ません', 'た', 'て', 'ない', 'なかっ', 'よう']))
                continue
            if vc == 'suru-compound':
                noun = w[:-2]
                pats.append((noun, rd[:-2] if rd else None, SURU_FOLLOW))
                continue
            if vc == 'kuru':
                if has_k:
                    pats.append((w[:-1], 'KURU', None))
                else:
                    for x in ['きます', 'きました', 'きません', 'くる', 'こない']:
                        pats.append((x, None, None))
                continue
            base = w[:-1]
            rb = rd[:-1] if rd else None
            if not has_k and len(base) <= 1:
                # stem kana satu huruf (なる, いる, みる): hanya akhiran yang tidak ambigu
                if vc == 'ichidan':
                    fol = ['る', 'ます', 'ませ', 'まし', 'ない', 'なかっ', 'た', 'て', 'よう']
                else:
                    row = GODAN_ROW[w[-1]]
                    te = row[5] if len(row) > 5 else 'し'
                    fol = [w[-1], row[1] + 'ま', te + 'た', te + 'て', row[0] + 'ない', row[0] + 'なかっ', row[3] + 'ば', row[4] + 'う']
                pats.append((base, None, fol))
                continue
            if vc == 'ichidan':
                pats.append((base, rb, ICHI_FOLLOW))
            else:
                row = GODAN_ROW[w[-1]]
                if vc == 'iku':
                    row = 'かきくけこっ'
                pats.append((base, rb, list(row)))
            continue
        if t == 'adjective':
            pass
        if V.word_type(e) == 'adjective-i':
            if r in ('いい', 'よい'):
                for x in ['いい', 'よい', 'よく', 'よかっ', 'よけれ', 'よさ']:
                    pats.append((x, None, None))
                break
            pats.append((w[:-1], rd[:-1] if rd else None, ADJ_FOLLOW))
            continue
        if not any(V.is_kanji(c) for c in e['word']) and len(w) <= 2 and all(V.is_hira(c) for c in w) and t in ('noun', 'phrase', 'pronoun'):
            pats.append((w, 'SHORT', None))  # kata kana pendek: huruf sesudahnya harus partikel / bukan hiragana
            continue
        pats.append((w, rd, None))
    return pats


def _match_at(us, ss, starts, a, pat):
    surf, rd, follow = pat
    if a not in starts:
        return False
    b = a + len(surf)
    if b not in starts and b != len(ss):
        return False
    ui, uj = starts[a], starts.get(b, len(us))
    seg = us[ui:uj]
    if rd == 'KURU':
        if not (len(seg) == 1 and seg[0][1] in ('き', 'く', 'こ')):
            return False
    elif rd == 'SHORT':
        nx = ss[b:b + 1]
        if nx and V.is_hira(nx) and nx not in KANA_NEXT_OK:
            return False
    elif rd is not None:
        if ''.join(u[1] for u in seg) != to_hira(rd):
            return False
    rest = ss[b:]
    if follow is not None and not any(rest.startswith(x) for x in follow):
        return False
    prev1 = ss[a - 1] if a else ''
    if surf in BAD_PREV and prev1 and prev1 in BAD_PREV[surf]:
        return False
    if surf in REQUIRE_PREV and prev1 not in REQUIRE_PREV[surf]:
        return False
    if any(rest.startswith(x) for x in BAD_REST.get(surf, ())):
        return False
    is_k = all(V.is_kata(c) for c in surf)
    if is_k and ((a > 0 and V.is_kata(ss[a - 1])) or (b < len(ss) and V.is_kata(ss[b]))):
        return False
    if all(V.is_hira(c) for c in surf):
        prev = ss[a - 1] if a else ''
        if surf in BAD_NEXT and rest[:1] and rest[:1] in BAD_NEXT[surf]:
            return False
        if prev and V.is_kanji(prev):
            return False
        if len(surf) <= 3 and prev and V.is_hira(prev) and prev not in PRE_OK and not (surf in ('す', 'し')):
            return False
        if surf in ('す', 'し') and prev and V.is_hira(prev) and prev not in PRE_OK:
            return False
    return True


def parse(f):
    """furigana -> (units, surface, starts) sekali per kalimat (dipakai ulang untuk semua kata)."""
    us = units(f)
    ss = ''.join(u[0] for u in us)
    starts, pos = {}, 0
    for i, u in enumerate(us):
        starts[pos] = i
        pos += len(u[0])
    return us, ss, starts


def contains(e, f, pats=None, parsed=None, kana_ok=True):
    """Apakah kalimat (furigana/ja) memuat kata e. Batas unit furigana dihormati dan bacaan kanji dicek.
    kana_ok=False: kata berkanji tidak boleh cocok lewat tulisan kana saja (homofon seperti 雨/飴)."""
    pats = pats or _patterns(e)
    us, ss, starts = parsed or parse(f)
    has_k = any(V.is_kanji(c) for c in e['word'])
    for p in pats:
        if has_k and not kana_ok and not any(V.is_kanji(c) for c in p[0]) and p[1] in (None, 'SHORT'):
            continue
        for m in re.finditer(re.escape(p[0]), ss):
            if _match_at(us, ss, starts, m.start(), p):
                return True
    # kata berkanji yang ditulis dengan kana dalam kalimat (mis. こども untuk 子供), minimal 3 kana
    # tetangga harus partikel/tanda baca/kanji/katakana agar tidak cocok di dalam kata lain (おとなしい, じゅうたん)
    r = e['reading']
    if (has_k and len(r) >= 3 and V.word_type(e) not in ('verb', 'adjective-i')
            and not any(c in NUMERAL for c in e['word']) and r not in ('こんばん', 'こんにち')):
        for m in re.finditer(re.escape(r), ss):
            a, b = m.start(), m.end()
            prv, nxt = ss[a - 1:a], ss[b:b + 1]
            if prv and V.is_hira(prv) and prv not in PRE_OK:
                continue
            if nxt and V.is_hira(nxt) and nxt not in KANA_NEXT_OK:
                continue
            if _match_at(us, ss, starts, a, (r, None, None)):
                return True
    return False


class Corpus:
    """Satu string gabungan semua kalimat; cari substring sekali per pola lalu petakan ke indeks kalimat."""
    def __init__(self, surfaces):
        import bisect
        self._bisect = bisect.bisect_right
        self.text = '\n'.join(surfaces)
        self.offs, o = [], 0
        for x in surfaces:
            self.offs.append(o)
            o += len(x) + 1

    def find(self, sub):
        out, i, t = set(), 0, self.text
        while True:
            i = t.find(sub, i)
            if i < 0:
                return out
            out.add(self._bisect(self.offs, i) - 1)
            i += 1


# ---------- kolam kalimat ----------
def pool_from(levels):
    seen, pool = set(), []
    for lv in LEVELS:
        for e in levels[lv]:
            for x in e.get('examples') or []:
                key = x.get('tatoeba_id') or x['ja']
                if key in seen:
                    continue
                seen.add(key)
                pool.append(dict(x, level=lv))
    return pool


def bang(s):
    """Kalimat bertanda seru (JA atau EN) tidak dipakai: DESIGN.md melarang tanda seru di teks antarmuka."""
    return any(c in s['ja'] + s.get('en', '') for c in '!！')


def load_ai():
    """tools/examples_ai/*.tsv (kecuali romaji.tsv): id_kosakata, ja, en, id."""
    rows = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(AI_DIR, '*.tsv'))):
        if os.path.basename(f) == 'romaji.tsv':
            continue
        for n, line in enumerate(open(f, encoding='utf-8').read().split('\n'), 1):
            if not line.strip() or line.startswith('#'):
                continue
            c = line.split('\t')
            if len(c) != 4:
                raise SystemExit(f'{f}:{n}: harus 4 kolom (id, ja, en, id)')
            rows[c[0].strip()].append(dict(ja=c[1].strip(), en=c[2].strip(), id=c[3].strip(), file=os.path.basename(f), line=n))
    return rows


def load_ai_romaji():
    p = os.path.join(AI_DIR, 'romaji.tsv')
    out = {}
    if os.path.exists(p):
        for line in open(p, encoding='utf-8').read().split('\n'):
            if line.strip() and not line.startswith('#'):
                tid, ro = line.split('\t')
                out[int(tid)] = ro.strip()
    return out


def load_ex_translations():
    """tools/translations/examples/*.tsv: tatoeba_id <TAB> terjemahan Indonesia."""
    out = {}
    for f in sorted(glob.glob(os.path.join(HERE, 'translations', 'examples', '*.tsv'))):
        for line in open(f, encoding='utf-8').read().split('\n'):
            if line.strip() and not line.startswith('#'):
                tid, tr = line.split('\t')
                out[int(tid)] = tr.strip()
    return out


AI_KANA_MAX = 15
AI_KANA_MAX_LONG = 20


def kana_len(s):
    return sum(1 for c in s if V.is_hira(c) or V.is_kata(c))


def ai_word_forms(e):
    """Bentuk kana yang wajib muncul di kalimat AI: bacaan, bentuk -masu untuk verba, stem adjektiva-i."""
    r = e['reading']
    fs = {r}
    t = V.word_type(e)
    if t == 'verb':
        fs.add(V.masu_form(r, V.verb_class(e)))
    return fs


AI_NAMES = {'やまだ'}
AI_JOINED = {'ですか': 'desu ka', 'ですね': 'desu ne', 'ですよ': 'desu yo'}


def ai_display(ja):
    """Teks tampilan kalimat AI: tanda | (batas partikel untuk romaji) dibuang, spasi antarfrasa dipertahankan."""
    return ja.replace('|', '')


def ai_romaji(ja):
    """Romaji kalimat AI berhuruf kana: token dipisah spasi dan |, tiap token lewat kana_to_romaji
    (partikel tunggal は/へ/を -> wa/e/o; こんにちは/では lewat reading_romaji). Huruf besar di awal kalimat."""
    from kana import kana_to_romaji
    out = []
    for tok in re.split(r'[ |]', ja):
        m = re.match(r'^(.*?)([。、？]*)$', tok)
        parts = re.split(r'([。、？])', m.group(1) + m.group(2))
        for q in parts:
            if not q:
                continue
            if q in '。、？':
                out[-1] += {'。': '.', '、': ',', '？': '?'}[q]
                continue
            r = {'は': 'wa', 'へ': 'e', 'を': 'o'}.get(q) or AI_JOINED.get(q) or V.reading_romaji(q)
            if q in AI_NAMES:
                r = r.capitalize()
            out.append(r)
    s = ' '.join(out)
    return re.sub(r'(^|[.?] )([a-z])', lambda m: m.group(1) + m.group(2).upper(), s)


def check_ai_row(e, row):
    """-> list of masalah (kosong = lolos)."""
    p = []
    ja = ai_display(row['ja'])
    for k in ('ja', 'en', 'id'):
        if not row.get(k):
            p.append(f'{k} kosong')
    bad = [c for c in ja if not (V.is_hira(c) or V.is_kata(c) or c in '。、？ ')]
    if bad:
        p.append('bukan kana saja: ' + ''.join(sorted(set(bad))))
    lim = AI_KANA_MAX_LONG if len(e['reading']) >= 5 else AI_KANA_MAX
    if kana_len(ja) > lim:
        p.append(f'terlalu panjang ({kana_len(ja)} kana > {lim})')
    if not any(f in ja.replace(' ', '') for f in ai_word_forms(e)):
        p.append('tidak memuat kata ' + '/'.join(sorted(ai_word_forms(e))))
    if '!' in row['en'] or '!' in row['id']:
        p.append('tanda seru di terjemahan')
    if '  ' in ja or ja != ja.strip():
        p.append('spasi ganda atau di tepi')
    return p
