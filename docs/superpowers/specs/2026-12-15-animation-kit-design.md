# Phase 2: animation kit (`ytvc animate`)

## Goal

Make fully animated explainer videos (money, society, "what if") without pictures: Claude describes each scene in
story.json and ytvc draws it, timed to the voice. This replaces the one-off kit written for *How Banks Make Money*.

## Decisions

- **Style: flat vector** (picked from the 10 style samples in `Youtube/Tests/Animation styles/`): sky-blue and
  cream backgrounds, rolling green hills, Inter text, red title pills, white icon badges with coloured rings.
- **Where the description lives:** an optional `"anim"` object on a story.json scene. No new file; `ytvc draft`
  output stays valid, and pictures and animations can be mixed in one video.
- **Scene types instead of free drawing:** ten parameterised types (title, icons, flow, compare, bars, counter,
  person, pie, timeline, place) and 36 icons. New looks are added as new types or icons in code.
- **Timing:** a scene's length is its slot from the timeline layout (cuts on pauses), plus a 0.4 s tail. Parts
  appear on their `"at"` phrase if given (must be spoken inside the scene); the rest keep their order, spread
  around the timed parts (first at 0.3 s, by default within 55% of the scene).
- **Output:** `Scene N.mp4` in the story folder (H.264 1920x1080 30 fps, silent stereo AAC), picked up by
  `ytvc check` like any scene. Existing files are never replaced (Premiere may have imported them).
- **Checking:** `--preview` writes 3 stills per scene to `Pack Media/Animation previews/` so Claude can look
  before rendering. story.json validation names the scene and the wrong key.
- **Dependency:** pycairo, optional (`.[anim]`); `story.json` loads without it.

## Not in this phase

Animated maps (need map data), the user's own character (on hold), thumbnails and Shorts (Phase 3).
