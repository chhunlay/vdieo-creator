# Story Video Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `ytvc check|listen|build|feedback` turns a story pack into an importable Premiere FCP7 XML plus text outputs.

**Architecture:** A small `ytvc` package of single-job modules (pack, media probe, transcript, story, timeline,
gfx, audio, xmeml, outputs, feedback) wired by `cli.py`. Pure timing/XML logic is unit-tested; ffmpeg/whisper
are called through thin wrappers.

**Tech Stack:** Python 3.13, Pillow, ffmpeg/ffprobe 8, whisper-cli (ggml-large-v3-turbo), pytest.

**Spec:** `docs/superpowers/specs/2026-12-13-story-pipeline-design.md`

## Global Constraints

- 1920x1080, 30 fps, integer frames; FCP7 xmeml v4; graphics qtrle argb `.mov`.
- Never overwrite an existing `<title> vN.xml` or `GFX vN/`; never modify files outside `Pack Media/`, `GFX vN/`,
  `Captions/` and the new output files.
- No `&` in any written file name.
- Colours: cream `#F2E8D5`, pill `#3F3D3D`, red `#B5452F`; font Inter.
- Editor-facing errors are one line, raised as `ytvc.errors.PackError`, printed without a traceback.

## Review Focus

- Phrase appears twice in a chapter → search must start after the previous scene's phrase (test in Task 3).
- Two labels/sounds overlapping → each gets its own track, nothing hidden (test in Task 5).
- Scene listed in story.json but its file missing in `Pack Media/` → clear error naming the scene (test in Task 6).
- Re-running `build` → writes v(N+1), never touches vN (test in Task 6).
- Curly quotes/apostrophes and numbers in phrases ("1914", "don’t") → normalised match (test in Task 3).

---

### Task 1: Project scaffold + pack check

**Files:** Create `pyproject.toml`, `ytvc/__init__.py` (`__version__ = "0.1.0"`), `ytvc/errors.py`,
`ytvc/media.py`, `ytvc/pack.py`, `tests/test_pack.py`, `.gitignore`.

**Interfaces — Produces:**
- `media.probe(path) -> dict` keys `frames, width, height, samplerate, channels, has_audio` (ffprobe JSON).
- `pack.scene_number(filename) -> int | None`; `pack.is_reference(filename) -> bool`;
  `pack.chapter_number(filename) -> int | None`; `pack.safe_name(name) -> str` (drops `&`).
- `pack.check(folder: Path) -> list[str]` (warnings); writes `Pack Media/Scene 001.jpg|mp4`, `Chapter N.mp3`,
  `Contact sheet.jpg`.

- [ ] Tests: `scene_number("Scene_02_-_Option_1:_20261024225725.jpg") == 2`, `scene_number("Scene 083b.jpg") == 83`,
  `is_reference("Character_reference_sheet_x.jpg")`, `is_reference("Cover_–_The_man.jpg")`,
  `chapter_number("Chapter1.mp3") == chapter_number("Chapter 1.mp3") == 1`, `safe_name("A & B") == "A and B"`.
- [ ] Run → fail; implement; run → pass. Majority-size resize with Pillow; mp4 re-encode
  `-c:v libx264 -profile:v high -level 4.0 -r 30 -pix_fmt yuv420p` + `anullsrc` stereo AAC when no audio.
- [ ] Commit per file.

### Task 2: Transcript

**Files:** `ytvc/transcript.py`, `tests/test_transcript.py`.
**Produces:** `transcribe(mp3: Path, out_json: Path, model: Path) -> list[Word]`, `load(path) -> list[Word]`,
`Word = dataclass(text: str, start: float, end: float)`; `normalize(s) -> str` (lower, curly→straight, strip
punctuation except digits/letters/apostrophes removed).
- [ ] Tests: `parse_whisper_json(sample)` merges sub-word tokens (whisper `-ml 1 -sow` segments) into words;
  `normalize("Don’t, 1914!") == "dont 1914"`.
- [ ] Implement: ffmpeg → 16 kHz mono wav in a temp dir, `whisper-cli -m model -f wav -ml 1 -sow -oj -of base`.

### Task 3: Story + timeline

**Files:** `ytvc/story.py`, `ytvc/timeline.py`, tests.
**Produces:** `story.load(path) -> Story` (dataclasses per spec, validates types, default motion cycle);
`timeline.find_phrase(words, phrase, after_index) -> int` (index of first word; raises PackError);
`timeline.cut_time(words, idx) -> float` (pause midpoint if gap ≥ 0.12 s else word start);
`timeline.layout(story, transcripts: dict[int, list[Word]], chapter_frames: dict[int,int]) -> Layout` with
`chapter_start: dict[int,int]`, `scenes: list[Placed(scene, start, end, motion)]`,
`events: list[Placed]` for labels/sfx, `total: int`.
- [ ] Tests: phrase repeated → second scene finds the later occurrence; curly apostrophe phrase matches;
  pause snapping (gap 0.4 s → midpoint; gap 0.05 s → word start); scenes contiguous, last ends at
  voice end + end_hold; chapter 2 starts at chapter 1 frames + gap.

### Task 4: Graphics

**Files:** `ytvc/gfx.py`, `tests/test_gfx.py`.
**Produces:** `render_frame(label, t_frame, total_frames) -> PIL.Image` (RGBA 1920x1080);
`render(label, out_mov: Path, fonts_dir: Path) -> int` (frames). `fonts.ensure(fonts_dir)` downloads Inter 4.0 once.
- [ ] Tests: frame size 1920x1080, corner pixel alpha 0, date pill pixel at (90, 97) opaque at mid-clip,
  frame 0 alpha < mid-clip alpha (fade in).
- [ ] Encode: `ffmpeg -framerate 30 -i %04d.png -c:v qtrle -pix_fmt argb`.

### Task 5: Audio + XML

**Files:** `ytvc/audio.py`, `ytvc/xmeml.py`, tests.
**Produces:** `audio.music_clips(story, layout, probe) -> list[Clip]`, `audio.lanes(clips) -> list[list[Clip]]`
(greedy, no overlap within a lane); `xmeml.Clip(name, path, start, end, in_, out, kind, level=None,
fades=None, motion=None)`; `xmeml.write(path, seq_name, total, video_tracks, audio_tracks, probes)`.
- [ ] Tests: overlapping sfx → 2 lanes; XML parses, `<name>` equals seq name, each `file id` has full
  description exactly once, scene clip has scale/center keyframes, ends clamped to media frames.

### Task 6: Build command + outputs + feedback + CLI

**Files:** `ytvc/outputs.py`, `ytvc/feedback.py`, `ytvc/build.py`, `ytvc/cli.py`, tests, README, CHANGELOG.
**Produces:** `outputs.next_version(folder, title) -> int`; `outputs.srt(words_by_chapter, chapter_start) -> str`;
`outputs.description(story, layout) -> str`; `outputs.credits(music_used, sfx_used) -> str`;
`feedback.summary(folder) -> str`; `build.build(folder, library) -> Path`; console script `ytvc`.
- [ ] Tests: existing v1, v2 → 3; SRT `00:00:01,180` formatting and 2–4 words per cue; description first
  line `0:00 <chapter 1 title>`; missing scene file → PackError naming "Scene 7"; markers JSON → lines
  `[0:37] comment (V1 IMG_1077…)`.
- [ ] End-to-end on a scratch copy of the WWI pack: check, listen, story.json, build; XML parses, all paths exist.
- [ ] README header + CHANGELOG 0.1.0; merge `feature/story-pipeline` into `staging`.
