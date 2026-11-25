"""Numbers -> spoken words for German and Urdu, so TTS never has to guess a figure.

The written text (subtitles, checks) keeps the digits exactly as in the source; only the string sent to the voice is
rewritten. English is handled in tts.spoken(). Large German figures (>= 1,000,000 as a bare numeral) are left as digits;
Urdu counts in lakh and crore (210,000 -> دو لاکھ دس ہزار) up to 999,999,999.
"""
import re

_DE1 = 'null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn'.split()
_DE10 = {2: 'zwanzig', 3: 'dreißig', 4: 'vierzig', 5: 'fünfzig', 6: 'sechzig', 7: 'siebzig', 8: 'achtzig', 9: 'neunzig'}

_UR = ('صفر ایک دو تین چار پانچ چھ سات آٹھ نو دس گیارہ بارہ تیرہ چودہ پندرہ سولہ سترہ اٹھارہ انیس بیس '
       'اکیس بائیس تیئیس چوبیس پچیس چھبیس ستائیس اٹھائیس انتیس تیس اکتیس بتیس تینتیس چونتیس پینتیس چھتیس سینتیس اڑتیس انتالیس چالیس '
       'اکتالیس بیالیس تینتالیس چوالیس پینتالیس چھیالیس سینتالیس اڑتالیس انچاس پچاس اکیاون باون ترپن چون پچپن چھپن ستاون اٹھاون انسٹھ ساٹھ '
       'اکسٹھ باسٹھ ترسٹھ چونسٹھ پینسٹھ چھیاسٹھ سڑسٹھ اڑسٹھ انہتر ستر اکہتر بہتر تہتر چوہتر پچھتر چھہتر ستتر اٹھہتر اناسی اسی '
       'اکیاسی بیاسی تراسی چوراسی پچاسی چھیاسی ستاسی اٹھاسی نواسی نوے اکیانوے بانوے ترانوے چورانوے پچانوے چھیانوے ستانوے اٹھانوے ننانوے').split()
assert len(_UR) == 100
UR_MAX = 1000000000


def de100(n, final):
    if n < 20:
        return ('eins' if final else 'ein') if n == 1 else _DE1[n]
    t, o = divmod(n, 10)
    return (('ein' if o == 1 else _DE1[o]) + 'und' + _DE10[t]) if o else _DE10[t]


def de1000(n, final):
    h, r = divmod(n, 100)
    out = (('ein' if h == 1 else _DE1[h]) + 'hundert') if h else ''
    return out + (de100(r, final) if r else '')


def de_int(n, year=False):
    if year and 1100 <= n <= 1999:
        h, r = divmod(n, 100)
        return de100(h, False) + 'hundert' + (de100(r, True) if r else '')
    if n < 1000:
        return de1000(n, True) if n else 'null'
    if n < 1000000:
        th, r = divmod(n, 1000)
        return ('' if th == 1 else de1000(th, False)) + 'tausend' + (de1000(r, True) if r else '')
    return str(n)


def ur_int(n, year=False):
    if n < 100:
        return _UR[n]
    if year and 1100 <= n <= 1999:
        h, r = divmod(n, 100)
        return _UR[h] + ' سو' + (' ' + _UR[r] if r else '')
    if n < 1000:
        h, r = divmod(n, 100)
        return _UR[h] + ' سو' + (' ' + _UR[r] if r else '')
    if n < 100000:
        th, r = divmod(n, 1000)
        return ur_int(th) + ' ہزار' + (' ' + ur_int(r) if r else '')
    if n < 10000000:
        lk, r = divmod(n, 100000)
        return ur_int(lk) + ' لاکھ' + (' ' + ur_int(r) if r else '')
    if n < UR_MAX:
        cr, r = divmod(n, 10000000)
        return ur_int(cr) + ' کروڑ' + (' ' + ur_int(r) if r else '')
    return str(n)


_TOKEN = re.compile(r'(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(%?)')
_ORD = re.compile(r'\.\s+[A-ZÄÖÜ]')


def speak_numbers(text, lang):
    """rewrite every numeral in `text` as words for lang ('de' | 'ur'); other languages are returned unchanged"""
    if lang not in ('de', 'ur'):
        return text
    word, point, pct = (de_int, ' Komma ', ' Prozent') if lang == 'de' else (ur_int, ' اعشاریہ ', ' فیصد')
    ones = (de100, ) if lang == 'de' else None

    def digit(c):
        return (_DE1[int(c)] if lang == 'de' else _UR[int(c)])

    def sub(m):
        whole, dec, pc = m.group(1).replace(',', ''), m.group(2), m.group(3)
        after = text[m.end():m.end() + 3]
        cur = re.match(r'\s+(Dollars?|Euros?|dollars?|euros?)\b', text[m.end():m.end() + 10])
        if dec and len(dec) == 2 and cur and not pc and int(whole) < 1000000:           # money: "4.50 Dollar" -> "vier Dollar fünfzig"
            c = int(dec)
            tail = (' ' + word(c)) if c else ''
            if lang == 'ur' and c:
                tail += ' cent'                                                # English words stay English in Urdu narration
            return word(int(whole)) + ' ' + cur.group(1) + tail, m.end() + len(cur.group(0))
        if lang == 'de' and not dec and not pc and _ORD.match(after):          # "15. August": an ordinal — leave it to the voice
            return m.group(0)
        n = int(whole)
        if n >= (UR_MAX if lang == 'ur' else 1000000):
            return m.group(0)
        is_year = (not dec and not pc and ',' not in m.group(1) and 1100 <= n <= 2099 and not re.match(r'\s*(?:Milliarde|Million|Billion|Trillion|ارب|کھرب|ملین)', text[m.end():m.end() + 14], re.I))
        s = (de_int(n, year=is_year and n < 2000) if lang == 'de' else ur_int(n, year=is_year and n < 2000))
        if lang == 'de' and not dec and not pc and re.match(r'\s+(?:Million|Milliarde|Billion|Dollar|Euro|Prozent|Jahr)', text[m.end():m.end() + 12]) and s.endswith('eins'):
            s = s[:-1]                                                          # "ein Dollar", "eine Million" (the voice inflects "eine")
        if dec:
            s += point + ' '.join(digit(c) for c in dec)
        return s + (pct if pc else '')
    out, pos = [], 0
    for m in _TOKEN.finditer(text):
        if m.start() < pos:
            continue
        r = sub(m)
        out.append(text[pos:m.start()])
        if isinstance(r, tuple):
            out.append(r[0])
            pos = r[1]
        else:
            out.append(r)
            pos = m.end()
    out.append(text[pos:])
    return ''.join(out)
