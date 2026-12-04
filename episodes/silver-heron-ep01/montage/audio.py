#!/usr/bin/env python3
"""Bande son de « Silver Heron » — épisode 1 (fiction).

Usage : python audio.py <workdir>   →  <workdir>/mix_norm.wav (65 s)
Voix narrateur accélérée (data/voix_rapide.wav) + voix radio de la commandante,
contrôleur aérien (data/atc1-3.wav), réacteurs, givre, chute, alarmes, saut.
Importable : build.py réutilise TOTAL, tokens, wt(), tok_range() et L().
"""
import json, os, re, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SR = 44100
TOTAL = 65.0

SCRIPT = open(os.path.join(DATA, "script.txt")).read().strip().split("\n")
words = json.load(open(os.path.join(DATA, "words.json")))  # déjà en temps de la voix accélérée


def norm_words(s):
    return re.findall(r"[a-z']+", s.lower().replace("…", " ").replace("-", " "))


tokens, lines_t, i = [], [], 0
for li, line in enumerate(SCRIPT):
    toks = line.split(); l0 = words[i][1]
    for k, tok in enumerate(toks):
        n = len(norm_words(tok)); seg = words[i:i + n]; i += n
        tokens.append([tok.replace('"', ""), seg[0][1], seg[-1][2], k == len(toks) - 1, li])
    lines_t.append((l0, words[i - 1][2]))
assert i == len(words), (i, len(words))


def wt(line, k=0): return [t for t in tokens if t[4] == line - 1][k][1]
def tok_range(line, a, b):
    tl = [t for t in tokens if t[4] == line - 1]; return tl[a][1], tl[b][2]
def ntok(line): return len([t for t in tokens if t[4] == line - 1])
L = lambda n: lines_t[n - 1][0]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)


def load(path, work):
    tmp = os.path.join(work, "_tmp_" + os.path.basename(path))
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", "highpass=f=70", "-ar", str(SR), "-ac", "1", tmp])
    _, x = wavfile.read(tmp); return x.astype(np.float32) / 32768


def main(work):
    os.makedirs(work, exist_ok=True)
    N = int((TOTAL + 0.1) * SR); T = np.arange(N) / SR
    rng = np.random.default_rng(117)

    def bp(x, lo, hi, o=4): return sosfilt(butter(o, [lo, hi], btype="band", fs=SR, output="sos"), x)
    def lp(x, hi, o=4): return sosfilt(butter(o, hi, btype="low", fs=SR, output="sos"), x)
    def hp(x, lo, o=4): return sosfilt(butter(o, lo, btype="high", fs=SR, output="sos"), x)
    def idx(t): return int(np.clip(t, 0, N / SR) * SR)

    def env(a, b, att=0.05, rel=0.1):
        e = np.zeros(N, np.float32); i0, i1 = idx(a), idx(b)
        if i1 <= i0: return e
        e[i0:i1] = 1; na, nr = max(1, int(att * SR)), max(1, int(rel * SR))
        e[i0:i0 + na] *= np.linspace(0, 1, na)[: len(e[i0:i0 + na])]
        e[max(i0, i1 - nr):i1] *= np.linspace(1, 0, len(e[max(i0, i1 - nr):i1]))
        return e

    # ---------------- voix du narrateur
    v = load(os.path.join(DATA, "voix_rapide.wav"), work)
    voice = np.zeros(N, np.float32); voice[:min(N, len(v))] = v[:N]

    def radio(seg, drive=2.6, lo=350, hi=3000):
        r = np.tanh(bp(seg, lo, hi) * drive) * 0.6
        crack = (rng.random(len(seg)) < 0.002) * rng.normal(0, 0.3, len(seg))
        return r + crack + hp(rng.normal(0, 0.015, len(seg)), 2500)

    def replace(a, b, proc):
        i0, i1 = idx(a), idx(b); seg = voice[i0:i1]; r = proc(seg)
        f = np.ones(len(seg)); k = int(0.015 * SR); f[:k] = np.linspace(0, 1, k); f[-k:] = np.linspace(1, 0, k)
        voice[i0:i1] = seg * (1 - f) + r * f

    # commandante à l'interphone (« Ice on the wings… ») et « Mayday » saturé
    q7a, q7b = tok_range(7, 6, ntok(7) - 1)
    replace(q7a - 0.04, q7b + 0.1, lambda s: radio(s))
    q9a, q9b = tok_range(9, 0, ntok(9) - 1)
    replace(q9a - 0.04, q9b + 0.1, lambda s: radio(s, 4.0, 400, 2800))

    fx = np.zeros(N, np.float32)

    def add(sig, t, g=1.0):
        i0 = idx(t); n = min(len(sig), N - i0)
        if n > 0: fx[i0:i0 + n] += sig[:n] * g

    def tone(f, d, dec=8.0):
        t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * f * t) * np.exp(-t * dec)

    def boom(d=2.2, f0=70, f1=32):
        t = np.arange(int(d * SR)) / SR; ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR
        return (np.sin(ph) + lp(rng.normal(0, 1, len(t)), 300) * 0.4) * np.exp(-t * 2.2)

    def squelch(d=0.18):
        n = bp(rng.normal(0, 1, int(d * SR)), 800, 5000); return n * np.linspace(1, 0, len(n)) ** 2

    def mic_click():
        return tone(1900, 0.06, 60) * 0.6 + squelch(0.06)[: int(0.06 * SR)] * 0.4

    # contrôleur aérien : radio lointaine, sous la narration
    for k, (t_at, g) in enumerate([(L(10) - 0.1, 0.42), (L(13) - 0.1, 0.42), (L(16) + 0.6, 0.38)]):
        a = load(os.path.join(DATA, f"atc{k + 1}.wav"), work)
        r = radio(a, 3.0, 450, 2600)
        if k == 2:  # le dernier appel s'éloigne pendant le saut
            fadeout = np.clip(1 - (np.arange(len(r)) / SR - 1.6) / 2.2, 0.15, 1); r = r * fadeout
        add(mic_click(), t_at - 0.08, 0.35); add(r, t_at, g)
        add(squelch(0.22), t_at + len(r) / SR, 0.25)
    for qa, qb in [(q7a, q7b), (q9a, q9b)]:
        add(mic_click(), qa - 0.12, 0.35); add(squelch(0.2), qb + 0.08, 0.25)

    # ---------------- ambiances
    brown = np.cumsum(rng.normal(0, 1, N)).astype(np.float32); brown = hp(brown, 20); brown /= np.abs(brown).max()
    jet = lp(brown, 200) * 0.6 + bp(rng.normal(0, 1, N), 200, 900) * 0.08
    whine = 0.02 * np.sin(2 * np.pi * (4200 + 30 * np.sin(2 * np.pi * 0.2 * T)) * T)
    jet = (jet / np.abs(jet).max() + whine)
    door_t = L(16)
    jet_env = np.full(N, 0.13, np.float32)
    jet_env[:idx(L(2))] = np.linspace(0.05, 0.13, idx(L(2)))              # moteurs qui montent au départ
    jet_env[idx(L(8)):idx(door_t)] = 0.19                                   # régime qui s'emballe
    jet_env[idx(door_t):] = 0
    fx += jet * jet_env
    # pluie sur le tarmac
    fx += hp(rng.normal(0, 1, N), 2000) * 0.035 * env(0, L(2) + 0.4, 0.2, 0.6)
    # froid : souffle glacé + craquements de givre
    fx += bp(rng.normal(0, 1, N), 1500, 6000) * 0.025 * env(L(5), L(7), 0.8, 0.4)
    ice = np.zeros(N, np.float32); ice_e = env(L(6), L(7), 0.3, 0.3)
    for t in np.sort(rng.uniform(L(6), L(7), 70)):
        add(bp(rng.normal(0, 1, int(0.02 * SR)), 2500, 9000) * np.exp(-np.arange(int(0.02 * SR)) / SR * 200), t, 0.18 * ice_e[idx(t)])
    # chute : souffle descendant, verres brisés, boom
    t8 = L(8)
    dur = 1.4; tt = np.arange(int(dur * SR)) / SR
    add(bp(rng.normal(0, 1, len(tt)), 300, 3000) * np.exp(-tt * 1.5), t8, 0.25)
    add(boom(2.4, 80, 28), t8, 0.9)
    gl = wt(8, 3)
    for k in range(26):
        f = rng.uniform(2500, 7000); add(tone(f, 0.25, rng.uniform(12, 30)), gl + rng.uniform(0, 0.5), rng.uniform(0.03, 0.08))
    add(hp(rng.normal(0, 1, int(0.3 * SR)), 2500) * np.exp(-np.arange(int(0.3 * SR)) / SR * 12), gl, 0.3)
    # alarmes du cockpit : carillon « master caution » + alarme de décrochage, jusqu'à la porte
    a0 = wt(8, 5)
    t = a0
    while t < door_t:
        add(tone(880, 0.12, 10) + tone(1320, 0.12, 10), t, 0.05); t += 0.9
    stall = np.sign(np.sin(2 * np.pi * 9 * T)) * np.sin(2 * np.pi * 1000 * T)
    fx += lp(stall, 3000) * 0.025 * env(L(9), door_t, 0.05, 0.05)
    # battements de cœur : sac, un seul parachute, la commandante
    t = L(10)
    while t < L(15):
        add(tone(55, 0.35, 14), t, 0.5); add(tone(48, 0.35, 14), t + 0.18, 0.38); t += 60 / 104
    add(boom(1.8, 65, 30), L(11), 0.6)                                   # « Only one. »
    add(boom(1.6, 55, 30), L(13), 0.4)                                   # porte du cockpit
    # A/B : montée + pops
    ra, rb = L(14), L(15)
    pad = sum(np.sin(2 * np.pi * f * T + k) for k, f in enumerate([55, 82.4, 110.3, 164.6]))
    pad = lp(pad, 900) / 4
    rise = np.clip((T - ra) / (rb - ra), 0, 1) ** 1.5 * env(ra, rb, 0.2, 0.05)
    fx += pad * 0.16 * rise
    tA, tB = wt(14, 0), wt(14, 11)
    add(tone(1500, 0.08, 40), tA - 0.05, 0.08); add(tone(1700, 0.08, 40), tB - 0.05, 0.08)
    add(tone(2200, 0.1, 30), L(15), 0.1)                                 # B s'allume
    for k in range(3): add(hp(rng.normal(0, 1, int(0.03 * SR)), 1200) * np.exp(-np.arange(int(0.03 * SR)) / SR * 150), wt(15, 4) + k * 0.22, 0.4)
    # porte qui s'ouvre : explosion d'air puis vent violent
    add(boom(1.5, 90, 35), door_t, 0.8)
    add(hp(rng.normal(0, 1, int(0.5 * SR)), 300) * np.exp(-np.arange(int(0.5 * SR)) / SR * 6), door_t, 0.5)
    roar = bp(rng.normal(0, 1, N), 120, 2500) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.7 * T)) + lp(brown, 150) * 0.5
    wind_env = env(door_t, L(19) + 0.3, 0.05, 0.15) * 0.22
    fx += roar * wind_env
    # le jet s'éloigne sous toi
    fall_a, fall_b = L(18), L(19)
    away = jet * np.clip(1 - (T - fall_a) / (fall_b - fall_a), 0, 1) * env(fall_a, fall_b, 0.05, 0.1)
    fx += lp(away, 600) * 0.15
    # corde coupée : boom puis presque silence, note tenue jusqu'au noir
    add(boom(2.6, 60, 26), wt(19, ntok(19) - 1), 0.9)
    tail = env(wt(19, ntok(19) - 1), TOTAL, 0.3, 0.8)
    fx += (pad * 0.10 + lp(brown, 80) * 0.15) * tail
    fx[idx(TOTAL - 0.05):] = 0

    mix = voice + fx
    mix /= np.abs(mix).max() * 1.12
    wavfile.write(os.path.join(work, "mix.wav"), SR, (mix * 32767).astype(np.int16))
    run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(work, "mix.wav"), "-af", "acompressor=threshold=-20dB:ratio=3:attack=8:release=200:makeup=2,alimiter=limit=0.89,loudnorm=I=-12:TP=-1.0:LRA=9",
         "-ar", str(SR), os.path.join(work, "mix_norm.wav")])
    return os.path.join(work, "mix_norm.wav")


if __name__ == "__main__":
    print(main(sys.argv[1]))
