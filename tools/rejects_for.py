"""Print all rejected hunks for a target file (substring match), compacted: changed lines + 2 lines context."""
import os, sys, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REJ = os.path.join(ROOT, 'work', 'rejects')
key = sys.argv[1].replace('/', '_')
for d in sorted(os.listdir(REJ)):
    for f in sorted(os.listdir(os.path.join(REJ, d))):
        if key not in f: continue
        print(f'######## {d} :: {f}')
        lines = open(os.path.join(REJ, d, f), encoding='utf-8').read().split('\n')
        keep = set()
        for i, l in enumerate(lines):
            if l.startswith('@@') : keep.add(i)
            if (l.startswith('+') or l.startswith('-')) and not l.startswith('+++') and not l.startswith('---'):
                for j in range(i-2, i+3): keep.add(j)
        last = -2
        for i in sorted(k for k in keep if 0 <= k < len(lines)):
            if i != last + 1: print('  ...')
            print(lines[i]); last = i
