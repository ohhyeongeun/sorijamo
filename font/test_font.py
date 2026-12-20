"""Inspect the actual font's cmap, metrics, ligatures and rasterization."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image, ImageFont, features
from fontTools.ttLib import TTFont
from build import build, extension_table
from convert import encode_blocks, encode_signs, decode_signs, nfd
from addendum import extra_records
from inventory import records

class FontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=TemporaryDirectory()
        cls.addClassCleanup(cls.directory.cleanup)
        cls.path=Path(cls.directory.name)/'test.ttf'
        build(cls.path)
        cls.ttf=TTFont(cls.path,checkChecksums=2)
        cls.addClassCleanup(cls.ttf.close)

    def test_cmap_and_bounds(self):
        font=self.ttf
        cmap=font.getBestCmap()
        self.assertTrue(set(range(0xAC00,0xD7A4)).issubset(cmap))
        self.assertTrue(all(cp in cmap for cp in extension_table()))
        self.assertEqual(len(records()),173)
        self.assertTrue(set(records()).issubset(cmap))
        lookups=font['GSUB'].table.LookupList.Lookup
        ligature_count=sum(len(lst) for lk in lookups for st in lk.SubTable
                           for lst in st.ExtSubTable.ligatures.values())
        self.assertEqual(ligature_count,1965)
        for g in font.getGlyphOrder():
            glyph=font['glyf'][g]
            if glyph.numberOfContours:
                self.assertGreaterEqual(glyph.xMin,0,g)
                self.assertLessEqual(glyph.xMax,1000,g)
                self.assertGreaterEqual(glyph.yMin,-170,g)
                self.assertLessEqual(glyph.yMax,934,g)

    def test_conversion(self):
        self.assertEqual(encode_blocks('k:a: n:o̯a:ks sk:a:ps'),'가놗ᄭᅡᆹ')
        self.assertEqual(encode_blocks('kɹ:aɪ:mp f:ɪ:ʃ'),'\ue000\ue001')
        self.assertRaises(ValueError,encode_blocks,'kɹ:aɪ:kk')

    def test_optical_profiles(self):
        font=ImageFont.truetype(str(self.path),256)
        for ch in '각 곡 곽 값 꽃 읽'.split():
            mask=font.getmask(ch)
            im=Image.frombytes('L',mask.size,bytes(mask)).point(lambda x: 255 if x>=128 else 0)
            height=im.getbbox()[3]
            bottom=im.crop((0,round(height*.65),im.width,height)).getbbox()
            self.assertGreater(bottom[2]-bottom[0],round(256*.51),ch)
        self.assertEqual(len(encode_signs('t͡ʃ')) ,3)

    def test_entire_ipa_inventory_has_distinct_ink(self):
        font=ImageFont.truetype(str(self.path),96)
        empty=bytes(font.getmask('\uFFFF'))
        signatures=set()
        for cp,(s,_) in records().items():
            mask=font.getmask(chr(cp))
            signature=(mask.size,bytes(mask),font.getbbox(chr(cp)))
            self.assertTrue(mask.getbbox(),s)
            self.assertNotEqual(signature[1],empty,s)
            self.assertNotIn(signature,signatures,s)
            signatures.add(signature)

    def test_opt_in_addendum_round_trip(self):
        added=extra_records()
        self.assertEqual(len(added),24)
        self.assertEqual(sum(v[1]=='ext2025' for v in added.values()),22)
        for cp,(s,*_) in added.items():
            with self.subTest(s=s):
                self.assertEqual(encode_signs(s,extended=True),chr(cp))
                self.assertEqual(decode_signs(chr(cp),extended=True),nfd(s))
                self.assertRaises(ValueError,decode_signs,chr(cp))
        self.assertEqual(encode_signs('𝼆̬𝼆',extended=True),'\ue203\ue202')
        self.assertEqual(encode_signs('v̾ v̍',extended=True),'\ue20f \ue216')
        self.assertRaises(ValueError,encode_signs,'𝼊')
        self.assertRaises(ValueError,encode_signs,'💬',extended=True)
        self.assertEqual(decode_signs(encode_signs('[ç t͡ʃ]')),nfd('[ç t͡ʃ]'))

    def test_addendum_ink_is_distinct_from_existing_ipa(self):
        font=ImageFont.truetype(str(self.path),96)
        ids=set(records()) | set(extra_records())
        signatures=set()
        for cp in ids:
            c=chr(cp)
            mask=font.getmask(c)
            self.assertTrue(mask.getbbox(),hex(cp))
            sig=(mask.size,bytes(mask),font.getbbox(c))
            self.assertNotIn(sig,signatures,hex(cp))
            signatures.add(sig)

    @unittest.skipUnless(features.check('raqm'),'requires Pillow with RAQM/HarfBuzz')
    def test_shape_and_render(self):
        font=ImageFont.truetype(str(self.path),64,layout_engine=ImageFont.Layout.RAQM)
        def mask(word):
            return bytes(font.getmask(word,mode='L'))
        self.assertEqual(mask('한'),mask('한'))
        for char in ('ᄭᅡᆹ','ᄫᆞᇫ','ᄒᆞ','과','값','\ue000','\ue001'):
            self.assertEqual(font.getlength(char),64)
            self.assertTrue(font.getmask(char).getbbox())
            self.assertNotEqual(mask(char),mask('\uFFFF'))
        self.assertNotEqual(mask('ᄫᆞᇫ'),mask('ᄭᅡᆹ'))

if __name__=='__main__':
    unittest.main()
