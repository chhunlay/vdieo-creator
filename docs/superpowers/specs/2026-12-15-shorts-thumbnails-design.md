# Phase 3: Shorts and thumbnails

## Goal

Long videos stay the main product; Shorts are cut from them to bring viewers in, and every video gets a
thumbnail without extra design work.

## Decisions

- **Shorts are picked by phrase** (story.json `"shorts"`: title, chapter, `from`, `to`), like scenes and labels,
  so they survive re-timing. The cut starts on the pause before `from` and ends 0.35 s after the last word of `to`.
- **Vertical layout without re-drawing:** the long video's scene, scaled to 115% of the Short's width, sits in the
  middle over a blurred, darkened copy of itself (made with ffmpeg, so it works for pictures and animations).
  The title (top) and 3-word captions (spoken word in gold) are one transparent qtrle clip, the format Premiere imports.
- **Own timeline per Short:** `<title> Short N vK.xml` (1080x1920) with its own version numbers and effects folder
  `Shorts/<title> Short N vK/`, so nothing Premiere imported is overwritten.
- **Audio:** the chapter's voice with the right in-point, the chapter's music bed faded in and out, and the sound
  effects that fall inside the cut.
- **Length:** up to 180 s (YouTube's Shorts limit), a warning above 60 s.
- **Thumbnails:** three designs drawn with the animation kit (blue burst + big icon, surprised character + arrow,
  dark glow + icon), bold outlined uppercase text with yellow highlight words, 1280x720 JPG under 2 MB.
  Settings come from story.json `"thumbnail"` or default to the title and the first animation icon.
