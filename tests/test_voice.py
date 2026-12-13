import math

from ytvc import media, voice
from ytvc import pack as pack_mod

SCRIPT = "---\ntitle: Test\nvoice: bm_george\n---\n# Chapter 1: One\nHello there.\n\nSecond part.\n# Chapter 2: Two\nBye.\n"


class FakeEngine:
    def __init__(self):
        self.calls = []

    def speak(self, text, v, speed):
        self.calls.append(text)
        rate = 24000
        return [0.2 * math.sin(i / 10) for i in range(rate)], rate    # 1 s per paragraph


def test_writes_48k_stereo_and_joins_paragraphs(tmp_path):
    (tmp_path / "script.md").write_text(SCRIPT)
    eng = FakeEngine()
    assert voice.make(tmp_path, eng, listen=False, log=lambda *a: None) == [1, 2]
    info = media.probe(tmp_path / "Pack Media" / "Chapter 1.wav")
    assert (info["samplerate"], info["channels"]) == (48000, 2)
    assert info["frames"] == round((1 + voice.PARAGRAPH_GAP + 1) * 30)    # two paragraphs + one gap
    assert eng.calls == ["Hello there.", "Second part.", "Bye."]


def test_skips_unchanged_and_remakes_changed_chapter(tmp_path):
    (tmp_path / "script.md").write_text(SCRIPT)
    voice.make(tmp_path, FakeEngine(), listen=False, log=lambda *a: None)
    media.probe.cache_clear()
    assert voice.make(tmp_path, FakeEngine(), listen=False, log=lambda *a: None) == []
    (tmp_path / "script.md").write_text(SCRIPT.replace("Bye.", "Goodbye, friends."))
    eng = FakeEngine()
    pack = tmp_path / "Pack Media"
    before = (pack / "Chapter 2.wav").read_bytes()
    assert voice.make(tmp_path, eng, listen=False, log=lambda *a: None) == [2]
    assert eng.calls == ["Goodbye, friends."]
    assert (pack / "Chapter 2.wav").read_bytes() == before            # the imported take is untouched
    assert pack_mod.voice_file(pack, 2).name == "Chapter 2 - take 2.wav"
    assert pack_mod.voice_file(pack, 1).name == "Chapter 1.wav"
