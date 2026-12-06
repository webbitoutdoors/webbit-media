# webbit-media

Public media for WEBBiT Outdoors social posts (raw GitHub URLs are what the posting tasks download).

- `reels/` vertical Reels / Shorts (1080x1920 mp4)
- `pins/` Pinterest pins (1000x1500 jpg)
- `stories/` Instagram Story cards (1080x1920 jpg)
- `carousels/` Instagram carousel slides (1080x1350 jpg)
- `tiny-wilds/` game clips and images
- `sounds/` original WEBBiT sound library (made by code, nothing to license)
- `queue.json` daily posting queue read by the daily posting task
- `studio/` the renderer: `python3 studio/render.py studio/content/<id>.json`
  (needs Python Playwright with Chromium, ffmpeg). Content files hold the slides,
  pin, story, captions and YouTube titles for each post.

Style: dark topo background, WEBBiT logo, cream text, blaze orange accents, Poppins.
Keep row labels and values short (about 22 characters).
