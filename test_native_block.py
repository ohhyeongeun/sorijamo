from itertools import product
import unittest

from native_block import _INITIAL, _MEDIAL, _FINAL, native_block


class UnicodeBlockTests(unittest.TestCase):
    def test_single_and_compound(self):
        self.assertEqual(native_block('n','a','ks'),'낛')
        self.assertEqual(native_block('n','o̯a',''),'놔')
        self.assertEqual(native_block('n','o̯a','ks'),'놗')
        self.assertEqual(native_block('v','ʌ','z'),'ᄫᆞᇫ')

    def test_archaic_compound_initials(self):
        self.assertEqual(native_block('sk','a','ps'),'ᄭᅡᆹ')
        self.assertEqual(native_block('st','a',''),'ᄯᅡ')
        self.assertEqual(native_block('sp','a',''),'ᄲᅡ')
        self.assertEqual(native_block('ps','a',''),'ᄡᅡ')

    def test_no_approximation(self):
        self.assertIsNone(native_block('','oa',''))
        self.assertIsNone(native_block('j','a',''))
        self.assertIsNone(native_block('n','a','st'))

    def test_no_collisions(self):
        variants = list(product(_INITIAL,_MEDIAL,_FINAL))
        self.assertEqual(len({native_block(*v) for v in variants}),len(variants))
