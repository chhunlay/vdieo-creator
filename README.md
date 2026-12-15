<div align="center">

# YouTube Video Creator

**Turns a script or a story pack into a voiced, animated or AI-illustrated Premiere Pro timeline, plus Shorts and thumbnails.**

[![Version](https://img.shields.io/github/v/tag/chhunlay/video-creator?label=version&color=blue)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-8.0-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![pycairo](https://img.shields.io/badge/pycairo-1.29-FFD43B?logo=python&logoColor=white)](https://pycairo.readthedocs.io/)
[![Premiere Pro](https://img.shields.io/badge/Premiere%20Pro-2024-9999FF?logo=adobepremierepro&logoColor=white)](https://www.adobe.com/products/premiere.html)

[Setup](#setup) · [Features](#features) · [Making a video](#making-a-video) · [story.json](#storyjson) · [Animated scenes](#animated-scenes) · [Shorts and thumbnails](#shorts-and-thumbnails) · [AI pictures](#ai-pictures) · [Changelog](CHANGELOG.md)

</div>

## Features

- **`ytvc voice`**: speaks `script.md` with a free voice that runs on the Mac (Kokoro) and transcribes it.
- **`ytvc draft`**: a first `story.json` (one scene per sentence) and a `Shot list.txt` for the pictures.
- **`ytvc animate`**: draws the scenes that have an `"anim"` entry as flat-vector animations timed to the voice
  (titles, icon rows, flows, comparisons, bar and pie charts, counters, a talking character, timelines, places).
- **`ytvc imagine`**: free AI pictures made on the Mac (FLUX.1 schnell) for scenes with an `"ai"` prompt.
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
- **`ytvc short`**: vertical 1080x1920 Shorts cut from the long video by phrase, as their own timelines
  (animations drawn for the tall frame, a title on top and word-by-word captions burned in).
- **`ytvc thumbnail`**: three 1280x720 thumbnail designs to choose from.
- **`ytvc feedback`**: the newest markers / hand edits sent from the Claude Updater panel, as a short list.

Tested by rebuilding *The Wrong Turn That Started WWI*: all 83 cuts within 0.3 s of the hand-finished v2, in 10 s.

## Setup

```bash
brew install ffmpeg whisper-cpp
python3 -m venv .venv && .venv/bin/pip install -e '.[dev,voice,anim,ai]'
.venv/bin/pytest            # 95 tests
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
4. Animated video: Claude gives scenes an `"anim"` entry ([Animated scenes](#animated-scenes)), checks
   `ytvc animate --preview` (stills in `Pack Media/Animation previews/`), then `ytvc animate` writes `Scene N.mp4`.
5. AI pictures: Claude gives scenes an `"ai"` prompt ([AI pictures](#ai-pictures)), then `ytvc imagine "<folder>"`.
   Own pictures: `ytvc build --placeholders "<folder>"` reviews the timing before they exist; save them as
   `Scene 1.jpg` ... in the folder.
6. `ytvc check "<folder>"`, then `ytvc build "<folder>"`.
7. Optional: `ytvc short "<folder>"` and `ytvc thumbnail "<folder>"` ([Shorts and thumbnails](#shorts-and-thumbnails)).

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

## Animated scenes

Add `"anim"` to a scene in story.json and `ytvc animate "<folder>"` renders it to `Scene N.mp4` (1920x1080, 30 fps),
exactly as long as the scene's slot. A scene that already has a file is skipped, never replaced
(give the scene a new number to redo it). `--preview` writes stills instead, `--only 4 7` limits the scenes.

```json
{"scene": 4, "chapter": 1, "from": "Your money goes from",
 "anim": {"type": "flow", "items": [{"icon": "person", "label": "You", "at": "from you"},
                                    {"icon": "bank", "label": "The bank", "at": "to the bank"},
                                    {"icon": "house", "label": "A home buyer"}]}}
```

| type | needs | also takes |
|---|---|---|
| `title` | `text` | `sub` |
| `icons` | `items` (1–5): `icon`, `label` | `title` |
| `flow` | `items` (2–5): `icon`, `label`; arrows grow between them, then a coin travels along | `title` |
| `compare` | `left`, `right`: `label`, `icon`, `value` (the right side appears second, with "VS") | `title` |
| `bars` | `items` (1–6): `label`, `value` (number), `color` | `title`, `prefix`, `suffix` |
| `counter` | `value` (counts up) | `from`, `prefix`, `suffix`, `label`, `icon`, `decimals` |
| `person` | – (a character; `say` puts text in a speech bubble, `icon` alone a thought bubble) | `say`, `mood`, `icon`, `title` |
| `pie` | `items` (2–6): `label`, `value`, `color` | `title` |
| `timeline` | `items` (2–6): `date`, `label`, `icon` | `title` |
| `place` | `icon` (shown big, people walk past) | `title` |

- Every type takes `bg`: `sky`, `plain`, `city` or `night` (defaults: title/person `sky`, place `city`, others `plain`).
- An item's `at` makes it appear when that phrase is spoken in the scene; items without `at` keep their order and
  are spread out around the timed ones. `person` takes `at` for its bubble.
- `mood`: happy, sad, think, surprised, angry. `color`: blue, red, green, yellow, purple, orange, navy, grey.
- Icons: coin, cash, bank, house, car, shop, card, phone, person, people, chart_up, chart_down, clock, piggy, gold,
  shield, lock, question, idea, globe, factory, briefcase, school, heart, warning, check, cross, cart, gift, plane,
  document, calendar, percent, fire, tree, star.

## Shorts and thumbnails

```json
"shorts": [{"title": "How banks make money in 15 seconds", "chapter": 1,
            "from": "Your money goes from", "to": "billions every year"}],
"thumbnail": {"text": "Banks use your money", "highlight": "your money", "icon": "bank", "mood": "surprised"}
```

- `ytvc short "<folder>"` builds every Short (`--only 2` for one) as `<title> Short N vK.xml`, 1080x1920, 30 fps:
  the voice from the first word of `from` to the last word of `to` (cut on the pause before), the same scenes,
  the chapter's music (`"music": false` to leave it out) and the sound effects inside the cut. Each scene is one
  finished portrait clip with `title` and captions (the spoken word in gold) burned in: animated scenes are drawn
  natively for the tall frame (sky above, ground below); pictures and videos sit the full width over a blurred
  copy of themselves. Captions break at the punctuation of `script.md` when the story has one.
  Its files go in `Shorts/<title> Short N vK/`; a description with `#Shorts` and credits is written beside the XML.
  A Short can be up to 180 s (a warning above 60 s); every scene in it needs its picture or animation.
- `ytvc thumbnail "<folder>"` writes `Thumbnails/<title> thumbnail vN A/B/C.jpg`: A big icon on a blue burst,
  B the surprised character with an arrow to the icon, C a glowing icon on dark. `text` defaults to the title,
  `highlight` (yellow words) to its last word, `icon` to the first icon of the animations, `mood` to surprised.
  Each run makes a new set N, earlier sets stay.

## AI pictures

```json
"ai_style": "cinematic digital painting, warm light, rich detail, no text",
"scenes": [
  {"scene": 3, "chapter": 1, "from": "In 1650", "ai": "a goldsmith in a candle-lit London shop handing a paper receipt to a merchant"},
  {"scene": 4, "chapter": 1, "from": "Soon the receipts", "ai": {"prompt": "merchants trading paper notes in a busy market", "seed": 7}}
]
```

- `ytvc imagine "<folder>"` (`--only 3 4`) makes `Scene N.jpg` (1920x1080) for every scene with `"ai"`, on this Mac,
  free: [FLUX.1 schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell) (Apache-2.0, fine for YouTube),
  4-bit copy, 9.6 GB downloaded once into `~/.cache/huggingface` (a stopped download resumes:
  `.venv/bin/hf download dhairyashil/FLUX.1-schnell-mflux-4bit`).
- `ai_style` is added to every prompt (default: cinematic digital painting, no text). The seed defaults to the
  scene number; the same prompt and seed give the same picture. Every picture is noted with its seed and prompt in
  `Pack Media/AI pictures.txt`.
- A scene that already has a file is skipped, never replaced; give the scene a new number to redo it.
  A scene takes `"anim"` or `"ai"`, not both. `ytvc build` moves the pictures with slow zooms and pans.
- Describe a recurring person the same way in every prompt (age, hair, clothes); AI pictures can't keep a face
  exactly the same from scene to scene.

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
ytvc/anim/          animate: spec checks, drawing kit, icons, scene types, renderer; thumb.py thumbnails
ytvc/short.py       vertical Shorts cut from the long video
ytvc/imagine.py     AI pictures (FLUX.1 schnell via mflux)
docs/superpowers/   design spec and implementation plan
```
