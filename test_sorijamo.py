import itertools
from pathlib import Path
import subprocess
import sys
import unittest
import unicodedata as ud
from sorijamo import DEC, ENC, decode, encode


class Tests(unittest.TestCase):
    def test_official_core_inventory(self):
        groups = (
            'pbtdʈɖcɟkɡqɢʔmɱnɳɲŋɴʙrʀⱱɾɽɸβfvθðszʃʒʂʐçʝxɣχʁħʕhɦɬɮʋɹɻjɰlɭʎʟ',
            'ʘǀǃǂǁɓɗʄɠʛʼʍwɥʜʢʡɕʑɺɧ',
            'iyɨʉɯuɪʏʊeøɘɵɤoəɛœɜɞʌɔæɐaɶɑɒ',
            '͜͡ˈˌːˑ.|‖‿˥˦˧˨˩ꜛꜜ↗↘ʰʷʲˠˤⁿˡ˞',
        )
        official = set(''.join(groups)) | {
            chr(int(cp,16)) for cp in
            '0325 030A 032C 0339 031C 031F 0320 0308 033D 0329 032F 0324 0330 033C 0334 031D 031E 0318 0319 032A 033A 033B 0303 031A 0306 030B 0301 0304 0300 030F 030C 0302 1DC4 1DC5 1DC8'.split()
        }
        self.assertEqual(set(ENC) - official, {'g','ɚ','ɝ'})
        self.assertEqual(official - set(ENC), set())

    def test_known_old_jamo(self):
        self.assertEqual(encode('ŋ v z ʌ'),'ᅌ ᄫ ᅀ ᆞ')

    def test_all_pairs(self):
        self.assertEqual(len(ENC), len(DEC))
        for x,y in itertools.product(ENC, repeat=2):
            s = x+y
            self.assertEqual(decode(encode(s)), ud.normalize('NFD',s))

    def test_distinct_sounds(self):
        for pair in ('p b','f v','t ʈ','s ʃ','a ɑ','i y','ɡ g','ŋ n','˥ ˩'):
            a,b = pair.split()
            self.assertNotEqual(encode(a),encode(b))

    def test_sample_transcriptions(self):
        for s in ('[ˈkæt]', '[aŋ aʌ t͡ʃʰ]', '/t̪ãː | ǃa˥˩/', '[t͜sʼ ɓ̥]', 'á\r\n\t/ɔ/', '[ç̴̥]'):
            self.assertEqual(decode(ud.normalize('NFD', encode(s))),ud.normalize('NFD',s))

    def test_escape(self):
        with self.assertRaises(ValueError):
            encode('🙂')
        self.assertEqual(decode(encode('🦉·漢',escape=True),escape=True),'🦉·漢')
        for bad in ('·','가··고','※D800','※110000'):
            with self.assertRaises(ValueError):
                decode(bad,escape=True)

    def test_cli_pipeline(self):
        cli = Path(__file__).with_name('sorijamo.py')
        def call(command,data):
            return subprocess.run([sys.executable,str(cli),command],input=data,
                                  capture_output=True, check=True).stdout
        ipa = '[ˈkæt ǃa˥˩]\r\n'.encode()
        self.assertEqual(call('decode',call('encode',ipa)),ipa)


if __name__ == '__main__':
    unittest.main()
