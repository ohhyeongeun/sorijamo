"""Convert text and locally transcribed recordings to Sorijamo, or render WAV."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave

from sorijamo import encode


def engine_path(explicit=None):
    exe = shutil.which(explicit) if explicit else (
        shutil.which("espeak-ng") or shutil.which("espeak")
    )
    if not exe:
        raise ValueError("eSpeak NG not found; install it or pass --engine PATH")
    return exe


def run_engine(exe, voice, options, text):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_+.-]{0,63}", voice):
        raise ValueError("invalid eSpeak voice name")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty text")
    run = subprocess.run(
        [exe, "-b", "1", "-v", voice, *options, "--stdin"],
        input=text.encode("utf-8"), capture_output=True,
        timeout=120, check=False,
    )
    if run.returncode:
        message = run.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"eSpeak failed ({run.returncode}): {message}")
    return run.stdout


def text_to_report(text, voice, exe):
    ipa = run_engine(exe, voice, ["-q", "--ipa"], text).decode("utf-8").strip()
    if not ipa:
        raise ValueError("eSpeak returned no pronunciation")
    spelling = encode(ipa, escape=True)
    escaped = {int(cp, 16) for cp in re.findall(r"※([0-9A-F]{1,6})", spelling)}
    return {
        "schema": "sorijamo-speech/1",
        "basis": "synthesizer-pronunciation-of-text",
        "voice": voice,
        "text": text,
        "ipa": ipa,
        "sorijamo": spelling,
        "escaped_codepoints": [f"U+{value:04X}" for value in sorted(escaped)],
    }


def speak_text(text, voice, exe, destination):
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(f"{destination} already exists")
    with tempfile.TemporaryDirectory(prefix="sorijamo-wav-") as tmp:
        wav = Path(tmp) / "speech.wav"
        run_engine(exe, voice, ["-w", str(wav)], text)
        with wave.open(str(wav), "rb") as stream:
            if not stream.getnframes():
                raise ValueError("eSpeak returned empty audio")
        with wav.open("rb") as src, destination.open("xb") as dst:
            shutil.copyfileobj(src, dst)


def transcribe_audio(audio, model_dir, language=None):
    audio, model_dir = Path(audio), Path(model_dir)
    if not audio.is_file():
        raise ValueError("audio input is not a file")
    required = ("model.bin", "tokenizer.json", "config.json")
    missing = [name for name in required if not (model_dir / name).is_file()]
    if missing:
        raise ValueError("local CTranslate2 Whisper model is missing: " + ", ".join(missing))
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise ValueError("for audio transcription, install faster-whisper separately") from error
    model = WhisperModel(str(model_dir.resolve()), device="cpu", compute_type="int8",
                         local_files_only=True)
    segments, info = model.transcribe(str(audio), language=language, task="transcribe")
    text = "".join(segment.text for segment in segments).strip()
    if not text:
        raise ValueError("no speech was transcribed")
    return text, info.language


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", help="path or name of the eSpeak NG executable")
    sub = parser.add_subparsers(dest="command", required=True)
    text = sub.add_parser("text", help="plain text → JSON with IPA and Sorijamo")
    text.add_argument("text", nargs="?", help="omit to read UTF-8 stdin")
    text.add_argument("--voice", required=True, help="eSpeak voice, e.g. ko or en-us")
    audio = sub.add_parser("audio", help="recorded file → text and synthesizer-based IPA")
    audio.add_argument("audio", type=Path)
    audio.add_argument("--model", type=Path, required=True, help="local CTranslate2 Whisper folder")
    audio.add_argument("--language", help="Whisper language code, e.g. ko; default: detect")
    audio.add_argument("--voice", help="eSpeak voice; default: Whisper language code")
    speak = sub.add_parser("speak", help="plain text → WAV")
    speak.add_argument("text", nargs="?", help="omit to read UTF-8 stdin")
    speak.add_argument("--voice", required=True)
    speak.add_argument("--out", type=Path, required=True)
    report = sub.add_parser("speak-report", help="read the original text stored in a report")
    report.add_argument("report", type=Path)
    report.add_argument("--voice", help="override the eSpeak voice stored in the report")
    report.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        exe = engine_path(args.engine)
        if args.command == "text":
            value = args.text if args.text is not None else sys.stdin.buffer.read().decode("utf-8")
            result = text_to_report(value, args.voice, exe)
        elif args.command == "audio":
            value, lang = transcribe_audio(args.audio, args.model, args.language)
            result = text_to_report(value, args.voice or lang, exe)
            result.update(source="recording-via-transcription", recognized_language=lang)
        else:
            if args.command == "speak-report":
                saved = json.loads(args.report.read_text(encoding="utf-8-sig"))
                if not isinstance(saved, dict) or saved.get("schema") != "sorijamo-speech/1":
                    raise ValueError("not a Sorijamo speech report")
                value, voice = saved.get("text"), args.voice or saved.get("voice")
                if not isinstance(voice, str):
                    raise ValueError("the report has no eSpeak voice")
            else:
                value = args.text if args.text is not None else sys.stdin.buffer.read().decode("utf-8")
                voice = args.voice
            speak_text(value, voice, exe, args.out)
            return 0
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, wave.Error, EOFError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
