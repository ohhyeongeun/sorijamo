"""Check sound references, including the IPA/extended separation, offline."""
import unittest
from pathlib import Path

from addendum import extra_records
from inventory import records
from pronunciations import audio_records, checked_link, html_link, safe

class PronunciationTests(unittest.TestCase):
    def test_recorder_matches_each_entry(self):
        audio=audio_records()
        base=records()
        extra=extra_records()
        self.assertGreater(len(audio),100)
        for cp,a in audio.items():
            if cp in base:
                self.assertEqual(a.collection,'ipa')
                self.assertEqual(checked_link(cp,base[cp][0],audio),a)
            else:
                self.assertEqual(a.collection,'youtube' if cp==0xE240 else 'star')
                self.assertEqual(checked_link(cp,extra[cp][0],audio),a)

    def test_links_and_no_wrong_click_substitution(self):
        audio=audio_records()
        # 𝼊 is not ǃ: do not label the common post-alveolar click as retroflex.
        self.assertIn('nSpXVOH9ods',html_link(0xE240,'𝼊',audio))
        self.assertIn('개인 시범',html_link(0xE240,'𝼊',audio))
        self.assertRaises(ValueError,checked_link,0xE240,'ǃ',audio)
        self.assertIn('미확인',html_link(0xE204,'𝼄',audio))
        self.assertTrue(html_link(0xE206,'ʪ',audio).count('https://')==2)
        self.assertRaises(ValueError,checked_link,0xE206,'ʫ',audio)
        self.assertRaises(ValueError,safe,'https://seeingspeech.ac.uk@example.net/a','seeingspeech.ac.uk')

    def test_committed_html_applies_audited_links(self):
        root=Path(__file__).resolve().parent
        base=(root/'sounds.html').read_text(encoding='utf8')
        ext=(root/'sounds-extended.html').read_text(encoding='utf8')
        for cp,a in audio_records().items():
            which=base if cp in records() else ext
            self.assertIn(a.media,which)
        self.assertNotIn('<audio',base)
        self.assertNotIn('<video',ext)
