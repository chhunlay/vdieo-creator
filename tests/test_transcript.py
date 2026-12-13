from ytvc import transcript
from ytvc.transcript import Word


def seg(a, b, text):
    return {"offsets": {"from": a, "to": b}, "text": text}


def test_parse_whisper_skips_empty_and_joins_split_words():
    data = {"transcription": [seg(0, 40, ""), seg(40, 170, " On"), seg(170, 400, " Sara"),
                              seg(400, 700, "jevo,"), seg(700, 900, " 1914.")]}
    words = transcript.parse_whisper(data)
    assert [w.text for w in words] == ["On", "Sarajevo,", "1914."]
    assert words[1].start == 0.17 and words[1].end == 0.7


def test_parse_silences_from_ffmpeg_log():
    log = ("[silencedetect @ 0x1] silence_start: 3.05\n"
           "[silencedetect @ 0x1] silence_end: 3.42 | silence_duration: 0.37\n"
           "[silencedetect @ 0x1] silence_start: 9.9\n")
    assert transcript.parse_silences(log, total=11.0) == [(3.05, 3.42), (9.9, 11.0)]


def test_normalize_handles_curly_quotes_case_and_punctuation():
    assert transcript.normalize("Don’t, 1914!") == "dont 1914"
    assert transcript.normalize("  The  Wrong—Turn ") == "the wrong turn"


def test_save_and_load_round_trip(tmp_path):
    p = tmp_path / "Chapter 1.json"
    transcript.save(p, [Word("Hi", 0.1, 0.4)], [(0.4, 0.9)])
    words, silences = transcript.load(p)
    assert words == [Word("Hi", 0.1, 0.4)] and silences == [(0.4, 0.9)]
