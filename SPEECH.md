# 소리자모 음성 도구 (실험)

세 기능은 서로 다릅니다.

| 입력 | 출력 | 실제로 하는 일 |
| --- | --- | --- |
| 음성 파일 | 인식 문장, IPA, 소리자모 | Whisper로 문장을 인식한 뒤 eSpeak NG가 그 문장의 합성기 발음을 계산 |
| 일반 문장 또는 인식 보고서 | WAV 파일 | 보고서 안의 원문 또는 입력 문장을 eSpeak NG로 합성 |
| 소리자모 문자열 | WAV 파일 | 제한된 영어 IPA를 복원하여 eSpeak NG 발음 코드로 합성 |

첫 줄은 **실제 조음의 측정이나 발화의 음성학적 전사**가 아닙니다. 억양·사투리·개인 발음은 표준화되거나 사라질 수 있습니다. 인식 문장과 변환 결과를 나란히 보존하므로 직접 비교할 수 있습니다. 세 번째 기능은 흡착음, 성조 및 대부분의 세밀한 발음 부호를 추측해서 읽지 않고 오류로 알립니다.

## 준비

- Python 3.10+와 [eSpeak NG](https://github.com/espeak-ng/espeak-ng)를 설치하고 실행 파일을 PATH에 넣습니다. `espeak-ng --voices`로 설치된 언어를 확인하세요. `speech.py`에서는 `--engine PATH`로 경로를 지정할 수 있습니다.
- 음성 인식이 필요할 때만 [faster-whisper](https://github.com/SYSTRAN/faster-whisper)를 `python -m pip install -r requirements-asr.txt`로 설치합니다. 모델은 별도로 받아 둔 CTranslate2 형식의 폴더를 명시합니다. 최소 `config.json`, `model.bin`, `tokenizer.json`이 필요합니다. 한국어를 쓰려면 영어 전용(`.en`)이 아닌 다국어 모델을 선택합니다. 프로그램은 모델을 자동 다운로드하지 않으며 CPU에서 실행합니다.
- 스마트폰 기본 녹음 앱으로 만든 음성 파일도 사용할 수 있습니다. 앱이 마이크를 직접 제어하거나 서버에 파일을 전송하지는 않습니다.

## 예제

```sh
python speech.py text --voice ko "안녕하세요" > greeting.json
python speech.py speak --voice ko --out greeting.wav "안녕하세요"
python speech.py audio recording.wav --model ./local-whisper --language ko --voice ko
python speech.py speak-report greeting.json --out replay.wav
python sorijamo.py encode "[ˈkæt]"
python read_sorijamo.py "[아·ᄀ·께·ᄃ]" cat.wav
```

마지막 두 명령에서 첫 줄의 변환 결과를 다음 줄에 붙여 넣으면 됩니다. 직접 읽기는 미국 영어용 eSpeak NG 음색의 근사입니다. 영어 음성에 적용되는 합성기 규칙으로 길이, 모음의 질, 강세가 바뀔 수 있습니다.

`escaped_codepoints`가 비어 있지 않다면 엔진이 사전에 없는 기호를 내보낸 것입니다. 이 기호는 `※...`로 유실 없이 남기되 발음값을 정한 것으로 보지 않습니다. WAV 파일은 기존 파일을 덮어쓰지 않습니다. 개인 녹음, 모델 파일, 생성된 WAV는 저장소에 올리지 마세요.

참고: [eSpeak NG 명령어 매뉴얼](https://github.com/espeak-ng/espeak-ng/blob/master/src/espeak-ng.1.ronn), [발음 입력 규칙](https://github.com/espeak-ng/espeak-ng/blob/master/docs/dictionary.md).
