"""Convert an explicit IPA syllable list to text for Sorijamo Square."""
import argparse
import unicodedata
from build import extension_table, native_block, parse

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

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('syllables',help='Each syllable uses onset:nucleus:coda')
    args=p.parse_args()
    try:
        print(encode_blocks(args.syllables))
    except ValueError as exc:
        p.error(str(exc))
