"""Montage — Évolution express ép. 3 : du singe des neiges au yéti (style vidéo de référence : étiquettes + flèches).
Usage : WORK=... python build.py  → export/evolution-ep03.mp4 (1:10)
"""
import json, os, re, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.io import wavfile
from scipy.signal import butter, lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
DATA = os.path.join(HERE, "data")
VID = os.path.join(EP, "videos")
WORK = os.environ.get("WORK", "/tmp/evo3_work")
OUT = os.path.join(EP, "export", "evolution-ep03.mp4")
os.makedirs(WORK, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
W, H, FPS = 1080, 1920, 30
FONTS = os.path.join(os.path.dirname(os.path.dirname(EP)), "assets", "fonts")
FR = os.path.join(FONTS, "fredoka-latin-700-normal.woff")
SR = 44100
VOICE = "voix_finale.wav"

words = json.load(open(os.path.join(DATA, "words.json")))
lines = [re.findall(r"[a-z']+", l.lower()) for l in open(os.path.join(DATA, "script.txt")).read().strip().split("\n")]
idx = []; i = 0
for l in lines: idx.append(i); i += len(l)
def L(n): return words[idx[n - 1]][1]
def wt(n, k): return words[idx[n - 1] + k][1]
TOTAL = 70.0

# (fichier, début, src_in, src_out) ; si la durée dépasse, la dernière image est tenue
EDL = [
    ("01-sortie", 0.0, 0.0, 5.0),
    ("02-gel", wt(1, 15) - 0.2, 0.0, 5.0),
    ("03-fourrure", L(3), 0.0, 5.0),
    ("04-queue", 15.0, 0.8, 5.0),
    ("05-enfonce", L(6), 0.5, 5.0),
    ("06-grandit", L(7), 0.0, 5.0),
    ("07-tempete", L(8), 0.0, 5.0),
    ("08-blanc", L(9), 0.5, 4.8),
    ("09a-pieds-enfoncent", L(10), 2.0, 5.0),
    ("09b-pieds-raquettes", wt(11, 2), 0.6, 5.0),
    ("11-glacier-nuit", L(12), 0.0, 5.0),
    ("12-1951-empreinte", L(14), 0.0, 5.0),
    ("13-chercheurs", L(15), 0.0, 5.0),
    ("14-final", L(16), 0.0, 5.0),
]
MAXSLOW = 0.62  # on ne ralentit pas sous ce facteur : au-delà, on tient la dernière image

def build_video():
    segs = []
    for k, (f, t0, a, b) in enumerate(EDL):
        t1 = EDL[k + 1][1] if k + 1 < len(EDL) else TOTAL
        dur = t1 - t0; sp = max((b - a) / dur, MAXSLOW)
        out = os.path.join(WORK, f"seg{k:02d}.mp4")
        vf = (f"trim={a}:{b},setpts=(PTS-STARTPTS)/{sp:.5f},fps={FPS},"
              f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},unsharp=5:5:0.6,"
              f"tpad=stop_mode=clone:stop_duration=6,trim=0:{dur:.4f},setpts=PTS-STARTPTS,eq=contrast=1.03:saturation=1.05")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(VID, f + ".mp4"), "-vf", vf, "-an",
                        "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-pix_fmt", "yuv420p", out], check=True)
        segs.append(out); print(f"seg{k:02d} {f} {t0:.2f}-{t1:.2f} ({dur:.2f}s) vitesse x{sp:.2f}")
    lst = os.path.join(WORK, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    os.path.join(WORK, "base.mp4")], check=True)

# ---------- habillage (style référence) ----------
def font(s): return ImageFont.truetype(FR, s)
WHITE, BLACK = (255, 255, 255, 255), (0, 0, 0, 255)

def outlined(d, xy, txt, f, sw, anchor="mm"):
    x, y = xy
    d.text((x + 3, y + 5), txt, font=f, fill=(0, 0, 0, 110), anchor=anchor, stroke_width=sw, stroke_fill=(0, 0, 0, 110))
    d.text(xy, txt, font=f, fill=WHITE, anchor=anchor, stroke_width=sw, stroke_fill=BLACK)

def label(txt, lx, ly, tx, ty, size=54):
    """Étiquette blanche contour noir + fine flèche vers (tx,ty). Renvoie une image plein cadre."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = font(size)
    outlined(d, (lx, ly), txt, f, 6)
    up = ty < ly
    sx, sy = lx, ly + (-1 if up else 1) * size * 0.62
    ang = math.atan2(ty - sy, tx - sx)
    ex, ey = tx, ty
    bx, by = ex - math.cos(ang) * 22, ey - math.sin(ang) * 22
    head = [(ex, ey), (ex - math.cos(ang - 0.42) * 30, ey - math.sin(ang - 0.42) * 30),
            (ex - math.cos(ang + 0.42) * 30, ey - math.sin(ang + 0.42) * 30)]
    d.line([(sx, sy), (bx, by)], fill=BLACK, width=10)
    d.polygon(head, outline=BLACK, fill=BLACK, width=4)
    d.line([(sx, sy), (bx, by)], fill=WHITE, width=4)
    cx = sum(p[0] for p in head) / 3; cy = sum(p[1] for p in head) / 3
    d.polygon([(cx + (p[0] - cx) * 0.6, cy + (p[1] - cy) * 0.6) for p in head], fill=WHITE)
    return im

def thermo(val):
    im = Image.new("RGBA", (420, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x, y = 70, 20
    for col, g in [(BLACK, 5), (WHITE, 0)]:
        d.rounded_rectangle((x - 22 - g, y - g, x + 22 + g, y + 300 + g), 22 + g, fill=col)
        d.ellipse((x - 48 - g, y + 260 - g, x + 48 + g, y + 356 + g), fill=col)
    d.rectangle((x - 10, y + 200, x + 10, y + 290), fill=(40, 130, 240, 255))
    d.ellipse((x - 38, y + 270, x + 38, y + 346), fill=(40, 130, 240, 255))
    for k in range(7): d.line([(x - 8, y + 30 + k * 26), (x + 10, y + 30 + k * 26)], fill=BLACK, width=4)
    outlined(d, (x + 64, y + 240), val, font(84), 7, anchor="lm")
    return im

def year_box(txt):
    f = font(70); tw = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f))
    im = Image.new("RGBA", (tw + 120, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 14, tw + 106, 136), 26, fill=(15, 15, 15, 240), outline=WHITE, width=6)
    d.text((60 + tw / 2, 75), txt, font=f, fill=WHITE, anchor="mm")
    return im

CAP_Y = int(H * 0.743)
def caption(word):
    f = font(74); w = word.upper()
    tw = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(w, font=f))
    im = Image.new("RGBA", (tw + 60, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    outlined(d, (30 + tw / 2, 80), w, f, 6)
    return im

DISPLAY = {"nineteen": "1951", "fifty": "1951", "one": "1951", "forty": "40", "it'd": "IT'D", "you've": "YOU'VE",
           "it's": "IT'S", "built": "BUILT-IN", "in": "IN"}

# étiquettes : (t0, t1, texte, lx, ly, tx, ty) — coordonnées sur l'image 1080x1920
LABELS = [
    (0.4, 3.6, "HOT SPRING", 420, 700, 170, 1180),
    (wt(1, 16), L(3) - 0.05, "FROZEN STIFF", 760, 640, 570, 1000),
    (wt(3, 3), wt(4, 1) - 0.05, "LONG FUR", 760, 560, 600, 960),
    (wt(4, 1), wt(4, 10), "SNOW", 300, 450, 560, 740),
    (wt(4, 14), L(5) - 0.05, "FROZEN TAIL", 820, 620, 560, 980),
    (wt(5, 3), L(6) - 0.05, "NO TAIL", 840, 560, 590, 850),
    (wt(6, 6), wt(6, 13) - 0.05, "CHEST DEEP", 300, 640, 460, 1170),
    (wt(6, 13), L(7) - 0.05, "STUCK", 250, 640, 400, 1090),
    (wt(7, 4), wt(7, 10), "TALLER THAN A MAN", 540, 380, 520, 600),
    (wt(8, 9), L(9) - 0.05, "BROWN", 820, 620, 560, 980),
    (wt(9, 4), L(10) - 0.05, "WHITE", 820, 560, 480, 900),
    (wt(10, 1), L(11) - 0.05, "SINKING", 720, 980, 430, 1170),
    (wt(11, 3), L(12) - 0.05, "WIDE FEET", 540, 880, 300, 1160),
    (wt(13, 9), L(14) - 0.05, "ALONE", 780, 230, 590, 420),
    (wt(14, 13), L(15) - 0.05, "OVER 1 FT", 300, 1180, 560, 1010),
    (L(15), wt(15, 10), "SEARCHERS", 330, 620, 330, 880),
    (wt(15, 10), L(16) - 0.05, "YETI", 700, 420, 860, 650),
]
def events():
    E = []
    for (t0, t1, txt, lx, ly, tx, ty) in LABELS:
        E.append((t0, t1, label(txt, lx, ly, tx, ty), W // 2, H // 2, "lab"))
    E.append((L(2), L(3) - 0.05, thermo("-40°"), 230, 760, "thermo"))
    E.append((wt(14, 1), L(15) - 0.05, year_box("1951"), W // 2, 330, "year"))
    return E

def scale_pop(t, t0, t1):
    a, b = t - t0, t1 - t
    if a < 0.07: s = 0.6 + 0.5 * a / 0.07
    elif a < 0.15: s = 1.1 - 0.1 * (a - 0.07) / 0.08
    else: s = 1.0
    alpha = min(1.0, b / 0.1) if b < 0.1 else 1.0
    return s, alpha

def render_overlay():
    E = events(); cache = {}
    caps = [(w_[1], words[k + 1][1] if k + 1 < len(words) else w_[2] + 0.5, w_[0]) for k, w_ in enumerate(words)]
    out = os.path.join(WORK, "final_noaudio.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(WORK, "base.mp4"),
                          "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-filter_complex", f"[0:v][1:v]overlay=0:0:format=auto,fade=t=out:st={TOTAL-0.35:.2f}:d=0.35,format=yuv420p[v]",
                          "-map", "[v]", "-c:v", "libx264", "-crf", "18", "-preset", "medium", out], stdin=subprocess.PIPE)
    N = int(round(TOTAL * FPS)); last = None
    for fr in range(N):
        t = fr / FPS
        can = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for (t0, t1, im, cx, cy, kind) in E:
            if t0 <= t < t1:
                a = t - t0; al = min(1.0, a / 0.12, (t1 - t) / 0.12)
                if kind == "lab":
                    sim = im
                else:
                    s, _ = scale_pop(t, t0, t1); key = (id(im), round(s, 3))
                    if key not in cache: cache[key] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
                    sim = cache[key]
                if al < 1: sim = sim.copy(); sim.putalpha(sim.getchannel("A").point(lambda v: int(v * al)))
                can.alpha_composite(sim, (int(cx - sim.width / 2), int(cy - sim.height / 2)))
        for (t0, t1, wd) in caps:
            if t0 <= t < min(t1, t0 + 0.9):
                txt = DISPLAY.get(wd, wd); key = ("cap", txt)
                if key not in cache: cache[key] = caption(txt)
                c = cache[key]; s = 0.85 + 0.15 * min(1, (t - t0) / 0.06)
                if s < 1: c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
                can.alpha_composite(c, (W // 2 - c.width // 2, CAP_Y - c.height // 2))
                break
        p.stdin.write(can.tobytes())
    p.stdin.close(); p.wait()
    return out

# ---------- son ----------
def lp(x, f): b, a = butter(2, f / (SR / 2)); return lfilter(b, a, x)
def hp(x, f): b, a = butter(2, f / (SR / 2), "high"); return lfilter(b, a, x)
def bp(x, f1, f2): b, a = butter(2, [f1 / (SR / 2), f2 / (SR / 2)], "band"); return lfilter(b, a, x)
rng = np.random.default_rng(7)
def env(n, att, rel):
    e = np.ones(n); a = int(att * SR); r = int(rel * SR)
    if a: e[:a] = np.linspace(0, 1, a)
    if r: e[-r:] *= np.linspace(1, 0, r)
    return e

def sfx_pop():
    n = int(0.09 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 25) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 40) * 0.5
def sfx_ding():
    n = int(0.6 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318 * t) * 0.5 + np.sin(2 * np.pi * 1976 * t) * 0.3) * np.exp(-t * 7) * 0.35
def sfx_alert():
    n = int(0.3 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for k in range(2):
        s = int(k * 0.14 * SR); m = int(0.11 * SR)
        x[s:s + m] += np.sign(np.sin(2 * np.pi * 440 * t[:m])) * env(m, 0.005, 0.03) * 0.12
    return lp(x, 2500)
def sfx_whoosh(d=0.45):
    n = int(d * SR); x = rng.standard_normal(n)
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    return bp(x, 400, 3000) * e * 0.35
def sfx_boing():
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 180 + 260 * t / 0.5 + 40 * np.sin(2 * np.pi * 14 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5) * 0.4
def sfx_crackle(d=1.2):
    n = int(d * SR); x = np.zeros(n)
    for _ in range(int(d * 60)):
        p = rng.integers(0, n - 400); x[p:p + 300] += rng.standard_normal(300) * np.exp(-np.arange(300) / 40) * rng.uniform(0.2, 0.6)
    return hp(x, 2500) * 0.5
def sfx_sparkle(d=1.0):
    n = int(d * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for k in range(10):
        s = int(k * d / 10 * SR); m = int(0.25 * SR); m = min(m, n - s)
        fr = 1500 + 180 * k
        x[s:s + m] += np.sin(2 * np.pi * fr * t[:m]) * np.exp(-t[:m] * 18) * 0.12
    return x
def sfx_thud():
    n = int(0.35 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 70 * t) * np.exp(-t * 12) + lp(rng.standard_normal(n), 400) * np.exp(-t * 20) * 0.5) * 0.6

def build_audio():
    sr, v = wavfile.read(os.path.join(DATA, VOICE)); v = v.astype(np.float32) / 32768
    if v.ndim > 1: v = v.mean(1)
    N = int(TOTAL * SR) + SR; mix = np.zeros(N); voice = np.zeros(N); voice[:min(len(v), N)] = v[:N]
    def add(x, t, g=1.0):
        s = int(t * SR); e = min(N, s + len(x)); mix[s:e] += x[:e - s] * g
    # vent de montagne, plus fort dans la tempête, plus calme la nuit
    wind = lp(rng.standard_normal(N), 650); wind = wind / np.abs(wind).max()
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * np.arange(N) / SR * 0.17) ** 2
    lvl = np.full(N, 0.08)
    for t0, t1, g in [(L(2), L(3), 0.16), (L(8), L(10), 0.22), (L(12), TOTAL, 0.06)]:
        lvl[int(t0 * SR):int(t1 * SR)] = g
    lvl = np.convolve(lvl, np.ones(SR // 2) / (SR // 2), "same")
    mix += wind * mod * lvl
    # nappe d'ambiance douce et grave (comme le fond musical discret de la référence)
    t = np.arange(N) / SR; pad = np.zeros(N)
    for f0, g in [(55, 1.0), (110, 0.8), (164.8, 0.5), (220, 0.35), (261.6, 0.25)]:
        pad += g * np.sin(2 * np.pi * f0 * t + 0.3 * np.sin(2 * np.pi * 0.07 * t))
    pad = lp(pad, 600) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.05 * t))
    pad *= np.clip(t / 2.0, 0, 1); mix += pad / np.abs(pad).max() * 0.07
    for k in range(1, len(EDL)): add(sfx_whoosh(0.35), EDL[k][1] - 0.15, 0.45)   # whoosh à chaque changement de plan
    for (t0, t1, im, cx, cy, kind) in events():
        add(sfx_pop(), t0, 0.6)
        if kind == "year": add(sfx_ding(), t0, 0.8)
    add(sfx_whoosh(0.5), 0.0, 0.8)
    add(sfx_crackle(2.0), wt(1, 16), 1.0)               # gel
    add(sfx_sparkle(1.4), L(3) + 0.4, 0.7)              # fourrure
    add(sfx_crackle(1.0), wt(4, 14), 0.7)               # queue gelée
    add(sfx_sparkle(1.2), L(5) + 0.2, 0.6)              # la queue disparaît
    add(sfx_thud(), wt(6, 6), 0.7); add(sfx_whoosh(0.4), wt(6, 13), 0.6)  # s'enfonce
    add(sfx_boing(), L(7) + 0.3, 0.5); add(sfx_sparkle(1.5), L(7) + 0.5, 0.7)  # grandit
    for k in (2, 6): add(sfx_thud(), wt(8, k), 0.6)     # pas lourds
    add(sfx_sparkle(1.5), L(9) + 0.3, 0.8)              # devient blanc
    add(sfx_thud(), wt(10, 2), 0.7); add(sfx_thud(), wt(10, 4), 0.7)    # s'enfonce
    add(sfx_sparkle(1.2), wt(11, 3), 0.7)               # pieds-raquettes
    add(sfx_whoosh(0.8), L(12), 0.5)
    add(sfx_ding(), L(16), 1.0); add(sfx_sparkle(1.5), L(17), 0.7)
    venv_ = np.convolve(np.abs(voice), np.ones(2205) / 2205, "same")
    duck = 1 - 0.35 * np.clip(venv_ / 0.05, 0, 1)
    out = voice * 1.0 + mix * duck
    out[int((TOTAL - 0.35) * SR):] *= np.linspace(1, 0, len(out) - int((TOTAL - 0.35) * SR))
    out = out[:int(TOTAL * SR)]
    out = out / max(1e-6, np.abs(out).max()) * 0.9
    raw = os.path.join(WORK, "mix.wav"); wavfile.write(raw, SR, (out * 32767).astype(np.int16))
    norm = os.path.join(WORK, "mix_norm.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                    "acompressor=threshold=-20dB:ratio=3:attack=8:release=200:makeup=2,alimiter=limit=0.89,loudnorm=I=-14:TP=-1.0:LRA=7",
                    "-ar", str(SR), norm], check=True)
    return norm

if __name__ == "__main__":
    if not os.environ.get("REUSE"): build_video()
    if os.environ.get("ONLYBASE"): raise SystemExit
    vid = render_overlay()
    aud = build_audio()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", aud, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], check=True)
    print("OK", OUT, TOTAL)
