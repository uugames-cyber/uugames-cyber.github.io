#!/usr/bin/env python3
"""Birdie Bombs ad remixer.

Builds new localized 9:16 ad videos by re-cutting gameplay windows from the
existing videos in v/ and covering the old top banner with new hook/banner
text. Usage:

    python3 tools/remix.py SPEC.json [--only CONCEPT_ID] [--langs en,es] [--no-queue]

SPEC.json format (see tools/README.md):
{
  "concepts": [
    {
      "id": "I_waitboss",                       # unique, becomes v/I_waitboss_<lang>.mp4
      "segments": [                              # first segment = HOOK (big card, pop-in)
        {"clip": "day_pigeon", "from": 0.0, "dur": 1.8},
        {"clip": "boss_storm", "from": 0.5, "dur": 2.2},
        ...
      ],
      "texts": {
        "en": {"banners": [{"top": "WAIT FOR IT...", "main": "THE BOSS IS COMING"}, {"main": "..."}],
               "instagram": "caption", "tiktok": "caption"},
        "es": {...}, "pt": {...}, "id": {...}, "ru": {...}, "ar": {...}
      }
    }
  ]
}
banners[i] belongs to segments[i]; "top" is optional (small white line).
Every video ends with the localized end card (PLAY FREE / Google Play) taken
from A_pov_<lang>.mp4.
"""
import argparse, json, os, subprocess, sys, tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VDIR = os.path.join(ROOT, "v")
FONTS = os.path.join(ROOT, "tools", "fonts")
LANGS = ["en", "es", "pt", "id", "ru", "ar", "tr"]
HOURS = {"pt": "03:00", "es": "04:00", "id": "14:00", "ru": "18:00", "en": "19:00", "tr": "20:00", "ar": "21:00"}
BASE_URL = "https://uugames-cyber.github.io/v/"

# Gameplay windows (seconds) whose only overlay is the standard top banner
# (x 20-1059, y 378-641). Same timing in every language version.
LIBRARY = {
    "day_pigeon":     ("A_pov", 0.10, 4.95, "Daytime city, player pigeon dodging the robo eye, SPLAT hits"),
    "boss_storm":     ("A_pov", 5.05, 9.85, "Night, Level 50 boss 'Storm Machine', lasers, DIZZY rivals"),
    "endless_combo":  ("A_pov", 10.25, 12.15, "Night endless mode, ZAP!/COMBO! popups"),
    "slowmo_day":     ("D_satisfying", 0.05, 4.95, "Daytime slow-motion hits, SLOW-MO text at bottom"),
    "storm_night":    ("D_satisfying", 5.10, 9.70, "Night storm, lightning, crosshair aiming at rivals"),
    "robo_eye_night": ("D_satisfying", 9.80, 14.10, "Night, robo eye laser blast, +30 points"),
    "fly_night":      ("G_birds", 5.65, 8.15, "Night flight with a special bird, robo eye"),
    "fly_day":        ("G_birds", 8.27, 10.65, "Daytime flight, hitting pedestrians"),
    "quests_day":     ("H_rewards", 5.47, 7.75, "Daytime gameplay (daily quests)"),
    "streak_night":   ("H_rewards", 7.85, 9.95, "Night gameplay, robo eye (login streak)"),
}
END_CARD = ("A_pov", 12.20, 15.0)

PURPLE = (42, 30, 82, 255)
GOLD = (245, 197, 24, 255)
YELLOW = (255, 214, 10, 255)
WHITE = (255, 255, 255, 255)
OUTLINE = (24, 14, 50, 255)


def font(lang, size):
    if lang == "ar":
        f = ImageFont.truetype(os.path.join(FONTS, "Cairo.ttf"), size, layout_engine=ImageFont.Layout.RAQM)
        try:
            f.set_variation_by_axes([1000, 0])
        except Exception:
            pass
        return f
    if lang in ("ru", "tr"):  # Lilita One has no İ/Ş/Ğ
        f = ImageFont.truetype(os.path.join(FONTS, "Rubik.ttf"), size)
        try:
            f.set_variation_by_axes([900])
        except Exception:
            pass
        return f
    return ImageFont.truetype(os.path.join(FONTS, "LilitaOne-Regular.ttf"), size)


def up(text, lang):
    if lang == "ar":
        return text
    if lang == "tr":
        text = text.replace("i", "İ").replace("ı", "I")
    return text.upper()


def wrap(draw, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(draw, text, lang, size, maxw, maxlines):
    while size > 30:
        f = font(lang, size)
        lines = wrap(draw, text, f, maxw)
        if len(lines) <= maxlines and all(draw.textlength(l, font=f) <= maxw for l in lines):
            return f, lines
        size -= 4
    f = font(lang, size)
    return f, wrap(draw, text, f, maxw)


def banner_png(path, lang, top, main, hook):
    """Card that fully covers the old banner (x 12-1068, y 370-650)."""
    W = 1056
    H = 400 if hook else 280
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=26, fill=GOLD)
    d.rounded_rectangle([7, 7, W - 8, H - 8], radius=22, fill=PURPLE)
    maxw = W - 80
    gap = 6
    msize = 128 if hook else 106
    while True:
        blocks = []
        if top:
            ft, lt = fit(d, up(top, lang), lang, 66 if hook else 54, maxw, 1)
            blocks.append((ft, lt, WHITE, 3))
        fm, lm = fit(d, up(main, lang), lang, msize, maxw, 2)
        blocks.append((fm, lm, YELLOW, 6))
        # line step: font metrics (compressed), but never smaller than the real ink
        # height, so 2-line mains + top line stay inside the card (Cairo/ar is tall)
        steps = []
        for f, lines, _, sw in blocks:
            asc, desc = f.getmetrics()
            step = (asc + desc) * (0.92 if lang != "ar" else 0.8)
            for l in lines:
                bb = d.textbbox((0, 0), l, font=f, anchor="mm", stroke_width=sw)
                step = max(step, (bb[3] - bb[1]) + 4)
            steps.append(step)
        total = sum(s * len(b[1]) for s, b in zip(steps, blocks)) + gap * (len(blocks) - 1)
        if total <= H - 30 or msize <= 40:
            break
        msize -= 6
    y = (H - total) / 2
    for (f, lines, col, sw), lh in zip(blocks, steps):
        for l in lines:
            bb = d.textbbox((0, 0), l, font=f, anchor="mm", stroke_width=sw)
            cy = y + lh / 2 - (bb[1] + bb[3]) / 2  # centre the ink, not the em box
            d.text((W / 2, cy), l, font=f, fill=col, anchor="mm",
                   stroke_width=sw, stroke_fill=OUTLINE)
            y += lh
        y += gap
    im.save(path)
    return W, H


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit("ffmpeg failed: " + " ".join(cmd[:6]))


def render_segment(out, src, start, dur, png, hook, pop=True):
    # Card centre: hook card sits slightly lower so it fully hides the old banner.
    cy = 545 if hook else 510
    zoom = "1+0.10*max(0\\,1-t/0.35)" if hook else "1+0.04*max(0\\,1-t/0.25)"
    popx = "1+0.18*max(0\\,1-t/0.14)" if pop else "1"
    fc = (
        f"[0:v]scale=w='1080*({zoom})':h='1920*({zoom})':eval=frame,crop=1080:1920,setsar=1[bg];"
        f"[1:v]format=rgba,scale=w='iw*({popx})':h='ih*({popx})':eval=frame[card];"
        f"[bg][card]overlay=x='(W-w)/2':y='{cy}-h/2':eval=frame:shortest=1,format=yuv420p[v];"
        f"[0:a]afade=t=in:d=0.03,afade=t=out:st={max(0, dur - 0.05):.3f}:d=0.05,aresample=44100[a]"
    )
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", src,
         "-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}", "-i", png,
         "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-r", "30",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "128k",
         "-ac", "2", out])


def render_endcard(out, src):
    s, e = END_CARD[1], END_CARD[2]
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", src,
         "-vf", "setsar=1,format=yuv420p", "-af", "afade=t=in:d=0.03,aresample=44100", "-r", "30",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-ac", "2", out])


def build(concept, lang, tmp):
    segs = concept["segments"]
    banners = concept["texts"][lang]["banners"]
    assert len(banners) == len(segs), f"{concept['id']}/{lang}: banners != segments"
    parts = []
    for i, (sg, bn) in enumerate(zip(segs, banners)):
        name, ws, we, _ = LIBRARY[sg["clip"]]
        start = ws + float(sg.get("from", 0))
        dur = float(sg["dur"])
        if start + dur > we + 1e-6:
            raise SystemExit(f"{concept['id']}: segment {i} exceeds clip window {sg['clip']} ({ws}-{we})")
        src = os.path.join(VDIR, f"{name}_{lang}.mp4")
        png = os.path.join(tmp, f"b{i}.png")
        banner_png(png, lang, bn.get("top"), bn["main"], hook=(i == 0))
        out = os.path.join(tmp, f"p{i}.mp4")
        render_segment(out, src, start, dur, png, hook=(i == 0))
        parts.append(out)
    end = os.path.join(tmp, "end.mp4")
    render_endcard(end, os.path.join(VDIR, f"{END_CARD[0]}_{lang}.mp4"))
    parts.append(end)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{p}'\n" for p in parts)
    final = os.path.join(VDIR, f"{concept['id']}_{lang}.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", final])
    return final


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--only")
    ap.add_argument("--langs", default=",".join(LANGS))
    ap.add_argument("--no-queue", action="store_true", help="render only, do not touch queue.json")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    langs = a.langs.split(",")
    qpath = os.path.join(ROOT, "queue.json")
    queue = json.load(open(qpath))
    have = {q["video"] for q in queue}
    made = []
    for c in spec["concepts"]:
        if a.only and c["id"] != a.only:
            continue
        for lang in langs:
            if lang not in c["texts"]:
                print(f"skip {c['id']}_{lang}: no texts in spec", flush=True)
                continue
            with tempfile.TemporaryDirectory() as tmp:
                path = build(c, lang, tmp)
            t = c["texts"][lang]
            item = {"video": BASE_URL + os.path.basename(path), "lang": lang, "hour_istanbul": HOURS[lang],
                    "instagram": t["instagram"], "tiktok": t["tiktok"]}
            made.append(item)
            print("rendered", os.path.basename(path), flush=True)
    if not a.no_queue:
        added = [m for m in made if m["video"] not in have]
        queue.extend(added)
        with open(qpath, "w") as fh:
            json.dump(queue, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print(f"queue.json: +{len(added)} items (total {len(queue)})")


if __name__ == "__main__":
    main()
