"""Inspect the actual font's cmap, metrics, ligatures and rasterization."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import ImageFont, features
from fontTools.ttLib import TTFont
from build import build, extension_table
from convert import encode_blocks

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
        self.assertEqual(sum(n.startswith('jamo') for n in font.getGlyphOrder()),1965)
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
