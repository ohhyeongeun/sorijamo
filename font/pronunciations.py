"""Verified links to external human recordings (no media is copied)."""
from dataclasses import dataclass
from html import escape
from pathlib import Path
import re
from urllib.parse import urlsplit
import unicodedata

FOLDER=Path(__file__).resolve().parent
COLLECTIONS={
    'ipa': ('국제음성학회', 'www.internationalphoneticassociation.org',
            '/IPAcharts/common_files/sounds/', '.mp3'),
    'star': ('SpeechSTAR', 'seeingspeech.ac.uk', '/speechstar/video/', '.mp4'),
    'youtube': ('YouTube · 개인 시범', 'www.youtube.com', '/watch', ''),
}

@dataclass(frozen=True)
class Pronunciation:
    sign: str
    collection: str
    speaker: str
    source: str
    media: str

def safe(url,host):
    parsed=urlsplit(url)
    if (parsed.scheme!='https' or parsed.netloc!=host or not parsed.path
            or parsed.username or parsed.password):
        raise ValueError(f'not a trusted recording URL: {url!r}')
    return parsed.path

def audio_records():
    results={}
    for line in (FOLDER/'pronunciations.tsv').read_text(encoding='utf8').splitlines():
        if not line or line.startswith('#'):
            continue
        raw,s,collection,speaker,source,media=line.split('\t')
        cp=int(raw,16)
        if cp in results or not 0xE000<=cp<=0xF8FF or collection not in COLLECTIONS:
            raise ValueError(f'duplicate or unknown audio entry: {line!r}')
        _,host,prefix,suffix=COLLECTIONS[collection]
        safe(source,host)
        path=safe(media,host)
        if collection=='youtube':
            watch=urlsplit(media)
            if path!='/watch' or watch.fragment or not re.fullmatch(r'v=[A-Za-z0-9_-]{11}',watch.query) or source!=media:
                raise ValueError(f'not a direct YouTube watch URL: {media!r}')
        elif not path.startswith(prefix) or not path.endswith(suffix):
            raise ValueError(f'unexpected media path: {path}')
        results[cp]=Pronunciation(s,collection,speaker,source,media)
    return results

def checked_link(cp,sign,rows):
    a=rows.get(cp)
    if a is None:
        return None
    if unicodedata.normalize('NFD',sign)!=unicodedata.normalize('NFD',a.sign):
        raise ValueError(f'audio notation mismatch for U+{cp:X}: {sign!r} vs {a.sign!r}')
    return a

def html_link(cp,sign,rows):
    a=checked_link(cp,sign,rows)
    if a is None:
        return '<small class="no-rec">녹음 링크 미확인</small>'
    name=COLLECTIONS[a.collection][0]
    desc=f'{sign} 듣기 ({name}, {a.speaker})'
    if a.collection=='youtube':
        return (f'<a class="listen" href="{escape(a.media,quote=True)}" '
                f'aria-label="{escape(desc,quote=True)}">YouTube 개인 시범 보기</a>'
                '<small class="source">제작자 표기 [k͡‼] · 무성 권설 클릭음</small>')
    return (f'<a class="listen" href="{escape(a.media,quote=True)}" '
            f'aria-label="{escape(desc,quote=True)}">발음 듣기</a> '
            f'<a class="source" href="{escape(a.source,quote=True)}">{escape(name)}</a>')

def write_listen():
    from inventory import records, CATEGORIES, display
    from addendum import extra_records

    audio=audio_records()
    base=records()
    extra=extra_records()
    lines=['# 실제 발음 듣기', '',
        '아래 링크는 사람이 발음한 교육용 녹음입니다. 합성음이나 비슷한 발음으로 대체하지 않았습니다. 일부 기호는 단독 음이 아니라 모음·자음에 붙인 예시를 들려줍니다.',
        '', '[국제음성학회 원본 표](https://www.internationalphoneticassociation.org/IPAcharts/IPA_charts_TI/IPA_charts_TI.html) · [SpeechSTAR 원본 표](https://seeingspeech.ac.uk/speechstar/extipa-charts/)',
        '', '[권설 클릭음 𝼊: YouTube 개인 시범](https://www.youtube.com/watch?v=nSpXVOH9ods) · 제작자 표기 `[k͡‼]`. [Unicode 설명](https://www.unicode.org/versions/Unicode17.0.0/core-spec/chapter-7/)은 `‼`를 권설 클릭에 쓰인 관행 표기로 설명합니다. 이 링크는 제작자의 무성 변이 시범이며 학술기관의 녹음이나 원어민 자연 발화 자료가 아닙니다.',
        '', '소리자모는 외부 원본에 연결만 하며 녹음·영상을 재배포하지 않습니다. 미확인 항목은 없다고 단정하지 않습니다.', '']
    def section(title, signs, *, mark_missing=False):
        lines.extend(['## '+title,''])
        linked=[]
        missing=[]
        for cp,sign in signs:
            a=checked_link(cp,sign,audio)
            shown=display(sign).replace('|','\\|')
            if a:
                linked.append(f'[{shown}]({a.media})')
            else:
                missing.append('`'+display(sign)+'`')
        for i in range(0,len(linked),12):
            lines.extend([' · '.join(linked[i:i+12]),''])
        if mark_missing and missing:
            lines.extend(['**녹음 링크 미확인:** '+' · '.join(missing),''])
    for cat,name in CATEGORIES.items():
        section('기본 IPA · '+name,[(cp,s) for cp,(s,c) in base.items() if c==cat],mark_missing=True)
    section('extIPA와 별도 표기',[(cp,s) for cp,(s,*_) in extra.items()],mark_missing=True)
    lines.append('SpeechSTAR 링크는 실제 발음 시범입니다. 특정 언어의 원어민 자연 발화라는 뜻은 아닙니다. MRI 1 영상에는 사람의 스튜디오 녹음을 입혔고, MRI 2는 촬영 시 녹음된 소리입니다.')
    (FOLDER/'LISTEN.md').write_text('\n'.join(lines)+'\n',encoding='utf8')

if __name__=='__main__':
    write_listen()
