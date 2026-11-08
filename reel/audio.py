"""Original music + sound design for the Novi AI reel (all synthesized, royalty-free).
Writes music.wav, sfx.wav and soundtrack.wav (mastered to -14 LUFS) next to this file."""
import numpy as np, soundfile as sf, pyloudnorm as pyln, os
from scipy import signal
from pedalboard import Pedalboard, Reverb, Delay, Compressor, Limiter, LadderFilter, HighpassFilter, LowpassFilter, Chorus, Distortion, Gain

SR = 48000; DUR = 22.6; N = int(SR * DUR); BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT
rng = np.random.default_rng(11)
here = os.path.dirname(os.path.abspath(__file__))

def buf(): return np.zeros((2, N), np.float32)
def place(dst, x, t, gain=1.0, pan=0.0):
    x = np.asarray(x, np.float32)
    if x.ndim == 1: x = np.stack([x * np.sqrt(.5 * (1 - pan)) * 1.414, x * np.sqrt(.5 * (1 + pan)) * 1.414])
    i = int(t * SR); n = min(x.shape[1], N - i)
    if n > 0: dst[:, i:i + n] += x[:, :n] * gain
def env(n, a, d, s=0.0, r=None):
    t = np.arange(n) / SR; e = np.minimum(t / max(a, 1e-4), 1.0)
    e = e * (s + (1 - s) * np.exp(-np.maximum(t - a, 0) / max(d, 1e-4)))
    return e
def fx(x, board, tail=0.0):
    x = np.asarray(x, np.float32)
    if tail: x = np.concatenate([x, np.zeros((x.shape[0], int(tail * SR)), np.float32)] if x.ndim == 2 else [x, np.zeros(int(tail * SR), np.float32)], axis=-1)
    return board(x, SR)
def noise(n): return rng.standard_normal(n).astype(np.float32)
def bp(x, lo, hi, order=2): return signal.sosfilt(signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x).astype(np.float32)
def hp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'highpass', fs=SR, output='sos'), x).astype(np.float32)
def lp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'lowpass', fs=SR, output='sos'), x).astype(np.float32)
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
def sweep_sine(f0, f1, dur, curve=3.0):
    n = int(dur * SR); k = np.linspace(0, 1, n); f = f1 + (f0 - f1) * np.exp(-k * curve * 3)
    return np.sin(2 * np.pi * np.cumsum(f) / SR).astype(np.float32)
def saw(f, n, detune=0.0, phase=None):
    t = np.arange(n) / SR; ph = rng.random() if phase is None else phase
    return (2 * ((t * f * (1 + detune) + ph) % 1) - 1).astype(np.float32)

# ---------------------------------------------------------------- music
# A minor-ish pop: Am F C G per bar (2 s), starting at t=0
PROG = [[57, 60, 64], [53, 57, 60], [48, 55, 60, 64], [55, 59, 62]]
ROOT = [45, 41, 48, 43]
def chord_at(t): return int(t // BAR) % 4

def supersaw(f, n, voices=7, spread=0.012):
    out = np.zeros(n, np.float32)
    for v in range(voices):
        d = (v - (voices - 1) / 2) / ((voices - 1) / 2) * spread
        out += saw(f, n, d) * (1.0 if v == voices // 2 else 0.6)
    return out / voices

music = buf()
# pads: one note set per bar, stereo, filtered, with section-dependent cutoff
pad = buf()
for b in range(12):
    t0 = b * BAR
    if t0 >= DUR: break
    n = int(BAR * SR) + int(0.6 * SR)
    L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
    for m in PROG[b % 4]:
        L += supersaw(mtof(m + 12), n); R += supersaw(mtof(m + 12), n)
    e = env(n, 0.25, 9.0, 1.0) * np.clip((n - np.arange(n)) / (0.6 * SR), 0, 1)
    place(pad, np.stack([L * e, R * e]), t0, 0.22)
cut = np.interp(np.arange(N) / SR, [0, 1.9, 2.0, 18.4, 18.95, 22.6], [500, 2200, 2600, 3400, 6000, 1400])
# block-wise lowpass to follow the cutoff curve
blk = 2400
for i in range(0, N, blk):
    c = float(cut[i])
    sos = signal.butter(2, c, 'lowpass', fs=SR, output='sos')
    pad[:, i:i + blk] = signal.sosfilt(sos, pad[:, max(0, i - 2048):i + blk])[:, -min(blk, N - i):]
pad = fx(pad, Pedalboard([Chorus(rate_hz=0.4, depth=0.3, mix=0.4), Reverb(room_size=0.8, wet_level=0.35, dry_level=0.8, width=1.0)]))[:, :N]

# drums
kick = sweep_sine(170, 44, 0.42, 2.2) * env(int(.42 * SR), 0.002, 0.18)
kick[:200] += noise(200) * np.linspace(.6, 0, 200)
kick = np.tanh(kick * 1.6) * 0.9
def clap():
    n = int(.35 * SR); x = np.zeros(n, np.float32)
    for k, d in enumerate([0, .009, .018, .028]):
        i = int(d * SR); m = n - i; x[i:] += bp(noise(m), 900, 5200) * env(m, .001, .05 if k < 3 else .16) * (0.8 if k < 3 else 1)
    return x
def hat(open_=False):
    n = int((.22 if open_ else .06) * SR); return hp(noise(n), 7500, 4) * env(n, .001, .09 if open_ else .018)
drums = buf(); kicks = []
for b in range(int(DUR / BEAT) + 1):
    t = b * BEAT
    groove = 2.0 <= t < 18.45; outro = t >= 18.95
    if groove or (outro and t < 21.0 and b % 2 == 0):
        place(drums, kick, t, 0.95); kicks.append(t)
    if groove and t >= 4.0 and b % 2 == 1: place(drums, fx(clap(), Pedalboard([Reverb(room_size=.35, wet_level=.25)])), t, 0.42)
    if groove:
        place(drums, hat(), t + BEAT / 2, 0.20, 0.3)
        if t >= 7.5:
            place(drums, hat(), t + BEAT / 4, 0.09, -0.3); place(drums, hat(), t + 3 * BEAT / 4, 0.09, -0.3)
# fill into 14.0 and into 18.95
for k in range(8): place(drums, clap(), 13.5 + k * BEAT / 8, 0.12 + k * 0.03)
for k in range(8): place(drums, sweep_sine(220, 80, .12) * env(int(.12 * SR), .001, .05), 18.45 + k * BEAT / 8, 0.25)

# sidechain envelope from kicks
sc = np.ones(N, np.float32)
for t in kicks:
    i = int(t * SR); n = min(int(.32 * SR), N - i)
    k = np.arange(n) / SR; sc[i:i + n] = np.minimum(sc[i:i + n], 1 - 0.65 * np.exp(-k / 0.09))

# bass: root in 8th notes with sidechain
bass = np.zeros(N, np.float32)
for b in range(int(DUR / (BEAT / 2))):
    t = b * BEAT / 2
    if not (2.0 <= t < 18.45 or 18.95 <= t < 21.5): continue
    f = mtof(ROOT[chord_at(t)] - 12); n = int(BEAT / 2 * SR * .95)
    x = np.sin(2 * np.pi * f * np.arange(n) / SR) + 0.25 * np.sin(4 * np.pi * f * np.arange(n) / SR) + 0.12 * lp(saw(f, n), 600)
    bass[int(t * SR):int(t * SR) + n] += (x * env(n, .004, .25, .6)).astype(np.float32)[: N - int(t * SR)]
bass = np.tanh(bass * 1.3) * 0.5

# pluck arpeggio (16ths) from 7.5 s, with ping-pong-ish delay
arp = buf()
pat = [0, 1, 2, 1, 2, 0, 1, 2]
for b in range(int(DUR / (BEAT / 4))):
    t = b * BEAT / 4
    if not (7.5 <= t < 18.45 or 19.3 <= t < 21.6): continue
    ch = PROG[chord_at(t)]; m = ch[pat[b % 8] % len(ch)] + 24
    n = int(.3 * SR); f = mtof(m)
    x = (saw(f, n, 0, 0) * .6 + np.sign(np.sin(2 * np.pi * f * np.arange(n) / SR)) * .25) * env(n, .002, .07)
    x = lp(x, 3800)
    place(arp, x, t, 0.11 if t < 18 else 0.08, 0.35 if b % 2 else -0.35)
arp = fx(arp, Pedalboard([Delay(delay_seconds=BEAT * .75, feedback=.3, mix=.25), Reverb(room_size=.5, wet_level=.2)]))[:, :N]

# intro riser (0-0.9) and pre-drop riser (13.4-14) and big end swell
def riser(dur, f0=300, f1=4000, amt=1.0):
    n = int(dur * SR); k = np.linspace(0, 1, n)
    x = noise(n); out = np.zeros(n, np.float32); step = 1200
    for i in range(0, n, step):
        fc = f0 * (f1 / f0) ** k[i]; out[i:i + step] = bp(x[max(0, i - 600):i + step], fc * .7, min(fc * 1.4, 20000))[-min(step, n - i):]
    return out * (k ** 2) * amt
music += pad
music += np.stack([bass, bass]) * 1.0
music *= np.stack([sc, sc])
music += arp * np.stack([sc, sc]) ** .5
music += drums
place(music, riser(1.9, 200, 5000), 0.0, 0.18)
place(music, riser(0.6, 500, 7000), 13.4, 0.18)
place(music, riser(0.5, 400, 9000), 18.45, 0.22)
# final chord sustain fade
fade = np.ones(N, np.float32); i0 = int(21.2 * SR); fade[i0:] = np.linspace(1, 0, N - i0) ** 1.5
music *= fade

# ---------------------------------------------------------------- sound effects
sfx = buf()
def pop(f=900, dur=.12, drop=.5, g=1.0):
    n = int(dur * SR); k = np.arange(n) / SR; fr = f * (1 - drop * (1 - np.exp(-k / .02)))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(n, .001, dur / 4) * g
def tick(f=3200, dur=.03):
    n = int(dur * SR); return (bp(noise(n), f * .7, f * 1.3) * env(n, .0005, .006) + np.sin(2 * np.pi * f * .5 * np.arange(n) / SR) * env(n, .0005, .004) * .5).astype(np.float32)
def bell(f, dur=1.2, bright=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * 3.5 * t) * 2.0 * bright * np.exp(-t / .15)
    return (np.sin(2 * np.pi * f * t + mod) * env(n, .002, dur / 3) + .3 * np.sin(2 * np.pi * f * 2 * t) * env(n, .001, .15)).astype(np.float32)
def chime(notes, gap=.06, g=1.0):
    n = int((len(notes) * gap + 1.5) * SR); x = np.zeros(n, np.float32)
    for i, m in enumerate(notes):
        b = bell(mtof(m), 1.4); j = int(i * gap * SR); x[j:j + len(b)] += b[:n - j] * (0.85 ** i)
    return x * g
def whoosh(dur=.5, f0=400, f1=2500, peak=.6, g=1.0):
    n = int(dur * SR); k = np.linspace(0, 1, n); x = noise(n); out = np.zeros(n, np.float32); step = 1024
    for i in range(0, n, step):
        fc = f0 * (f1 / f0) ** k[i]; out[i:i + step] = bp(x[max(0, i - 512):i + step], fc * .6, min(fc * 1.6, 20000))[-min(step, n - i):]
    e = np.where(k < peak, (k / peak) ** 2, ((1 - k) / (1 - peak)) ** 1.5)
    return out * e * g
def stereo_whoosh(dur, f0, f1, peak, g, pan_from=-.8, pan_to=.8):
    w = whoosh(dur, f0, f1, peak, g); p = np.linspace(pan_from, pan_to, len(w))
    return np.stack([w * np.sqrt((1 - p) / 2) * 1.4, w * np.sqrt((1 + p) / 2) * 1.4])
def impact(g=1.0, size=1.0):
    n = int(1.6 * SR); sub = sweep_sine(110, 32, 1.6, 1.2) * env(n, .002, .45 * size)
    crack = lp(noise(int(.25 * SR)), 5000) * env(int(.25 * SR), .001, .05)
    x = np.tanh(sub * 1.8) * .9; x[:len(crack)] += crack * .6
    return x * g
def shutter():
    x = np.zeros(int(.2 * SR), np.float32)
    for d, f in [(0, 2500), (.055, 1800)]:
        n = int(.05 * SR); i = int(d * SR); x[i:i + n] += bp(noise(n), f * .5, f * 2) * env(n, .0005, .01)
    return x
def boing():
    n = int(.45 * SR); t = np.arange(n) / SR; f = 260 + 220 * (1 - np.exp(-t / .05)) + 25 * np.sin(2 * np.pi * 14 * t) * np.exp(-t / .2)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .003, .12)
def hum(dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = 520 + 260 * t / dur
    x = (np.sin(2 * np.pi * np.cumsum(f) / SR) * .5 + bp(noise(n), 2000, 6000) * .3) * np.sin(np.pi * t / dur) ** .5
    return x * (0.7 + 0.3 * np.sin(2 * np.pi * 18 * t))
def sparkle(dur=1.0, dens=40):
    n = int(dur * SR); x = np.zeros(n, np.float32); r = np.random.default_rng(5)
    for _ in range(dens):
        f = r.uniform(3000, 9000); j = int(r.uniform(0, dur * .8) * SR); m = int(.08 * SR)
        x[j:j + m] += (np.sin(2 * np.pi * f * np.arange(m) / SR) * env(m, .001, .02))[:n - j] * r.uniform(.2, .6)
    return x * np.linspace(1, .3, n)

def A(*xs):
    xs=[np.asarray(x,np.float32) for x in xs]
    if any(x.ndim==2 for x in xs): xs=[x if x.ndim==2 else np.stack([x,x]) for x in xs]
    n=max(x.shape[-1] for x in xs); out=np.zeros(xs[0].shape[:-1]+(n,),np.float32)
    for x in xs: out[...,:x.shape[-1]]+=x
    return out
RV = Pedalboard([Reverb(room_size=.55, wet_level=.28, dry_level=.9, width=1.0)])
RVbig = Pedalboard([Reverb(room_size=.85, wet_level=.35, dry_level=.85, width=1.0)])
def S_(x, t, g=1.0, pan=0.0, board=RV):
    x = np.asarray(x, np.float32)
    if x.ndim == 1: x = np.stack([x * np.sqrt((1 - pan) / 2) * 1.414, x * np.sqrt((1 + pan) / 2) * 1.414])
    place(sfx, fx(x, board, tail=.8), t, g)

# scene 1
S_(A(riser(0.9, 800, 9000), sparkle(0.9, 25) * .5), 0.0, .5)
S_(impact(1.0, 1.0), 0.9, .75, board=RVbig)
S_(stereo_whoosh(.55, 3000, 400, .1, .8), 0.9, .35)
S_(chime([84, 88, 91, 96], .07), 1.0, .30, board=RVbig)
for i in range(7): S_(pop(1300 + i * 90, .07, .4), 1.22 + i * .045, .12, pan=(i - 3) / 5)
S_(whoosh(.35, 1500, 5000, .5), 1.55, .12)
# scene 2-3
S_(stereo_whoosh(.7, 250, 1800, .6, 1.0, .3, -.1), 1.95, .45)
S_(A(tick(2600, .04), pop(700, .09, .3, .8)), 3.5, .55)
S_(stereo_whoosh(.35, 600, 3000, .5, 1.0, .8, -.8), 3.8, .3)
S_(np.concatenate([bell(mtof(96), .09, .3), np.zeros(int(.03 * SR)), bell(mtof(96), .12, .3)]), 4.25, .15)
for i, d in enumerate([0, .03, .06, .09]): S_(tick(4200, .02), 4.6 + d, .18, pan=[-.5, .5, -.4, .4][i])
S_(hum(1.2), 4.95, .18)
for i, t in enumerate([5.25, 5.37, 5.47, 5.62, 5.86]): S_(pop(1800 + i * 160, .06, .2), t, .16, pan=-.3 + i * .15)
S_(shutter(), 6.28, .75)
S_(pop(950, .1, .3), 6.7, .2)
# scene 4
S_(A(stereo_whoosh(.6, 200, 4000, .75, 1.0, 0, 0), riser(.4, 1000, 9000)), 7.1, .5)
S_(impact(.6, .6), 7.55, .35)
for a, b in [(7.95, 8.4), (8.5, 8.85), (8.95, 9.3)]:
    for k, t in enumerate(np.arange(a, b, .045)): S_(tick(2600 + (k % 3) * 300, .025), t, .12, pan=((k % 5) - 2) / 6)
for i, t in enumerate([8.42, 8.87, 9.32]): S_(bell(mtof(84 + [0, 4, 7][i]), .5), t, .16)
S_(chime([79, 84, 88], .05), 9.32, .2)
for i in range(5):
    t0 = 9.42 + i * .2; S_(whoosh(.18, 1200, 4000, .4), t0, .08); ok = [1, 1, 0, 0, 1][i]
    S_(pop(1500 if ok else 420, .1, .2 if ok else .45, 1), t0 + .2, .26 if ok else .32)
S_(A(pop(330, .22, .5), pop(250, .25, .5)), 10.72, .22)
# scene 5
S_(stereo_whoosh(.4, 300, 3500, .8, 1.0, .9, -.9), 11.4, .55)
S_(impact(.8, .7), 11.86, .6, board=RVbig)
S_(np.concatenate([bell(mtof(76), .22, .4), bell(mtof(72), .5, .4)]), 12.0, .2)
S_(pop(700, .12, .4), 11.9, .25)
for i in range(3): S_(pop(900 + i * 120, .08, .35), 12.15 + i * .1, .2)
S_(boing(), 12.45, .32)
S_(pop(1100, .1, .3), 12.78, .22)
S_(stereo_whoosh(.4, 300, 1500, .7, 1.0, 0, 0), 13.2, .25)
# scene 6
S_(A(stereo_whoosh(.9, 700, 6000, .7, 1.0, -.9, .9), sparkle(.9, 30) * .4), 13.6, .32)
S_(A(tick(2600, .04), pop(700, .09, .3, .8)), 14.55, .5)
S_(stereo_whoosh(.45, 400, 2500, .6, 1.0, 0, 0), 14.8, .35)
S_(pop(800, .11, .35), 15.25, .22)
for i in range(3):
    t0 = 15.9 + i * .28; S_(stereo_whoosh(.3, 700, 3500, .6, 1.0, .8, .1), t0, .25)
    S_(bell(mtof(88 + [0, 3, 7][i]), .6), t0 + .32, .17)
# scene 7
S_(A(riser(.5, 300, 9000), whoosh(.5, 3000, 300, .9)), 18.45, .5)
S_(impact(1.2, 1.3), 18.95, .85, board=RVbig)
S_(sparkle(1.4, 60), 18.95, .35, board=RVbig)
for i, d in enumerate([.09, 0, .18]): S_(pop(600 + i * 150, .12, .35), 19.0 + d, .25, pan=[-.6, 0, .6][i])
S_(chime([84, 88, 91, 96, 100], .06), 19.3, .28, board=RVbig)
S_(A(pop(1000, .12, .3), tick(3000)), 19.85, .3)
for t in [20.3, 21.1]: S_(sparkle(.5, 10), t, .25)

# ---------------------------------------------------------------- mix + master
music = music.astype(np.float32); sfx = sfx.astype(np.float32)
sf.write(os.path.join(here, 'music.wav'), (music / max(1e-6, np.abs(music).max()) * .9).T, SR)
sf.write(os.path.join(here, 'sfx.wav'), (sfx / max(1e-6, np.abs(sfx).max()) * .9).T, SR)
print('music LUFS', round(pyln.Meter(SR).integrated_loudness(music.T),1), 'sfx LUFS', round(pyln.Meter(SR).integrated_loudness(sfx.T),1))
mix = music * 0.85 + sfx * 0.75
mix = Pedalboard([HighpassFilter(28), Compressor(threshold_db=-16, ratio=2.5, attack_ms=10, release_ms=120)])(mix, SR)
from scipy.ndimage import minimum_filter1d, uniform_filter1d
def limit(x, ceil_db=-1.2):
    c = 10 ** (ceil_db / 20); g = np.minimum(1.0, c / np.maximum(np.abs(x).max(axis=0), 1e-9))
    g = uniform_filter1d(minimum_filter1d(g, int(.006 * SR)), int(.003 * SR))
    return np.clip(x * g, -c, c).astype(np.float32)
meter = pyln.Meter(SR); lufs = meter.integrated_loudness(mix.T)
for _ in range(4):
    mix = limit(mix * 10 ** ((-14 - meter.integrated_loudness(mix.T)) / 20))
mix = mix[:, :int(22.0 * SR)]
fo = int(.15 * SR); mix[:, -fo:] *= np.linspace(1, 0, fo)
print('LUFS before/after:', round(lufs, 1), round(meter.integrated_loudness(mix.T), 1), 'peak', round(20 * np.log10(np.abs(mix).max()), 2))
sf.write(os.path.join(here, 'soundtrack.wav'), mix.T, SR, subtype='PCM_24')
