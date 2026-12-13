# Story video pipeline: design

Date: 2026-12-13. Status: approved by the user ("go ahead" on the in-chat design).

## Goal

Turn a **stickman story pack** (chapter voiceovers + AI scene pictures) into a Premiere Pro timeline that imports
ready to edit, like *The Wrong Turn That Started WWI v2*. A new story's v1 should come out about that good in minutes,
and the Claude Updater panel feedback loop keeps working unchanged.

Out of scope for now: trip/vlog videos (they stay in `claude-video-creator`; they may move here later), thumbnails,
calling the Claude API from the code.

## Who does what

- **Code**: checking the pack, transcribing, cut timing, graphics, audio placement, the XML and the text files.
- **Claude** (in the chat): looks at the contact sheet, writes `story.json` (scene per sentence, labels,
  sound-effect words, music, the changes list) and turns the editor's feedback into `story.json` edits.

## Flow

```
ytvc check    <story folder>   copy + rename the pack into "Pack Media/", fix files Premiere chokes on,
                               write "Pack Media/Contact sheet.jpg", list warnings
ytvc listen   <story folder>   whisper-cli per chapter -> "Pack Media/Transcript/Chapter N.json" (words + times)
ytvc build    <story folder>   story.json -> "GFX vN/", "<title> vN.xml", "<title> vN.changes.txt",
                               "Music Credits (paste in YouTube description).txt", "Captions/<title> vN.srt",
                               "<title> vN description.txt"
ytvc feedback <story folder>   newest "Feedback/* markers *.json" / "* my edits *.json" -> readable list
```

## Pack layout (input, as the editor saves it)

```
<story folder>/
  Chapter 1.mp3 ... Chapter 5.mp3      (also "Chapter1.mp3")
  Scene_01_-_<words>_<stamp>.jpg|.mp4  (scene number = first number after "Scene")
  Character_reference_sheet_*.jpg, Reference_Sheet_*, Cover_*  (ignored, never used as scenes)
```

`check` never changes the originals. It copies into `Pack Media/` as `Scene 001.jpg`, `Chapter 1.mp3`, and:

- every picture gets the size most scenes have (Premiere imports empty on mixed sizes);
- every mp4 is re-encoded to H.264 level 4.0, 30 fps, with a silent stereo AAC track if it has no audio;
- `&` is removed from names;
- files whose name says reference/sheet/cover are skipped and listed;
- writes a numbered contact sheet so Claude can spot baked-in character sheets.

Shared assets live in a library folder (default `~/Documents/Youtube/Library/`, override with `--library`):
`Music/` (Kevin MacLeod mp3s) and `SFX/` (wav). `build` copies the ones it uses into `Pack Media/Music` and
`Pack Media/SFX`, so each story folder is self-contained. A pack's own `Pack Media/Music|SFX` files win.

## story.json

```json
{
  "title": "The Wrong Turn That Started WWI",
  "chapters": [{"n": 1, "title": "A Sunday in Sarajevo"}],
  "chapter_gap": 0.0,
  "scenes": [
    {"scene": 1, "chapter": 1, "from": "start"},
    {"scene": 2, "chapter": 1, "from": "a driver in a strange city", "motion": "pan_right"}
  ],
  "labels": [
    {"type": "date", "text": "SARAJEVO · 28 JUNE 1914", "chapter": 1, "at": "on a sunny sunday", "dur": 4},
    {"type": "name", "text": "Archduke Franz Ferdinand", "sub": "Heir to the throne of Austria-Hungary",
     "chapter": 1, "at": "archduke", "dur": 4},
    {"type": "stat", "text": "≈ 9,000,000", "sub": "SOLDIERS KILLED", "chapter": 5, "at": "nine million", "dur": 4}
  ],
  "sfx": [{"name": "Brake Squeal", "chapter": 1, "at": "wrong turn", "level": 0.45}],
  "music": [{"track": "Lightless Dawn", "chapters": [1], "level": 0.08}],
  "end_hold": 14,
  "changes": ["First cut: 83 scenes synced to the 5 voiceovers"]
}
```

- `from` / `at` are **phrases from the voiceover** (case and punctuation ignored), searched in that chapter's
  transcript after the previous scene's phrase. `"start"` = the chapter start. An optional `"offset"` (seconds)
  nudges a label or sound.
- Missing phrase = build stops and names the scene/label and the phrase (never a silent guess).
- `motion`: `zoom_in`, `zoom_out`, `pan_left`, `pan_right`, `still`; default cycles through the first four.

## Timing rules

- Chapters play back to back (+ `chapter_gap` seconds). 30 fps, frames are integers.
- Pauses come from ffmpeg `silencedetect` (-35 dB, ≥ 0.15 s) on the voice, saved with the transcript
  (whisper's word ends run into the silence, so word gaps alone miss pauses).
- A scene cut goes in the **middle of the pause** ending closest to its phrase's first word (pause must end
  between 0.8 s before and 0.3 s after it); with no such pause it goes on the phrase's first word. Scene 1 of chapter 1 starts at 0. The last scene runs to the end of the voice + `end_hold`.
- Labels and sounds start on the phrase's first word (+ offset).
- Music: each entry covers its chapters' span, fades in 1.5 s and out 1.5 s, and repeats the track if it is too short.
  Entries alternate between two music tracks so neighbours can overlap.
- Sounds stack onto as many audio tracks as needed so none overlap.

## Graphics (channel style, from the WWI v2 frames)

Inter font, cream `#F2E8D5` text, dark pill `#3F3D3D` at ~95 % opacity, brick-red `#B5452F` bar, 1920x1080:

- **date**: top-left pill (x 70, y 66, height 62), red bar on the left, tracked caps (Inter SemiBold 30).
- **name**: bottom-left card (bottom at y 1010), name in caps (Inter Bold 40), subtitle (Inter Regular 26).
- **stat**: centre card 1300x420, huge number (Inter Black 150), red underline, tracked caption.

- **stat kicker**: optional small tracked line above the big text (the WWI "THE ULTIMATUM / 48 HOURS" card).
- **list**: right-hand card (x 1200–1840, centred vertically), red bar, tracked title, rows of red date + text
  92 px apart; each row fades in at its own phrase (or `delay`), so the list builds while the voice reads it.
- **plate**: cream plate (#EBE5D6) with a 9 px dark border, centred; the `reveal` line (red on a dark pill) and
  its caption appear at `reveal_at`.
- **end**: black at 59 % over the whole frame, "THANKS FOR WATCHING" + red rule, "WATCH NEXT" box
  (171–969 × 381–829), channel circle and red SUBSCRIBE button where YouTube's end-screen elements go;
  covers the last `dur` seconds (5–20, default 12).

Animated in 10 frames (fade + 24 px slide), out in 10 frames; later parts (list rows, plate reveal) ease in the same
way from their own frame. Encoded as QuickTime Animation (qtrle, argb), the format
that imports. Written to a new `GFX vN/` each build.

## XML (FCP7 xmeml v4), copied from the layout that imports

- V1 scenes, V2 date pills, V3 name cards, V4 stat cards; A1 voice, A2–A3 music, A4+ sounds.
- Every `<file>` fully described at its first use (path, duration, size or sample rate/channels exactly as probed),
  then referenced by id. Clip ends clamped to the media length. Stills use the scene's own size.
- Pictures get Basic Motion: scale to cover 1920x1080 ×1.10 (as in WWI v2: 154.688 for 1376x768), keyframed zoom (×1.00→×1.08) or pan (±0.025 centre).
- Levels: voice 1.0, music per entry with fades, sounds per entry.
- Sequence name = file name `<title> vN`; N = one more than the highest existing version. Never overwrite.

## Other outputs

- `vN.changes.txt`: `- ` lines from `story.json` `changes`.
- Music credits: Kevin MacLeod CC BY 4.0 block, only tracks used, plus the sound-effect credit line.
- Captions `.srt`: 2–4 word chunks from the transcript, shifted to timeline time.
- Description: chapter timestamps (`0:00 Chapter title`) followed by the credits.

## Errors

Clear one-line messages for the editor, no tracebacks: missing chapter audio, unknown scene number, phrase not found,
missing music/SFX file, whisper or ffmpeg missing.

## Testing

pytest units: pack naming, phrase search + pause snapping, version bump, motion keyframes, XML structure (parses,
tracks, file ids defined once), SRT format, graphics size/alpha. End-to-end: rebuild WWI in a scratch copy and
check the XML parses, every path exists and scene count/length are close to v2.
