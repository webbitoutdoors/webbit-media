"""WEBBiT Outdoors sound library: original, synthesized audio beds for social posts.
Every sound here is generated from scratch (noise, oscillators, plucked strings), so there is
nothing to license and nothing for Instagram/YouTube/TikTok to flag."""
import numpy as np, subprocess, os
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 32.0
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)
N = int(SR * DUR)
t = np.arange(N) / SR


def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def noise(n=N): return rng.standard_normal(n)
def env_adsr(n, a, d, s, r):
    a, d, r = int(a * SR), int(d * SR), int(r * SR)
    e = np.full(n, s, float)
    e[:a] = np.linspace(0, 1, a, endpoint=False)
    e[a:a + d] = np.linspace(1, s, d, endpoint=False)
    e[-r:] *= np.linspace(1, 0, r)
    return e
def place(buf, clip, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= len(buf): return
    clip = clip[:len(buf) - i]
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:i + len(clip), 0] += clip * gain * l
    buf[i:i + len(clip), 1] += clip * gain * r
def stereo(mono, width=0.0):
    s = np.stack([mono, mono], 1)
    if width:
        d = int(width * SR)
        s[:, 1] = np.concatenate([np.zeros(d), mono[:-d]])
    return s
def wind(level=1.0, slow=0.07):
    w = lp(noise(), 500)
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * slow * t + rng.random() * 6) * np.sin(2 * np.pi * slow * 0.37 * t + 1.3)
    gust = lp(noise(), 0.4, 1); gust = 0.6 + 0.4 * gust / (np.abs(gust).max() + 1e-9)
    return w * mod * gust * level
def reverb(st, decay=1.8, mix=0.25):
    n = int(SR * decay)
    ir = noise(n) * np.exp(-np.linspace(0, 6, n)); ir = lp(ir, 3500) / np.sqrt(n)
    out = st.copy()
    for c in range(2):
        wet = np.convolve(st[:, c], ir if c == 0 else np.roll(ir, 37))[:len(st)]
        out[:, c] = st[:, c] * (1 - mix) + wet * mix * 6
    return out
def fade(st, fi=1.5, fo=2.0):
    a, b = int(fi * SR), int(fo * SR)
    st[:a] *= np.linspace(0, 1, a)[:, None]; st[-b:] *= np.linspace(1, 0, b)[:, None]
    return st
def write(name, st, lufs):
    st = st / (np.abs(st).max() + 1e-9) * 0.9
    wav = os.path.join(OUT, name + '.wav')
    pcm = (np.clip(st, -1, 1) * 32767).astype('<i2')
    import wave
    with wave.open(wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    m4a = os.path.join(OUT, name + '.m4a')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', f'loudnorm=I={lufs}:TP=-1.5:LRA=11',
                    '-ar', '48000', '-c:a', 'aac', '-b:a', '160k', m4a], check=True)
    os.remove(wav)
    print('wrote', m4a)


# ---------- 1. Texas night: crickets, wind, a distant owl ----------
def texas_night():
    st = stereo(wind(0.5), 0.011)
    for k, (f, rate, pan) in enumerate([(4300, 3.1, -0.6), (4700, 2.6, 0.5), (3900, 3.6, 0.1), (5100, 2.2, -0.2)]):
        chirp = np.zeros(N)
        tt = rng.random() * 0.5
        while tt < DUR:
            for p in range(3):  # three pulses per chirp
                L = int(0.022 * SR)
                s = np.sin(2 * np.pi * f * np.arange(L) / SR) * np.hanning(L)
                i = int((tt + p * 0.032) * SR)
                if i + L < N: chirp[i:i + L] += s
            tt += 1 / rate * (0.9 + rng.random() * 0.2)
        place(st, chirp, 0, 0.12 + 0.03 * k, pan)
    def hoot(at, pan):
        for j, (dl, ln) in enumerate([(0, .28), (.42, .16), (.62, .5)]):
            L = int(ln * SR); tt2 = np.arange(L) / SR
            f = 340 - 20 * j + 15 * np.sin(2 * np.pi * 4 * tt2)
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_adsr(L, .05, .05, .8, .12)
            place(st, lp(s + 0.15 * noise(L), 900), at + dl, 0.25, pan)
    hoot(6.5, 0.7); hoot(21.0, -0.6)
    return fade(reverb(st, 2.4, 0.3))


# ---------- 2. Campfire: crackles, pops, low roar ----------
def campfire():
    roar = lp(noise(), 180) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.2 * t))
    st = stereo(roar * 1.4, 0.007)
    tt = 0.0
    while tt < DUR:
        L = int(SR * (0.003 + rng.random() * 0.012))
        c = lp(hp(noise(L), 1200), 6000) * np.exp(-np.linspace(0, 8, L))
        place(st, c, tt, 0.3 + rng.random() * 0.9, rng.uniform(-0.6, 0.6))
        tt += rng.exponential(0.16)
    for _ in range(14):  # bigger pops
        L = int(SR * 0.05)
        c = bp(noise(L), 700, 5000) * np.exp(-np.linspace(0, 10, L))
        place(st, c, rng.random() * DUR, 2.2, rng.uniform(-0.4, 0.4))
    return fade(reverb(st, 1.2, 0.18))


# ---------- 3. Dawn woods: songbirds, light breeze ----------
def dawn_woods():
    st = stereo(wind(0.35, 0.05), 0.013)
    def bird(at, base, pan, kind):
        if kind == 0:  # whistled descending phrase
            for j in range(rng.integers(3, 6)):
                L = int(0.11 * SR); tt2 = np.arange(L) / SR
                f = base * (1.15 - 0.06 * j) - 600 * tt2
                s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(L)
                place(st, s, at + j * 0.14, 0.22, pan)
        else:  # quick trill
            L = int(0.5 * SR); tt2 = np.arange(L) / SR
            f = base + 500 * np.sin(2 * np.pi * 22 * tt2)
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(L) * (0.6 + 0.4 * np.sin(2 * np.pi * 22 * tt2))
            place(st, s, at, 0.16, pan)
    tt = 0.8
    while tt < DUR - 2:
        bird(tt, rng.uniform(2600, 4200), rng.uniform(-0.8, 0.8), int(rng.random() < 0.35))
        tt += rng.uniform(0.9, 2.6)
    return fade(reverb(st, 2.0, 0.32))


# ---------- 4. Tension: low drone, slow heartbeat, rising shimmer ----------
def tension():
    rise = np.clip(t / DUR, 0, 1)
    drone = sum(np.sin(2 * np.pi * f * t + rng.random()) for f in (55, 55.6, 82.4, 41.2))
    drone = lp(drone + 0.3 * np.sign(np.sin(2 * np.pi * 55 * t)), 260) * (0.6 + 0.4 * rise)
    st = stereo(drone * 0.5, 0.009)
    beat = 60 / (58 + 30 * rise)
    tt = 1.0
    while tt < DUR - 1:
        for dl, g in ((0, 1.0), (0.22, 0.7)):
            L = int(0.18 * SR); tt2 = np.arange(L) / SR
            s = np.sin(2 * np.pi * (60 - 25 * tt2) * tt2) * np.exp(-tt2 * 22)
            place(st, s, tt + dl, 1.1 * g)
        tt += float(np.interp(tt, t, beat))
    shimmer = hp(noise(), 6000) * (rise ** 2) * 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t))
    st += stereo(shimmer, 0.017)
    return fade(reverb(st, 3.0, 0.35), 2.0, 1.0)


# ---------- 5. Trail beat: punchy kick/clap/hats + bass, 100 bpm ----------
def trail_beat():
    bpm = 100; beat = 60 / bpm; st = np.zeros((N, 2))
    def kick():
        L = int(0.35 * SR); tt2 = np.arange(L) / SR
        return np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-tt2 * 30)) / SR) * np.exp(-tt2 * 9)
    def clap():
        L = int(0.25 * SR); s = bp(noise(L), 900, 4000) * np.exp(-np.linspace(0, 12, L))
        for d in (0.01, 0.02): s[int(d * SR):] += s[:L - int(d * SR)] * 0.5
        return s
    def hat(o=False):
        L = int((0.18 if o else 0.05) * SR); return hp(noise(L), 7000) * np.exp(-np.linspace(0, 6 if o else 14, L))
    K, C, H, HO = kick(), clap(), hat(), hat(True)
    bass_notes = [43.65, 43.65, 49.0, 38.89]  # F1 F1 G1 Eb1 (one per bar)
    bar = 0; tt = 0.0
    while tt < DUR:
        for s in range(16):
            at = tt + s * beat / 4
            if s in (0, 6, 10): place(st, K, at, 1.0)
            if s in (4, 12): place(st, C, at, 0.55, 0.05)
            if s % 2 == 0: place(st, H, at, 0.18, -0.3)
            if s == 14: place(st, HO, at, 0.14, 0.3)
            if s in (0, 3, 6, 10, 11):
                f = bass_notes[bar % 4]; L = int(beat / 4 * 1.6 * SR); tt2 = np.arange(L) / SR
                b = (np.sin(2 * np.pi * f * 2 * tt2) + 0.4 * np.sin(2 * np.pi * f * 4 * tt2)) * env_adsr(L, .005, .05, .7, .05)
                place(st, lp(b, 400), at, 0.5)
        tt += 4 * beat; bar += 1
    return fade(st, 0.3, 1.5)


# ---------- 6. Porch picking: fingerpicked steel-string guitar, G D Em C ----------
def porch_picking():
    def pluck(f, dur=2.2, bright=0.5):
        L = int(dur * SR); p = int(SR / f)
        buf = rng.uniform(-1, 1, p); out = np.zeros(L)
        for i in range(L):
            out[i] = buf[i % p]
            buf[i % p] = 0.996 * (bright * buf[i % p] + (1 - bright) * buf[(i + 1) % p]) if True else 0
        return lp(out, 5000) * env_adsr(L, .002, .1, .9, .4)
    chords = {'G': [98.0, 123.47, 146.83, 196.0, 246.94, 392.0], 'D': [146.83, 220.0, 293.66, 369.99],
              'Em': [82.41, 123.47, 164.81, 196.0, 246.94, 329.63], 'C': [130.81, 164.81, 196.0, 261.63, 329.63]}
    cache = {}
    def note(f):
        if f not in cache: cache[f] = pluck(f)
        return cache[f]
    bpm = 88; e8 = 60 / bpm / 2; st = np.zeros((N, 2)); tt = 0.4
    prog = ['G', 'D', 'Em', 'C']; i = 0
    pattern = [0, 3, 2, 4, 1, 3, 2, 4]  # travis-ish
    while tt < DUR - 1:
        ch = chords[prog[i % 4]]
        for k, idx in enumerate(pattern):
            f = ch[min(idx, len(ch) - 1)]
            place(st, note(f), tt + k * e8 + rng.uniform(0, 0.012), 0.35 if idx else 0.5, -0.25 + 0.12 * idx)
        tt += 8 * e8; i += 1
    return fade(reverb(st, 1.6, 0.22), 0.2, 2.5)


# ---------- 7. Storm on the lease: rain, distant thunder ----------
def storm():
    rain = hp(noise(), 1200) * 0.25 + bp(noise(), 300, 1800) * 0.25
    st = stereo(rain, 0.005)
    tt = 0.0
    while tt < DUR:  # individual drops
        L = int(0.01 * SR); d = bp(noise(L), 2000, 8000) * np.exp(-np.linspace(0, 10, L))
        place(st, d, tt, rng.uniform(0.2, 0.6), rng.uniform(-0.9, 0.9)); tt += rng.exponential(0.015)
    for at in (5.0, 17.5, 26.0):
        L = int(4.5 * SR); tt2 = np.arange(L) / SR
        th = lp(noise(L), 120, 3) * (np.exp(-tt2 * 0.9) * (1 - np.exp(-tt2 * 12)))
        th *= 1 + 0.6 * (lp(noise(L), 3, 1) > 0)
        place(st, th, at, 9.0, rng.uniform(-0.3, 0.3))
    return fade(reverb(st, 2.2, 0.2))


if __name__ == '__main__':
    import sys
    jobs = {'texas-night': (texas_night, -20), 'campfire': (campfire, -20), 'dawn-woods': (dawn_woods, -20),
            'tension': (tension, -18), 'trail-beat': (trail_beat, -16), 'porch-picking': (porch_picking, -17),
            'storm': (storm, -19)}
    for name in (sys.argv[1:] or jobs):
        fn, lufs = jobs[name]
        write(name, fn(), lufs)
