#!/usr/bin/env python3
"""Montage de « Room 413 » — épisode 1 (1:00 pile).

Usage : python build.py <voice.wav> <words.json> <workdir> <out.mp4>
words.json : alignement mot à mot de la voix ([mot, début, fin] en secondes).
Adapté du build.py de « Night Flight » : plans fixes animés (zoom, secousses),
texte de la règle sur la carte, voyant rouge, voix filtrées, étiquettes A/B.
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
FONT_TYPE = "/usr/share/fonts/X11/Type1/c0583bt_.pfb"  # Courier 10 Pitch Bold : carte tapée à la machine
W, H, FPS, SR = 1080, 1920, 30, 44100
TOTAL = 60.0

VOICE, WORDS, WORK, OUT = sys.argv[1:5]
os.makedirs(WORK, exist_ok=True)

SCRIPT = [l for l in open(os.path.join(HERE, "data", "script.txt")).read().strip().split("\n")]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)[:2000]); print(r.stderr[-3000:]); sys.exit(1)


def norm_words(s):
    return re.findall(r"[a-z']+", s.lower().replace("…", " "))


# ---------------------------------------------------------------- timings
words = json.load(open(WORDS))
tokens, lines_t, i = [], [], 0  # [texte, début, fin, fin de ligne ?, n° de ligne]
for li, line in enumerate(SCRIPT):
    toks = line.split()
    l0 = words[i][1]
    for k, tok in enumerate(toks):
        n = len(norm_words(tok))
        seg = words[i:i + n]; i += n
        tokens.append([tok.replace('"', ""), seg[0][1], seg[-1][2], k == len(toks) - 1, li])
    lines_t.append((l0, words[i - 1][2]))
assert i == len(words), (i, len(words))
END = TOTAL


def wt(line, k=0):
    return [t for t in tokens if t[4] == line - 1][k][1]


def tok_range(line, first, last):
    tl = [t for t in tokens if t[4] == line - 1]
    return tl[first][1], tl[last][2]


L = lambda n: lines_t[n - 1][0]

# ---------------------------------------------------------------- images fixes préparées
def prep(name, out_name=None, fn=None):
    """Recadre en 9:16 exact, applique une retouche éventuelle, sauve en 2160x3840."""
    out = os.path.join(WORK, (out_name or name) + "_hd.png")
    if os.environ.get("REUSE") and os.path.exists(out):
        return out
    im = Image.open(os.path.join(PLANS, name + ".png")).convert("RGB")
    if fn: im = fn(im)
    w, h = im.size
    if w / h > 9 / 16:
        nw = int(h * 9 / 16); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w * 16 / 9); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im.resize((2160, 3840), Image.LANCZOS).save(out)
    return out


def perspective_coeffs(dst, src):
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def card_text(im):
    """Écrit la règle sur la carte vierge (I03), en perspective."""
    s = im.size[0] / 1129
    quad = [(78, 1045), (715, 872), (970, 1150), (295, 1345)]  # coins de la carte (aperçu 1129 px)
    quad = [(x * s, y * s) for x, y in quad]
    cw, chh = 1400, 900
    flat = Image.new("RGBA", (cw, chh), (0, 0, 0, 0)); d = ImageDraw.Draw(flat)
    f1 = ImageFont.truetype(FONT_TYPE, 74)
    f2 = ImageFont.truetype(FONT_TYPE, 104)
    ink = (38, 22, 14, 235)
    d.text((cw / 2, 160), "ROOM 413 — HOUSE RULE", font=f1, fill=ink, anchor="mm")
    d.line([(260, 230), (1140, 230)], fill=ink, width=5)
    for k, l in enumerate(["IF SOMEONE KNOCKS", "THREE TIMES...", "DON'T BE IN", "THE ROOM."]):
        d.text((cw / 2, 370 + k * 125), l, font=f2, fill=(120, 14, 10, 240) if k >= 2 else ink, anchor="mm")
    flat = flat.filter(ImageFilter.GaussianBlur(1.2))
    co = perspective_coeffs(quad, [(0, 0), (cw, 0), (cw, chh), (0, chh)])
    warped = flat.transform(im.size, Image.PERSPECTIVE, co, Image.BICUBIC)
    base = im.convert("RGBA")
    return Image.alpha_composite(base, warped).convert("RGB")


def red_led(im):
    """Voyant de la serrure (I15) : bleu → rouge."""
    s = im.size[0] / 1129
    cx, cy, r = 555 * s, 1430 * s, 34 * s
    base = im.convert("RGBA")
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse([cx - r * 3, cy - r * 3, cx + r * 3, cy + r * 3], fill=(255, 20, 10, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(r * 1.3))
    core = Image.new("RGBA", im.size, (0, 0, 0, 0)); c = ImageDraw.Draw(core)
    c.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(235, 25, 15, 255))
    c.ellipse([cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45], fill=(255, 190, 170, 255))
    core = core.filter(ImageFilter.GaussianBlur(r * 0.15))
    return Image.alpha_composite(Image.alpha_composite(base, glow), core).convert("RGB")


STILL = {
    "I01": prep("I01-facade-corrige", "I01"),
    "I03": prep("I03-carte", "I03"),
    "I03t": prep("I03-carte", "I03t", card_text),
    "I04": prep("I04-couloir", "I04"),
    "I05": prep("I05-chambre-depuis-R6", "I05"),
    "I06": prep("I06-lit", "I06"),
    "I07": prep("I07-porte", "I07"),
    "I08": prep("I08-fige", "I08"),
    "I10": prep("I10-photo", "I10"),
    "I11": prep("I11-judas", "I11"),
    "I13": prep("I13-telephone", "I13"),
    "I15": prep("I15-serrure", "I15"),
    "I15r": prep("I15-serrure", "I15r", red_led),
    "I17": prep("I17-main", "I17"),
    "I18": prep("I18-choix", "I18"),
}
VID = {"V1": "V1-reception", "V2": "V2-telephone", "V3": "V3-ombres", "V4": "V4-salle-de-bain"}

# ---------------------------------------------------------------- plan de montage
# (source, fin du plan en secondes, options)  —  zoom = (z début, z fin, cx, cy)
knock1, knock2 = wt(7, 1), wt(7, 2)
sweet = wt(9, 8)
red_t = wt(15, 4)
clicks_t = wt(15, 7)
EDL = [
    ("I01", L(2), {"zoom": (1.0, 1.10, 0.5, 0.55), "fade_in": True}),
    ("V1", L(3), {"cin": 0.0}),
    ("I03", L(4), {"zoom": (1.0, 1.12, 0.45, 0.55), "write": wt(3, 4)}),
    ("I04", L(5), {"zoom": (1.0, 1.35, 0.5, 0.48)}),
    ("I05", L(6), {"zoom": (1.0, 1.08, 0.5, 0.6)}),
    ("I06", L(7), {"zoom": (1.0, 1.12, 0.45, 0.6)}),
    ("I07", L(8), {"zoom": (1.05, 1.15, 0.5, 0.45), "knocks": [knock1, knock2]}),
    ("I08", L(9), {"zoom": (1.0, 1.10, 0.5, 0.35)}),
    ("I07", sweet - 0.05, {"zoom": (1.2, 1.32, 0.3, 0.75), "dark": True}),
    ("I05", L(10), {"zoom": (1.15, 1.35, 0.35, 0.45), "dark": True}),
    ("I10", L(11), {"zoom": (1.0, 1.10, 0.5, 0.5), "sepia": True}),
    ("I11", L(12), {"zoom": (1.0, 1.45, 0.52, 0.5)}),
    ("V2", L(13), {"cin": 0.3, "shake": 5}),
    ("I13", L(14), {"zoom": (1.0, 1.08, 0.6, 0.4)}),
    ("V3", L(15), {"cin": 1.0}),
    ("I15", L(16), {"zoom": (1.0, 1.12, 0.5, 0.65), "red": red_t, "knocks": [clicks_t]}),
    ("V4", L(17), {"cin": 0.4}),
    ("I17", L(18), {"zoom": (1.0, 1.15, 0.55, 0.62)}),
    ("I18", END, {"zoom": (1.0, 1.06, 0.5, 0.5), "knocks": [59.25]}),
]

GRADE = "eq=contrast=1.06:saturation=0.95,colorbalance=bs=0.04:bm=0.01,vignette=PI/5"


def shake_expr(ts, amp=26):
    """secousse amortie déclenchée à chaque instant de ts (temps local au plan)"""
    parts_x = [f"{amp}*exp(-(t-{k:.3f})*9)*sin((t-{k:.3f})*63)*gte(t,{k:.3f})" for k in ts]
    parts_y = [f"{amp*0.7:.1f}*exp(-(t-{k:.3f})*9)*sin((t-{k:.3f})*51+1)*gte(t,{k:.3f})" for k in ts]
    return "+".join(parts_x), "+".join(parts_y)


segs, t0 = [], 0.0
for n, (name, tend, o) in enumerate(EDL):
    t1 = tend
    dur = t1 - t0
    out = os.path.join(WORK, f"seg{n:02d}.mp4")
    nf = int(round(dur * FPS))
    vf = []
    if name in VID:
        src = os.path.join(PLANS, VID[name] + ".mp4"); cin = o.get("cin", 0.0)
        speed = min(1.0, (5.04 - cin) / dur)
        inputs = ["-ss", f"{cin:.3f}", "-i", src]
        if speed < 1.0: vf.append(f"setpts=PTS/{speed:.4f}")
        vf += [f"fps={FPS}", f"scale={W}:{H}:flags=lanczos", "unsharp=5:5:0.5"]
        fc_pre = None
    else:
        z0, z1, cx, cy = o["zoom"]
        zp = (f"zoompan=z='{z0}+{z1 - z0}*on/{max(1, nf - 1)}':x='(iw-iw/zoom)*{cx}':y='(ih-ih/zoom)*{cy}'"
              f":d=1:s={W}x{H}:fps={FPS}")
        if o.get("write") or o.get("red"):
            alt = STILL[name + ("t" if o.get("write") else "r")]
            ts = (o.get("write") or o.get("red")) - t0
            fd = 0.9 if o.get("write") else 0.12
            inputs = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.4f}", "-i", STILL[name],
                      "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.4f}", "-i", alt]
            fc_pre = f"[1:v]format=rgba,fade=t=in:st={ts:.3f}:d={fd}:alpha=1[al];[0:v][al]overlay=0:0,{zp}"
        else:
            inputs = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.4f}", "-i", STILL[name]]
            fc_pre = zp
    if o.get("sepia"):
        vf += ["colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131", "eq=brightness=-0.06:contrast=1.1"]
    if o.get("dark"):
        vf.append("eq=brightness=-0.06:gamma=0.85,vignette=PI/3.2")
    if o.get("knocks"):
        sx, sy = shake_expr([k - t0 for k in o["knocks"]])
        vf += [f"scale={int(W*1.06)}:{int(H*1.06)}", f"crop={W}:{H}:x='{int(W*0.03)}+{sx}':y='{int(H*0.03)}+{sy}'"]
    if o.get("shake"):
        a = o["shake"]
        vf += [f"scale={int(W*1.04)}:{int(H*1.04)}",
               f"crop={W}:{H}:x='{int(W*0.02)}+{a}*sin(t*71)*lt(mod(t,2),1.2)':y='{int(H*0.02)}+{a}*sin(t*59+1)*lt(mod(t,2),1.2)'"]
    vf.append(GRADE)
    if o.get("fade_in"):
        vf.append("fade=t=in:st=0:d=0.5")
    vf.append("noise=alls=5:allf=t")
    chain = ",".join(vf)
    fc = f"{fc_pre},{chain}" if fc_pre else chain
    if not (os.environ.get("REUSE") and os.path.exists(out)):
        run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", f"{fc},trim=end_frame={nf},setpts=PTS-STARTPTS[v]" if fc_pre else f"[0:v]{fc},trim=end_frame={nf},setpts=PTS-STARTPTS[v]",
             "-map", "[v]", "-an", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "16",
             "-pix_fmt", "yuv420p", out])
    segs.append((name, t0, t1, out, o))
    t0 = round(t0 + nf / FPS, 6)
print("segments ok, durée", round(t0, 2))

with open(os.path.join(WORK, "concat.txt"), "w") as fh:
    for s in segs:
        fh.write(f"file '{s[3]}'\n")
base = os.path.join(WORK, "base.mp4")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(WORK, "concat.txt"), "-c", "copy", base])

# ---------------------------------------------------------------- sous-titres (ASS)
def chunks():
    out, cur = [], []
    for t in tokens:
        cur.append(t)
        txt = " ".join(c[0] for c in cur)
        if t[3] or re.search(r"[.,!?:…]$", t[0]) or len(cur) == 3 or (len(cur) >= 2 and len(txt) > 13):
            out.append(cur); cur = []
    if cur: out.append(cur)
    for k in range(1, len(out)):
        if len(out[k]) == 1 and (out[k][0][3] or re.search(r"[.,!?:…]$", out[k][0][0])) and len(out[k - 1]) == 3 \
                and out[k - 1][-1][4] == out[k][0][4] and not re.search(r"[.,!?:…]$", out[k - 1][-1][0]):
            out[k].insert(0, out[k - 1].pop())
    return out


def ass_time(s):
    s = max(0, s); h = int(s // 3600); m = int(s % 3600 // 60)
    return f"{h}:{m:02d}:{s%60:05.2f}"


low_zones = [(s[1], s[2]) for s in segs if s[0] in ("I03", "I11")]  # sous-titres plus bas (carte, judas)
ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Cap,Inter Display Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,0,4,5,60,60,0,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
ch = chunks()
for k, c in enumerate(ch):
    a = c[0][1] - 0.04
    b = ch[k + 1][0][1] - 0.04 if k + 1 < len(ch) else END
    b = min(b, c[-1][2] + 0.7) if k + 1 < len(ch) else c[-1][2] + 0.9
    txt = " ".join(t[0] for t in c).upper()
    y = 1600 if any(za <= a < zb for za, zb in low_zones) else 1300
    ass.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{{\\pos(540,{y})\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}}{txt}")
open(os.path.join(WORK, "caps.ass"), "w").write("\n".join(ass) + "\n")

# ---------------------------------------------------------------- étiquettes A / B
def font(p, s): return ImageFont.truetype(p, s)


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


label("A", "HOLD THE DOOR", (245, 197, 24), (17, 17, 17), (300, 560), (175, 1120), os.path.join(WORK, "labelA.png"))
label("B", "HIDE IN THE BATHROOM", (47, 123, 246), (255, 255, 255), (610, 330), (850, 820), os.path.join(WORK, "labelB.png"))
tA, tB = wt(18, 2), wt(18, 7)  # « Hold », « hide »

# ---------------------------------------------------------------- son
tmpv = os.path.join(WORK, "voice_t.wav")
run(["ffmpeg", "-v", "error", "-y", "-i", VOICE, "-af", "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120",
     "-ar", str(SR), "-ac", "1", tmpv])
_, v = wavfile.read(tmpv)
v = v.astype(np.float32) / 32768
N = int((END + 0.1) * SR)
voice = np.zeros(N, np.float32); voice[:min(N, len(v))] = v[:N]
rng = np.random.default_rng(13)
T = np.arange(N) / SR


def bp(x, lo, hi, order=4): return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)
def lp(x, hi, order=4): return sosfilt(butter(order, hi, btype="low", fs=SR, output="sos"), x)
def hp(x, lo, order=4): return sosfilt(butter(order, lo, btype="high", fs=SR, output="sos"), x)
def idx(t): return int(np.clip(t, 0, N / SR) * SR)


def env(a, b, att=0.05, rel=0.1):
    e = np.zeros(N, np.float32); i0, i1 = idx(a), idx(b)
    if i1 <= i0: return e
    e[i0:i1] = 1
    na, nr = max(1, int(att * SR)), max(1, int(rel * SR))
    e[i0:i0 + na] *= np.linspace(0, 1, na)[: len(e[i0:i0 + na])]
    e[max(i0, i1 - nr):i1] *= np.linspace(1, 0, len(e[max(i0, i1 - nr):i1]))
    return e


def xfade_replace(a, b, proc):
    i0, i1 = idx(a), idx(b); seg = voice[i0:i1]
    r = proc(seg)
    fade = np.ones(len(seg)); k = int(0.02 * SR); fade[:k] = np.linspace(0, 1, k); fade[-k:] = np.linspace(1, 0, k)
    voice[i0:i1] = seg * (1 - fade) + r * fade


# voix de la mère « à travers la porte » : étouffée
a, b = tok_range(9, 8, 12)
xfade_replace(a - 0.04, b + 0.15, lambda s: lp(s, 1300) * 1.25)
# téléphone (réception) : bande étroite + légère saturation
a, b = tok_range(13, 0, len([t for t in tokens if t[4] == 12]) - 1)
xfade_replace(a - 0.05, b + 0.12, lambda s: np.tanh(bp(s, 400, 3000) * 2.6) * 0.6 + hp(rng.normal(0, 0.012, len(s)), 2500))

# réverbe : règle, mère, chuchotement final
ir_t = np.arange(int(1.6 * SR)) / SR
ir = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 3.6); ir = lp(ir, 5000); ir /= np.abs(ir).sum() ** 0.5 * 6
wet = np.zeros(N, np.float32)
for (a, b, g) in [(*tok_range(3, 6, 15), 0.25), (*tok_range(9, 8, 12), 0.4), (*tok_range(17, 5, 7), 0.45)]:
    i0, i1 = idx(a - 0.03), idx(b + 0.05)
    y = fftconvolve(voice[i0:i1], ir)[: N - i0]
    wet[i0:i0 + len(y)] += y * g

fx = np.zeros(N, np.float32)
brown = np.cumsum(rng.normal(0, 1, N)).astype(np.float32); brown = hp(brown, 20); brown /= np.abs(brown).max()
# bourdonnement d'hôtel continu (ventilation + secteur 50 Hz)
drone = lp(brown, 180) * 0.5 + 0.10 * np.sin(2 * np.pi * 50 * T) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * T))
drone /= np.abs(drone).max()
dr_env = np.full(N, 0.09, np.float32)
dr_env[idx(L(8)):idx(L(9))] = 0.03                     # « You freeze »
fx += drone * dr_env
# pluie + néon (extérieur)
rain = hp(rng.normal(0, 1, N), 1800) * 0.05 + bp(rng.normal(0, 1, N), 300, 1500) * 0.03
fx += rain * env(0, L(2) + 0.3, 0.3, 0.6)
neon = lp(np.sign(np.sin(2 * np.pi * 100 * T)), 1200) * 0.012 * (rng.random(N) > 0.0004)
fx += neon * env(0, L(2), 0.2, 0.3)


def add(sig, t, gain=1.0):
    i0 = idx(t); n = min(len(sig), N - i0)
    if n > 0: fx[i0:i0 + n] += sig[:n] * gain


def tone(fr, dur, dec=8.0):
    t = np.arange(int(dur * SR)) / SR
    return np.sin(2 * np.pi * fr * t) * np.exp(-t * dec)


def boom(dur=2.2, f0=70, f1=32):
    t = np.arange(int(dur * SR)) / SR
    ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR
    return (np.sin(ph) + lp(rng.normal(0, 1, len(t)), 300) * 0.4) * np.exp(-t * 2.2)


def click(dur=0.03):
    n = hp(rng.normal(0, 1, int(dur * SR)), 1500); return n * np.exp(-np.arange(len(n)) / SR * 120)


def thump(f=55, dur=0.35):
    t = np.arange(int(dur * SR)) / SR; return np.sin(2 * np.pi * f * t) * np.exp(-t * 14)


def knock():
    t = np.arange(int(0.25 * SR)) / SR
    body = np.sin(2 * np.pi * 95 * t) * np.exp(-t * 28)
    wood = bp(rng.normal(0, 1, len(t)), 500, 2200) * np.exp(-t * 60) * 0.8
    return body + wood


def heart(t0, t1, bpm, g=0.5):
    t = t0
    while t < t1:
        add(thump(55), t, g); add(thump(48), t + 0.18, g * 0.75); t += 60 / bpm


def ring(dur=1.3):
    t = np.arange(int(dur * SR)) / SR
    bell = sum(np.sin(2 * np.pi * f * t) * a for f, a in [(1100, 1), (1650, 0.5), (2480, 0.3), (3300, 0.15)])
    return bell * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 22 * t))) * np.minimum(1, t * 30) * np.minimum(1, (dur - t) * 10)


def creak(dur=1.6):
    t = np.arange(int(dur * SR)) / SR
    f = 95 + 40 * np.sin(2 * np.pi * 0.7 * t) + rng.normal(0, 6, len(t)).cumsum() / 200
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    stick = (rng.random(len(t)) < 0.6).astype(float)
    return bp(saw * stick, 300, 2500) * np.minimum(1, t * 6) * np.minimum(1, (dur - t) * 4)


# 2. carte qui glisse sur le comptoir
add(bp(rng.normal(0, 1, int(1.4 * SR)), 1500, 6000) * np.hanning(int(1.4 * SR)), wt(2, 6) - 0.3, 0.05)
# 3. la règle : boom sur « don't be in the room »
add(boom(2.4, 72, 30), wt(3, 11), 0.7)
# 4. couloir : souffle qui monte
ra, rb = L(4) - 0.2, L(5)
fx += bp(rng.normal(0, 1, N), 300, 3000) * 0.07 * np.clip((T - ra) / (rb - ra), 0, 1) ** 2 * env(ra, rb, 0.1, 0.05)
# 6. le lit tiède : note tenue grave
fx += (np.sin(2 * np.pi * 73.4 * T) + 0.5 * np.sin(2 * np.pi * 110 * T)) * 0.05 * env(L(6), L(7), 0.6, 0.2)
# 7. toc… toc
for k in (knock1, knock2):
    add(knock(), k - 0.05, 0.9)
# 8. « You freeze » : battements
heart(L(8), L(12) - 0.3, 92, 0.35)
# 10. la mère est morte : boom + note de piano
add(boom(2.0, 60, 30), L(10), 0.6)
add(tone(220, 3.0, 1.4) + 0.5 * tone(329.6, 3.0, 1.8) + 0.3 * tone(110, 3.0, 1.2), L(10) + 0.05, 0.12)
# 11. respiration derrière la porte
br = lp(rng.normal(0, 1, N), 700) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.42 * T)) ** 3
fx += br * 0.06 * env(L(11) + 0.8, L(12), 0.5, 0.3)
# 12. sonnerie
add(ring(1.3), L(12) - 0.25, 0.07)
add(ring(1.0), L(12) + 1.55, 0.05)
# 14. ombre : grondement + boom sur « Too tall »
fx += lp(brown, 90) * 0.35 * env(L(14), L(15), 0.5, 0.3)
add(boom(2.0, 55, 28), wt(14, 5), 0.6)
# 15. bip rouge + verrou
add(tone(880, 0.12, 20) + tone(660, 0.12, 20), red_t - 0.02, 0.10)
add(tone(660, 0.18, 14), red_t + 0.16, 0.10)
add(click(0.04) * 1.5 + np.concatenate([np.zeros(int(0.06 * SR)), knock()[: int(0.15 * SR)] * 0.6]), clicks_t - 0.05, 0.6)
# 16. grincement de porte
add(creak(1.7), L(16) + 0.05, 0.09)
# 18. montée vers le choix, pops des étiquettes, puis le 3e coup
ra, rb = L(18), 59.1
pad = sum(np.sin(2 * np.pi * fr * T + k) for k, fr in enumerate([55, 82.4, 110.3, 164.6, 220.7]))
pad = lp(pad, 900) / 5
rise = np.clip((T - ra) / (rb - ra), 0, 1) ** 1.6 * env(ra, rb, 0.3, 0.02)
fx += pad * 0.2 * rise + bp(rng.normal(0, 1, N), 400, 5000) * 0.04 * rise
add(tone(1500, 0.08, 40), tA - 0.05, 0.08); add(tone(1700, 0.08, 40), tB - 0.05, 0.08)
fx[idx(rb):] *= 0.05
add(knock(), 59.2, 1.3); add(boom(0.8, 70, 35), 59.2, 0.5)

mix = voice + wet + fx
mix /= np.abs(mix).max() * 1.12
wavfile.write(os.path.join(WORK, "mix.wav"), SR, (mix * 32767).astype(np.int16))
run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(WORK, "mix.wav"), "-af", "loudnorm=I=-12.8:TP=-1.0:LRA=11", "-ar", str(SR),
     os.path.join(WORK, "mix_norm.wav")])

# ---------------------------------------------------------------- rendu final
ass_path = os.path.join(WORK, "caps.ass").replace(":", r"\:")
fc = (f"[1:v]format=rgba,fade=t=in:st={tA:.3f}:d=0.2:alpha=1[la];"
      f"[2:v]format=rgba,fade=t=in:st={tB:.3f}:d=0.2:alpha=1[lb];"
      f"[0:v][la]overlay=0:0:enable='gte(t,{tA:.3f})'[v2];"
      f"[v2][lb]overlay=0:0:enable='gte(t,{tB:.3f})'[v3];"
      f"[v3]ass='{ass_path}':fontsdir=/usr/share/fonts/opentype/inter,fade=t=out:st={END-0.25:.3f}:d=0.25[v]")
run(["ffmpeg", "-v", "error", "-y", "-i", base,
     "-loop", "1", "-t", f"{END:.3f}", "-i", os.path.join(WORK, "labelA.png"),
     "-loop", "1", "-t", f"{END:.3f}", "-i", os.path.join(WORK, "labelB.png"),
     "-i", os.path.join(WORK, "mix_norm.wav"),
     "-filter_complex", fc, "-map", "[v]", "-map", "3:a", "-t", f"{min(END, t0):.3f}",
     "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "7M", "-bufsize", "14M", "-pix_fmt", "yuv420p", "-r", str(FPS),
     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT])
print("OK", OUT, "durée", round(min(END, t0), 2))
