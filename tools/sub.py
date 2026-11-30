import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALIASES = {'M': 'multipaper-server/src/minecraft/java/net/minecraft/', 'P': 'paper-server/src/main/java/',
           'C': 'paper-server/src/main/java/org/bukkit/craftbukkit/', 'U': 'purpur-server/src/main/java/',
           'MP': 'multipaper-server/src/main/java/puregero/multipaper/'}
def path(p):
    a, _, rest = p.partition(':')
    return os.path.join(ROOT, ALIASES[a] + rest) if rest and a in ALIASES else os.path.join(ROOT, p)
def R(p, old, new, count=1):
    fp = path(p); s = open(fp, encoding='utf-8', newline='').read()
    n = s.count(old)
    if n != count:
        print(f'!! {p}: expected {count} match(es), found {n}: {old[:80]!r}'); return False
    open(fp, 'w', encoding='utf-8', newline='').write(s.replace(old, new)); return True
def after(p, anchor, text): return R(p, anchor, anchor + text)
def before(p, anchor, text): return R(p, anchor, text + anchor)
