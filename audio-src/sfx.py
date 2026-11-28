# Saving Mr. Saymaz: the sound-effect sprite. Musical cues are played on the FluidR3 GM sound font
# (MIT licence) through fluidsynth; impacts, whooshes, splashes and growls are synthesized here.
# Output: one mono WAV with every sound one after another, and a JSON map name -> [offset, duration].
import numpy as np, scipy.signal as ss, subprocess, wave, os, json, sys, mido

SR = 44100
OUT = sys.argv[1]
SF2 = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
rng = np.random.default_rng(7)
os.makedirs(OUT, exist_ok=True)

def n_(d): return int(round(d * SR))
def silence(d): return np.zeros(n_(d))
def tt(d): return np.arange(n_(d)) / SR
def noise(d): return rng.standard_normal(n_(d))
def sos_f(kind, f, order=2):
    return ss.butter(order, f, btype=kind, fs=SR, output='sos')
def lp(x, f, o=2): return ss.sosfilt(sos_f('lowpass', f, o), x)
def hp(x, f, o=2): return ss.sosfilt(sos_f('highpass', f, o), x)
def bp(x, lo, hi, o=2): return ss.sosfilt(sos_f('bandpass', [lo, hi], o), x)
def expdec(d, tau, attack=0.003):
    t = tt(d); e = np.exp(-t / tau)
    a = n_(attack)
    if a > 1: e[:a] *= np.linspace(0, 1, a)
    return e
def env_ar(d, a, r_tau, hold=0.0):
    t = tt(d); e = np.ones_like(t)
    e[t < a] = t[t < a] / a
    m = t > a + hold
    e[m] = np.exp(-(t[m] - a - hold) / r_tau)
    return e
def sweep(f0, f1, d, kind='exp'):
    t = tt(d)
    f = f0 * (f1 / f0) ** (t / d) if kind == 'exp' else f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def place(base, x, at):
    i = n_(at); end = min(len(base), i + len(x))
    base[i:end] += x[:end - i]
    return base
def norm(x, peak=0.9):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x
def fade_out(x, d=0.03):
    k = n_(d); x = x.copy(); x[-k:] *= np.linspace(1, 0, k); return x
def tvbp(x, fc_fn, width=0.5):
    """Time-varying band-pass: keep a band (in octaves, `width`) around fc(t) using an STFT mask."""
    f, t, Z = ss.stft(x, fs=SR, nperseg=1024, noverlap=768)
    fc = np.maximum(40, fc_fn(t))[None, :]
    lf = np.log2(np.maximum(f[:, None], 1) / fc)
    mask = np.exp(-0.5 * (lf / width) ** 2)
    _, y = ss.istft(Z * mask, fs=SR, nperseg=1024, noverlap=768)
    return y[:len(x)]
def verb(x, amount=0.25, tau=0.35, d=0.9):
    """A small synthetic room: convolve with decaying noise."""
    ir = noise(d) * np.exp(-tt(d) / tau); ir = lp(ir, 5000); ir /= np.sqrt((ir ** 2).sum())
    wet = ss.fftconvolve(x, ir)
    dry = np.zeros(len(wet)); dry[:len(x)] = x
    return dry + amount * wet
def bell(f0, d, ratios, amps, taus):
    t = tt(d); y = np.zeros_like(t)
    for r, a, tau in zip(ratios, amps, taus): y += a * np.sin(2 * np.pi * f0 * r * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    a = n_(0.002); y[:a] *= np.linspace(0, 1, a)
    return y

# ---------- fluidsynth cues: one MIDI file, each cue 8 s apart ----------
CUE_GAP = 8.0
cues = {}
def cue(name, notes, length):
    cues[name] = (notes, length)
# notes: (t, dur, channel, program, midi, velocity) with times in seconds
cue('cel_d6', [(0, .9, 0, 8, 86, 100), (0, .9, 1, 9, 93, 70)], 1.2)
for i, m in enumerate([86, 88, 90, 93]):
    cue(f'cel_{i}', [(0, .6, 0, 8, m, 90)], 0.9)
cue('harp_gliss', [(k * 0.032, .5, 0, 46, m, 70 + k) for k, m in enumerate([62, 64, 66, 67, 69, 71, 73, 74, 76, 78, 79, 81, 83, 85, 86])], 1.4)
cue('card_harp', [(k * 0.03, .45, 0, 46, m, 66 + k) for k, m in enumerate([50, 52, 53, 55, 57, 58, 60, 62, 64, 65, 67, 69, 70, 72, 74])] +
    [(0.45, 1.0, 1, 8, m, 80) for m in (74, 77, 81)], 1.6)
cue('correct', [(0, .5, 0, 8, 86, 96), (0.08, .5, 0, 8, 90, 96), (0.16, .8, 0, 8, 93, 100), (0.16, .8, 1, 9, 98, 70),
                (0.16, .9, 2, 46, 62, 80), (0.16, .9, 2, 46, 66, 80), (0.16, .9, 2, 46, 69, 80)], 1.2)
cue('first', [(0, .5, 0, 8, 86, 100), (0.07, .5, 0, 8, 90, 100), (0.14, .5, 0, 8, 93, 100), (0.21, 1.0, 0, 8, 98, 110), (0.21, 1.0, 1, 9, 105, 80),
              (0.21, 1.1, 2, 46, 62, 86), (0.21, 1.1, 2, 46, 66, 86), (0.21, 1.1, 2, 46, 69, 86), (0.21, 1.1, 2, 46, 74, 86), (0.21, 1.4, 9, 0, 51, 60)], 1.6)
cue('wrong', [(0, .3, 0, 45, 50, 96), (0.17, .45, 0, 45, 49, 90), (0.17, .45, 1, 70, 37, 62)], 0.9)
cue('meter', [(k * 0.065, .45, 0, 8, m, 92) for k, m in enumerate([74, 77, 81, 86])] + [(0.28, .9, 1, 9, 98, 74)], 1.1)
cue('treasure', [(k * 0.08, .6, 0, 9, m, 96 - k * 4) for k, m in enumerate([98, 93, 90, 86, 81])] +
    [(0.05, 1.2, 1, 46, m, 76) for m in (62, 66, 69, 74)], 1.6)
cue('timp_hit', [(0, 1.2, 0, 47, 38, 127), (0, 1.6, 9, 0, 49, 110)], 1.8)
cue('timp_soft', [(0, .8, 0, 47, 38, 76)], 0.9)
cue('crash', [(0, 1.6, 9, 0, 57, 100)], 1.8)
cue('win', [(0, .14, 0, 56, 69, 100), (0.15, .14, 0, 56, 69, 100), (0.3, .14, 0, 56, 69, 104), (0.45, 1.5, 0, 56, 74, 112),
            (0.45, 2.2, 1, 61, 62, 96), (0.45, 2.2, 1, 61, 66, 96), (0.45, 2.2, 1, 61, 69, 96),
            (0.45, 2.6, 2, 48, 50, 90), (0.45, 2.6, 2, 48, 62, 84), (0.45, 2.6, 2, 48, 74, 80), (0.45, 2.6, 2, 48, 78, 80),
            (0.45, .9, 3, 9, 86, 100), (0.55, .9, 3, 9, 90, 100), (0.65, .9, 3, 9, 93, 100), (0.75, 1.4, 3, 9, 98, 104),
            (0.45, 2.4, 9, 0, 49, 110)] + [(k * 0.05, .06, 4, 47, 38, 60 + k * 6) for k in range(9)] + [(0.45, 1.0, 4, 47, 38, 120),
            (1.95, 1.8, 5, 60, 62, 96), (1.95, 1.8, 5, 60, 69, 96), (1.95, 1.8, 5, 60, 74, 100)], 4.6)
cue('lose', [(0, .55, 0, 48, 69, 90), (0.55, .55, 0, 48, 65, 88), (1.1, 1.6, 0, 48, 62, 86),
             (0, 2.8, 1, 48, 50, 76), (0, 2.8, 1, 48, 45, 70), (1.1, 1.9, 2, 60, 50, 80), (1.1, 1.9, 2, 60, 57, 76),
             (2.0, 1.2, 3, 47, 38, 70), (2.12, 1.0, 3, 47, 38, 60)], 3.6)
cue('start', [(0, .3, 0, 60, 62, 100), (0.3, .3, 0, 60, 69, 104), (0.6, 1.2, 0, 60, 74, 112),
              (0, .5, 1, 47, 38, 110), (0.3, .5, 1, 47, 45, 104), (0.6, 1.2, 1, 47, 38, 124),
              (0.6, 1.6, 2, 48, 50, 84), (0.6, 1.6, 2, 48, 62, 84), (0.6, 1.6, 2, 48, 69, 84), (0.6, 1.8, 9, 0, 49, 96)], 2.6)

def render_cues():
    mid = mido.MidiFile(ticks_per_beat=1000)
    tr = mido.MidiTrack(); mid.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=1000000, time=0))   # 60 bpm: 1 tick = 1 ms
    ev = []
    for ch in range(16):
        ev.append((0, -2, mido.Message('control_change', channel=ch, control=91, value=46)))
        ev.append((0, -2, mido.Message('control_change', channel=ch, control=93, value=0)))
    order = list(cues.keys())
    for i, name in enumerate(order):
        base = i * CUE_GAP; notes, _ = cues[name]
        progs = {}
        for (t, d, ch, prog, m, v) in notes:
            if ch != 9 and progs.get(ch) != prog:
                progs[ch] = prog; ev.append((int((base) * 1000) + 0, -1, mido.Message('program_change', channel=ch, program=prog)))
        for (t, d, ch, prog, m, v) in notes:
            t0 = int(round((base + 0.05 + t) * 1000)); t1 = int(round((base + 0.05 + t + d) * 1000))
            ev.append((t0, 1, mido.Message('note_on', channel=ch, note=m, velocity=v)))
            ev.append((t1, 0, mido.Message('note_off', channel=ch, note=m, velocity=0)))
    ev.sort(key=lambda x: (x[0], x[1]))
    last = 0
    for t, _, m in ev: tr.append(m.copy(time=t - last)); last = t
    tr.append(mido.MetaMessage('end_of_track', time=int(CUE_GAP * 1000)))
    mp, wp = os.path.join(OUT, 'cues.mid'), os.path.join(OUT, 'cues.wav')
    mid.save(mp)
    subprocess.run(['fluidsynth', '-ni', '-g', '0.6', '-r', str(SR), '-F', wp, SF2, mp], check=True, capture_output=True)
    w = wave.open(wp); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    a = a.reshape(-1, w.getnchannels()).mean(axis=1)
    out = {}
    for i, name in enumerate(order):
        b = n_(i * CUE_GAP); out[name] = a[b: b + n_(cues[name][1] + 0.05)].copy()
    return out

FS = render_cues()

# ---------- the sounds ----------
S = {}
# Crystal match: a glassy chime with a tiny shatter, four pitches (D6 E6 F#6 A6), with a celesta layer.
for i, f0 in enumerate([1175, 1319, 1480, 1760]):
    d = 0.6
    y = bell(f0, d, [1, 2.0, 2.76, 4.07, 5.4], [1, .3, .32, .15, .08], [.26, .16, .11, .07, .05]) * 0.55
    cel = FS[f'cel_{i}'][:n_(d)]; y[:len(cel)] += norm(cel, 0.5)
    shatter = bp(noise(0.12), 2500, 9000) * expdec(0.12, 0.022); y = place(y, shatter * 0.5, 0)
    pop = sweep(240, 110, 0.07) * expdec(0.07, 0.02); y = place(y, pop * 0.45, 0)
    for k in range(4):
        tk = bell(rng.uniform(3200, 7200), 0.12, [1], [1], [0.03]); y = place(y, tk * 0.14, rng.uniform(0.02, 0.16))
    S[f'match{i + 1}'] = norm(verb(y, 0.18, 0.25, 0.5), 0.85)
# Swap: a quick airy whoosh with a soft tick.
d = 0.22; y = tvbp(noise(d), lambda t: 700 * (5 ** np.clip(t / 0.16, 0, 1)), 0.6) * env_ar(d, 0.03, 0.05)
y = place(y, bell(2600, 0.03, [1], [1], [0.006]) * 0.25, 0); S['swap'] = norm(y, 0.55)
# Select: a tiny tick.
S['select'] = norm(bell(2200, 0.06, [1, 2.7], [1, .3], [0.012, 0.006]) + lp(noise(0.06), 3000) * expdec(0.06, 0.004) * 0.3, 0.4)
# No match: two soft wooden bonks.
y = silence(0.38)
for at, f0, f1 in [(0, 330, 230), (0.12, 270, 190)]:
    b = sweep(f0, f1, 0.12) * expdec(0.12, 0.035) + lp(noise(0.12), 1200) * expdec(0.12, 0.006) * 0.4
    y = place(y, b, at)
S['nomatch'] = norm(y, 0.6)
# Power created: a rising shimmer, a harp glissando and a bright chime.
d = 1.25; y = tvbp(noise(d), lambda t: 500 * (14 ** np.clip(t / 0.65, 0, 1)), 0.45) * env_ar(d, 0.45, 0.25, 0.15) * 0.5
y = place(y, norm(FS['harp_gliss'], 0.8), 0.02)
y = place(y, norm(FS['cel_d6'], 0.55), 0.55)
for k in range(10): y = place(y, bell(rng.uniform(3000, 8000), 0.15, [1], [1], [0.04]) * 0.1, rng.uniform(0.4, 1.0))
S['power'] = norm(y, 0.85)
# Fire bomb: a deep boom, a roar of flame and crackles.
d = 1.1; y = sweep(110, 32, 0.8) * expdec(0.8, 0.22, 0.004); y = np.concatenate([y, silence(d - 0.8)])
y = place(y, lp(noise(0.7), 1000) * env_ar(0.7, 0.01, 0.18) * 0.8, 0)
for k in range(45):
    at = 0.04 + rng.exponential(0.22)
    if at < d - 0.01: y = place(y, bp(noise(0.004), 1800, 6500) * rng.uniform(0.05, 0.18) * np.exp(-at * 2.2), at)
S['fire'] = norm(verb(y, 0.15), 0.9)
# Wave: a rushing wash with bubbles and spray.
d = 1.1; y = lp(noise(d), 1800) * env_ar(d, 0.14, 0.28, 0.1) * 0.8
y = place(y, hp(noise(0.3), 4000) * expdec(0.3, 0.07) * 0.35, 0.02)
for k in range(9):
    f0 = rng.uniform(380, 700); y = place(y, sweep(f0, f0 * 2.1, 0.05) * expdec(0.05, 0.02) * 0.22, rng.uniform(0.05, 0.8))
S['water'] = norm(verb(y, 0.2), 0.85)
# Vine: a woody snap, then rustling leaves.
d = 0.8; y = silence(d)
y = place(y, bp(noise(0.01), 900, 4500) * 1.0, 0); y = place(y, bell(680, 0.08, [1, 2.3], [1, .4], [0.02, 0.01]) * 0.6, 0)
for k in range(70):
    g = 0.008 + rng.uniform(0, 0.014); at = rng.uniform(0.02, 0.55)
    grain = bp(noise(g), 2200, 7000) * np.hanning(n_(g)) * rng.uniform(0.35, 0.9) * (1 - at / 0.6)
    y = place(y, grain, at)
S['leaf'] = norm(verb(y, 0.12), 0.8)
# Tornado: wind swirling round, rising and falling.
d = 1.15; y = tvbp(noise(d), lambda t: (650 + 900 * (t / d)) * (1.6 ** np.sin(2 * np.pi * 5.5 * t)), 0.38) * env_ar(d, 0.3, 0.25, 0.35)
S['wind'] = norm(verb(y, 0.15), 0.85)
# Combo: a timpani strike with a crash, a boom and a rising shimmer.
d = 1.9; y = silence(d)
y = place(y, norm(FS['timp_hit'], 0.9), 0)
y = place(y, sweep(90, 30, 0.9) * expdec(0.9, 0.3) * 0.7, 0)
y = place(y, S['power'] * 0.45, 0.05)
S['combo'] = norm(y, 0.92)
# Coin: a bright two-note ping.
y = silence(0.34)
y = place(y, bell(1976, 0.2, [1, 2.01, 3.0], [1, .35, .2], [0.06, .03, .02]), 0)
y = place(y, bell(2637, 0.3, [1, 2.01, 3.0], [1, .35, .2], [0.11, .05, .03]), 0.06)
S['coin'] = norm(y, 0.6)
# Stone: a crunch with a low thump and trickling gravel.
d = 0.55; y = silence(d)
for at, a in zip([0, .018, .045, .085, .13, .19], [1, .8, .6, .45, .3, .2]):
    y = place(y, lp(noise(0.03), rng.uniform(1500, 3000)) * expdec(0.03, 0.008) * a, at)
y = place(y, sweep(140, 55, 0.14) * expdec(0.14, 0.05) * 0.8, 0)
for k in range(28):
    at = rng.uniform(0.05, 0.45); y = place(y, bp(noise(0.006), 1500, 5000) * np.hanning(n_(0.006)) * rng.uniform(0.05, 0.22) * (1 - at / 0.5), at)
S['rock'] = norm(verb(y, 0.15), 0.85)
# Dragon roar: a growling saw through mouth-like formants, with rumble.
d = 1.4; t = tt(d)
f0 = 82 + 6 * np.sin(2 * np.pi * 5.5 * t) + 10 * np.sin(2 * np.pi * 0.7 * t) + rng.normal(0, 2, len(t)).cumsum() * 0.002
saw = 2 * ((np.cumsum(f0) / SR) % 1) - 1
src = saw * (1 + 0.45 * np.sin(2 * np.pi * 27 * t)) + noise(d) * 0.35
form = bp(src, 280, 520) * 1.0 + bp(src, 700, 1150) * 0.8 + bp(src, 1500, 2300) * 0.45 + bp(src, 2800, 3600) * 0.2
y = form * env_ar(d, 0.14, 0.32, 0.45) + np.sin(2 * np.pi * 48 * t) * env_ar(d, 0.2, 0.4, 0.3) * 0.25
S['roar'] = norm(verb(y, 0.25, 0.4), 0.9)
# Snake hiss.
d = 1.05; t = tt(d)
y = (bp(noise(d), 3800, 10000) + bp(noise(d), 2200, 3600) * 0.35) * env_ar(d, 0.06, 0.18, 0.55) * (1 + 0.25 * np.sin(2 * np.pi * 11 * t))
S['hiss'] = norm(y, 0.7)
# Flood strike: a heavy splash, a low slap, bubbles and spray.
d = 1.2; y = lp(noise(d), 2400) * env_ar(d, 0.006, 0.22, 0.05)
y = place(y, sweep(95, 45, 0.25) * expdec(0.25, 0.08) * 0.8, 0)
y = place(y, hp(noise(0.35), 5000) * expdec(0.35, 0.09) * 0.4, 0.01)
for k in range(14):
    f0 = rng.uniform(300, 650); y = place(y, sweep(f0, f0 * 2.2, 0.05) * expdec(0.05, 0.02) * 0.18, rng.uniform(0.15, 1.0))
S['splash'] = norm(verb(y, 0.22), 0.9)
# Lava strike: a rumbling boil, thick bubbles and a sizzle.
d = 1.2; y = lp(noise(d), 260) * env_ar(d, 0.08, 0.35, 0.4) * 1.2
for k in range(26):
    f0 = rng.uniform(80, 160); g = rng.uniform(0.06, 0.1)
    y = place(y, sweep(f0, f0 * 2.4, g) * expdec(g, g / 3) * 0.45, rng.uniform(0.0, 1.0))
y = place(y, hp(noise(0.8), 3000) * env_ar(0.8, 0.1, 0.25) * 0.05, 0.1)
S['boil'] = norm(verb(y, 0.18), 0.9)
# Attack impact: a timpani strike and crash with a deep boom.
d = 1.8; y = silence(d)
y = place(y, norm(FS['timp_hit'], 0.85), 0)
y = place(y, sweep(70, 28, 1.0) * expdec(1.0, 0.35) * 0.8, 0)
y = place(y, lp(noise(0.4), 450) * expdec(0.4, 0.1) * 0.5, 0)
S['impact'] = norm(y, 0.92)
# Warning: a heartbeat with a soft timpani.
d = 0.75; y = silence(d)
y = place(y, norm(FS['timp_soft'], 0.5), 0)
for at, a in [(0, 1), (0.21, 0.7)]: y = place(y, sweep(68, 42, 0.14) * expdec(0.14, 0.05) * a, at)
S['warn'] = norm(y, 0.8)
# Cascade: a bright celesta and glockenspiel chime (the game raises its pitch with each step).
y = FS['cel_d6'].copy()
for k in range(5): y = place(y, bell(rng.uniform(4000, 8000), 0.12, [1], [1], [0.03]) * 0.08, rng.uniform(0.02, 0.3))
S['cascade'] = norm(y[:n_(0.95)], 0.8)
# Card opens: a harp sweep up into a celesta chord, on a soft whoosh.
d = 1.6; y = place(silence(d), norm(FS['card_harp'], 0.8), 0)
y = place(y, tvbp(noise(0.6), lambda t: 400 * (10 ** np.clip(t / 0.5, 0, 1)), 0.5) * env_ar(0.6, 0.35, 0.12) * 0.25, 0)
S['card'] = norm(y, 0.85)
S['correct'] = norm(FS['correct'], 0.85)
S['first'] = norm(FS['first'], 0.9)
S['wrong'] = norm(FS['wrong'], 0.75)
S['meter'] = norm(FS['meter'], 0.8)
S['treasure'] = norm(FS['treasure'], 0.85)
S['win'] = norm(FS['win'], 0.92)
S['lose'] = norm(FS['lose'], 0.85)
S['start'] = norm(FS['start'], 0.9)

# ---------- pack the sprite ----------
PAD = 0.12
order = list(S.keys())
parts, mp, pos = [silence(PAD)], {}, PAD
for name in order:
    y = fade_out(np.asarray(S[name], dtype=np.float64), 0.02)
    # trim leading and trailing near-silence, so every sound starts at once
    live = np.where(np.abs(y) > 0.004)[0]
    if len(live): y = y[max(0, live[0] - n_(0.003)): live[-1] + n_(0.03)]
    mp[name] = [round(pos, 4), round(len(y) / SR, 4)]
    parts += [y, silence(PAD)]; pos += len(y) / SR + PAD
sprite = np.concatenate(parts)
sprite = np.tanh(sprite * 1.0) * 0.98
pcm = (np.clip(sprite, -1, 1) * 32767).astype(np.int16)
w = wave.open(os.path.join(OUT, 'sfx.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
json.dump(mp, open(os.path.join(OUT, 'sfx.json'), 'w'))
print('sounds', len(mp), 'length %.1fs' % (len(sprite) / SR))
