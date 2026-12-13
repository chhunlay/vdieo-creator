<div align="center">

# YouTube Video Creator

**Turns a stickman story pack (chapter voiceovers + scene pictures) into a ready-to-import Premiere Pro timeline.**

[![Version](https://img.shields.io/github/v/tag/chhunlay/vdieo-creator?label=version&color=blue)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-8.0-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![Premiere Pro](https://img.shields.io/badge/Premiere%20Pro-2024-9999FF?logo=adobepremierepro&logoColor=white)](https://www.adobe.com/products/premiere.html)

[Setup](#setup) · [Features](#features) · [Making a video](#making-a-video) · [story.json](#storyjson) · [Changelog](CHANGELOG.md)

</div>

## Features

- **`ytvc voice`**: speaks `script.md` with a free voice that runs on the Mac (Kokoro) and transcribes it.
- **`ytvc draft`**: a first `story.json` (one scene per sentence) and a `Shot list.txt` for the pictures.
- **`ytvc check`**: copies the pack into `Pack Media/` with clean names (`Scene 001.jpg`, `Chapter 1.mp3`),
  gives every picture the same size, re-encodes videos so Premiere imports them, skips character sheets and
  covers, and writes a numbered **contact sheet** for the visual check.
- **`ytvc listen`**: whisper word timings + the pauses in each voiceover (`Pack Media/Transcript/`).
- **`ytvc build`**: from `story.json` writes the next `<title> vN.xml` (never overwrites), with
  - scene cuts snapped to pauses in the voice, slow zooms and pans on every picture,
  - date lines, name cards, stat cards, timed lists, number plates and an optional end screen in a clean cinematic style
    (Inter, white text with a soft shadow, gold accents)
    as transparent QuickTime Animation clips in `GFX vN/`,
  - music per chapter with fades, sound effects on their words,
  - `vN.changes.txt`, music credits, captions (`Captions/<title> vN.srt`) and a YouTube description
    with chapter timestamps,
  - with `--placeholders`, numbered cards for scenes that have no picture yet.
- **`ytvc feedback`**: the newest markers / hand edits sent from the Claude Updater panel, as a short list.

Tested by rebuilding *The Wrong Turn That Started WWI*: all 83 cuts within 0.3 s of the hand-finished v2, in 10 s.

## Setup

```bash
brew install ffmpeg whisper-cpp
python3 -m venv .venv && .venv/bin/pip install -e '.[dev,voice]'
.venv/bin/pytest            # 50 tests
```

The Inter font downloads into `fonts/` on the first build, the Kokoro voice model (~340 MB) into
`~/Library/Application Support/ytvc/kokoro/` on the first `ytvc voice`. The whisper model is read from
`~/Library/Application Support/ClaudeUpdater/models/ggml-large-v3-turbo.bin` (`--model` to change).
Shared music and sound effects live in `~/Documents/Youtube/Library/` (`--library` to change):

```
Library/
  Music/         Kevin MacLeod tracks (+ Forest Lullabye by Asher Fulero)
  SFX/           sound effects and ambiences (story.json "sfx" names = file names)
  Meme SFX/      meme sounds for trip edits (not licensable by a credit)
  catalog.json   per track: artist, feel, notes (e.g. "rejected as not chill")
```

The tracks a video uses are copied into its `Pack Media/`. A music track's artist for the credits comes from
story.json, else `catalog.json`, else the file's own tags; an unknown artist is reported as a warning.

## Making a video

### From a script (free voice)

1. Claude writes `<folder>/script.md`:

   ```markdown
   ---
   title: The Churning of the Ocean of Milk
   voice: bm_george      # also bm_fable, am_michael, am_fenrir, af_heart, bf_emma
   speed: 0.95
   ---
   # Chapter 1: The Gods Grow Weak
   Long ago, the gods had grown weak. ...

   Next paragraph (a short pause is left between paragraphs) ...
   ```
2. `ytvc voice "<folder>"`: the chapter voiceovers and their transcripts (about 15 s for a minute of speech).
   Changing the voice, speed or text later makes a new take (`Chapter 1 - take 2.wav`); old takes stay untouched.
3. `ytvc draft "<folder>"`: `story.json` + `Shot list.txt`; Claude adds labels, sounds and music.
4. `ytvc build --placeholders "<folder>"` to review the timing in Premiere before the pictures exist.
5. Save the pictures or animations as `Scene 1.jpg`, `Scene 7.mp4` ... in the folder, `ytvc check`, build again.

### From a story pack (your own voiceovers)

1. Save the pack in a story folder, e.g. `~/Documents/Youtube/05. <Story>/`.
2. `ytvc check "<folder>"`: Claude looks at `Pack Media/Contact sheet.jpg` for bad pictures.
3. `ytvc listen "<folder>"`: Claude reads `Pack Media/Transcript/Chapter N.txt`.
4. Claude writes `<folder>/story.json`, then `ytvc build "<folder>"`.
5. In Premiere: *Window → Extensions → Claude Updater*, choose the story folder, tick the new version, **Load latest**.
6. Feedback: add markers, click **Send feedback**, then `ytvc feedback "<folder>"`; Claude edits `story.json`,
   writes the `changes` list and builds again (v2, v3 ...).

## story.json

```json
{
  "title": "The Wrong Turn That Started WWI",
  "chapters": [{"n": 1, "title": "One Wrong Turn"}],
  "chapter_gap": 1.0,
  "end_hold": 14,
  "scenes": [
    {"scene": 1, "chapter": 1, "from": "start"},
    {"scene": 2, "chapter": 1, "from": "a driver in a strange", "motion": "pan_right"}
  ],
  "labels": [
    {"type": "date", "text": "SARAJEVO · 28 JUNE 1914", "chapter": 1, "at": "On a sunny Sunday", "dur": 4},
    {"type": "name", "text": "Gavrilo Princip", "sub": "A 19-year-old student", "chapter": 3, "at": "Princip was", "dur": 4},
    {"type": "stat", "text": "≈ 9,000,000", "sub": "SOLDIERS KILLED", "chapter": 5, "at": "nine million", "dur": 4},
    {"type": "stat", "kicker": "The Ultimatum", "text": "48 HOURS", "sub": "To accept every demand",
     "chapter": 4, "at": "Serbia had 48 hours", "dur": 4},
    {"type": "list", "text": "Declarations of War", "chapter": 4, "at": "exactly one month after", "dur": 35.5,
     "items": [{"date": "28 JUL", "text": "Austria-Hungary → Serbia", "at": "declared war on Serbia"},
               {"date": "1 AUG", "text": "Germany → Russia", "at": "Germany declared war on Russia"}]},
    {"type": "plate", "text": "A III 118", "chapter": 5, "at": "It read", "dur": 9.8,
     "reveal": "ARMISTICE · 11 · 11 · 18", "reveal_sub": "The day the war would end",
     "reveal_at": "Some read it as Armistice"},
    {"type": "end", "dur": 12}
  ],
  "sfx": [{"name": "Brake Squeal", "chapter": 1, "at": "He braked", "level": 0.45, "dur": 2.7}],
  "music": [{"track": "Lightless Dawn", "chapters": [1], "level": 0.08}],
  "changes": ["First cut: 83 scenes synced to the 5 voiceovers"]
}
```

- `from` / `at` are words from the voiceover (case and punctuation don't matter). A scene's phrase is searched
  after the previous scene's; a label's or sound's phrase must appear once in its chapter, or add `"nth": 2`.
- Graphics: `date` (top-left line), `name` (bottom-left name with a gold line), `stat` (centre card, optional `kicker` line above),
  `list` (right-side card whose rows appear on their own phrase, or `"delay"` seconds after the card),
  `plate` (number plate whose `reveal` line appears on `reveal_at`), `end` (optional end screen, not added by `ytvc draft`, over the last `dur`
  seconds, 5–20 s, default 12; optional `text` and `sub` replace "THANKS FOR WATCHING" / "WATCH NEXT").
  Place the YouTube end-screen video and subscribe elements over its box and circle in YouTube Studio.
- `offset` (seconds) nudges a label or sound; `motion` is `zoom_in`, `zoom_out`, `pan_left`, `pan_right` or `still`.
- Reuse a picture as a stand-in by listing its scene number again.

## Project layout

```
ytvc/pack.py        check: names, sizes, videos, contact sheet
ytvc/transcript.py  listen: whisper words + silencedetect pauses
ytvc/story.py       story.json loader
ytvc/timeline.py    phrases -> frames, cuts on pauses
ytvc/gfx.py         date / name / stat / list / plate / end graphics (qtrle argb)
ytvc/audio.py       music beds, sound lanes, picture motion
ytvc/xmeml.py       FCP7 XML writer
ytvc/outputs.py     changes, captions, description, credits, version number
ytvc/feedback.py    Claude Updater panel feedback
ytvc/build.py       build command
docs/superpowers/   design spec and implementation plan
```
