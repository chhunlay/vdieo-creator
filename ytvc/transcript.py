"""`ytvc listen`: word timings (whisper-cli) and pauses (ffmpeg silencedetect) for each chapter voiceover."""
import json
import re
import subprocess
import tempfile
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

from . import media
from .errors import PackError

DEFAULT_MODEL = Path.home() / "Library/Application Support/ClaudeUpdater/models/ggml-large-v3-turbo.bin"


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


def normalize(s):
    """Lowercase words only, so 'Don’t, 1914!' matches 'dont 1914'."""
    s = unicodedata.normalize("NFKC", s).lower().replace("’", "").replace("'", "")
    return " ".join(re.sub(r"[^\w]+", " ", s).split())


def parse_whisper(data):
    words = []
    for seg in data["transcription"]:
        text = seg["text"]
        if not text.strip():
            continue
        start, end = seg["offsets"]["from"] / 1000, seg["offsets"]["to"] / 1000
        if words and not text.startswith(" "):   # a word whisper split into pieces
            prev = words[-1]
            words[-1] = Word(prev.text + text.strip(), prev.start, end)
        else:
            words.append(Word(text.strip(), start, end))
    return words


def parse_silences(log, total):
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    ends += [total] * (len(starts) - len(ends))
    return [(round(a, 3), round(b, 3)) for a, b in zip(starts, ends)]


def save(path, words, silences):
    Path(path).write_text(json.dumps({"words": [asdict(w) for w in words], "silences": silences}, indent=1))


def load(path):
    d = json.loads(Path(path).read_text())
    return [Word(**w) for w in d["words"]], [tuple(s) for s in d["silences"]]


def transcribe(audio, out_json, model=DEFAULT_MODEL):
    """
    Writes one chapter's words and pauses to a JSON file next to the pack.

    Parameters:
    audio (Path): The chapter voiceover (mp3/wav).
    out_json (Path): Where the transcript goes.
    model (Path): The whisper ggml model.

    Returns:
    tuple[list[Word], list[tuple[float, float]]]: Words and silences, in seconds.
    """
    if not Path(model).exists():
        raise PackError(f"Whisper model not found: {model}")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "voice.wav"
        media.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio), "-ar", "16000", "-ac", "1", str(wav)])
        media.run(["whisper-cli", "-m", str(model), "-f", str(wav), "-ml", "1", "-sow", "-oj",
                   "-of", str(Path(tmp) / "out"), "-np"])
        words = parse_whisper(json.loads((Path(tmp) / "out.json").read_text(errors="replace")))
    log = subprocess.run(["ffmpeg", "-i", str(audio), "-af", "silencedetect=noise=-35dB:d=0.15", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    total = media.probe(audio)["frames"] / media.FPS
    silences = parse_silences(log, total)
    save(out_json, words, silences)
    return words, silences


def readable(words):
    """One sentence per line with its start time, for writing story.json."""
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if w.text[-1:] in ".?!":
            lines.append(f"[{cur[0].start:7.2f}] " + " ".join(x.text for x in cur))
            cur = []
    if cur:
        lines.append(f"[{cur[0].start:7.2f}] " + " ".join(x.text for x in cur))
    return "\n".join(lines) + "\n"
