"""Convert explicit IPA syllables or sign sequences for Sorijamo Square."""
import argparse
import unicodedata
from build import extension_table, native_block, parse
from inventory import records
from addendum import extra_records

def nfd(text):
    return unicodedata.normalize('NFD',text)

def encode_blocks(value):
    extensions={parse(nfd(s))[0]:chr(cp) for cp,s in extension_table().items()}
    chars=[]
    for syllable in parse(nfd(value)):
        result=native_block(syllable.onset, syllable.nucleus, syllable.coda)
        result=result if result is not None else extensions.get(syllable)
        if result is None:
            raise ValueError(f'no glyph for {syllable.ipa!r}; use blocks.py svg')
        chars.append(result)
    return ''.join(chars)

def sign_map(extended):
    pairs={chr(cp):s for cp,(s,_) in records().items()}
    if extended:
        pairs.update({chr(cp):s for cp,(s,*_) in extra_records().items()})
    return pairs

def encode_signs(ipa,*,extended=False):
    """Search the longest known sequence, without inferring articulation."""
    cmap={nfd(s):c for c,s in sign_map(extended).items()}
    limit=max(map(len,cmap))
    text=nfd(ipa)
    out=[]
    i=0
    while i<len(text):
        ch=text[i]
        if ch.isspace() or ch in '/[]()':
            out.append(ch)
            i+=1
            continue
        for width in range(min(limit,len(text)-i),0,-1):
            key=text[i:i+width]
            if key in cmap:
                out.append(cmap[key])
                i+=width
                break
        else:
            raise ValueError(f'unsupported IPA symbol: {ch!r} at normalized index {i}')
    return ''.join(out)

def decode_signs(encoded,*,extended=False):
    cmap=sign_map(extended)
    out=[]
    for c in encoded:
        if c.isspace() or c in '/[]()':
            out.append(c)
        elif c in cmap:
            out.append(cmap[c])
        else:
            raise ValueError(f'unsupported Sorijamo sign: U+{ord(c):04X}')
    return nfd(''.join(out))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('value',help='IPA notation or, with --decode-signs, Sorijamo text')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--signs',action='store_true',help='encode individual sign entries')
    mode.add_argument('--decode-signs',action='store_true',help='restore IPA from Sorijamo signs')
    p.add_argument('--extended',action='store_true',help='enable the opt-in IPA addendum')
    args=p.parse_args()
    if args.extended and not (args.signs or args.decode_signs):
        p.error('--extended requires --signs or --decode-signs')
    try:
        if args.signs:
            output=encode_signs(args.value,extended=args.extended)
        elif args.decode_signs:
            output=decode_signs(args.value,extended=args.extended)
        else:
            output=encode_blocks(args.value)
        print(output)
    except ValueError as exc:
        p.error(str(exc))
