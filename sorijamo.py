"""Sorijamo 0.1: reversible Hangul-based notation for IPA text."""
import argparse
import re
import sys
import unicodedata as ud

SEP = '·'
# Place is encoded by the onset. Manner is encoded by the medial.
# Slash separates the voiceless and voiced glyphs in each cell, not tokens.
PLACES = 'ㄱ ㄴ ㄷ ㄹ ㅁ ㅂ ㅅ ㅈ ㅊ ㅋ ㅌ ㅍ'.split()
MANNERS = 'ㅏ ㅑ ㅓ ㅕ ㅗ ㅛ ㅜ ㅠ'.split()
ROWS = (
    ('p/b', '-/-', '-/-', 't/d', '-/-', 'ʈ/ɖ', 'c/ɟ', 'k/ɡ', 'q/ɢ', '-/-', '-/-', 'ʔ/-'),
    ('-/m', '-/ɱ', '-/-', '-/n', '-/-', '-/ɳ', '-/ɲ', '-/ŋ', '-/ɴ', '-/-', '-/-', '-/-'),
    ('-/ʙ', '-/-', '-/-', '-/r', '-/-', '-/-', '-/-', '-/-', '-/ʀ', '-/-', '-/-', '-/-'),
    ('-/-', '-/ⱱ', '-/-', '-/ɾ', '-/-', '-/ɽ', '-/-', '-/-', '-/-', '-/-', '-/-', '-/-'),
    ('ɸ/β', 'f/v', 'θ/ð', 's/z', 'ʃ/ʒ', 'ʂ/ʐ', 'ç/ʝ', 'x/ɣ', 'χ/ʁ', 'ħ/ʕ', '-/-', 'h/ɦ'),
    ('-/-', '-/-', '-/-', 'ɬ/ɮ', '-/-', '-/-', '-/-', '-/-', '-/-', '-/-', '-/-', '-/-'),
    ('-/-', '-/ʋ', '-/-', '-/ɹ', '-/-', '-/ɻ', '-/j', '-/ɰ', '-/-', '-/-', '-/-', '-/-'),
    ('-/-', '-/-', '-/-', '-/l', '-/-', '-/ɭ', '-/ʎ', '-/ʟ', '-/-', '-/-', '-/-', '-/-'),
)
# Affricates are represented compositionally with tie bars; these are single units.
OTHER = tuple('ʍwɥʜʢʡɕʑɺɧɚɝg')
CLICKS = tuple('ʘǀǃǂǁ')
IMPLOSIVES = tuple('ɓɗʄɠʛ')
# Each vowel row contains (front, central, back), unrounded/rounded.
VOWELS = (
    ('i/y', 'ɨ/ʉ', 'ɯ/u'),
    ('ɪ/ʏ', '-/-', '-/ʊ'),
    ('e/ø', 'ɘ/ɵ', 'ɤ/o'),
    ('-/-', 'ə/-', '-/-'),
    ('ɛ/œ', 'ɜ/ɞ', 'ʌ/ɔ'),
    ('æ/-', 'ɐ/-', '-/-'),
    ('a/ɶ', '-/-', 'ɑ/ɒ'),
)
# One token per IPA combining/spacing mark; no silent semantic validation.
MARKS = tuple('̥̬̊ʰ̹̜̟̠̩̯̈̽˞̤̰̼ʷʲˠˤ̴̝̞̘̙̪̺̻̃ⁿˡ̚ʼ͜͡')
PROSODY = tuple('ˈˌːˑ̆.|‖‿˥˦˧˨˩ꜜꜛ↗↘̋́̄̀̏̌̂᷄᷅᷈')
SEED = {
    'k':'ᄀ','n':'ᄂ','t':'ᄃ','l':'ᄅ','m':'ᄆ','p':'ᄇ','s':'ᄉ','h':'ᄒ',
    'ŋ':'ᅌ','v':'ᄫ','z':'ᅀ','ʌ':'ᆞ',
    'a':'ᅡ','o':'ᅩ','u':'ᅮ','ɯ':'ᅳ','i':'ᅵ','e':'ᅦ',
}
ONSET = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
MEDIAL = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'


def block(onset, medial, marked=False):
    # U+11AB (ㄴ) as the coda marks the second element of a pair.
    return chr(0xAC00 + (ONSET.index(onset) * 21 + MEDIAL.index(medial)) * 28 + (4 if marked else 0))


def table():
    result = {}
    def add(ipa, token):
        if ipa in result:
            raise ValueError(f'duplicate IPA symbol: {ipa}')
        result[ipa] = SEED.get(ipa, token)
    for medial, row in zip(MANNERS, ROWS, strict=True):
        for onset, cell in zip(PLACES, row, strict=True):
            for second, symbol in enumerate(cell.split('/')):
                if symbol != '-':
                    add(symbol, block(onset, medial, bool(second)))
    for vowel, row in zip('ㅏㅐㅑㅒㅓㅔㅕ', VOWELS, strict=True):
        for onset, cell in zip('ㄲㄸㅃ', row, strict=True):
            for second, symbol in enumerate(cell.split('/')):
                if symbol != '-':
                    add(symbol, block(onset, vowel, bool(second)))
    for onset, group in (('ㅆ', OTHER), ('ㅉ', CLICKS + IMPLOSIVES), ('ㅎ', MARKS), ('ㅇ', PROSODY)):
        for index, symbol in enumerate(group):
            add(symbol, block(onset, MEDIAL[index % 21], index >= 21))
    if len(set(result.values())) != len(result):
        raise ValueError('duplicate output token')
    return result


ENC = table()
DEC = {token: ipa for ipa, token in ENC.items()}
BOUNDARIES = frozenset('/[]()')
ESCAPE = re.compile(r'※[0-9A-F]{1,6}\Z')


def ipa_units(chunk):
    # ç is an IPA base, but Unicode NFD decomposes it into c + cedilla.
    # Restore this base even when a lower-class IPA mark intervenes.
    chars = list(chunk)
    for i, ch in enumerate(chars):
        if ch == 'c':
            j = i + 1
            while j < len(chars) and 0 < ud.combining(chars[j]) < 202:
                j += 1
            if j < len(chars) and chars[j] == '\u0327':
                chars[i] = 'ç'
                del chars[j]
    return chars


def encode(ipa, *, escape=False):
    """Encode IPA in NFD, preserving spacing and transcription brackets."""
    chunks = re.split(r'(\s+|[/\[\]()])', ud.normalize('NFD', ipa))
    def token(symbol):
        if symbol in ENC:
            return ENC[symbol]
        if escape and not 0xD800 <= ord(symbol) <= 0xDFFF:
            return f'※{ord(symbol):X}'
        raise ValueError(f'unsupported IPA symbol {symbol!r} (U+{ord(symbol):04X}); try --escape')
    return ''.join(c if c and (c[0].isspace() or c in BOUNDARIES)
                   else SEP.join(token(ch) for ch in ipa_units(c)) for c in chunks)


def decode(encoded, *, escape=False):
    """Decode canonically equivalent Hangul text; reject malformed tokens."""
    chunks = re.split(r'(\s+|[/\[\]()])', ud.normalize('NFC', encoded))
    def symbol(token):
        if token in DEC:
            return DEC[token]
        if escape and ESCAPE.fullmatch(token):
            value = int(token[1:], 16)
            if value <= 0x10FFFF and not 0xD800 <= value <= 0xDFFF:
                return chr(value)
        raise ValueError(f'invalid Sorijamo token {token!r}')
    return ud.normalize('NFD', ''.join(
        c if not c or c[0].isspace() or c in BOUNDARIES
        else ''.join(symbol(piece) for piece in c.split(SEP)) for c in chunks))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('encode', 'decode', 'table'))
    parser.add_argument('value', nargs='?', help='Read UTF-8 stdin if omitted.')
    parser.add_argument('--escape', action='store_true', help='Allow explicit Unicode escapes for unmodeled symbols.')
    args = parser.parse_args(argv)
    if args.command == 'table':
        for ipa, spelling in ENC.items():
            name = ' '.join(ud.name(ch, '?') for ch in ipa)
            print(f'{ipa}\t{spelling}\t{name}')
        return 0
    from_stdin = args.value is None
    if from_stdin:
        sys.stdin.reconfigure(encoding='utf-8', newline='')
        sys.stdout.reconfigure(encoding='utf-8', newline='')
    operation = encode if args.command == 'encode' else decode
    try:
        result = operation(sys.stdin.read() if from_stdin else args.value, escape=args.escape)
    except ValueError as error:
        parser.error(str(error))
    sys.stdout.write(result + ('' if from_stdin else '\n'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
