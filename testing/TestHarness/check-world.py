"""Checks the Master's stored world for corruption. Run it while the Master is stopped.

Every region file must have a valid, non-overlapping sector table, every chunk must decompress and parse completely, and
chunks must be stored at their own position. Entity UUIDs must be unique across the whole world (duplicated mobs/items).
usage: python check-world.py <master dir>      prints one line, exit code 1 on problems"""
import collections
import glob
import gzip
import os
import struct
import sys
import zlib

problems, chunks, uuids = [], collections.Counter(), collections.defaultdict(list)


def parse(b):
    pos = 0

    def take(n):
        nonlocal pos
        if pos + n > len(b):
            raise ValueError('truncated nbt')
        pos += n
        return b[pos - n:pos]

    def string():
        return take(struct.unpack('>H', take(2))[0]).decode('utf-8', 'replace')

    def value(t):
        if t == 1: return struct.unpack('>b', take(1))[0]
        if t == 2: return struct.unpack('>h', take(2))[0]
        if t == 3: return struct.unpack('>i', take(4))[0]
        if t == 4: return struct.unpack('>q', take(8))[0]
        if t == 5: return struct.unpack('>f', take(4))[0]
        if t == 6: return struct.unpack('>d', take(8))[0]
        if t in (7, 11, 12):
            n = struct.unpack('>i', take(4))[0]
            size = {7: 1, 11: 4, 12: 8}[t]
            raw = take(n * size)
            return struct.unpack('>%di' % n, raw) if t == 11 else raw
        if t == 8: return string()
        if t == 9:
            et, n = struct.unpack('>bi', take(5))
            return [value(et) for _ in range(n)]
        if t == 10:
            d = {}
            while True:
                tt = take(1)[0]
                if tt == 0: return d
                name = string()
                d[name] = value(tt)
        raise ValueError('bad tag %d' % t)

    if take(1)[0] != 10:
        raise ValueError('root is not a compound')
    string()
    return value(10)


def entities(lst, where):
    for e in lst:
        if 'UUID' in e:
            uuids[e['UUID']].append('%s in %s' % (e.get('id'), where))
        entities(e.get('Passengers', []), where)


root = sys.argv[1]
for f in glob.glob(os.path.join(root, '**', 'r.*.mca'), recursive=True):
    kind = os.path.basename(os.path.dirname(f))
    rx, rz = map(int, os.path.basename(f).split('.')[1:3])
    data = open(f, 'rb').read()
    if not data:
        continue
    name = os.path.relpath(f, root)
    if len(data) < 8192:
        problems.append(name + ' has an incomplete header')
        continue
    used = {}
    for i in range(1024):
        v = struct.unpack_from('>I', data, i * 4)[0]
        if not v:
            continue
        off, n = v >> 8, v & 255
        cx, cz = rx * 32 + i % 32, rz * 32 + i // 32
        where = '%s chunk %d,%d' % (name, cx, cz)
        for s in range(off, off + n):
            if s < 2 or s in used:
                problems.append('%s overlaps %s' % (where, used.get(s, 'the header')))
                break
            used[s] = where
        try:
            length, comp = struct.unpack_from('>IB', data, off * 4096)
            if length < 1 or length + 4 > n * 4096 or off * 4096 + 4 + length > len(data):
                raise ValueError('bad length %d in %d sectors' % (length, n))
            raw = data[off * 4096 + 5:off * 4096 + 4 + length]
            nbt = parse(zlib.decompress(raw) if comp == 2 else gzip.decompress(raw) if comp == 1 else raw)
            chunks[kind] += 1
            if kind == 'region' and (nbt.get('xPos'), nbt.get('zPos')) != (cx, cz):
                raise ValueError('contains chunk %s,%s' % (nbt.get('xPos'), nbt.get('zPos')))
            if kind == 'entities':
                if tuple(nbt.get('Position', (cx, cz))) != (cx, cz):
                    raise ValueError('contains entities of %s' % (nbt['Position'],))
                entities(nbt.get('Entities', []), where)
        except Exception as e:
            problems.append('%s: %s' % (where, e))

dupes = [v for v in uuids.values() if len(v) > 1]
for d in dupes[:20]:
    problems.append('entity stored %d times: %s' % (len(d), ', '.join(d)))
for f in glob.glob(os.path.join(root, '**', '*.dat'), recursive=True):
    raw = open(f, 'rb').read()
    if raw and os.path.basename(f) != 'uid.dat':
        try:
            parse(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw)
        except Exception as e:
            problems.append('%s: %s' % (os.path.relpath(f, root), e))
print('%s, %d entities, %d problems%s' % (', '.join('%d %s chunks' % (n, k) for k, n in sorted(chunks.items())), len(uuids), len(problems), ''.join(' ; ' + p for p in problems[:8])))
sys.exit(1 if problems else 0)
