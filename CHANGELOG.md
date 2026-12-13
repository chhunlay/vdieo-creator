# Changelog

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
