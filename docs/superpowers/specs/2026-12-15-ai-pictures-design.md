# Phase 4: AI pictures (free, on the Mac)

## Goal

Pictures for scenes code can't draw well (realistic people, places, history), without paying per picture.

## Decisions

- **Free and local** (the user's choice over paid APIs): FLUX.1 schnell through mflux on Apple silicon.
  The official repo needs a Hugging Face login and 34 GB, so ytvc uses the Apache-2.0 4-bit copy
  `dhairyashil/FLUX.1-schnell-mflux-4bit` (9.6 GB, no account). 4 steps at 1360x768, upscaled to 1920x1080.
- **story.json `"ai"`** on a scene: a prompt string or `{"prompt", "seed"}`; story-wide `"ai_style"` is appended.
  Default seed = scene number, so a rebuild makes the same picture. Prompts and seeds are logged.
- **Same rules as animations:** output `Scene N.jpg` in the story folder for `ytvc check`; existing files are
  never replaced; a scene has `"anim"` or `"ai"`, not both.
- **Engine behind a small class** (`FluxEngine.draw`) so tests use a fake and a later paid engine can slot in.
- **No AI video:** too slow on a laptop; motion comes from `ytvc build`'s zooms and pans.
