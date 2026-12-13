"""`ytvc voice`: narration for each script chapter, made on the Mac with Kokoro (free, offline)."""
import tempfile
import urllib.request
import wave
from pathlib import Path

from . import media, script as script_mod, transcript
from .errors import PackError
from .pack import PACK, voice_file, voice_take

PARAGRAPH_GAP = 0.45            # seconds of silence between paragraphs
MODEL_DIR = Path.home() / "Library/Application Support/ytvc/kokoro"
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL_FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")


class KokoroEngine:
    """Kokoro TTS via kokoro-onnx (Apache-2.0 model; commercial use allowed)."""

    def __init__(self, model_dir=MODEL_DIR):
        try:
            from kokoro_onnx import Kokoro
        except ImportError:
            raise PackError("The free voice isn't installed: run  .venv/bin/pip install -e '.[voice]'") from None
        model_dir = Path(model_dir)
        model_dir.mkdir(parents=True, exist_ok=True)
        for name in MODEL_FILES:
            f = model_dir / name
            if not f.exists() or f.stat().st_size == 0:
                try:
                    urllib.request.urlretrieve(MODEL_URL + name, f)
                except OSError as e:
                    f.unlink(missing_ok=True)
                    raise PackError(f"Could not download the Kokoro voice model ({e}).") from None
        self._k = Kokoro(str(model_dir / MODEL_FILES[0]), str(model_dir / MODEL_FILES[1]))

    def speak(self, text, voice, speed):
        """Returns (samples as float list/array in -1..1, sample_rate)."""
        lang = "en-gb" if voice.startswith("b") else "en-us"
        try:
            return self._k.create(text, voice=voice, speed=speed, lang=lang)
        except (KeyError, ValueError) as e:
            raise PackError(f"Kokoro can't use voice \"{voice}\" ({e}).") from None


def _signature(chapter, sc):
    return f"voice={sc.voice} speed={sc.speed}\n\n{chapter.text}\n"


def _write_wav(samples, rate, path):
    """Mono float samples -> 48 kHz stereo 16-bit WAV (the format Premiere and the XML expect)."""
    import numpy as np
    pcm = (np.clip(np.asarray(samples, dtype="float32"), -1, 1) * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.wav"
        with wave.open(str(raw), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(pcm.tobytes())
        media.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
                   str(path)])


def make(folder, engine=None, force=False, listen=True, log=print):
    """
    Speaks every script chapter that has no voiceover yet (or whose text, voice or speed changed) and transcribes it.

    A changed chapter is saved as the next take ("Chapter 1 - take 2.wav"); earlier takes are never replaced.

    Parameters:
    folder (Path): The story folder with script.md.
    engine (object): Something with speak(text, voice, speed) -> (samples, rate); Kokoro by default.
    force (bool): Re-make every chapter.
    listen (bool): Transcribe the new chapters afterwards (word timings for the build).
    log (callable): Progress output.

    Returns:
    list[int]: The chapter numbers that were (re)made.
    """
    import numpy as np
    folder = Path(folder)
    sc = script_mod.parse(folder / "script.md")
    pack_dir = folder / PACK
    (pack_dir / "Script").mkdir(parents=True, exist_ok=True)
    made = []
    for ch in sc.chapters:
        current = voice_file(pack_dir, ch.n)
        sig_file = pack_dir / "Script" / f"Chapter {ch.n}.txt"
        sig = _signature(ch, sc)
        if current and not force and sig_file.exists() and sig_file.read_text() == sig:
            log(f"Chapter {ch.n}: voiceover is up to date")
            continue
        engine = engine or KokoroEngine()
        log(f"Chapter {ch.n}: speaking {len(ch.text.split())} words ({sc.voice})...")
        parts, rate = [], None
        for para in ch.paragraphs:
            samples, rate = engine.speak(para, sc.voice, sc.speed)
            parts += [np.asarray(samples, dtype="float32"), np.zeros(int(rate * PARAGRAPH_GAP), dtype="float32")]
        # never replace a voiceover Premiere may have imported: a new voice is the next take
        wav = pack_dir / (f"Chapter {ch.n} - take {voice_take(current.name, ch.n) + 1}.wav" if current
                          else f"Chapter {ch.n}.wav")
        _write_wav(np.concatenate(parts[:-1]), rate, wav)
        sig_file.write_text(sig)
        made.append(ch.n)
        old = pack_dir / "Transcript" / f"Chapter {ch.n}.json"
        old.unlink(missing_ok=True)          # timings of the old voice are wrong now
    if listen and made:
        out_dir = pack_dir / "Transcript"
        out_dir.mkdir(exist_ok=True)
        for n in made:
            log(f"Chapter {n}: transcribing...")
            words, _ = transcript.transcribe(voice_file(pack_dir, n), out_dir / f"Chapter {n}.json")
            (out_dir / f"Chapter {n}.txt").write_text(transcript.readable(words))
    return made
