"""Print ALL legacy hunks (from every patch) touching a target file (substring of path), excluding pure import lines.
Usage: python tools/hunks_for.py <path-substring> [--imports]"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEG = os.path.join(ROOT, 'legacy', 'patches-1.20.1', 'server')
key = sys.argv[1]; imports = '--imports' in sys.argv
for fn in sorted(os.listdir(LEG)):
    t = open(os.path.join(LEG, fn), encoding='utf-8').read().split('\n-- \n')[0]
    for p in re.split(r'(?m)^(?=diff --git )', t):
        m = re.match(r'diff --git a/(\S+)', p)
        if not m or key not in m.group(1) or '/puregero/' in m.group(1): continue
        hunks = re.split(r'(?m)^(?=@@ )', p)[1:]
        out = []
        for h in hunks:
            lines = h.split('\n')
            changed = [l for l in lines[1:] if l[:1] in '+-']
            if not imports and changed and all(re.match(r'^[+-]\s*(import |$)', l) for l in changed): continue
            keep = set()
            for i, l in enumerate(lines):
                if i == 0 or l[:1] in '+-':
                    keep.update(range(max(0, i - 3), i + 4))
            last = -2; buf = []
            for i in sorted(k for k in keep if k < len(lines)):
                if i != last + 1: buf.append('  ...')
                buf.append(lines[i]); last = i
            out.append('\n'.join(buf))
        if out:
            print(f'######## {fn[:-6]}')
            print('\n'.join(out))
