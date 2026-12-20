"""Stable transcription addendum: opt-in extIPA entries and rare signs."""
from html import escape
from pathlib import Path
import unicodedata as ud
from pronunciations import audio_records, html_link

FOLDER=Path(__file__).resolve().parent
SOURCES={
    'ext2025': ('extIPA 2025 · ICPLA','https://www.icpla.org.uk/resources'),
    'ext2024': ('extIPA 2024 개정 논문','https://doi.org/10.1080/02699206.2024.2365205'),
    'rare': ('Unicode 17 · 기본 IPA 요약표 밖','https://www.unicode.org/versions/Unicode17.0.0/core-spec/chapter-7/'),
}

def extra_records():
    result={}
    seen=set()
    for line in (FOLDER/'addendum.tsv').read_text(encoding='utf8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        raw,s,source,anchor,label=line.split('\t')
        cp=int(raw,16)
        norm=ud.normalize('NFD',s)
        if not 0xE200<=cp<0xE300 or cp in result or norm in seen or source not in SOURCES:
            raise ValueError(f'invalid addendum row: {line!r}')
        if not norm or any(c.isspace() or c in '/[]()' for c in norm):
            raise ValueError(f'invalid addendum notation: {s!r}')
        seen.add(norm)
        result[cp]=(s,source,anchor,label)
    return result

def write_addendum():
    rows=extra_records()
    audio=audio_records()
    parts=['''<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>소리자모 확장 기호표</title>
<style>
@font-face{font-family:Square;src:url(SorijamoSquare-Regular.ttf) format("truetype")}
body{max-width:65rem;margin:2rem auto;padding:0 1rem;background:#f6f4ed;color:#17392e;font:1rem/1.55 system-ui,sans-serif}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.65rem;padding:0;list-style:none}
li{background:white;border:1px solid #cbd5c7;border-radius:.55rem;padding:.6rem .9rem}
.mark{display:flex;align-items:center;gap:1rem}.sj{font:3.2rem/1.2 Square,serif}
.ipa{font-size:1.5rem;font-weight:650}.listen,.source,.no-rec{font-size:.86rem;margin:.15rem .4rem .15rem 0}.no-rec{color:#526354} code{overflow-wrap:anywhere}a{color:#1d5b48}
</style>
<h1>소리자모 확장 기호표</h1>
<p>발음 듣기 링크는 실제 사람이 소리 낸 예시로 연결됩니다. 일부는 MRI 영상과 함께 재생되며, 확인되지 않은 소리에 합성음을 붙이지 않았습니다.</p>
<p><a href="sounds.html">기본 IPA 173개 기호표</a>와 별개로, 출처가 확인된 확장 표기를 골라 모았습니다. 왼쪽은 소리자모, 오른쪽은 원래 발음 기호입니다. 원래 기호가 빈 네모로 보이면 아래 유니코드 코드를 확인하세요.</p>
<p>이 표는 공식 extIPA 도표 전체가 아닙니다. 소리자모 글꼴과 함께 열어야 왼쪽의 사설 코드 글자가 보입니다. 임상 진단이나 음성 합성에는 사용하지 않습니다.</p>''']
    for source,(name,url) in SOURCES.items():
        subset=[(cp,r) for cp,r in rows.items() if r[1]==source]
        parts.append(f'<h2><a href="{escape(url,quote=True)}">{escape(name)}</a> ({len(subset)}개)</h2><ul class="cards">')
        for cp,(s,_,_anchor,label) in subset:
            codes=' '.join(f'U+{ord(c):04X}' for c in s)
            parts.append(f'<li><div class="mark"><span class="sj" aria-hidden="true">&#x{cp:X};</span>'
                f'<span class="ipa">{escape(s)}</span></div><div>{escape(label)}</div>'
                f'<code>{codes} → U+{cp:X}</code><div>{html_link(cp,s,audio)}</div></li>')
        parts.append('</ul>')
    parts.append('</html>')
    (FOLDER/'sounds-extended.html').write_text('\n'.join(parts)+'\n',encoding='utf8')

if __name__=='__main__':
    write_addendum()
