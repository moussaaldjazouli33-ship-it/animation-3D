#!/usr/bin/env python3
"""Montage de l'épisode 1 « Night Flight ».

Usage : python build.py <voice.wav> <words.json> <workdir> <out.mp4>
words.json : alignement mot à mot de la voix ([mot, début, fin] en secondes, voix d'origine).
"""
import json, os, re, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
PLANS = os.path.join(EP, "plans")
FONT_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
W, H, FPS, SR = 1080, 1920, 30, 44100
TEMPO = 1.02  # léger accéléré de la voix pour tenir sous 1:05

VOICE, WORDS, WORK, OUT = sys.argv[1:5]
os.makedirs(WORK, exist_ok=True)

SCRIPT = [
    "Imagine you fall asleep on a night flight… just after takeoff.",
    "When you wake up… something feels wrong. The cabin is dark.",
    "No sound. No movement.",
    "Everyone wears a sleep mask. Even the little girl next to you.",
    'Your screen says: "Landing in forty-seven minutes."',
    "But outside… the plane is skimming the ocean.",
    'The speakers crackle: "Whatever happens… do not look out the windows."',
    "You start to panic.",
    "The lights come on. A flight attendant walks down the aisle.",
    "Flashlight. She checks every face.",
    "She stops… right next to you.",
    'She lifts your mask, and whispers: "You should never have woken up."',
    "The plane starts to shake.",
    "Oxygen masks drop. Passengers wake up screaming.",
    'An alarm. Then the pilot: "Mayday, mayday! We\'re losing control!"',
    "The little girl isn't scared.",
    'She takes your hand: "This isn\'t the first time this plane has crashed."',
    'Then, just before the clouds swallow the plane, she whispers: "And this time… you have to wake up."',
    "Two choices. Rip off your mask… or look out the window. What would you do?",
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)[:2000]); print(r.stderr[-3000:]); sys.exit(1)


def norm_words(s):
    s = s.lower().replace("…", " ").replace("forty-seven", "forty seven").replace("takeoff", "take off")
    return re.findall(r"[a-z']+", s)


# ---------------------------------------------------------------- timings
words = json.load(open(WORDS))
f = 1 / TEMPO
words = [[w, a * f, b * f] for w, a, b in words]
tokens, lines_t, i = [], [], 0  # tokens: (texte affiché, début, fin, fin de ligne?)
for li, line in enumerate(SCRIPT):
    toks = line.split()
    l0 = words[i][1]
    for k, tok in enumerate(toks):
        n = len(norm_words(tok))
        seg = words[i:i + n]; i += n
        tokens.append([tok.replace('"', ""), seg[0][1], seg[-1][2], k == len(toks) - 1, li])
    lines_t.append((l0, words[i - 1][2]))
assert i == len(words), (i, len(words))
END = lines_t[-1][1] + 0.65


def wt(line, word_idx=0):
    """début du mot word_idx (index de token) de la ligne line (1-based)"""
    return [t for t in tokens if t[4] == line - 1][word_idx][1]


def tok_range(line, first, last):
    tl = [t for t in tokens if t[4] == line - 1]
    return tl[first][1], tl[last][2]


# ---------------------------------------------------------------- plan de montage
# (fichier, début dans le clip, fin du segment en temps "voix d'origine", options)
L = lambda n: lines_t[n - 1][0] * TEMPO  # repère en temps voix d'origine
EDL = [
    ("plan01", 0.0, L(2) - 0.05, {}),
    ("plan02", 0.0, L(3) - 0.1, {}),
    ("plan03", 0.0, L(4) - 0.1, {}),
    ("plan04", 0.6, L(5) - 0.1, {}),
    ("plan05", 0.0, L(6) - 0.1, {"landing": True}),
    ("plan06", 0.0, L(7) - 0.1, {}),
    ("plan07", 0.3, L(8) - 0.1, {}),
    ("plan03", 2.0, L(9) - 0.1, {"zoom": 0.0025}),
    ("plan08", 1.6, 27.40, {}),
    ("plan09", 1.4, L(10) - 0.1, {"dark_bottom": True}),
    ("plan10", 0.8, L(11) - 0.1, {}),
    ("plan11", 1.3, L(12) - 0.1, {}),
    ("plan12", 0.9, L(13) - 0.1, {"flash_out": True}),
    ("plan13", 2.0, L(14) - 0.1, {"shake": 22, "flash_in": True}),
    ("plan14", 1.0, L(15) - 0.15, {"shake": 18, "fix14": True}),
    ("plan15", 0.0, L(16) - 0.15, {"shake": 14}),
    ("plan16", 1.0, L(17) - 0.1, {"shake": 5, "crop16": True}),
    ("plan17", 0.6, L(18) - 0.1, {}),
    ("plan06", 2.4, 56.55, {"fade_black": True}),
    ("plan18", 0.9, L(19) - 0.2, {"crop16": True}),
    ("plan19", 0.0, END * TEMPO, {"crop19": True}),
]

GRADE = "eq=contrast=1.06:saturation=0.92,colorbalance=bs=0.05:bm=0.025:bh=0.01,vignette=PI/5"

segs, t0 = [], 0.0
for n, (name, cin, tend, o) in enumerate(EDL):
    t1 = tend / TEMPO
    dur = t1 - t0
    src = os.path.join(PLANS, name + ".mp4")
    avail = 5.04 - cin
    speed = min(1.0, avail / dur)  # ralentit si le clip est trop court
    vf = []
    if speed < 1.0:
        vf.append(f"setpts=PTS/{speed:.4f}")
    if o.get("crop19"):
        vf.append("crop=540:960:170:200")
    if o.get("crop16"):
        vf.append("crop=iw*0.93:ih*0.93:(iw-ow)/2:0")
    vf += [f"fps={FPS}", f"scale={W}:{H}:flags=lanczos", "unsharp=5:5:0.6"]
    if o.get("zoom"):
        vf.append(f"zoompan=z='1+{o['zoom']}*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}")
    if o.get("shake"):
        a = o["shake"]
        vf += [f"scale={int(W*1.08)}:{int(H*1.08)}",
               f"crop={W}:{H}:x='{int(W*0.04)}+{a}*sin(t*41)+{a*0.6:.1f}*sin(t*23+1)':y='{int(H*0.04)}+{a}*sin(t*37+2)+{a*0.6:.1f}*sin(t*19)'"]
    if o.get("fix14"):
        vf += ["hue=s=0.5", "eq=brightness=-0.07:gamma=0.85", "colorbalance=bs=0.08:bm=0.04"]
    if o.get("dark_bottom"):
        vf.append("eq=brightness=-0.02,vignette=PI/3.5")
    vf.append(GRADE)
    if o.get("flash_out"):
        vf.append(f"fade=t=out:st={dur-0.35:.3f}:d=0.35:color=white")
    if o.get("flash_in"):
        vf.append("fade=t=in:st=0:d=0.2:color=white")
    if o.get("fade_black"):
        vf.append(f"fade=t=out:st={dur-0.7:.3f}:d=0.7")
    if n == 0:
        vf.append("fade=t=in:st=0:d=0.4")
    vf.append("noise=alls=5:allf=t")
    out = os.path.join(WORK, f"seg{n:02d}.mp4")
    if not (os.environ.get("REUSE") and os.path.exists(out)):
      run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cin:.3f}", "-i", src, "-t", f"{dur:.4f}", "-vf", ",".join(vf),
         "-an", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out])
    segs.append((name, t0, t1, out, o))
    t0 = t1
print("segments ok, durée", round(t0, 2))

with open(os.path.join(WORK, "concat.txt"), "w") as fh:
    for s in segs:
        fh.write(f"file '{s[3]}'\n")
base = os.path.join(WORK, "base.mp4")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(WORK, "concat.txt"),
     "-c", "copy", base])

# ---------------------------------------------------------------- sous-titres (ASS)
def chunks():
    out, cur = [], []
    for t in tokens:
        cur.append(t)
        txt = " ".join(c[0] for c in cur)
        if t[3] or re.search(r"[.,!?:…]$", t[0]) or len(cur) == 3 or (len(cur) >= 2 and len(txt) > 13):
            out.append(cur); cur = []
    if cur: out.append(cur)
    # pas de mot seul en fin de phrase : on lui donne le dernier mot du carton précédent
    for k in range(1, len(out)):
        if len(out[k]) == 1 and (out[k][0][3] or re.search(r"[.,!?:…]$", out[k][0][0])) and len(out[k - 1]) == 3 and out[k - 1][-1][4] == out[k][0][4] \
                and not re.search(r"[.,!?:…]$", out[k - 1][-1][0]):
            out[k].insert(0, out[k - 1].pop())
    return out

def ass_time(s):
    s = max(0, s); h = int(s // 3600); m = int(s % 3600 // 60)
    return f"{h}:{m:02d}:{s%60:05.2f}"

p05 = [s for s in segs if s[4].get("landing")][0]
ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Cap,Inter Display Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,0,4,5,60,60,0,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
ch = chunks()
for k, c in enumerate(ch):
    a = c[0][1] - 0.04
    b = ch[k + 1][0][1] - 0.04 if k + 1 < len(ch) else END
    b = min(b, c[-1][2] + 0.7) if k + 1 < len(ch) else END
    txt = " ".join(t[0] for t in c).upper()
    y = 1560 if p05[1] <= a < p05[2] else 1300
    ass.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{{\\pos(540,{y})\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}}{txt}")
open(os.path.join(WORK, "caps.ass"), "w").write("\n".join(ass) + "\n")

# ---------------------------------------------------------------- incrustations (PNG)
def font(p, s): return ImageFont.truetype(p, s)

# écran « LANDING IN 0:47 »
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
bx0, by0, bx1, by1 = 205, 1035, 885, 1215
d.rectangle([bx0, by0, bx1, by1], fill=(8, 22, 60, 215))
d.line([bx0, by0, bx1, by0], fill=(120, 170, 255, 200), width=3)
txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
dt = ImageDraw.Draw(txt_layer)
col = (244, 232, 178, 255)
dt.text((545, 1075), "LANDING IN", font=font(FONT_BOLD, 40), fill=col, anchor="mm")
dt.text((545, 1150), "0:47", font=font(FONT_BLACK, 92), fill=col, anchor="mm")
glow = txt_layer.filter(ImageFilter.GaussianBlur(8))
img = Image.alpha_composite(Image.alpha_composite(img, glow), txt_layer)
img.save(os.path.join(WORK, "landing.png"))

# étiquettes A / B
def label(letter, text, badge, badge_txt, pill_c, target, path):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    f_ = font(FONT_BLACK, 40); tw = dd.textlength(text, font=f_)
    pw, ph = int(tw + 120), 78
    x0, y0 = int(pill_c[0] - pw / 2), int(pill_c[1] - ph / 2)
    anchor = (pill_c[0], y0 + ph)
    dd.line([anchor, target], fill=(255, 255, 255, 235), width=4)
    dd.ellipse([target[0] - 11, target[1] - 11, target[0] + 11, target[1] + 11], fill=badge + (255,), outline=(255, 255, 255, 255), width=4)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle([x0, y0 + 6, x0 + pw, y0 + ph + 6], radius=ph // 2, fill=(0, 0, 0, 140))
    im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), im); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(255, 255, 255, 245))
    cx, cy = x0 + 42, y0 + ph // 2
    dd.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=badge + (255,))
    dd.text((cx, cy), letter, font=font(FONT_BLACK, 34), fill=badge_txt, anchor="mm")
    dd.text((x0 + 82, cy), text, font=f_, fill=(17, 17, 17, 255), anchor="lm")
    im.save(path)

label("A", "RIP OFF YOUR MASK", (245, 197, 24), (17, 17, 17), (330, 470), (450, 930), os.path.join(WORK, "labelA.png"))
label("B", "LOOK OUTSIDE", (47, 123, 246), (255, 255, 255), (760, 300), (985, 760), os.path.join(WORK, "labelB.png"))

tA, tB = wt(19, 2), wt(19, 7)  # « Rip », « look »

# ---------------------------------------------------------------- son
sr0, v = wavfile.read(VOICE)
tmpv = os.path.join(WORK, "voice_t.wav")
run(["ffmpeg", "-v", "error", "-y", "-i", VOICE, "-af", f"atempo={TEMPO},highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120",
     "-ar", str(SR), "-ac", "1", tmpv])
_, v = wavfile.read(tmpv)
v = v.astype(np.float32) / 32768
N = int((END + 0.2) * SR)
voice = np.zeros(N, np.float32); voice[:min(N, len(v))] = v[:N]
rng = np.random.default_rng(7)
T = np.arange(N) / SR

def bp(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)
def lp(x, hi, order=4):
    return sosfilt(butter(order, hi, btype="low", fs=SR, output="sos"), x)
def hp(x, lo, order=4):
    return sosfilt(butter(order, lo, btype="high", fs=SR, output="sos"), x)
def idx(t): return int(np.clip(t, 0, N / SR) * SR)
def env(a, b, att=0.05, rel=0.1):
    e = np.zeros(N, np.float32); i0, i1 = idx(a), idx(b)
    if i1 <= i0: return e
    e[i0:i1] = 1
    na, nr = max(1, int(att * SR)), max(1, int(rel * SR))
    e[i0:i0 + na] *= np.linspace(0, 1, na)[: len(e[i0:i0 + na])]
    e[max(i0, i1 - nr):i1] *= np.linspace(1, 0, len(e[max(i0, i1 - nr):i1]))
    return e

# radio : haut-parleur et pilote
for (a, b) in [tok_range(7, 3, 10), tok_range(15, 5, 9)]:
    a -= 0.05; b += 0.12; i0, i1 = idx(a), idx(b)
    seg = voice[i0:i1]
    r = np.tanh(bp(seg, 380, 3200) * 3.2) * 0.55
    crack = (rng.random(len(seg)) < 0.0025) * rng.normal(0, 0.35, len(seg))
    hiss = hp(rng.normal(0, 0.02, len(seg)), 2500)
    fade = np.ones(len(seg)); k = int(0.02 * SR); fade[:k] = np.linspace(0, 1, k); fade[-k:] = np.linspace(1, 0, k)
    voice[i0:i1] = seg * (1 - fade) + (r + crack + hiss) * fade

# réverbe sur les chuchotements
ir_t = np.arange(int(1.4 * SR)) / SR
ir = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 4.0); ir = lp(ir, 5000); ir /= np.abs(ir).sum() ** 0.5 * 6
wet = np.zeros(N, np.float32)
for (a, b) in [tok_range(12, 6, 11), tok_range(17, 4, 12), tok_range(18, 10, 17)]:
    i0, i1 = idx(a - 0.03), idx(b + 0.05)
    y = fftconvolve(voice[i0:i1], ir)[: N - i0]
    wet[i0:i0 + len(y)] += y * 0.35

fx = np.zeros(N, np.float32)
brown = np.cumsum(rng.normal(0, 1, N)).astype(np.float32); brown = hp(brown, 20); brown /= np.abs(brown).max()
# nappe de cabine continue
drone = lp(brown, 160) * 0.5 + 0.12 * np.sin(2 * np.pi * 52 * T) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.13 * T))
drone /= np.abs(drone).max()
dr_env = np.full(N, 0.10, np.float32)
dr_env[idx(lines_t[2][0]):idx(lines_t[2][1] + 0.3)] = 0.04   # « No sound »
fx += drone * dr_env
# réacteurs au début, coupés au réveil
eng = bp(rng.normal(0, 1, N), 70, 500) * 0.5 + 0.3 * np.sin(2 * np.pi * 110 * T)
fx += eng / np.abs(eng).max() * 0.16 * env(0, lines_t[1][0] - 0.02, 0.4, 0.03)

def add(sig, t, gain=1.0):
    i0 = idx(t); n = min(len(sig), N - i0)
    if n > 0: fx[i0:i0 + n] += sig[:n] * gain

def tone(fr, dur, dec=8.0):
    t = np.arange(int(dur * SR)) / SR
    return np.sin(2 * np.pi * fr * t) * np.exp(-t * dec)
def boom(dur=2.2, f0=70, f1=32):
    t = np.arange(int(dur * SR)) / SR
    ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR
    n = lp(rng.normal(0, 1, len(t)), 300) * 0.4
    return (np.sin(ph) + n) * np.exp(-t * 2.2)
def click(dur=0.03):
    n = hp(rng.normal(0, 1, int(dur * SR)), 1500); return n * np.exp(-np.arange(len(n)) / SR * 120)
def thump(f=55, dur=0.35):
    t = np.arange(int(dur * SR)) / SR; return np.sin(2 * np.pi * f * t) * np.exp(-t * 14)
def heart(t0, t1, bpm):
    t = t0
    while t < t1:
        add(thump(55), t, 0.55); add(thump(48), t + 0.18, 0.4); t += 60 / bpm

add(tone(1180, 0.14, 25), wt(5, 3) - 0.1, 0.10)                       # bip écran
add(tone(1180, 0.14, 25), wt(5, 3) + 0.1, 0.10)
w0, w1 = lines_t[5][0] - 0.2, lines_t[5][1] + 0.3                         # vent / océan
fx += bp(rng.normal(0, 1, N), 250, 1800) * 0.06 * env(w0, w1, 0.6, 0.4)
fx += hp(rng.normal(0, 1, N), 3000) * 0.01 * env(*tok_range(7, 3, 10))   # grésillement
heart(lines_t[7][0] - 0.1, lines_t[7][1] + 0.3, 112)                       # panique
for k in range(3): add(click(), lines_t[8][0] + 0.02 + k * 0.17, 0.5)      # lumières
add(boom(1.6, 90, 40), lines_t[8][0] + 0.5, 0.35)
for k in range(5): add(lp(rng.normal(0, 1, int(0.12 * SR)), 400) * np.exp(-np.arange(int(0.12 * SR)) / SR * 30), wt(9, 6) - 0.2 + k * 0.42, 0.25)  # pas
add(click(0.02), lines_t[9][0], 0.6)                                       # lampe
add(boom(1.2, 60, 35), lines_t[10][0], 0.25)                               # elle s'arrête
rise_a, rise_b = lines_t[11][1] - 1.0, lines_t[12][0]                      # flash blanc
rz = env(rise_a, rise_b, 0.9, 0.02) * np.clip((T - rise_a) / (rise_b - rise_a), 0, 1) ** 2
fx += bp(rng.normal(0, 1, N), 600, 6000) * 0.12 * rz
add(boom(2.5, 75, 28), lines_t[12][0], 0.9)
ch_a, ch_b = lines_t[12][0], lines_t[15][0] + 0.6                          # grondement turbulence
am = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 3.1 * T) * np.sin(2 * np.pi * 1.7 * T + 1))
chaos = lp(brown, 140) * 0.9 * am + bp(rng.normal(0, 1, N), 150, 900) * 0.15 * am
chaos_env = env(ch_a, ch_b, 0.05, 1.2)
for k in range(7): add(click(0.05) * 0.8, lines_t[13][0] + 0.1 + k * 0.11, 0.35)  # masques à oxygène
al = np.sign(np.sin(2 * np.pi * np.where((T * 2.2) % 1 < 0.5, 880, 660) * T))   # alarme
alarm = lp(al, 2500) * 0.07 * env(lines_t[14][0], ch_b, 0.02, 1.2)
muffle_t = lines_t[15][0]                                                   # « The little girl isn't scared »
pre = (chaos * 0.32 * chaos_env + alarm)
post = lp(pre, 350)
mix_m = np.clip((T - muffle_t) / 0.4, 0, 1)
fx += pre * (1 - mix_m) + post * mix_m
heart(lines_t[16][0], lines_t[17][0] + 1.0, 72)                            # main
ra, rb = lines_t[17][0], lines_t[17][1] + 0.05                              # montée finale
pad = sum(np.sin(2 * np.pi * fr * T + k) for k, fr in enumerate([55, 82.4, 110.3, 164.6, 220.7]))
pad = lp(pad, 900) / 5
rise = np.clip((T - ra) / (rb - ra), 0, 1) ** 1.6 * env(ra, rb, 0.3, 0.01)
fx += pad * 0.22 * rise + bp(rng.normal(0, 1, N), 400, 5000) * 0.05 * rise
fx[idx(rb):idx(rb + 0.45)] *= 0.05                                         # silence net après « wake up »
tail = env(rb + 0.45, END + 0.2, 0.8, 0.4)
fx += pad * 0.10 * tail
add(tone(1500, 0.08, 40), tA - 0.05, 0.08); add(tone(1700, 0.08, 40), tB - 0.05, 0.08)  # pops étiquettes

mix = voice * 1.0 + wet + fx
mix /= np.abs(mix).max() * 1.12
wavfile.write(os.path.join(WORK, "mix.wav"), SR, (mix * 32767).astype(np.int16))
run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(WORK, "mix.wav"), "-af", "loudnorm=I=-12.8:TP=-1.0:LRA=11", "-ar", str(SR),
     os.path.join(WORK, "mix_norm.wav")])

# ---------------------------------------------------------------- rendu final
ass_path = os.path.join(WORK, "caps.ass").replace(":", r"\:")
fc = (f"[0:v][1:v]overlay=0:0:enable='between(t,{p05[1]+0.15:.3f},{p05[2]:.3f})'[v1];"
      f"[2:v]format=rgba,fade=t=in:st={tA:.3f}:d=0.2:alpha=1[la];"
      f"[3:v]format=rgba,fade=t=in:st={tB:.3f}:d=0.2:alpha=1[lb];"
      f"[v1][la]overlay=0:0:enable='gte(t,{tA:.3f})'[v2];"
      f"[v2][lb]overlay=0:0:enable='gte(t,{tB:.3f})'[v3];"
      f"[v3]ass='{ass_path}':fontsdir=/usr/share/fonts/opentype/inter[v]")
run(["ffmpeg", "-v", "error", "-y", "-i", base,
     "-loop", "1", "-t", f"{END:.3f}", "-i", os.path.join(WORK, "landing.png"),
     "-loop", "1", "-t", f"{END:.3f}", "-i", os.path.join(WORK, "labelA.png"),
     "-loop", "1", "-t", f"{END:.3f}", "-i", os.path.join(WORK, "labelB.png"),
     "-i", os.path.join(WORK, "mix_norm.wav"),
     "-filter_complex", fc, "-map", "[v]", "-map", "4:a", "-t", f"{min(END, t0):.3f}",
     "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT])
print("OK", OUT, "durée", round(min(END, t0), 2))
