# Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** `ytvc voice`, `ytvc draft` and `ytvc build --placeholders`.
**Architecture:** `script.py` (parse), `voice.py` (engine interface + Kokoro), `draft.py` (story.json + shot list),
placeholder cards in `build.py`. **Tech:** kokoro-onnx (optional extra `voice`), numpy, ffmpeg.
**Spec:** `docs/superpowers/specs/2026-12-13-phase1-voice-draft-design.md`

## Global Constraints
- Never overwrite story.json, an XML or a voiceover that exists (voice re-makes only on changed text or --force).
- Audio written as 48 kHz stereo s16 WAV. No `&` in names.

## Review Focus
- Same sentence twice in a chapter → draft phrase grows until unique (test in Task 3).
- Script edited after voicing → only the changed chapter is re-made (Task 2).
- kokoro-onnx not installed → one plain line, not a traceback (Task 2).

### Task 1: script.py — `parse(path) -> Script(title, voice, speed, chapters: list[Chapter(n, title, paragraphs)])`
- [ ] Tests: front matter + 2 chapters; defaults without front matter; no chapters → PackError.
### Task 2: voice.py — `make(folder, engine=None, force=False, log) -> list[int]` (chapters made)
- [ ] Tests with a fake engine: writes Chapter N.wav 48 kHz stereo; skips unchanged; re-makes changed text.
### Task 3: draft.py — `draft(folder) -> Path`
- [ ] Tests: one scene per sentence, repeated sentence gets a longer phrase, shot list lines, refuses overwrite.
### Task 4: placeholders in build + CLI `voice`, `draft`, `build --placeholders`; README, CHANGELOG 0.4.0.
- [ ] End-to-end Churning test story; first Premiere import by the user.
