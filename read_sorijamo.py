"""Experimental direct reader for a limited English subset of Sorijamo."""
import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import wave

from sorijamo import decode

# eSpeak NG's en-us phoneme mnemonics, not English spelling.
EN_US = {
    **{s:s for s in 'p b t d k f v s z h m n l w j'.split()},
    'ɡ':'g', 'g':'g', 'θ':'T', 'ð':'D', 'ʃ':'S', 'ʒ':'Z', 'ŋ':'N', 'ɹ':'r',
    't͡ʃ':'tS', 'd͡ʒ':'dZ', 't͜ʃ':'tS', 'd͜ʒ':'dZ',
    'ɪ':'I', 'ɛ':'E', 'æ':'a', 'ʌ':'V', 'ə':'@', 'ʊ':'U',
    'i':'i:', 'iː':'i:', 'u':'u:', 'uː':'u:',
    'ɑ':'A:', 'ɑː':'A:', 'ɔ':'O:', 'ɔː':'O:',
    'ɝ':'3:', 'ɝː':'3:', 'ɚ':'@r', 'eɪ':'eI', 'aɪ':'aI', 'ɔɪ':'OI', 'aʊ':'aU', 'oʊ':'oU',
    'ˈ':"'", 'ˌ':',',
}
SCAN = re.compile('|'.join(re.escape(k) for k in sorted(EN_US, key=len, reverse=True)))
STRESS = {"'", ','}


def mnemonics(annotated):
    ipa = decode(annotated)
    trimmed = ipa.strip()
    if trimmed.startswith('[') and trimmed.endswith(']') or (
        trimmed.startswith('/') and trimmed.endswith('/') and len(trimmed) > 1
    ):
        trimmed = trimmed[1:-1]
    words = []
    for word in trimmed.split():
        pieces = []
        i = 0
        while i < len(word):
            match = SCAN.match(word,i)
            if not match:
                raise ValueError(f'eSpeak en-us direct reader does not support {word[i]!r}')
            value = EN_US[match.group()]
            if pieces and pieces[-1] in STRESS:
                if value in STRESS:
                    raise ValueError('two consecutive stress marks')
                pieces[-1] += value
            else:
                pieces.append(value)
            i = match.end()
        if pieces and pieces[-1] in STRESS:
            raise ValueError('stress mark requires a following phoneme')
        words.append('|'.join(pieces))
    if not words:
        raise ValueError('no speech tokens')
    return '[[' + '||'.join(words) + ']]'


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sorijamo')
    p.add_argument('wav', type=Path)
    args = p.parse_args(argv)
    try:
        pronunciation = mnemonics(args.sorijamo)
        exe = shutil.which('espeak-ng')
        if not exe:
            raise ValueError('install eSpeak NG and add espeak-ng to PATH')
        if args.wav.exists():
            raise FileExistsError(f'output already exists: {args.wav}')
        with tempfile.TemporaryDirectory(prefix='sorijamo-') as temp:
            wav = Path(temp)/'voice.wav'
            subprocess.run([exe,'-v','en-us','-b','1','-w',str(wav),'--stdin'],
                           input=pronunciation.encode('ascii'),check=True,timeout=60)
            with wave.open(str(wav),'rb') as audio:
                if not audio.getnframes():
                    raise ValueError('synthesizer produced an empty WAV')
            with args.wav.open('xb') as out:
                out.write(wav.read_bytes())
    except (OSError, ValueError, subprocess.SubprocessError, wave.Error) as error:
        p.error(str(error))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
