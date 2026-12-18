# Generic: take the melody (top note at each onset) of one MIDI track, quantise to a grid, cut bars a..b,
# write ACE Music ABC (one Ins voice) with sections and chord symbols per half bar.
# Usage: mid2ace.py in.mid track grid(16|32) beats_num beat_den first_bar last_bar bpm key chordset title sections out.abc
import sys, re, mido
f, trk, grid, num, den, b0, b1, bpm, key, cset, title, secs, out = sys.argv[1:14]
arg = sys.argv[14] if len(sys.argv) > 14 else '0'
fold = arg == 'fold'; shift = 0 if fold else int(arg)
trk, grid, num, den, b0, b1, bpm = int(trk), int(grid), int(num), int(den), int(b0), int(b1), int(bpm)
m = mido.MidiFile(f); tpb = m.ticks_per_beat; q = tpb * 4 / grid           # ticks per grid unit
ons, act, t = {}, {}, 0
for msg in m.tracks[trk]:
    t += msg.time
    if msg.type == 'note_on' and msg.velocity > 0: act[msg.note] = t
    elif msg.type in ('note_off', 'note_on') and msg.note in act:
        s = act.pop(msg.note); d = t - s
        if d < q * 0.6: continue                                          # drop grace notes
        k = round(s / q); L = max(1, round(d / q))
        nn = msg.note + shift
        if fold:
            while nn > 84: nn -= 12
            while nn < 59: nn += 12
        if k not in ons or nn > ons[k][0]: ons[k] = (nn, L)
BAR = grid * num // den
lo, hi = (b0 - 1) * BAR, b1 * BAR
ks = sorted(k for k in ons if lo <= k < hi)
ev, cur = [], lo
for i, k in enumerate(ks):
    n, L = ons[k]; nxt = ks[i + 1] if i + 1 < len(ks) else hi
    L = min(L, nxt - k, hi - k)
    if k > cur: ev.append((cur, k - cur, None))
    ev.append((k, L, n)); cur = k + L
if cur < hi: ev.append((cur, hi - cur, None))
# merge short gaps (staccato) into the note before them
merged = []
for e in ev:
    if e[2] is None and merged and merged[-1][2] is not None and e[1] <= grid // 8:
        s0, l0, n0 = merged[-1]; merged[-1] = (s0, l0 + e[1], n0)
    else: merged.append(e)
ev = merged
nb = b1 - b0 + 1; bars = [[] for _ in range(nb)]
for s, L, n in ev:
    while L > 0:
        b = (s - lo) // BAR; room = (b + 1) * BAR - (s - lo); l = min(L, room)
        bars[b].append((l, n, L > l and n is not None)); s += l; L -= l
FLATKEYS = {'Dm': True}
names_sharp = ['C', '^C', 'D', '^D', 'E', 'F', '^F', 'G', '^G', 'A', '^A', 'B']
names_flat = ['C', '_D', 'D', '_E', 'E', 'F', '_G', 'G', '_A', 'A', '_B', 'B']
KEYSIG = {'Am': {}, 'Bm': {'F': 1, 'C': 1}, 'Dm': {'B': -1}}[key]
def p(n):
    nm = (names_flat if key == 'Dm' else names_sharp)[n % 12]; acc, b = nm[:-1], nm[-1]
    sig = KEYSIG.get(b, 0)
    a = {'^': 1, '_': -1, '': 0}[acc]
    acc = '' if a == sig else ('=' if a == 0 else acc)                    # honour the key signature
    o = n // 12 - 1
    return acc + (b.lower() + "'" * (o - 5) if o >= 5 else b + ',' * (4 - o))
OK = [48, 32, 24, 16, 12, 8, 6, 4, 3, 2, 1]
def tok(l, n, tie):
    parts = []
    while l:
        x = next(v for v in OK if v <= l); parts.append(x); l -= x
    out = []
    for i, x in enumerate(parts):
        last = i == len(parts) - 1
        out.append(('z' if n is None else p(n)) + (str(x) if x > 1 else '') + ('' if n is None or (last and not tie) else '-'))
    return ''.join(out)
bars = [b for b in bars if any(n is not None for _, n, _ in b)]
nb = len(bars)
for b in bars: assert sum(l for l, _, _ in b) == BAR
# chords per half bar
CH = {'Am': (9, 0, 4), 'Dm': (2, 5, 9), 'E7': (4, 8, 11, 2), 'E': (4, 8, 11), 'F': (5, 9, 0), 'G': (7, 11, 2),
      'C': (0, 4, 7), 'A': (9, 1, 4), 'A7': (9, 1, 4, 7), 'Gm': (7, 10, 2), 'Bb': (10, 2, 5), 'C#dim': (1, 4, 7),
      'Bm': (11, 2, 6), 'Em': (4, 7, 11), 'F#': (6, 10, 1), 'F#7': (6, 10, 1, 4), 'D': (2, 6, 9), 'G#dim': (8, 11, 2),
      'A#dim': (10, 1, 4)}
SETS = {'Am': ['Am', 'E7', 'E', 'C', 'G', 'F', 'Dm', 'G#dim'], 'Bm': ['Bm', 'F#7', 'F#', 'Em', 'G', 'D', 'A', 'A#dim'],
        'Dm': ['Dm', 'A7', 'A', 'Gm', 'Bb', 'C', 'F', 'C#dim']}[cset]
tonic = SETS[0]; dom = SETS[1]
half = BAR // 2 if num % 2 == 0 else BAR                                  # 3/8: one chord per bar
last, lines_bars = None, []
for b in bars:
    t = 0; spans = []
    for l, n, tie in b: spans.append((t, l, n)); t += l
    out_tokens = []; chord_at = {}
    for h in range(0, BAR, half):
        w = [0.0] * 12
        for s, l, n in spans:
            ov = max(0, min(s + l, h + half) - max(s, h))
            if n is not None and ov: w[n % 12] += ov
        if not sum(w): continue
        best = max(SETS, key=lambda c: sum(w[x] for x in CH[c]) / sum(w) + (0.3 if c == tonic else 0.15 if c == dom else 0)
                   - 0.5 * sum(w[x] for x in range(12) if x not in CH[c]) / sum(w))
        if best != last and any(s == h for s, _, _ in spans): chord_at[h] = best; last = best
    for (s, l, n), (_, _, tie) in zip(spans, b):
        out_tokens.append(('"%s"' % chord_at[s] if s in chord_at else '') + tok(l, n, tie))
    # restore ties
    toks = []
    for (s, l, n), (l2, n2, tie) in zip(spans, b): toks.append(out_tokens[len(toks)])
    lines_bars.append(''.join(toks))
sections = secs.split(',')
size = -(-nb // len(sections))
o = ['X:1', 'T:' + title, f'M:{num}/{den}', f'L:1/{grid}', f'Q:1/4={bpm}', 'V: Ins clef=treble name="Ins Melody" snm="Inst."', 'K:' + key]
for i, sname in enumerate(sections):
    chunk = lines_bars[i * size:(i + 1) * size]
    if not chunk: continue
    o += ['% ' + sname, 'V: Ins'] + ['|'.join(chunk[j:j + 4]) + '|' for j in range(0, len(chunk), 4)]
open(out, 'w').write('\n'.join(o) + '\n')
secs_len = nb * num * (4 / den) * 60 / bpm
print(f'{title}: {nb} bars, about {secs_len:.0f} s, notes {sum(1 for e in ev if e[2] is not None)}', file=sys.stderr)
