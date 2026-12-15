# Changelog

## 0.9.0 - 2026-12-15

### Changed
- Shorts are true portrait videos: each scene is one finished 1080x1920 clip with the title and captions burned
  in. Animated scenes are drawn natively for the tall frame, the background filling it (sky above, ground
  below) and the scene the full width with nothing cut off. Pictures and videos sit the full width over a
  blurred copy of themselves (they used to be cropped at the sides).

### Fixed
- Premiere garbled the Short's tall transparent title-and-captions clip into streaks: there is no such clip now.
- Captions ran across sentences ("in Germany in") when the transcript had no punctuation: they now take the
  punctuation of script.md.

## 0.8.1 - 2026-12-15

### Fixed
- Animated scene labels that need more lines than they have room for now get smaller text instead of losing
  their last words ("Keeps the economy moving" showed as "Keeps the economy").

## 0.8.0 - 2026-12-15

### Added
- `ytvc imagine`: free AI pictures made on the Mac with FLUX.1 schnell (Apache-2.0, 4-bit, via mflux) for scenes
  with an `"ai"` prompt in story.json, saved as full-HD `Scene N.jpg`. A story-wide `"ai_style"` is added to every
  prompt; seeds make pictures repeatable and every prompt is logged in `Pack Media/AI pictures.txt`.
- story.json checks `"ai"` entries and refuses a scene with both `"anim"` and `"ai"`.

### Known issues
- Not yet tried with the real model: the 9.6 GB download stalled on this connection, so only the fake-engine
  tests ran. Speed and picture quality are still to be checked.

## 0.7.0 - 2026-12-15

### Added
- `ytvc short`: vertical 1080x1920 Shorts cut from the long video between two phrases (story.json `"shorts"`),
  each as its own Premiere timeline: the scene centred over a blurred copy of itself, the title on top,
  big word-by-word captions with the spoken word in gold, plus the chapter's music and the sound effects in the cut.
- `ytvc thumbnail`: three 1280x720 thumbnail designs (big icon, surprised character, dark glow) with bold
  outlined text and highlighted words, from story.json `"thumbnail"` or the title.

## 0.6.0 - 2026-12-15

### Added
- `ytvc animate`: scenes with an `"anim"` entry in story.json are drawn as flat-vector animations and saved as
  `Scene N.mp4`, each exactly as long as its place on the timeline. Ten scene types (title, icons, flow, compare,
  bars, counter, person, pie, timeline, place), 36 icons and four backgrounds.
- Parts of a scene can appear on a spoken phrase (`"at"`); the rest keep their order and spread out around them.
- `ytvc animate --preview` writes still previews for checking; an existing scene video is never replaced.
- story.json checks every `"anim"` entry and names the scene and the problem (unknown icon, missing value ...).

## 0.5.2 - 2026-12-13

### Fixed
- `ytvc draft` finds each sentence of the script in the voiceover instead of relying on the transcript's
  punctuation, so a chapter the transcriber wrote without any full stops no longer becomes one long scene,
  and numbers spoken as words ("one thousand dollars" heard as "$1,000") still line up.
- A list graphic with a long title keeps a margin from the right edge.

## 0.5.1 - 2026-12-13

### Fixed
- `ytvc voice` no longer replaces a voiceover that earlier timelines use: a changed voice, speed or text is
  saved as the next take (`Chapter 1 - take 2.wav`) and new builds use the newest take.

## 0.5.0 - 2026-12-13

### Changed
- New clean cinematic graphics: white text with a soft shadow and gold accents instead of dark pills and cards.
  A soft blurred glow behind the text keeps it readable on light pictures; stat cards gently darken the picture.
  The number plate keeps its plate look, with the new style for its reveal line.
- `ytvc draft` no longer adds an end screen, and the video ends 4 s after the voice (was 14 s).
  An end screen can still be added with `{"type": "end"}` in story.json.

## 0.4.0 - 2026-12-13

### Added
- `ytvc voice`: speaks `script.md` chapter by chapter with **Kokoro**, a free voice that runs on the Mac
  (commercial use allowed), writes `Chapter N.wav` and transcribes it. Only new or changed chapters are re-made.
- `script.md`: the narration in chapters (`# Chapter 1: Title`) with optional title, voice and speed.
- `ytvc draft`: a first `story.json` with one scene per sentence and a `Shot list.txt` saying what each scene
  must show.
- `ytvc build --placeholders`: a numbered card with the spoken words stands in for each scene that has no
  picture yet, so the timing can be reviewed in Premiere before the pictures exist.

### Fixed
- `ytvc check` no longer stops when the voiceovers were made by `ytvc voice` (already in `Pack Media`).

## 0.3.0 - 2026-12-13

### Added
- Special graphics in the WWI style: `list` (rows appear as the voice names them), `plate` (number plate with a
  second line revealed on its phrase), `end` (end screen with Watch Next box, channel circle and Subscribe button,
  over the last 5–20 s) and a `kicker` line for `stat` cards ("THE ULTIMATUM / 48 HOURS").
- Specials share their own video track (K01, K02 ...), the end screen gets the top track (`GFX 99 - End Screen`).

### Changed
- Graphics render faster: identical held frames are encoded once.

## 0.2.0 - 2026-12-13

### Added
- Music credits take each track's artist from the library's `catalog.json` (or the file's tags), so story.json
  no longer needs an artist and non-Kevin MacLeod tracks are credited correctly; unknown artists are warned about.
- README section on the shared music and sound library.

## 0.1.0 - 2026-12-13

### Added
- `ytvc check`: copies a story pack into `Pack Media/` with clean names, one picture size, Premiere-safe videos,
  skips character sheets/covers and writes a contact sheet.
- `ytvc listen`: whisper word timings and voice pauses per chapter, plus a readable sentence list.
- `ytvc build`: `story.json` → next `<title> vN.xml` with cuts on voice pauses, zooms/pans, date/name/stat
  graphics, music per chapter, sound effects, changes list, credits, captions and YouTube description.
- `ytvc feedback`: newest Claude Updater markers and hand edits as a readable list.
- Design spec and implementation plan in `docs/superpowers/`.
