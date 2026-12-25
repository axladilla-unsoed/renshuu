"""Daftar kana (sumber kebenaran untuk build) + konverter kana -> romaji Hepburn (gaya wapuro: ou, uu, ii)."""

H_BASIC = 'あa いi うu えe おo かka きki くku けke こko さsa しshi すsu せse そso たta ちchi つtsu てte とto なna にni ぬnu ねne のno はha ひhi ふfu へhe ほho まma みmi むmu めme もmo やya ゆyu よyo らra りri るru れre ろro わwa をwo んn'
H_DAKU = 'がga ぎgi ぐgu げge ごgo ざza じji ずzu ぜze ぞzo だda ぢji づzu でde どdo ばba びbi ぶbu べbe ぼbo ぱpa ぴpi ぷpu ぺpe ぽpo'
H_YOUON = ('きゃkya きゅkyu きょkyo しゃsha しゅshu しょsho ちゃcha ちゅchu ちょcho にゃnya にゅnyu にょnyo '
           'ひゃhya ひゅhyu ひょhyo みゃmya みゅmyu みょmyo りゃrya りゅryu りょryo ぎゃgya ぎゅgyu ぎょgyo '
           'じゃja じゅju じょjo びゃbya びゅbyu びょbyo ぴゃpya ぴゅpyu ぴょpyo')


def _split(s):
    out = []
    for tok in s.split():
        i = 0
        while i < len(tok) and not tok[i].isascii():
            i += 1
        out.append((tok[:i], tok[i:]))
    return out


def to_kata(s):
    return ''.join(chr(ord(c) + 0x60) if 'ぁ' <= c <= 'ゖ' else c for c in s)


def to_hira(s):
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)


def kana_list():
    items = []
    for script in ('hiragana', 'katakana'):
        conv = (lambda x: x) if script == 'hiragana' else to_kata
        for grp, src in (('dasar', H_BASIC), ('dakuten', H_DAKU), ('youon', H_YOUON)):
            for ch, ro in _split(src):
                items.append({'char': conv(ch), 'romaji': ro, 'script': script, 'group': grp})
        items.append({'char': conv('っ'), 'romaji': 'tsu kecil', 'script': script, 'group': 'khusus'})
        if script == 'katakana':
            items.append({'char': 'ー', 'romaji': 'pemanjang', 'script': script, 'group': 'khusus'})
    return items


# ---------- kana -> romaji ----------
_MAP = {}
for ch, ro in _split(H_BASIC + ' ' + H_DAKU + ' ' + H_YOUON):
    _MAP[ch] = ro
_MAP['を'] = 'o'  # bunyi; ejaan kartu kana tetap 'wo'
_MAP.update({'ぁ': 'a', 'ぃ': 'i', 'ぅ': 'u', 'ぇ': 'e', 'ぉ': 'o', 'ゃ': 'ya', 'ゅ': 'yu', 'ょ': 'yo', 'ゎ': 'wa', 'ゔ': 'vu'})
# kombinasi katakana tambahan (dicek terhadap hiragana setelah to_hira)
_EXTRA = {'てぃ': 'ti', 'でぃ': 'di', 'ふぁ': 'fa', 'ふぃ': 'fi', 'ふぇ': 'fe', 'ふぉ': 'fo', 'うぃ': 'wi', 'うぇ': 'we',
          'うぉ': 'wo', 'しぇ': 'she', 'じぇ': 'je', 'ちぇ': 'che', 'とぅ': 'tu', 'ゔぁ': 'va', 'ゔぃ': 'vi',
          'ゔぇ': 've', 'ゔぉ': 'vo', 'でゅ': 'dyu', 'ふゅ': 'fyu'}


def kana_to_romaji(s, wo='o'):
    """Konversi kana (hiragana/katakana campur) ke romaji. ー mengulang vokal sebelumnya, っ menggandakan konsonan."""
    h = to_hira(s)
    out = []
    i = 0
    sokuon = False
    while i < len(h):
        c = h[i]
        two = h[i:i + 2]
        if c == 'っ':
            sokuon = True
            i += 1
            continue
        if c == 'ー':
            if out and out[-1] and out[-1][-1] in 'aeiou':
                out.append(out[-1][-1])
            i += 1
            continue
        if two in _EXTRA:
            ro = _EXTRA[two]
            i += 2
        elif two in _MAP:
            ro = _MAP[two]
            i += 2
        elif c in _MAP:
            ro = _MAP[c]
            if c == 'を':
                ro = wo
            i += 1
        else:
            ro = c
            i += 1
        if sokuon:
            if ro and ro[0] not in 'aeiou':
                ro = ('t' if ro.startswith('ch') else ro[0]) + ro
            sokuon = False
        # ん sebelum vokal/y ditulis n' agar tak ambigu (gaya wapuro OpenJLPT tidak memakai apostrof, jadi tidak ditambah)
        out.append(ro)
    if sokuon:
        out.append('')
    return ''.join(out)


if __name__ == '__main__':
    ks = kana_list()
    from collections import Counter
    print(len(ks), Counter((k['script'], k['group']) for k in ks))
    for t in ['きって', 'コーヒー', 'がっこう', 'ちょっと', 'まっちゃ', 'パーティー', 'ふぉーく']:
        print(t, kana_to_romaji(t))
