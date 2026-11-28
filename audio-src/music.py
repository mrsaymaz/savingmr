# Saving Mr. Saymaz: adaptive music in three stems (calm, tension, danger), D minor, 100 bpm, 16 bars.
# Each stem is rendered as [bar 16][bars 1-16][bar 1] so the loop (bars 1-16) is seamless with natural tails.
import mido, subprocess, os, sys
OUT = sys.argv[1]
SF2 = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
TPB, BPM = 480, 100
BAR = 4 * TPB
# Chords: (root pitch class name, MIDI notes of a close voicing around octave 4)
CH = {
  'Dm': (50, [62, 65, 69]), 'Bb': (46, [58, 62, 65]), 'F': (53, [60, 65, 69]), 'C': (48, [60, 64, 67]),
  'Gm': (55, [62, 67, 70]), 'A': (45, [61, 64, 69]),
}
PROG = ['Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'Gm', 'A', 'Dm', 'Bb', 'F', 'C', 'Gm', 'Bb', 'C', 'A']
# Celesta melody: per bar, list of (start beat, length beats, note)
MEL = [
  [(2, .5, 69), (2.5, .5, 74), (3, .5, 76), (3.5, .5, 77)],
  [(0, 2, 77), (2, 1, 74)],
  [(2, .5, 72), (2.5, .5, 77), (3, .5, 79), (3.5, .5, 81)],
  [(0, 2, 79), (2, 1, 76)],
  [(2, .5, 69), (2.5, .5, 74), (3, .5, 76), (3.5, .5, 77)],
  [(0, 2, 74), (2, 1, 70)],
  [(2, .5, 67), (2.5, .5, 70), (3, .5, 74), (3.5, .5, 79)],
  [(0, 1, 76), (1, 1, 73), (2, 2, 69)],
  [(2, .5, 77), (2.5, .5, 76), (3, .5, 74), (3.5, .5, 81)],
  [(0, 2, 82), (2, 1, 81), (3, 1, 77)],
  [(2, .5, 81), (2.5, .5, 79), (3, .5, 77), (3.5, .5, 84)],
  [(0, 2, 79), (2, 1, 76), (3, 1, 72)],
  [(2, .5, 74), (2.5, .5, 79), (3, .5, 82), (3.5, .5, 86)],
  [(0, 2, 77), (2, 2, 74)],
  [(0, 1, 72), (1, 1, 76), (2, 1, 79), (3, 1, 76)],
  [(0, 2, 73), (2, 1, 76), (3, 1, 69)],
]
# Horn counter-melody (danger): half notes
HORN = [[62, 65], [65, 62], [60, 65], [64, 67], [62, 69], [65, 70], [67, 62], [64, 61],
        [62, 65], [65, 70], [69, 65], [67, 64], [67, 70], [70, 65], [67, 72], [69, 64]]

def bar_events(stem, b):
  """Notes for one bar: list of (channel, program, start_tick, dur_tick, note, vel)."""
  name = PROG[b]; root, chord = CH[name]; ev = []
  low = [n - 12 for n in chord]
  if stem == 'calm':
    # Harp arpeggio in eighths over two octaves
    tones = [root, root + (chord[1] - chord[0]) if False else None]
    arp_src = sorted(set([root] + [n - 12 for n in chord] + chord))
    arp_src = [n for n in arp_src if 45 <= n <= 74]
    pat = [0, 1, 2, 3, 4, 3, 2, 1]
    for i, k in enumerate(pat):
      n = arp_src[min(k, len(arp_src) - 1)]
      ev.append((0, 46, i * TPB // 2, TPB // 2 + 120, n, 62 if i % 4 == 0 else 50))
    # Soft string pad holding the chord
    for n in chord: ev.append((1, 49, 0, BAR, n, 34))
    # Pizzicato bass on beats 1 and 3
    for beat in (0, 2): ev.append((2, 45, beat * TPB, TPB, root - 12, 70))
    # Celesta melody
    for st, ln, n in MEL[b]: ev.append((3, 8, int(st * TPB), int(ln * TPB) - 20, n, 64))
  elif stem == 'tension':
    # Staccato string ostinato in eighths
    pat = [0, 0, 12, 0, 0, 12, 0, 7]
    for i, k in enumerate(pat): ev.append((0, 48, i * TPB // 2, TPB // 4, root - 12 + k, 82 if i in (0, 4) else 60))
    # Cello long root
    ev.append((1, 42, 0, BAR, root - 12, 58))
    # Timpani: root on 1, fifth on 3
    ev.append((2, 47, 0, TPB, root - 12, 92)); ev.append((2, 47, 2 * TPB, TPB, root - 5, 74))
    # Drums: kick, toms
    for t, n, v in [(0, 36, 70), (int(1.5 * TPB), 36, 55), (2 * TPB, 45, 62), (3 * TPB, 43, 60), (int(3.5 * TPB), 41, 66)]:
      ev.append((9, 0, t, TPB // 2, n, v))
    if b in (7, 15):
      for k in range(8): ev.append((9, 0, 2 * TPB + k * TPB // 4, TPB // 4, 38, 40 + k * 8))   # snare roll into the phrase
  elif stem == 'danger':
    # Brass stabs
    for n in chord: ev.append((0, 61, 0, int(1.5 * TPB), n - 12, 92)); ev.append((0, 61, int(3.5 * TPB), TPB // 2 - 30, n - 12, 84))
    # Horn counter-melody
    h = HORN[b]; ev.append((1, 60, 0, 2 * TPB - 30, h[0], 84)); ev.append((1, 60, 2 * TPB, 2 * TPB - 30, h[1], 80))
    # Choir pad
    for n in chord: ev.append((2, 52, 0, BAR, n, 52))
    # Taiko and crash
    ev.append((3, 116, 0, TPB, 38, 100)); ev.append((3, 116, 2 * TPB, TPB, 38, 84)); ev.append((3, 116, int(3.5 * TPB), TPB // 2, 38, 70))
    if b in (0, 8): ev.append((9, 0, 0, TPB * 2, 49, 90))
    # Fast string runs up the scale at phrase ends
    if b in (3, 7, 11, 15):
      scale = [62, 64, 65, 67, 69, 70, 72, 74]
      for k, n in enumerate(scale): ev.append((4, 48, 2 * TPB + k * TPB // 4, TPB // 4, n, 70 + k * 3))
  return ev

def write_mid(stem, path, order):
  mid = mido.MidiFile(ticks_per_beat=TPB)
  tr = mido.MidiTrack(); mid.tracks.append(tr)
  tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM), time=0))
  msgs = []
  progs = {}
  for pos, b in enumerate(order):
    for ch, prog, st, dur, n, vel in bar_events(stem, b):
      t0 = pos * BAR + st
      if ch != 9 and progs.get(ch) != prog:
        progs[ch] = prog; msgs.append((0 if pos == 0 and st == 0 else t0, 0, mido.Message('program_change', channel=ch, program=prog)))
      msgs.append((t0, 2, mido.Message('note_on', channel=ch, note=n, velocity=vel)))
      msgs.append((t0 + dur, 1, mido.Message('note_off', channel=ch, note=n, velocity=0)))
  # reverb/chorus levels per channel
  pre = []
  for ch in range(16):
    pre.append((0, -1, mido.Message('control_change', channel=ch, control=91, value=70)))
    pre.append((0, -1, mido.Message('control_change', channel=ch, control=93, value=20)))
  allm = sorted(pre + msgs, key=lambda x: (x[0], x[1]))
  last = 0
  for t, _, m in allm:
    tr.append(m.copy(time=t - last)); last = t
  tr.append(mido.MetaMessage('end_of_track', time=BAR))
  mid.save(path)

order = [15] + list(range(16)) + [0]
os.makedirs(OUT, exist_ok=True)
for stem in ('calm', 'tension', 'danger'):
  mp = os.path.join(OUT, f'{stem}.mid'); wp = os.path.join(OUT, f'{stem}.wav')
  write_mid(stem, mp, order)
  subprocess.run(['fluidsynth', '-ni', '-g', '0.5', '-r', '44100', '-F', wp, SF2, mp], check=True, capture_output=True)
  print('rendered', stem)
