"""Apply legacy 1.20.1 MultiPaper patch hunks (non-puregero files) onto the 1.21.11 trees with fuzz.
Usage: python tools/port_apply.py [first_patch_num] [last_patch_num]
Writes rejects to work/rejects/<patch>/<file>.rej and a summary to logs/port-apply.txt"""
import os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEG = os.path.join(ROOT, 'legacy', 'patches-1.20.1', 'server')
TREES = [os.path.join(ROOT, 'multipaper-server', 'src', 'minecraft', 'java'),
         os.path.join(ROOT, 'paper-server', 'src', 'main', 'java'),
         os.path.join(ROOT, 'purpur-server', 'src', 'main', 'java')]
REJ = os.path.join(ROOT, 'work', 'rejects')
lo = int(sys.argv[1]) if len(sys.argv) > 1 else 1
hi = int(sys.argv[2]) if len(sys.argv) > 2 else 9999

def split(text):
    parts = re.split(r'(?m)^(?=diff --git )', text)
    for p in parts:
        m = re.match(r'diff --git a/(\S+) b/(\S+)', p)
        if m: yield m.group(2), p

summary = []
ONLY = set(filter(None, os.environ.get('ONLY', '').split(',')))
for fn in sorted(os.listdir(LEG)):
    num = int(fn[:4])
    if num < lo or num > hi: continue
    text = open(os.path.join(LEG, fn), encoding='utf-8', newline='').read()
    text = text.split('\n-- \n')[0]
    for path, diff in split(text):
        if '/puregero/' in path or not path.startswith('src/main/java/'):
            if '/puregero/' not in path: summary.append(f'{fn}\tSKIP-MANUAL\t{path}')
            continue
        rel = path[len('src/main/java/'):]
        if ONLY and rel not in ONLY: continue
        if 'new file mode' in diff.split('@@')[0]:
            summary.append(f'{fn}\tNEWFILE-MANUAL\t{rel}'); continue
        target = next((t for t in TREES if os.path.isfile(os.path.join(t, rel))), None)
        if not target:
            base = os.path.basename(rel)
            hits = [os.path.join(dp, base) for t in TREES[:2] for dp, _, fs in os.walk(os.path.join(t, rel.split('/')[0])) if base in fs]
            if len(hits) == 1:
                t2 = next(t for t in TREES if hits[0].startswith(t))
                newrel = os.path.relpath(hits[0], t2).replace(os.sep, '/')
                diff = diff.replace('src/main/java/' + rel, 'src/main/java/' + newrel)
                rel, target = newrel, t2
            else:
                summary.append(f'{fn}\tMISSING\t{rel}'); continue
        rejdir = os.path.join(REJ, fn[:-6]); os.makedirs(rejdir, exist_ok=True)
        rej = os.path.join(rejdir, rel.replace('/', '_') + '.rej')
        body = diff[diff.index('--- '):] if '--- ' in diff else diff
        body = re.sub(r'(?m)^--- a/src/main/java/', '--- a/', body)
        body = re.sub(r'(?m)^\+\+\+ b/src/main/java/', '+++ b/', body)
        r = subprocess.run(['patch', '-p1', '--fuzz=3', '-N', '--no-backup-if-mismatch', '-r', rej, '-d', target],
                           input=body.encode('utf-8'), capture_output=True)
        out = r.stdout.decode('utf-8', 'replace')
        failed = len(re.findall(r'FAILED', out)); total = len(re.findall(r'(?m)^@@', body))
        status = 'OK' if r.returncode == 0 else f'REJ {failed}/{total}'
        if r.returncode == 0 and os.path.exists(rej): os.remove(rej)
        summary.append(f'{fn}\t{status}\t{rel}')
open(os.path.join(ROOT, 'logs', 'port-apply.txt'), 'a', encoding='utf-8').write('\n'.join(summary) + '\n')
from collections import Counter
print(Counter(s.split('\t')[1].split(' ')[0] for s in summary))
