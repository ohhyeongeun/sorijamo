"""Convert an explicit IPA syllable list to text for Sorijamo Square."""
import argparse
import unicodedata
from build import extension_table, native_block, parse
from inventory import records

def encode_blocks(value):
    normalized=lambda text: unicodedata.normalize("NFD", text)
    extensions={parse(normalized(s))[0]:chr(cp) for cp,s in extension_table().items()}
    chars=[]
    for syllable in parse(normalized(value)):
        result=native_block(syllable.onset, syllable.nucleus, syllable.coda)
        result=result if result is not None else extensions.get(syllable)
        if result is None:
            raise ValueError(f'no glyph for {syllable.ipa!r}; use blocks.py svg')
        chars.append(result)
    return ''.join(chars)

def encode_signs(ipa):
    """Encode individual IPA symbols, without guessing syllable boundaries."""
    from sorijamo import ipa_units
    cmap={s:chr(cp) for cp,(s,_) in records().items()}
    out=[]
    for c in ipa_units(unicodedata.normalize('NFD',ipa)):
        if c.isspace() or c in '/[]()':
            out.append(c)
        elif c in cmap:
            out.append(cmap[c])
        else:
            raise ValueError(f'unsupported IPA symbol: {c!r}')
    return ''.join(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('syllables',help='Each syllable uses onset:nucleus:coda')
    p.add_argument('--signs',action='store_true',help='show individual IPA signs instead of composing syllables')
    args=p.parse_args()
    try:
        print((encode_signs if args.signs else encode_blocks)(args.syllables))
    except ValueError as exc:
        p.error(str(exc))
