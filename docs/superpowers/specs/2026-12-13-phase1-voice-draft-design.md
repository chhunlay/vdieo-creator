# Phase 1: script → voice → draft → timeline: design

Date: 2026-12-13. Status: approved ("start your plan").

## Goal
From a written script to an importable timeline with no manual audio work: Claude writes `script.md`,
`ytvc voice` makes the narration for free on the Mac, `ytvc draft` turns it into a first `story.json` and a shot list,
and `ytvc build` can run before the pictures exist (placeholder cards), so timing is reviewable in Premiere early.

## script.md (in the story folder)
```
---
title: The Churning of the Ocean of Milk
voice: bm_george
speed: 0.95
---
# Chapter 1: The Gods Grow Weak
First paragraph ...

Second paragraph ...

# Chapter 2: A Dangerous Deal
...
```
Front matter is optional (defaults: voice `bm_george`, speed 0.95; title from the folder name). Chapters are `#`
headings `Chapter N: Title`; paragraphs are separated by blank lines. No `&` in the title.

## ytvc voice <folder> [--force]
- Engine: **Kokoro** (kokoro-onnx, Apache-2.0 model, free, offline, commercial use allowed). Model files
  (~340 MB) download once to `~/Library/Application Support/ytvc/kokoro/`. ElevenLabs can be added later as a
  second engine behind the same interface.
- Each paragraph is spoken separately and joined with 0.45 s of silence (natural pauses for the cut snapping).
- Writes `Pack Media/Chapter N.wav` (48 kHz stereo 16-bit, what Premiere and the XML expect).
- Skips chapters whose `.wav` already exists unless `--force` (also re-makes only changed chapters: the
  chapter text is stored in `Pack Media/Script/Chapter N.txt`; a different text = re-made).
- Then transcribes the new chapters (same as `ytvc listen`), so the next step can run straight away.
- Voices: `bm_george`, `bm_fable`, `am_michael`, `am_fenrir`, `af_heart`, `bf_emma` (any Kokoro voice id works;
  `b*` voices use British English, others American).

## ytvc draft <folder>
- Needs the script and transcripts; refuses to overwrite an existing `story.json`.
- One scene per sentence of the voiceover (`from` = its first 4 words; a sentence that can't be matched
  uniquely gets one more word until it can), chapter titles from the script, an end screen, `changes: ["First cut"]`.
- Writes `Shot list.txt`: `Scene 007  (ch.1, 0:42)  <sentence>`: what each picture/animation must show.
- Claude then edits story.json (merges short sentences, labels, sounds, music) like before.

## ytvc build --placeholders
- A missing scene file becomes a placeholder card (dark card, red bar, "SCENE 7" + the sentence) in
  `Pack Media/Placeholders/`, with a warning per scene, instead of stopping the build.

## Errors
Missing kokoro-onnx → "pip install -e '.[voice]'"; empty chapter; script without chapters; model download failure.

## Testing
Script parsing, voice with a fake engine (files, skipping, re-make on changed text), draft scenes/phrases/shot list,
placeholder rendering. End-to-end: a 1-minute Churning of the Ocean test story with the real Kokoro voice,
the animated test clip as Scene 1 and placeholders for the rest → first real Premiere import.
