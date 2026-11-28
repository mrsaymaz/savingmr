import numpy as np, wave, subprocess, json, os, shutil
OUTDIR = '/home/user/word-rescue/audio'
os.makedirs(OUTDIR, exist_ok=True)
def load(p):
    w = wave.open(p); sr = w.getframerate(); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    return a.reshape(-1, ch), sr
def save(p, a, sr):
    pcm = (np.clip(a, -1, 1) * 32767).astype(np.int16)
    w = wave.open(p, 'wb'); w.setnchannels(a.shape[1]); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes()); w.close()
BAR = 2.4
for stem in ('calm', 'tension', 'danger'):
    a, sr = load(f'out/{stem}.wav')
    a = a[: int(round(18 * BAR * sr))]
    rms = np.sqrt((a ** 2).mean()); a = a * (0.085 / rms)
    a = np.tanh(a * 1.1) / 1.1
    save(f'out/{stem}_n.wav', a, sr)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'out/{stem}_n.wav', '-c:a', 'libmp3lame', '-b:a', '80k', '-ac', '1', f'{OUTDIR}/music-{stem}.mp3'], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'out/sfx.wav', '-c:a', 'libmp3lame', '-b:a', '80k', '-ac', '1', f'{OUTDIR}/sfx.mp3'], check=True)
shutil.copy('out/sfx.json', f'{OUTDIR}/sfx.json')
for f in sorted(os.listdir(OUTDIR)): print(f, os.path.getsize(f'{OUTDIR}/{f}'))
