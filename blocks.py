"""Explicit IPA syllables to font-independent, square Sorijamo blocks."""
import argparse
from dataclasses import dataclass
from html import escape
import re
import unicodedata as ud

from native_block import native_block
from sorijamo import ENC, ONSET, MARKS, PROSODY, VOWELS, ipa_units

VOWEL_SET = {s for row in VOWELS for cell in row for s in cell.split('/') if s != '-'} | {'ɚ','ɝ'}
CONSONANT_SET = set(ENC).difference(VOWEL_SET, MARKS, PROSODY) | {'ʼ'}
MODIFIERS = set(MARKS) | set('ːˑ˥˦˧˨˩̋́̄̀̏̌̂᷄᷅᷈')
# Hand-drawn vector skeletons in an 18-by-18 grid. Not extracted from a font.
C = dict(zip('ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ', (
    'M2 3H16V15', 'M2 3V15H16', 'M16 3H2V15H16', 'M2 3H16V9H2V15H16',
    'M2 3H16V15H2Z', 'M2 3V15H16V3M2 9H16', 'M2 15L9 3L16 15',
    'M9 3a6 6 0 1 0 0 12a6 6 0 1 0 0-12', 'M2 4H16M2 15L9 4L16 15',
    'M6 2H12M2 6H16M3 15L9 6L15 15', 'M2 3H16V15M2 9H16',
    'M16 3H2V15H16M2 9H16', 'M2 3H16M2 15H16M5 3V15M13 3V15',
    'M6 2H12M2 6H16M9 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8',
), strict=True))
V = dict(zip('ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ', (
    'M7 2V16M7 9H15', 'M5 2V16M13 2V16M5 9H13',
    'M6 2V16M6 7H14M6 11H14', 'M5 2V16M13 2V16M5 7H13M5 11H13',
    'M11 2V16M3 9H11', 'M8 2V16M14 2V16M2 9H8',
    'M12 2V16M4 7H12M4 11H12','M8 2V16M14 2V16M2 7H8M2 11H8',
    'M2 12H16M9 4V12','M2 12H8M5 6V12M11 3V16M11 8H16',
    'M1 12H7M4 6V12M10 3V16M16 3V16M10 8H16', 'M2 12H8M5 6V12M13 3V16',
    'M2 12H16M6 5V12M12 5V12', 'M2 6H16M9 6V14',
    'M2 6H8M5 6V12M15 3V16M9 9H15', 'M1 6H7M4 6V12M11 3V16M17 3V16M7 9H11',
    'M2 6H8M5 6V12M13 3V16', 'M2 6H16M6 6V13M12 6V13',
    'M2 9H16', 'M2 9H8M13 3V16', 'M9 2V16',
), strict=True))
OLD = {
    'ᄫ':'M3 2V9H15V2M3 5H15M9 11a3 3 0 1 0 0 6a3 3 0 1 0 0-6',
    'ᅀ':'M2 15L9 3L16 15Z',
    'ᅌ':'M9 1V4M9 4a6 6 0 1 0 0 12a6 6 0 1 0 0-12',
    'ᆞ':'M8 9h2',
}
DOUBLE = dict(zip('ㄲㄸㅃㅆㅉ', 'ㄱㄷㅂㅅㅈ', strict=True))
MAX_BLOCKS = 64


@dataclass(frozen=True)
class Syllable:
    onset: str
    nucleus: str
    coda: str

    @property
    def ipa(self):
        return self.onset + self.nucleus + self.coda


def units(group):
    return ipa_units(ud.normalize('NFD',group))


def parse(value):
    chunks = value.split()
    if not 1 <= len(chunks) <= MAX_BLOCKS:
        raise ValueError(f'give 1 to {MAX_BLOCKS} blocks')
    blocks = []
    for chunk in chunks:
        parts = chunk.split(':')
        if len(parts) != 3:
            raise ValueError(f'use onset:nucleus:coda: {chunk!r}')
        for name, part, bases in zip(('onset','nucleus','coda'),parts,
                                     (CONSONANT_SET,VOWEL_SET,CONSONANT_SET),strict=True):
            items = units(part)
            if len(items) > 6:
                raise ValueError(f'{name} may contain at most six IPA units')
            if part and (not items or items[0] not in bases or any(ch not in bases | MODIFIERS | {'͡','͜'} for ch in items)):
                raise ValueError(f'{name} has invalid IPA units: {part!r}')
        if not parts[1]:
            raise ValueError('nucleus must contain at least one vowel')
        blocks.append(Syllable(*parts))
    return blocks


# Single-stroke signatures: no IPA token is rendered as a miniature syllable.
# Dimensions are varied by role; stroke thickness stays constant across roles.
BASE_C = dict(zip('kntlmpshŋvz', 'ㄱㄴㄷㄹㅁㅂㅅㅎᅌᄫᅀ', strict=True))
BASE_V = dict(zip('aouɯieʌ', 'ㅏㅗㅜㅡㅣㅔᆞ', strict=True))
HORIZONTAL_FORMS = set('ㅗㅜㅡᆞ')
# Shared axis for familiar ㅗ/ㅜ/ㅡ + vertical groups. Only coalesce when
# the first vowel is explicitly nonsyllabic; nothing is silently deleted.
MIXED = {
    'o̯a': ('ㅗ','ㅏ'), 'o̯i': ('ㅗ','ㅣ'),
    'u̯e': ('ㅜ','ㅔ'), 'u̯i': ('ㅜ','ㅣ'), 'ɯ̯i': ('ㅡ','ㅣ'),
}


def _inventory():
    # Anchor each unsupported vowel near a familiar vowel family. The small
    # discriminating dots are project symbols, not historical phonetic values.
    families = ('iiyɪʏɨʉ', 'eeøɘɵɛœ', 'aaɶɑæɐ', 'ooɔɤɒ',
                'uuʊ', 'ɯɯ', 'ʌʌəɜɞɚɝ')
    vowel_groups = {v: BASE_V.get(g[0], 'ㅓ') for g in families for v in g[1:]}
    # Key the consonant anchors to the preserved v0.1 articulation map.
    groups = {}
    for ch in sorted(CONSONANT_SET - BASE_C.keys()):
        token = ENC[ch]
        source = ONSET[(ord(token)-0xAC00)//588]
        anchor = DOUBLE.get(source, source)
        groups.setdefault(anchor, []).append(ch)
    for ch in sorted(VOWEL_SET - BASE_V.keys()):
        groups.setdefault(vowel_groups.get(ch, 'ㅓ'), []).append(ch)
    return {ch: (anchor, i + 1) for anchor, chars in groups.items()
            for i, ch in enumerate(chars)}


EXTENSION = _inventory()
MARK_INDEX = {m: i + 1 for i, m in enumerate(sorted(MODIFIERS | {'͡','͜'}))}


def path(d, box):
    """Scale the skeleton, not its stroke width (also works in PDF exporters)."""
    x,y,w,h = box
    sx,sy = w/18,h/18
    scaled = []
    for match in re.finditer(r'([MHVLZah])([^A-Za-z]*)', d):
        command = match[1]
        p = [float(val) for val in re.findall(r'-?\d+(?:\.\d+)?',match[2])]
        if command in 'ML':
            vals = (x+p[0]*sx,y+p[1]*sy)
        elif command == 'H':
            vals = (x+p[0]*sx,)
        elif command == 'V':
            vals = (y+p[0]*sy,)
        elif command == 'h':
            vals = (p[0]*sx,)
        elif command == 'a':
            scaled.append(f'a{p[0]*sx:.2f} {p[1]*sy:.2f} {p[2]:.2f} '
                          f'{int(p[3])} {int(p[4])} {p[5]*sx:.2f} {p[6]*sy:.2f}')
            continue
        else:
            vals = ()
        scaled.append(command+' '.join(f'{v:.2f}' for v in vals))
    return '<path d="' + ''.join(scaled) + '"/>'


def dots(code, x, y, step, limit):
    # Draw only present bits; slots have fixed direction (top-left to right).
    return ''.join(f'<circle cx="{x+(i%limit)*step:.2f}" cy="{y+(i//limit)*step:.2f}" '
                   f'r=".85" fill="currentColor" stroke="none"/>'
                   for i in range(code.bit_length()) if code & (1 << i))


def char_shape(ch, box):
    x,y,w,h = box
    if ch in BASE_C or ch in BASE_V:
        anchor, code = (BASE_C if ch in BASE_C else BASE_V)[ch], 0
    else:
        anchor, code = EXTENSION[ch]
    d = (C | V | OLD)[anchor]
    if not code:
        return path(d, box)
    step = min(w*.15, 3)
    return (path(d,(x,y,w,h*.74)) +
            dots(code, x+w/2-step, y+h*.81, step, 3))


def letter_parts(items):
    clusters = []
    for item in items:
        if item in CONSONANT_SET or item in VOWEL_SET:
            clusters.append((item,[]))
        else:
            clusters[-1][1].append(item)
    return clusters


def cluster(items, box, role, *, optical=False):
    x,y,w,h = box
    letters = letter_parts(items)
    if not letters:
        return path(C['ㅇ'],(x+w*.22,y+h*.12,w*.56,h*.76)) if role == 'onset' else ''
    # Like ㅄ and ㅺ: syllable position has one width, split side-by-side.
    num = len(letters)
    if role == 'coda' and num <= 2:
        cap = min(w, (68 if num == 1 else 76) if optical else (29 if num == 1 else 54))
        x,w = x+(w-cap)/2,cap
    step = w/num
    out=[]
    for i,(ch, marks) in enumerate(letters):
        lx = x+i*step
        # Attached marks live under their host, never become miniature cells.
        mh = min(h*.32, 5+2*len(marks)) if marks else 0
        out.append(char_shape(ch,(lx,y,step,h-mh)))
        for j,m in enumerate(marks):
            side = min(2.,step/7)
            out.append(dots(MARK_INDEX[m],lx+step*.25,y+h-mh+(j+.4)*mh/len(marks),side,6))
    return ''.join(out)


def joined_vowel(nucleus, side, base):
    # The horizontal stroke goes under the onset and meets the upright.
    bx, by, bw, bh = base
    sx, sy, sw, sh = side
    h, v = MIXED[nucleus]
    stem = {'ㅏ':7,'ㅣ':9,'ㅔ':8}[v]
    spine = sx + sw * stem/18
    axis = by+bh*.57
    start = bx+bw*.08
    pillar = f'M{start:.2f} {axis:.2f}H{spine:.2f}'
    if h != 'ㅡ':
        tick = start+(spine-start)*.41
        tip = axis + bh * (-.40 if h == 'ㅗ' else .35)
        pillar += f'M{tick:.2f} {axis:.2f}V{tip:.2f}'
    return f'<path d="{pillar}"/>' + path(V[v],side)


def render_block(b, *, optical=False):
    l,v,t = units(b.onset),units(b.nucleus),units(b.coda)
    tail_y = (65 if optical else 71) if t else 94
    y, right = (6,95) if optical else (9,90)
    upper = tail_y-y-(2 if optical else 4)
    # '가': tall medial to the right; '고': broad medial underneath;
    # '과': the medial occupies both positions, wrapping around the onset.
    norm = ud.normalize('NFD', b.nucleus)
    if norm in MIXED:
        # Align the joined horizontal bar with the vertical stem.
        base = (10,y+upper*.69,80,upper*.31)
        side = (60,y+3,32,upper)
        pieces = cluster(l,(10 if optical else 13,y,48 if optical else 43,upper*.69 if optical else upper*.67),'onset') + joined_vowel(norm,side,base)
        layout = 'mixed'
    elif all((BASE_V.get(ch) or EXTENSION[ch][0]) in HORIZONTAL_FORMS for ch,_ in letter_parts(v)):
        pieces = (cluster(l,(13 if optical else 19,y,74 if optical else 62,upper*.65),'onset') +
                  cluster(v,(12,y+upper*.65,76,upper*.35),'nucleus'))
        layout = 'horizontal'
    else:
        pieces = (cluster(l,(7 if optical else 10,y+upper*.08,48 if optical else 45,upper*.81 if optical else upper*.78),'onset') +
                  cluster(v,(54,y,right-54,upper),'nucleus'))
        layout = 'vertical'
    if t:
        pieces += cluster(t,(12,tail_y,76,28 if optical else 21),'coda',optical=optical)
    return layout,pieces


def svg(blocks, *, optical=False):
    n = len(blocks)
    if not 1 <= n <= MAX_BLOCKS:
        raise ValueError('invalid number of blocks')
    width = n * 100
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 100" width="{width}" height="100" role="img">',
             '<title>Sorijamo syllable blocks: '+escape(' '.join(b.ipa for b in blocks))+'</title>',
             '<g fill="none" color="#172a3a" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">']
    for i,b in enumerate(blocks):
        layout, pieces = render_block(b,optical=optical)
        groups = {'onset': b.onset, 'nucleus': b.nucleus, 'coda': b.coda}
        data = ' '.join(f'data-{k}="{escape(v,quote=True)}"' for k,v in groups.items())
        parts.append(f'<g transform="translate({i*100} 0)" data-layout="{layout}" data-ipa="{escape(b.ipa,quote=True)}" {data}><title>{escape(b.ipa)}</title>{pieces}</g>')
    return '\n'.join((*parts,'</g></svg>'))+'\n'

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('svg','native'))
    p.add_argument('notation', help='IPA onset:nucleus:coda per block; separate multiple blocks with spaces')
    a = p.parse_args(argv)
    try:
        blocks=parse(a.notation)
        if a.mode == 'svg':
            print(svg(blocks),end='')
        else:
            rendered=[]
            for b in blocks:
                char=native_block(b.onset,b.nucleus,b.coda)
                if char is None:
                    raise ValueError(f'no exact native Hangul block for {b.ipa!r}; use svg')
                rendered.append(char)
            print(' '.join(rendered))
    except ValueError as e:
        p.error(str(e))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
