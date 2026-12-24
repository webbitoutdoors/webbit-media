"""WEBBiT studio renderer.

Usage: python3 studio/render.py studio/content/<id>.json [more.json ...]

For each content file it renders:
  reels/<id>.mp4        vertical 1080x1920 Reel/Short, slides with slow push-in,
                        crossfades, and a track from sounds/
  pins/<id>.jpg         1000x1500 Pinterest pin
  stories/<id>.jpg      1080x1920 Instagram Story card
  carousels/<id>-N.jpg  1080x1350 Instagram carousel slides (if "carousel" is set)

Content JSON keys: id, sound, slides[], pin{}, story{}, carousel[] (optional).
Slide keys: type (hook|text|rows|end), kicker, title, body, rows [[label, value]],
photo + photoPos (top level: file in studio/photos, shown across the top of every
slide, the pin, the Story, and carousel slide 1),
cta, src, ts (title size override), dur (seconds override).
Keep row labels/values short (about 22 characters) so they fit.
"""
import json, os, subprocess, sys, tempfile, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
STUDIO = ROOT / "studio"
FPS = 30
XF = 0.35  # crossfade seconds

FORMATS = {
    "reel":     dict(w=1080, h=1920, top=560,  safeBottom=1500, dots=1600, foot=210, photoTop=850, photoH=960),
    "story":    dict(w=1080, h=1920, top=560,  safeBottom=1500, dots=1600, foot=260, photoTop=880, photoH=960),
    "pin":      dict(w=1000, h=1500, top=290,  safeBottom=1390, dots=1400, foot=60,  photoTop=560, photoH=640),
    "carousel": dict(w=1080, h=1350, top=300,  safeBottom=1180, dots=1240, foot=50,  photoTop=640, photoH=740),
}
DUR = {"hook": 3.5, "text": 3.4, "rows": 4.6, "end": 3.6}


def shoot(page, slide, fmt, path):
    page.set_viewport_size({"width": fmt["w"], "height": fmt["h"]})
    info = page.evaluate("([s,f]) => {window.SLIDE=s; window.FMT=f; return render();}", [slide, fmt])
    page.evaluate("document.fonts.ready")
    if slide.get("photo"):
        page.evaluate("async p => {const i=new Image(); i.src='photos/'+p; await i.decode();}", slide["photo"])
    page.screenshot(path=str(path), **({"type": "jpeg", "quality": 90} if str(path).endswith(".jpg") else {}))
    if info["h"] > info["max"]:
        print(f"  WARNING overflow on {path.name}: {info}")
    return info


def build_video(pngs, durs, sound, out):
    n = len(pngs)
    args = ["ffmpeg", "-v", "error", "-y"]
    for p, d in zip(pngs, durs):
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{d + XF:.2f}", "-i", str(p)]
    total = sum(durs) + XF
    args += ["-i", str(ROOT / "sounds" / f"{sound}.m4a")]
    fc = []
    for i, d in enumerate(durs):
        frames = int((d + XF) * FPS)
        fc.append(
            f"[{i}:v]scale=2160:3840,zoompan=z='1+0.035*on/{frames}':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps={FPS},"
            f"trim=duration={d + XF:.2f},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
    last = "v0"
    offset = 0.0
    for i in range(1, n):
        offset += durs[i - 1]
        fc.append(f"[{last}][v{i}]xfade=transition=fade:duration={XF}:offset={offset:.2f}[x{i}]")
        last = f"x{i}"
    fc.append(f"[{n}:a]atrim=0:{total:.2f},afade=t=in:d=0.6,afade=t=out:st={total - 1.4:.2f}:d=1.4,volume=0.85[a]")
    args += ["-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "[a]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", f"{total:.2f}", str(out)]
    subprocess.run(args, check=True)


def render_file(page, path):
    c = json.loads(pathlib.Path(path).read_text())
    cid = c["id"]
    print(f"rendering {cid}")
    for d in ("reels", "pins", "stories", "carousels"):
        (ROOT / d).mkdir(exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix=cid))
    seed = c.get("seed", sum(map(ord, cid)) % 997 + 3)

    ph = {k: c[k] for k in ("photo", "photoPos") if c.get(k)}  # optional real photo
    # Reel / Short
    slides = c.get("slides", [])
    pngs, durs = [], []
    for i, s in enumerate(slides):
        s = dict(s, i=i, n=len(slides), seed=seed, **ph)
        p = tmp / f"s{i:02d}.png"
        shoot(page, s, FORMATS["reel"], p)
        pngs.append(p)
        durs.append(s.get("dur", DUR.get(s.get("type", "text"), 3.4)))
    if slides:
        build_video(pngs, durs, c.get("sound", "campfire"), ROOT / "reels" / f"{cid}.mp4")

    # Pin
    if c.get("pin"):
        s = dict(c["pin"], **ph, seed=seed, n=0, foot="webbitoutdoors.wordpress.com  |  Field Notes")
        shoot(page, s, FORMATS["pin"], ROOT / "pins" / f"{cid}.jpg")
    # Story
    if c.get("story"):
        s = dict(c["story"], **ph, seed=seed, n=0)
        shoot(page, s, FORMATS["story"], ROOT / "stories" / f"{cid}.jpg")
    # Carousel
    for i, s in enumerate(c.get("carousel", [])):
        s = dict(s, i=i, n=len(c["carousel"]), seed=seed, **(ph if i == 0 else {}))
        shoot(page, s, FORMATS["carousel"], ROOT / "carousels" / f"{cid}-{i + 1}.jpg")


def main(files):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page()
        page.goto((STUDIO / "template.html").as_uri())
        page.evaluate("document.fonts.ready")
        for f in files:
            render_file(page, f)
        b.close()


if __name__ == "__main__":
    main(sys.argv[1:])
