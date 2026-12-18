# Add chord symbols to an ACE ABC score (one Ins voice, L:1/32, 4/4): one chord per half bar, chosen as the
# chord whose notes cover most of that half bar's melody (weighted by duration), from a set per section.
# A chord is written only where it changes, before the note or rest that starts on that half bar.
import re, sys
TOK = re.compile(r"(\^|_|=)?([A-Ga-gzZ])([',]*)(\d*)(-?)")
LET = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
CH = {'Am': (9, 0, 4), 'Dm': (2, 5, 9), 'E7': (4, 8, 11, 2), 'E': (4, 8, 11), 'F': (5, 9, 0), 'G': (7, 11, 2),
      'C': (0, 4, 7), 'A': (9, 1, 4), 'D': (2, 6, 9), 'Bm': (11, 2, 6), 'F#m': (6, 9, 1), 'C#m': (1, 4, 8),
      'G#dim': (8, 11, 2)}
MINOR = ['Am', 'Dm', 'E7', 'F', 'G', 'C', 'G#dim']
MAJOR = ['A', 'D', 'E7', 'F#m', 'Bm', 'C#m', 'Dm', 'F']
SETS = {'intro': MINOR, 'verse': MINOR, 'chorus': MINOR, 'bridge': MAJOR, 'outro': MAJOR}
PREF = {'Am': 0.3, 'A': 0.3, 'E7': 0.15, 'Dm': 0.1, 'D': 0.1}     # small tie-breaks towards tonic and dominant

def pc(acc, let):
    p = LET[let.upper()] + (1 if acc == '^' else -1 if acc == '_' else 0)
    return p % 12

out, sec, last = [], None, None
for line in open(sys.argv[1]).read().split('\n'):
    m = re.match(r'^%\s*(\S+)', line)
    if m: sec = m.group(1); out.append(line); continue
    if not line or re.match(r'^[A-Z]:', line) or line.startswith('V:'): out.append(line); continue
    bars = [b for b in line.split('|') if b]
    newbars = []
    for b in bars:
        toks = [(mm.start(), mm.group(0), mm.groups()) for mm in TOK.finditer(b)]
        t = 0; spans = []
        for pos, txt, (acc, let, octs, dur, tie) in toks:
            d = 32 if let == 'Z' else int(dur or 1); spans.append((pos, t, d, None if let in 'zZ' else pc(acc, let))); t += d
        ins = {}
        for half in (0, 16):
            w = [0.0] * 12
            for pos, s, d, p in spans:
                ov = max(0, min(s + d, half + 16) - max(s, half))
                if p is not None and ov: w[p] += ov
            if sum(w) == 0: continue
            best = max(SETS[sec], key=lambda c: sum(w[x] for x in CH[c]) / sum(w) + PREF.get(c, 0)
                       - 0.5 * sum(w[x] for x in range(12) if x not in CH[c]) / sum(w))
            start = [pos for pos, s, d, p in spans if s == half]
            if best != last and start: ins[start[0]] = best; last = best
        nb = ''.join(('"%s"' % ins[i] if i in ins else '') + b[i] for i in range(len(b)))
        newbars.append(nb)
    out.append('|'.join(newbars) + '|')
open(sys.argv[2], 'w').write('\n'.join(out))
