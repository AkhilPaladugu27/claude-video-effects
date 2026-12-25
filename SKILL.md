---
name: akhil-fx
description: Add one of 15 effects to a talking-head video (behind-word, magazine-cover, count-up, orbit, clone-me, pop-out, neon-outline, cutout-sticker, spotlight, float-cards, glass-chart, tick-list, split-screen, glow-card, comment-type). Use when the user types /akhil-fx or names one of these effects.
---

Paths are relative to this skill's folder. Keep replies short and do the work for the user.

1. First run: `python -m pip install -r requirements.txt`, then `python scripts/setup.py`. If `ffmpeg` is missing, install it (Windows: `winget install ffmpeg`).
2. Get the video path and the effect name. `python scripts/fx.py list` shows every effect and its default text.
3. If they name a spoken word as the time, find that second from a transcript or ask them for it.
4. Check one picture first and look at it: `python scripts/fx.py NAME video.mp4 --start S --text "..." --still check.jpg`. The face must not be covered and no text may be cut off.
5. Render: the same command without `--still`, adding `-o out.mp4`. `--dur` sets the length, `--to` the number for count-up.
6. Always pass the user's own words with `--text`. Never post their default example text as fact.
