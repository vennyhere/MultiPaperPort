"""Summarise javac errors from logs/server-compile.log into logs/errs.txt."""
import re, collections, sys
lines = open('logs/server-compile.log', encoding='utf-8', errors='replace').read().split('\n')
errs = []
seen = set()
prefix = 'D:' + chr(92) + 'Serversd' + chr(92) + 'Source' + chr(92)
for i, l in enumerate(lines):
    m = re.match(r'^(\S.*?\.java):(\d+): error: (.*)', l)
    if m and (m.group(1), m.group(2), m.group(3)) not in seen:
        seen.add((m.group(1), m.group(2), m.group(3)))
        sym = ''
        for k in range(i + 1, min(i + 6, len(lines))):
            t = lines[k].strip()
            if t.startswith('symbol:') or t.startswith('location:') or t.startswith('required:') or t.startswith('found:'):
                sym += ' | ' + t
        errs.append((m.group(1).replace(prefix, ''), int(m.group(2)), m.group(3) + sym, lines[i + 1].strip() if i + 1 < len(lines) else ''))
open('logs/errs.txt', 'w', encoding='utf-8').write('\n'.join(f'{f}:{n}: {e}\n    {c}' for f, n, e, c in errs))
c = collections.Counter(f.split(chr(92))[-1] for f, _, _, _ in errs)
print(len(errs), 'errors')
print(', '.join(f'{k}:{v}' for k, v in c.most_common()))
