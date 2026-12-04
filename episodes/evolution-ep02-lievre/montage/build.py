"""Montage — Évolution express ép. 2 : du lapin au lièvre de Californie (Mojave).
Usage : python build.py  (venv avec numpy/scipy/PIL) → export/evolution-ep02.mp4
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
WORK = os.path.join(os.environ.get("WORK", "/tmp/evo_work"))
OUT = os.path.join(EP, "export", "evolution-ep02.mp4")
os.makedirs(WORK, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
W, H, FPS = 1080, 1920, 30
FB = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
SR = 44100

# ---------- mots ----------
words = json.load(open(os.path.join(DATA, "words.json")))
lines = [re.findall(r"[a-z']+", l.lower()) for l in open(os.path.join(DATA, "script.txt")).read().strip().split("\n")]
idx = []; i = 0
for l in lines: idx.append(i); i += len(l)
def L(n): return words[idx[n - 1]][1]
def wt(n, k): return words[idx[n - 1] + k][1]
TOTAL = 60.0  # 1:00 pile (le gros plan final tient plus longtemps)

# ---------- EDL : (fichier, début ligne, src_in, src_out) ----------
EDL = [
    ("01-arrivee", 0.0, 1.85, 5.04),
    ("02-chaleur", 3.6, 0.0, 3.8),
    ("03-oreilles", L(3), 0.5, 5.04),
    ("04-climatisation", wt(3, 12), 0.3, 5.04),
    ("05-trop-visible", 17.6, 0.0, 2.3),
    ("06-pelage", L(5), 0.8, 5.04),
    ("07-coyote", L(6), 0.0, 5.0),
    ("08-pattes", L(7), 1.8, 5.04),
    ("09-course", wt(7, 8), 0.2, 5.04),
    ("10-cactus", 37.0, 0.0, 5.04),
    ("11-abri", L(10), 0.0, 5.04),
    ("12-saut", 49.0, 0.2, 5.04),
    ("13-final", L(13), 0.0, 5.04),
]

def src(f):
    """Vidéo Kling si elle existe, sinon plan fixe animé (léger zoom + tremblement) depuis plans/."""
    p = os.path.join(VID, f + ".mp4")
    if os.path.exists(p): return p
    png = [x for x in os.listdir(os.path.join(EP, "plans")) if x.startswith(f[:2])][0]
    out = os.path.join(WORK, f + "_fixe.mp4")
    n = int(5.04 * 24)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", os.path.join(EP, "plans", png), "-vf",
                    f"scale=1440:2560,zoompan=z='1+0.12*on/{n}':x='iw/2-(iw/zoom/2)+4*sin(on*1.3)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps=24",
                    "-frames:v", str(n), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True)
    print("  (plan fixe animé pour", f, ")")
    return out

def build_video():
    segs = []
    for k, (f, t0, a, b) in enumerate(EDL):
        t1 = EDL[k + 1][1] if k + 1 < len(EDL) else TOTAL
        dur = t1 - t0; sp = (b - a) / dur  # >1 accélère, <1 ralentit
        out = os.path.join(WORK, f"seg{k:02d}.mp4")
        vf = (f"trim={a}:{b},setpts=(PTS-STARTPTS)/{sp:.5f},fps={FPS},"
              f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},"
              f"tpad=stop_mode=clone:stop_duration=1,trim=0:{dur:.4f},setpts=PTS-STARTPTS,"
              f"eq=contrast=1.04:saturation=1.08")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src(f), "-vf", vf, "-an",
                        "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-pix_fmt", "yuv420p", out], check=True)
        segs.append(out); print(f"seg{k:02d} {f} {dur:.2f}s vitesse x{sp:.2f}")
    lst = os.path.join(WORK, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    os.path.join(WORK, "base.mp4")], check=True)

# ---------- habillage ----------
def font(s): return ImageFont.truetype(FB, s)
YELLOW, GREEN = (255, 204, 0, 255), (52, 199, 89, 255)

def icon(kind, r=34):
    im = Image.new("RGBA", (r * 2, r * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == "warn":
        d.polygon([(r, 4), (2 * r - 3, 2 * r - 6), (3, 2 * r - 6)], fill=YELLOW)
        d.rounded_rectangle((r - 4, r - 12, r + 4, r + 12), 3, fill=(0, 0, 0, 255))
        d.ellipse((r - 5, r + 17, r + 5, r + 27), fill=(0, 0, 0, 255))
    else:
        d.ellipse((2, 2, 2 * r - 2, 2 * r - 2), fill=GREEN)
        d.line([(r - 15, r + 1), (r - 4, r + 12), (r + 16, r - 12)], fill=(255, 255, 255, 255), width=8, joint="curve")
    return im

def badge(text, kind):
    f = font(46); tw = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(text, font=f))
    w, h = tw + 150, 100
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 26, 20 + w, 26 + h), 50, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im); col = YELLOW if kind == "warn" else GREEN
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), 50, fill=(14, 14, 14, 240), outline=col, width=6)
    im.alpha_composite(icon(kind), (52, 20 + h // 2 - 34))
    d.text((132, 20 + h // 2), text, font=f, fill=(255, 255, 255, 255), anchor="lm")
    return im

def place_card(title, sub):
    f1, f2 = font(78), font(38)
    tw = max(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(title, font=f1), 300)
    w, h = int(tw) + 90, 170
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), 26, fill=(10, 10, 10, 235), outline=(255, 255, 255, 230), width=4)
    d.text((20 + w / 2, 82), title, font=f1, fill=(255, 255, 255, 255), anchor="mm")
    d.text((20 + w / 2, 152), sub, font=f2, fill=(205, 205, 205, 255), anchor="mm")
    return im

def qmark():
    im = Image.new("RGBA", (200, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for dx, dy in [(-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, 4), (4, -4), (-4, 4)]:
        d.text((100 + dx, 120 + dy), "?", font=font(200), fill=(255, 255, 255, 255), anchor="mm")
    d.text((100, 120), "?", font=font(200), fill=(20, 20, 20, 255), anchor="mm")
    return im

def big_number(text, col=(255, 255, 255, 255)):
    f = font(150); tw = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(text, font=f))
    im = Image.new("RGBA", (tw + 60, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((30 + tw / 2, 110), text, font=f, fill=col, anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0, 255))
    return im

CAP_Y = int(H * 0.78)
def caption(word):
    f = font(84); w = word.upper()
    tw = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(w, font=f))
    im = Image.new("RGBA", (tw + 60, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((30 + tw / 2 + 4, 79), w, font=f, fill=(0, 0, 0, 150), anchor="mm", stroke_width=9, stroke_fill=(0, 0, 0, 150))
    d.text((30 + tw / 2, 75), w, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0, 255))
    return im

DISPLAY = {"seven": "7", "forty": "40", "fifty": "50", "you've": "YOU'VE",
           "it'd": "IT'D", "can't": "CAN'T", "there's": "THERE'S", "it's": "IT'S", "zigzagging": "ZIGZAG!"}

# événements graphiques : (t_début, t_fin, image, centre_x, centre_y, apparition, type de son)
def events():
    E = []
    B = lambda t0, t1, txt, kind: E.append((t0, t1, badge(txt, kind), W // 2, 300, "pop", kind))
    N = lambda t0, t1, txt, col=(255, 255, 255, 255): E.append((t0, t1, big_number(txt, col), W // 2, 640, "pop", "num"))
    E.append((0.6, 2.3, qmark(), 640, 760, "pop", "q"))
    E.append((wt(1, 8), wt(1, 11) - 0.05, place_card("MOJAVE DESERT", "CALIFORNIA, USA"), W // 2, 330, "pop", "card"))
    B(wt(1, 11), L(2) - 0.05, "OVERHEATING", "warn")
    N(wt(2, 5), L(3) - 0.05, "150°F", (255, 140, 40, 255))
    N(wt(3, 5), wt(3, 8), "7 IN")
    B(wt(3, 20), L(4) - 0.05, "AIR CONDITIONING", "ok")
    B(wt(4, 12), L(5) - 0.05, "TOO VISIBLE", "warn")
    B(wt(5, 7), L(6) - 0.05, "CAMOUFLAGE", "ok")
    B(wt(6, 2), wt(6, 9) - 0.05, "COYOTE", "warn")
    B(wt(6, 13), L(7) - 0.05, "TOO SLOW", "warn")
    N(wt(7, 11), wt(7, 15), "40 MPH")
    B(wt(7, 15), L(8) - 0.05, "ZIGZAG ESCAPE", "ok")
    B(wt(8, 2), L(9) - 0.05, "NO WATER", "warn")
    B(wt(9, 4), L(10) - 0.05, "CACTUS JUICE", "ok")
    B(wt(10, 3), L(11) - 0.05, "DEADLY SUN", "warn")
    B(wt(11, 8), L(12) - 0.05, "SHADE BED", "ok")
    B(wt(12, 10), L(13) - 0.05, "ESCAPED", "ok")
    return E

def scale_pop(t, t0, t1):
    a, b = t - t0, t1 - t
    if a < 0.07: s = 0.55 + (1.1 - 0.55) * a / 0.07
    elif a < 0.15: s = 1.1 - 0.1 * (a - 0.07) / 0.08
    else: s = 1.0
    alpha = min(1.0, b / 0.08) if b < 0.08 else 1.0
    return s, alpha

def render_overlay():
    E = events(); cache = {}
    caps = [(w_[1], words[k + 1][1] if k + 1 < len(words) else w_[2] + 0.4, w_[0]) for k, w_ in enumerate(words)]
    out = os.path.join(WORK, "final_noaudio.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(WORK, "base.mp4"),
                          "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-filter_complex", f"[0:v][1:v]overlay=0:0:format=auto,fade=t=out:st={TOTAL-0.3:.2f}:d=0.3,format=yuv420p[v]",
                          "-map", "[v]", "-c:v", "libx264", "-crf", "18", "-preset", "medium", out], stdin=subprocess.PIPE)
    N = int(round(TOTAL * FPS))
    for fr in range(N):
        t = fr / FPS
        can = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for (t0, t1, im, cx, cy, _, _k) in E:
            if t0 <= t < t1:
                s, al = scale_pop(t, t0, t1)
                key = (id(im), round(s, 3))
                if key not in cache:
                    cache[key] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
                sim = cache[key]
                if al < 1: sim = sim.copy(); sim.putalpha(sim.getchannel("A").point(lambda v: int(v * al)))
                can.alpha_composite(sim, (int(cx - sim.width / 2), int(cy - sim.height / 2)))
        for (t0, t1, wd) in caps:
            if t0 <= t < min(t1, t0 + 0.9):
                txt = DISPLAY.get(wd, wd)
                key = ("cap", txt)
                if key not in cache: cache[key] = caption(txt)
                c = cache[key]; a = t - t0; s = 0.85 + 0.15 * min(1, a / 0.06)
                if s < 1:
                    c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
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
    sr, v = wavfile.read(os.path.join(DATA, "voix_serree.wav")); v = v.astype(np.float32) / 32768
    if v.ndim > 1: v = v.mean(1)
    N = int(TOTAL * SR) + SR; mix = np.zeros(N); voice = np.zeros(N); voice[:len(v)] = v
    def add(x, t, g=1.0):
        s = int(t * SR); e = min(N, s + len(x)); mix[s:e] += x[:e - s] * g
    # brise du désert (douce), un peu plus forte en plein soleil
    wind = lp(rng.standard_normal(N), 450); wind = wind / np.abs(wind).max()
    mod = 0.6 + 0.4 * np.sin(2 * np.pi * np.arange(N) / SR * 0.13) ** 2
    lvl = np.full(N, 0.06)
    for t0, t1, g in [(0, L(3), 0.09), (L(10), L(12), 0.10)]:
        lvl[int(t0 * SR):int(t1 * SR)] = g
    lvl = np.convolve(lvl, np.ones(SR // 2) / (SR // 2), "same")
    mix += wind * mod * lvl
    # bruitages
    add(sfx_whoosh(0.5), 0.0, 1.0); add(sfx_thud(), 0.75)
    for (t0, t1, im, cx, cy, _, kind) in events():
        if kind == "warn": add(sfx_alert(), t0, 0.8)
        elif kind == "ok": add(sfx_ding(), t0, 0.8)
        add(sfx_pop(), t0, 0.7)
    add(sfx_crackle(2.0), wt(1, 11), 0.9)                  # chaleur qui grésille
    add(sfx_sparkle(1.4), L(3) + 0.5, 0.8)                 # oreilles qui poussent
    add(sfx_whoosh(0.4), wt(3, 12), 0.6); add(sfx_whoosh(0.4), wt(3, 16), 0.6)  # sang chaud / froid
    add(sfx_sparkle(1.4), L(5) + 0.5, 0.8)                 # pelage sable
    add(sfx_sparkle(1.2), L(7) + 0.4, 0.8)                 # pattes arrière
    for k in (11, 15, 17): add(sfx_whoosh(0.35), wt(7, k), 1.0)  # zigzag
    add(sfx_crackle(0.8), L(9) + 0.7, 0.7)                 # croque le cactus
    add(sfx_whoosh(0.5), L(11) + 0.4, 0.6)                 # creuse
    add(sfx_boing(), wt(12, 10) - 0.1, 1.0); add(sfx_whoosh(0.7), wt(12, 10), 1.0)  # bond géant
    add(sfx_ding(), L(13), 1.0); add(sfx_sparkle(1.5), L(14), 0.7)
    # ducking léger sous la voix
    venv_ = np.convolve(np.abs(voice), np.ones(2205) / 2205, "same")
    duck = 1 - 0.35 * np.clip(venv_ / 0.05, 0, 1)
    out = voice * 1.0 + mix * duck
    out[int((TOTAL - 0.3) * SR):] *= np.linspace(1, 0, len(out) - int((TOTAL - 0.3) * SR))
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
    vid = render_overlay()
    aud = build_audio()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", aud, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], check=True)
    print("OK", OUT, TOTAL)
