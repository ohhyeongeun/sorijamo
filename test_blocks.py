import subprocess
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from blocks import parse, svg


class BlockTests(unittest.TestCase):
    def test_compounds_remain_in_one_square(self):
        b=parse('kɹ:aɪ:mp')
        self.assertEqual((b[0].onset,b[0].nucleus,b[0].coda),('kɹ','aɪ','mp'))
        root = ET.fromstring(svg(b))
        ns = '{http://www.w3.org/2000/svg}'
        cells = root.findall(f'.//{ns}g[@data-ipa]')
        self.assertEqual(len(cells),1)
        self.assertGreaterEqual(len(cells[0].findall(f'{ns}path')),6)
        self.assertEqual(root.get('viewBox'),'0 0 100 100')
        self.assertNotIn('<text',svg(b))

    def test_complex_and_multiple_blocks(self):
        b=parse('t͡ʃ:a˥˩:ŋ ç:ø:')
        code=svg(b)
        self.assertIn('0 0 200 100',code)
        self.assertIn('t͡ʃa˥˩ŋ',code)
        self.assertIn('çø',code)

    def test_hangul_layout_varies_with_vowel_axis(self):
        b = parse('k:a: n:o: n:o̯a:ks')
        root = ET.fromstring(svg(b))
        ns = '{http://www.w3.org/2000/svg}'
        cells = root.findall(f'.//{ns}g[@data-ipa]')
        self.assertEqual([c.get('data-layout') for c in cells],
                         ['vertical', 'horizontal', 'mixed'])
        self.assertEqual([cells[2].get('data-' + k) for k in ('onset','nucleus','coda')],
                         ['n','o̯a','ks'])
        # A joined mixed vowel has a full-width cross stroke, not two cells.
        self.assertTrue(any(q.get('transform') is None and 'H' in q.get('d','')
                            for q in cells[2].findall(f'{ns}path')))

    def test_arbitrary_cluster_has_one_anchor_per_base(self):
        ns = '{http://www.w3.org/2000/svg}'
        a = ET.fromstring(svg(parse('kɹ:aɪ:mp')))
        # Extras use local marks, not nested mini-syllables.
        self.assertEqual(len(a.findall(f'.//{ns}path')), 6)
        self.assertGreater(len(a.findall(f'.//{ns}circle')), 0)

    def test_bad_grouping(self):
        for entry in ('notipa','n::k','a:a:k','n:t:k','n:a:i','n:a:<','kkkkkkk:a:t'):
            with self.subTest(entry=entry),self.assertRaises(ValueError):
                parse(entry)

    def test_cli_native_does_not_flatten(self):
        script = Path(__file__).with_name('blocks.py')
        out=subprocess.run([sys.executable,str(script),'native','kɹ:aɪ:mp'],
                           text=True,capture_output=True,check=False)
        self.assertNotEqual(out.returncode,0)
        self.assertIn('use svg',out.stderr)
