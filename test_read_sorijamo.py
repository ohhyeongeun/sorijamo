import unittest
from sorijamo import encode
from read_sorijamo import mnemonics


class TestDirectReader(unittest.TestCase):
    def test_stress_and_segments(self):
        self.assertEqual(mnemonics(encode('[ˈkæt]')), "[['k|a|t]]")

    def test_tie_and_word_boundary(self):
        self.assertEqual(mnemonics(encode('/t͡ʃɪp ʃɪp/')), '[[tS|I|p||S|I|p]]')

    def test_explicit_rejections(self):
        for ipa in ('[ǃa]', '[i˥]', '[ˈ]', '[ˈˌa]', '[]'):
            with self.subTest(ipa=ipa), self.assertRaises(ValueError):
                mnemonics(encode(ipa))
