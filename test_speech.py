import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import wave

import speech
import sorijamo


class SpeechAdapters(unittest.TestCase):
    def test_report_exposes_unmapped_units(self):
        with patch.object(speech, "run_engine", return_value="a🦉".encode()):
            report = speech.text_to_report("example", "en", "espeak-ng")
        self.assertEqual(report["basis"], "synthesizer-pronunciation-of-text")
        self.assertEqual(report["escaped_codepoints"], ["U+1F989"])
        self.assertEqual(sorijamo.decode(report["sorijamo"], escape=True), "a🦉")

    def test_nonexistent_engine(self):
        with patch.object(speech.shutil, "which", return_value=None):
            with self.assertRaisesRegex(ValueError, "eSpeak NG not found"):
                speech.engine_path()

    def test_subprocess_utf8_and_no_shell(self):
        p = SimpleNamespace(stdout=b"ok", stderr=b"", returncode=0)
        with patch.object(speech.subprocess, "run", return_value=p) as run:
            self.assertEqual(speech.run_engine("exe", "ko", ["-q"], "안녕"), b"ok")
            args, kwargs = run.call_args
        self.assertEqual(args[0], ["exe", "-b", "1", "-v", "ko", "-q", "--stdin"])
        self.assertEqual(kwargs["input"], "안녕".encode("utf-8"))
        self.assertFalse(kwargs.get("shell", False))

    def test_validate_local_model_and_disabled_downloads(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            audio = folder / "recording.wav"
            audio.touch()
            model = folder / "model"
            model.mkdir()
            with self.assertRaisesRegex(ValueError, "tokenizer.json"):
                speech.transcribe_audio(audio, model, "ko")
            for name in ("model.bin", "tokenizer.json", "config.json"):
                (model / name).touch()
            loaded = Mock()
            loaded.transcribe.return_value = ([SimpleNamespace(text=" 안녕하세요 ")],
                                              SimpleNamespace(language="ko"))
            factory = Mock(return_value=loaded)
            with patch.dict(sys.modules, {"faster_whisper": SimpleNamespace(WhisperModel=factory)}):
                self.assertEqual(speech.transcribe_audio(audio, model, "ko"), ("안녕하세요", "ko"))
            factory.assert_called_once_with(str(model.resolve()), device="cpu", compute_type="int8",
                                            local_files_only=True)
            loaded.transcribe.assert_called_once_with(str(audio), language="ko", task="transcribe")

    def test_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "existing.wav"
            p.write_bytes(b"keep")
            with patch.object(speech, "run_engine") as run:
                with self.assertRaises(FileExistsError):
                    speech.speak_text("안녕", "ko", "espeak-ng", p)
                run.assert_not_called()
            self.assertEqual(p.read_bytes(), b"keep")


ESPEAK = os.environ.get("SORIJAMO_TEST_ESPEAK") or shutil.which("espeak-ng") or shutil.which("espeak")


@unittest.skipUnless(ESPEAK, "optional eSpeak engine not available")
class LiveSpeech(unittest.TestCase):
    def command(self, *args):
        cli = str(Path(speech.__file__))
        return subprocess.run([sys.executable, "-B", cli, "--engine", ESPEAK, *args],
                              capture_output=True, check=True).stdout

    def test_real_text_and_report_to_wav(self):
        voice = os.environ.get("SORIJAMO_TEST_VOICE", "en-us")
        sentence = "안녕하세요" if voice == "ko" else "Hello world"
        data = self.command("text", "--voice", voice, sentence)
        report = json.loads(data)
        self.assertTrue(report["ipa"])
        self.assertTrue(report["sorijamo"])
        self.assertEqual(report["text"], sentence)
        with tempfile.TemporaryDirectory() as folder:
            saved = Path(folder) / "report.json"
            saved.write_bytes(data)
            wav = Path(folder) / "speech.wav"
            self.command("speak-report", str(saved), "--out", str(wav))
            with wave.open(str(wav), "rb") as stream:
                self.assertGreater(stream.getnframes(), 0)


if __name__ == "__main__":
    unittest.main()
