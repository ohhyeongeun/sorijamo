"""Build Sorijamo Square from original procedural Hangul outlines."""
import argparse
from itertools import product
from math import atan2, cos, pi, sin
from pathlib import Path
import sys
from xml.etree import ElementTree

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0,str(FOLDER.parent))
from blocks import C, V, OLD, DOUBLE, parse, svg
from native_block import _INITIAL, _MEDIAL, _FINAL, native_block
from sorijamo import ONSET, MEDIAL

TAIL = ' ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'
TAIL_CLUSTER = dict(zip('ㄳㄵㄶㄺㄻㄼㄽㄾㄿㅀㅄ',
    ['ㄱㅅ','ㄴㅈ','ㄴㅎ','ㄹㄱ','ㄹㅁ','ㄹㅂ','ㄹㅅ','ㄹㅌ','ㄹㅍ','ㄹㅎ','ㅂㅅ'],strict=True))
ARCH_L = {'ᅌ':'ᅌ','ᄫ':'ᄫ','ᅀ':'ᅀ','ᄭ':'ㅅㄱ','ᄯ':'ㅅㄷ','ᄲ':'ㅅㅂ','ᄡ':'ㅂㅅ'}
ARCH_V = {'ᆞ':'ᆞ'}
ARCH_T = {'ᇫ':'ᅀ','ᇦ':'ᄫ'}
MIXED = dict(zip('ㅘㅙㅚㅝㅞㅟㅢ',
                 [('ㅗ','ㅏ'),('ㅗ','ㅐ'),('ㅗ','ㅣ'),('ㅜ','ㅓ'),
                  ('ㅜ','ㅔ'),('ㅜ','ㅣ'),('ㅡ','ㅣ')],strict=True))
HORIZONTAL = set('ㅗㅛㅜㅠㅡᆞ')
# Glyph-space units (UPM 1000), including punctuation-free safety margins.
STROKE = 46
ARCH_EPOCH = 3786912000   # Reproducible OpenType timestamps (2024-01-01 UTC).

def cp_name(cp):
    return f'uni{cp:04X}'

def extension_table():
    result={}
    seen=set()
    for row in (FOLDER/'extended.tsv').read_text(encoding='utf-8').splitlines():
        if not row.strip() or row.startswith('#'):
            continue
        c,s=row.split('\t')
        cp=int(c,16)
        if not 0xE000 <= cp <= 0xF8FF or cp in result or s in seen or len(parse(s)) != 1:
            raise ValueError(f'invalid extension row: {row}')
        result[cp]=s
        seen.add(s)
    return result

def poly(pen, points):
    coords=[tuple(map(round,p)) for p in points]
    pen.moveTo(coords[0])
    for p in coords[1:]:
        pen.lineTo(p)
    pen.closePath()

def disc(pen,x,y,r):
    # Four quadratic arcs form a softly squared dot.
    pen.moveTo((round(x+r),round(y)))
    for px,py,qx,qy in [(x+r,y-r,x,y-r),(x-r,y-r,x-r,y),
                        (x-r,y+r,x,y+r),(x+r,y+r,x+r,y)]:
        pen.qCurveTo((round(px),round(py)),(round(qx),round(qy)))
    pen.closePath()

def stroke(pen,a,b,w=STROKE):
    x,y=a; X,Y=b; r=w/2
    if a==b:
        disc(pen,x,y,r)
        return
    theta=atan2(Y-y,X-x)
    poly(pen, [(X+r*cos(theta+pi/2-i*pi/8),Y+r*sin(theta+pi/2-i*pi/8))
                for i in range(9)] +
               [(x+r*cos(theta-pi/2-i*pi/8),y+r*sin(theta-pi/2-i*pi/8))
                for i in range(9)])

class Skeleton(BasePen):
    """Flatten small curves into monoline strokes in final font units."""
    def __init__(self,pen,transform,w):
        super().__init__(None)
        self.pen=pen
        self.transform=transform
        self.w=w
        self.pos=self.start=None
    def _moveTo(self,p):
        self.pos=self.start=p
    def _lineTo(self,p):
        stroke(self.pen,self.transform(self.pos),self.transform(p),self.w)
        self.pos=p
    def _curveToOne(self,p1,p2,p3):
        p0=self.pos
        for i in range(1,7):
            t=i/6; u=1-t
            self._lineTo(tuple(u**3*p0[j]+3*u*u*t*p1[j]+3*u*t*t*p2[j]+t**3*p3[j] for j in range(2)))
    def _closePath(self):
        if self.pos != self.start:
            self._lineTo(self.start)
    def _endPath(self):
        pass

def skeleton(pen,d,box,w=STROKE):
    x,y,b,h=box
    parse_path(d,Skeleton(pen,lambda p:(x+b*p[0]/18, y-h*p[1]/18),w))

def consonants(pen,forms,box):
    x,y,b,h=box
    if forms in DOUBLE:
        forms=DOUBLE[forms]*2
    chunk=b/len(forms)
    for i,ch in enumerate(forms):
        skeleton(pen,(C | OLD)[ch],(x+i*chunk+7,y,chunk-14,h))

def vowel(pen,ch,box):
    x,y,w,h=box
    if ch=='ᆞ':
        disc(pen,x+w*.55,y-h*.51,32)
    else:
        skeleton(pen,V[ch],box)

def form_l(c):
    return ARCH_L[c] if c in ARCH_L else ONSET[ord(c)-0x1100]

def form_v(c):
    return ARCH_V[c] if c in ARCH_V else MEDIAL[ord(c)-0x1161]

def form_t(c):
    if not c:
        return ''
    if c in ARCH_T:
        return ARCH_T[c]
    ch=TAIL[ord(c)-0x11A7]
    return TAIL_CLUSTER.get(ch,ch)

def glyph_of(p):
    g=p.glyph()
    if g.numberOfContours>1:
        # OpenType OVERLAP_SIMPLE: strokes overlap using the nonzero fill rule.
        g.flags[0]|=0x40
    return g

def syllable(glyphs,l,v,t):
    def component(kind,args):
        key=(kind,args)
        if key in cache:
            return cache[key]
        name=f'part{len(cache)}'
        p=TTGlyphPen(None)
        if kind=='l' or kind=='t':
            consonants(p,*args)
        elif kind=='v':
            vowel(p,*args)
        elif kind=='bar':
            ch,x,y,end=args
            stroke(p,(x,y),(end,y))
            if ch in 'ㅗㅜ':
                a=x+(end-x)*.40
                stroke(p,(a,y),(a,y+(95 if ch=='ㅗ' else -80)))
        glyphs[name]=glyph_of(p)
        cache[key]=name
        return name

    p=TTGlyphPen(glyphs)
    def add(kind,*args):
        p.addComponent(component(kind,args),(1,0,0,1,0,0))
    top=820
    floor=300 if t else 38
    h=top-floor
    if v in MIXED:
        horiz,vert=MIXED[v]
        add('l',l,(120,top,470,round(h*.71)))
        # Account for each stem's skeleton x-coordinate.
        stem={'ㅏ':7,'ㅐ':5,'ㅣ':9,'ㅓ':11,'ㅔ':8}[vert]
        box=(615,top,260,h)
        add('bar',horiz,132,round(floor+h*.20),round(615+260*stem/18))
        add('v',vert,box)
    elif v in HORIZONTAL:
        add('l',l,(200,top+10,600,round(h*.65)))
        add('v',v,(105,round(top-h*.63),790,round(h*.37)))
    else:
        add('l',l,(95,round(top-h*.06),460,round(h*.88)))
        add('v',v,(552,top,365,h))
    if t:
        width=565 if len(t)>1 or t in DOUBLE else 420
        add('t',t,((1000-width)//2,275,width,255))
    result=p.glyph()
    if len(result.components)>1:
        result.components[0].flags|=0x0400  # OVERLAP_COMPOUND, e.g. ㅘ stem + bar.
    return result

cache={}

def extended_glyph(s):
    p=TTGlyphPen(None)
    svg_root=ElementTree.fromstring(svg(parse(s)))
    ns='{http://www.w3.org/2000/svg}'
    for path in svg_root.iter(ns+'path'):
        d=path.get('d')
        if path.get('transform'):
            raise ValueError('unexpected SVG path transform')
        parse_path(d,Skeleton(p,lambda xy:(53+8.94*xy[0],900-8.95*xy[1]),STROKE))
    for circ in svg_root.iter(ns+'circle'):
        x,y=float(circ.get('cx')),float(circ.get('cy'))
        disc(p,53+x*8.94,900-y*8.95,14)
    return glyph_of(p)

def build(target):
    cache.clear()
    missing=TTGlyphPen(None)
    for a,b in [((250,100),(750,100)),((750,100),(750,740)),
                ((750,740),(250,740)),((250,740),(250,100))]:
        stroke(missing,a,b)
    glyphs={'.notdef':glyph_of(missing),'space':TTGlyphPen(None).glyph()}
    cmap={32:'space',0x3000:'space.full'}
    glyphs['space.full']=TTGlyphPen(None).glyph()
    # All standard modern syllables, irrespective of IPA notation coverage.
    for l,v,t in product(range(19),range(21),range(28)):
        cp=0xAC00+(l*21+v)*28+t
        name=cp_name(cp)
        cmap[cp]=name
        glyphs[name]=syllable(glyphs,ONSET[l],MEDIAL[v],form_t(chr(0x11A7+t)) if t else '')
    # Isolated compatibility jamo used in Hangul charts and examples.
    for ch in 'ㄱㄲㄳㄴㄵㄶㄷㄸㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅃㅄㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'+MEDIAL+'ㅿㆁㆍ':
        name=cp_name(ord(ch))
        p=TTGlyphPen(None)
        rect=(120,820,760,740)
        if ch in MEDIAL and ch in MIXED:
            # Reuse the genuine mixed outline; hide the onset using a dedicated
            # medial-only layout, not a precomposed character.
            h,v=MIXED[ch]
            stem={'ㅏ':7,'ㅐ':5,'ㅣ':9,'ㅓ':11,'ㅔ':8}[v]
            end=560+300*stem/18
            stroke(p,(170,270),(end,270))
            if h!='ㅡ':
                stroke(p,(345,270),(345,270+(135 if h=='ㅗ' else -110)))
            vowel(p,v,(560,800,300,680))
        elif ch in MEDIAL or ch=='ㆍ':
            vowel(p,'ᆞ' if ch=='ㆍ' else ch,rect)
        else:
            consonants(p,{'ㅿ':'ᅀ','ㆁ':'ᅌ'}.get(ch,TAIL_CLUSTER.get(ch,ch)),rect)
        cmap[ord(ch)]=name
        glyphs[name]=glyph_of(p)
    archaic_rules=[]
    for l,v,t in product(_INITIAL,_MEDIAL,_FINAL):
        block=native_block(l,v,t)
        if len(block)<2:
            continue
        # Map the existing Unicode jamo, not the museum's private codes.
        for c in block:
            cp=ord(c)
            if cp not in cmap:
                nm=cp_name(cp)
                cmap[cp]=nm
                p=TTGlyphPen(None)
                b=(120,820,760,760)
                if 0x1160 <= cp <= 0x11A7:
                    vowel(p,form_v(c),b)
                else:
                    consonants(p,form_l(c) if cp<0x1160 else form_t(c),b)
                glyphs[nm]=glyph_of(p)
        name='jamo'+'_'.join(f'{ord(c):04X}' for c in block)
        glyphs[name]=syllable(glyphs,form_l(block[0]),form_v(block[1]),form_t(block[2]) if len(block)==3 else '')
        archaic_rules.append((block,name))
    for cp,s in extension_table().items():
        name=cp_name(cp)
        cmap[cp]=name
        glyphs[name]=extended_glyph(s)
    f=FontBuilder(1000,isTTF=True)
    f.setupGlyphOrder(list(glyphs))
    f.setupCharacterMap(cmap)
    f.setupGlyf(glyphs)
    f.setupHorizontalMetrics({g: (320 if g=='space' else 1000,getattr(gl,'xMin',0))
                              for g,gl in glyphs.items()})
    f.setupHorizontalHeader(ascent=934,descent=-170,lineGap=80)
    f.setupNameTable({'familyName':'Sorijamo Square','styleName':'Regular',
      'uniqueFontIdentifier':'SorijamoSquare-Regular-0.1',
      'fullName':'Sorijamo Square Regular','psName':'SorijamoSquare-Regular',
      'version':'Version 0.100','licenseDescription':'MIT License',
      'licenseInfoURL':'https://github.com/ohhyeongeun/sorijamo/blob/main/LICENSE',
      'manufacturer':'Sorijamo Project'})
    f.setupOS2(sTypoAscender=934,sTypoDescender=-170,sTypoLineGap=80,
               usWinAscent=934,usWinDescent=170,fsSelection=0x40,usWeightClass=400,fsType=0)
    f.setupPost(keepGlyphNames=True)
    rules='\n'.join('sub '+' '.join(cp_name(ord(c)) for c in s)+' by '+g+';'
                    for s,g in sorted(archaic_rules,key=lambda sg:(-len(sg[0]),sg[0])))
    addOpenTypeFeaturesFromString(f.font,
        'languagesystem DFLT dflt; languagesystem hang dflt; '
        'lookup Archaic useExtension {\n'+rules+'\n} Archaic; '
        'feature ccmp { lookup Archaic; } ccmp;')
    f.font['head'].created=f.font['head'].modified=ARCH_EPOCH
    f.font.recalcTimestamp=False
    f.font['head'].fontRevision=.1
    target.parent.mkdir(parents=True,exist_ok=True)
    f.save(target)
    print(f'{target.name}: 11172 modern / {len(archaic_rules)} archaic / {len(extension_table())} private extensions')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,default=FOLDER/'SorijamoSquare-Regular.ttf')
    args=ap.parse_args()
    build(args.output)

if __name__=='__main__':
    main()
