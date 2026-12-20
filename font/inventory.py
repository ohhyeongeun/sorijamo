"""Read the stable sound-glyph map and generate a portable IPA specimen."""
from pathlib import Path
from html import escape
import unicodedata as ud
from pronunciations import audio_records, html_link

FOLDER=Path(__file__).resolve().parent
CATEGORIES={'consonant':'자음','vowel':'모음','mark':'변별 부호','prosody':'성조·운율·경계'}

def records():
    found={}
    seen=set()
    for line in (FOLDER/'inventory.tsv').read_text(encoding='utf8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        cp,s,cat=line.split('\t')
        code=int(cp,16)
        if code not in range(0xE100,0xF900) or code in found or s in seen or len(s)!=1 or cat not in CATEGORIES:
            raise ValueError(f'invalid inventory row: {line!r}')
        seen.add(s)
        found[code]=s,cat
    return found

def display(s):
    return ('◌' if s and ud.category(s[0]).startswith('M') else '')+s

def write_chart():
    rows=records()
    audio=audio_records()
    parts=['''<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>소리자모 전체 발음 기호표</title>
<style>
@font-face{font-family:Square;src:url(SorijamoSquare-Regular.ttf) format("truetype")}
body{font:1rem/1.55 system-ui,sans-serif;max-width:74rem;margin:2rem auto;padding:0 1rem;color:#17392e;background:#f6f4ed}
h1{line-height:1.12}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(7rem,1fr));gap:.5rem;padding:0;list-style:none}
li{background:#fff;border:1px solid #cbd5c7;border-radius:.5rem;padding:.45rem;text-align:center}
.sj{font:3rem/1.16 Square,serif;display:block}
.listen,.source,.no-rec{display:block;font-size:.8rem;margin:.08rem 0}.no-rec{color:#526354} code{font-size:.78rem}.ipa{display:block;font-family:system-ui,sans-serif;font-weight:650;font-size:1.12rem;color:#18352c}
</style>
<h1>소리자모 기본 IPA 기호표</h1>
<p>발음 듣기 링크는 실제 사람이 발음한 녹음으로 연결됩니다. 재생에는 인터넷이 필요합니다.</p>
<p><a href="sounds-extended.html">별도 확장 기호표: extIPA와 희귀 기호</a></p>
<p>이 프로젝트의 기본 IPA 도표 기호와 관용 표기입니다. 위에 소리자모, 아래에 원래 IPA와 사설 코드가 나옵니다. 점원은 결합 부호를 읽기 쉽게 받치는 안내 기호입니다. 독립된 새 발음을 뜻하지 않습니다.</p>
<p>발음 기호표는 모든 언어의 모든 실제 발음이나 가능한 음절 조합의 목록이 아닙니다. 패키지를 내려받은 경우 이 HTML과 글꼴 파일을 같은 폴더에서 여세요.</p>''']
    for cat,label in CATEGORIES.items():
        subset=[(cp,s) for cp,(s,c) in rows.items() if cat==c]
        parts.append(f'<h2>{label} ({len(subset)}개)</h2><ul class="grid">')
        for cp,s in subset:
            name=ud.name(s,'IPA')
            parts.append(f'<li title="{escape(name,quote=True)}"><span class="sj" aria-hidden="true">&#x{cp:X};</span>'
                f'<span class="ipa">{escape(display(s))}</span><code>U+{cp:X}</code>{html_link(cp,s,audio)}</li>')
        parts.append('</ul>')
    parts.append('<footer><a href="https://www.internationalphoneticassociation.org/IPAcharts/IPA_charts_E/IPA_charts_E.html">국제음성학회 IPA 표</a> · 소리자모 자체 실험 기호</footer></html>')
    (FOLDER/'sounds.html').write_text('\n'.join(parts)+'\n',encoding='utf8')

if __name__=='__main__':
    write_chart()
