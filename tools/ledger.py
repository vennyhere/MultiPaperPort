"""Merges the ledger.log files of both servers (soak.js --ledger) and shows when the total of all items changed for good.
usage: ledger.py <from ms> <to ms> [item owner server 1|2]"""
import re, sys
a, b = int(sys.argv[1]), int(sys.argv[2])
own = sys.argv[3] if len(sys.argv) > 3 else '1'
ev = []
for s in '12':
    for l in open(r'D:\Serversd\Servers\Server%s\plugins\MPTest\ledger.log' % s):
        t, k, who, rest = l.rstrip().split(' ', 3)
        ev.append((int(t), s, k, who, rest))
ev.sort(key=lambda e: e[0])
val = {}
last = None
for t, s, k, who, rest in ev:
    new = rest.split(' -> ')[1]
    n = 0 if new == 'gone' else int(new.split()[0])
    if k == 'P' or (k in 'IC' and s == own):
        val[(k, who, s if k == 'P' else '')] = n
    if k in 'PX' and (k == 'P' or s == own):
        m = re.search(r'cursor(\d+)', new); val[('cur', who, s)] = int(m.group(1)) if m else 0
    tot = sum(val.values())
    if a <= t <= b:
        print(t - a, 'S' + s, k, who[-12:], rest, '| total', tot)
