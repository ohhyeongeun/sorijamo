"""Display selected IPA syllables as existing Unicode Hangul blocks."""
import unicodedata as ud
from sorijamo import SEED

_INITIAL = {'': 'ᄋ', **{c: SEED[c] for c in 'kntlmpshŋvz'}}
_INITIAL.update({'sk': 'ᄭ', 'st': 'ᄯ', 'sp': 'ᄲ', 'ps': 'ᄡ'})
_MEDIAL = {v: SEED[v] for v in 'aouɯieʌ'}
# Explicit nonsyllabic first vowel; do not equate /w/, /j/, or hiatus.
_MEDIAL.update({'o̯a': 'ᅪ', 'o̯i': 'ᅬ', 'u̯e': 'ᅰ', 'u̯i': 'ᅱ', 'ɯ̯i': 'ᅴ'})
_FINAL = {'': '', 'k': 'ᆨ', 'n': 'ᆫ', 't': 'ᆮ', 'l': 'ᆯ', 'm': 'ᆷ',
          'p': 'ᆸ', 's': 'ᆺ', 'h': 'ᇂ', 'ŋ': 'ᆼ', 'z': 'ᇫ', 'v': 'ᇦ',
          'ks': 'ᆪ', 'lk': 'ᆰ', 'lm': 'ᆱ', 'lp': 'ᆲ', 'ls': 'ᆳ', 'lh': 'ᆶ', 'ps': 'ᆹ'}


def native_block(onset, nucleus, coda):
    """Return one supported L/V[/T] block, or None. Display-only notation."""
    a, b, c = (ud.normalize('NFD', part) for part in (onset, nucleus, coda))
    if a not in _INITIAL or b not in _MEDIAL or c not in _FINAL:
        return None
    initial, vowel, final = _INITIAL[a], _MEDIAL[b], _FINAL[c]
    block = initial + vowel + final
    if ('\u1100' <= initial <= '\u1112' and '\u1161' <= vowel <= '\u1175'
            and (not final or '\u11a8' <= final <= '\u11c2')):
        return ud.normalize('NFC', block)
    # Keep all archaic conjoining characters explicit for font shaping.
    return block
