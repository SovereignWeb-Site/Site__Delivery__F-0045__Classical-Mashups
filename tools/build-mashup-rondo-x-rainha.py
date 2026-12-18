# Build the Rondo alla Turca x Der Hölle Rache mashup in ACE Music's ABC dialect, and its MIDI.
# Both in A minor, 4/4, L:1/32, one tempo. The Rondo (2/4, L:1/16) has its durations doubled and
# its bars paired; the aria (D minor) is moved down a fourth (5 semitones) into A minor.
import re, sys, mido

LET = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
TOK = re.compile(r"(\^|_|=)?([A-Ga-gzZ])([',]*)(\d*)(-?)")

def sections(path):
    out, cur, voice = [], None, None
    for line in open(path):
        line = line.rstrip('\n')
        m = re.match(r'^%\s*(.+)$', line)
        if m: cur = [m.group(1), []]; out.append(cur); continue
        if line.startswith('V:'): continue
        if re.match(r'^[A-Z]:', line) or not line.strip(): continue
        for b in line.strip().strip('|').split('|'):
            if b.strip(): cur[1].append(b.strip())
    return out

def parse_bar(bar, keyflat_b, bar_units):
    notes = []
    for acc, let, octs, dur, tie in TOK.findall(bar):
        d = int(dur or 1)
        if let == 'Z': notes.append((None, bar_units, False)); continue
        if let == 'z': notes.append((None, d, False)); continue
        p = 60 + LET[let.upper()] + (12 if let.islower() else 0)
        p += 12 * octs.count("'") - 12 * octs.count(',')
        if acc == '^': p += 1
        elif acc == '_': p -= 1
        elif acc == '' and keyflat_b and let.upper() == 'B': p -= 1
        notes.append((p, d, tie == '-'))
    return notes

SPELL = {0: 'C', 1: '^C', 2: 'D', 3: '^D', 4: 'E', 5: 'F', 6: '^F', 7: 'G', 8: '^G', 9: 'A', 10: '_B', 11: 'B'}
def name(p):
    s = SPELL[p % 12]; acc = s[:-1]; let = s[-1]; o = p // 12 - 5   # o=0: C4..B4 uppercase
    if o >= 1: return acc + let.lower() + "'" * (o - 1)
    return acc + let + ',' * (-o)

def emit(notes):
    return ''.join(('z' if p is None else name(p)) + str(d) + ('-' if t else '') for p, d, t in notes)

ron = dict((i, s) for i, s in enumerate(sections(sys.argv[1])))   # rondo-alla-turca-ace.abc
ari = dict((i, s) for i, s in enumerate(sections(sys.argv[2])))   # der-holle-rache-full-ace.abc

def rondo_bars(bars):
    """2/4 L:1/16 bars -> 4/4 L:1/32 bars (durations x2, pairs joined)."""
    parsed = [[(p, d * 2, t) for p, d, t in parse_bar(b, False, 8)] for b in bars]
    assert len(parsed) % 2 == 0, len(parsed)
    return [parsed[i] + parsed[i + 1] for i in range(0, len(parsed), 2)]

def aria_bars(bars):
    return [[(None if p is None else p - 5, d, t) for p, d, t in parse_bar(b, True, 32)] for b in bars]

r_intro, r_verse, r_chorus, r_verse2 = ron[0][1], ron[1][1], ron[2][1], ron[3][1]
a_verse, a_pre, a_chorus = ari[0][1], ari[1][1], ari[2][1]
ending = "AB^cde^f^ga|a^g^feed^cB|^ceA^cBd^GB|A4a2b2|^c'4a2b2|^c'2b2a2^g2|^f2b2^g2e2|a2^c'2a2^c'2|a2e'2a4|a4a4".split('|')

plan = [
    ('intro',      'Rondo: the A minor theme',            rondo_bars(r_intro + r_verse[:1])),
    ('verse',      'Aria: the opening',                    aria_bars(a_verse[1:])),
    ('pre-chorus', 'Aria: the climb',                      aria_bars(a_pre)),
    ('chorus',     'Rondo: the A major march',             rondo_bars(r_verse[9:15] + r_chorus + r_verse2[:1])),
    ('solo',       'Aria: the staccato runs',              aria_bars(a_chorus)),
    ('outro',      'Rondo: the march coda',                rondo_bars(ending)),
]

bpm = 136
lines = ['X:1', 'T:Rondo alla Turca x Der Holle Rache', 'M:4/4', 'L:1/32', f'Q:1/4={bpm}',
         'V: Ins clef=treble name="Ins Melody" snm="Inst."', 'K:Am']
total = 0; mapping = []
for sec, what, bars in plan:
    for b in bars:
        u = sum(d for _, d, _ in b); assert u == 32, (sec, u, emit(b))
    lines += [f'% {sec}', 'V: Ins']
    for i in range(0, len(bars), 4):
        lines.append('|'.join(emit(b) for b in bars[i:i + 4]) + '|')
    mapping.append((sec, what, total + 1, total + len(bars))); total += len(bars)
open(sys.argv[3], 'w').write('\n'.join(lines) + '\n')

# MIDI: 480 ticks per quarter; one 1/32 unit = 60 ticks
mf = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mf.tracks.append(tr)
tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
tr.append(mido.Message('program_change', program=29, time=0))   # overdriven guitar
wait = 0; held = None
for sec, what, bars in plan:
    for b in bars:
        for p, d, tie in b:
            ticks = d * 60
            if p is None: wait += ticks; continue
            if held == p:            # continuing a tie
                wait += ticks
            else:
                tr.append(mido.Message('note_on', note=p, velocity=96, time=wait)); wait = ticks
            if tie: held = p
            else:
                tr.append(mido.Message('note_off', note=p, velocity=0, time=wait)); wait = 0; held = None
mf.save(sys.argv[4])
for m in mapping: print(f'{m[0]:<11} bars {m[2]:>2}-{m[3]:<2}  {m[1]}')
print('bars', total, 'seconds', round(total * 4 * 60 / bpm))
