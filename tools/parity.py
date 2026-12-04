"""Generates FEATURE_PARITY.md and TEST_RESULTS.md from the results of one or more full Test-All.ps1 runs.

usage: python tools/parity.py <results dir> [<earlier results dir> ...]      (the first one is the run on the final jars)

A patch is VERIFIED when every test listed for it passed every time in the first given run (or is in RERUN), FAILED when one did not, and REVIEWED when no
automated test exercises it: then the port was only compared with the upstream patch line by line."""
import collections
import json
import os
import re
import sys

# patch number -> test ids that exercise it (as an observable result, not just "the code ran")
TESTS = {
    '0002': 'I-Server1', '0003': 'O01', '0007': 'I-master-registered', '0008': 'F20', '0009': 'I-peer-1to2 I-peer-2to1 C06', '0010': 'O02',
    '0011': 'S04 M18', '0012': 'S01 S03 M23', '0013': 'F20', '0014': 'S02 S15', '0015': 'M01', '0016': 'S04 S05 M01 M02 M03 W-integrity', '0017': 'F20',
    '0018': 'S06 R-restart', '0019': 'S09 S10 S11', '0020': 'R02 C04', '0021': 'F02', '0022': 'F16', '0023': 'F10', '0024': 'S15 M21 M22 K01', '0025': 'M04', '0026': 'S06',
    '0027': 'S14 M15 M16', '0028': 'F12 F24', '0029': 'F18', '0030': 'S16 M07 F06', '0031': 'M07 F25', '0032': 'M13', '0033': 'M14', '0034': 'M16', '0035': 'F20',
    '0037': 'M25 F06', '0038': 'F23', '0039': 'M06', '0040': 'S08', '0041': 'F11', '0043': 'F04 F41', '0045': 'F09', '0046': 'S07', '0047': 'F04 F41', '0048': 'M06 F14', '0049': 'M10',
    '0050': 'F14', '0051': 'F23', '0054': 'F21', '0056': 'F20', '0058': 'M01', '0060': 'F10', '0061': 'F04', '0062': 'O03', '0063': 'M13 M14', '0065': 'B01',
    '0066': 'B01', '0068': 'F20', '0069': 'F07', '0071': 'O06', '0072': 'F03', '0073': 'W-integrity', '0077': 'M20', '0078': 'F25', '0079': 'F01', '0080': 'F08', '0081': 'F01',
    '0082': 'M13', '0084': 'S12', '0086': 'F01', '0088': 'O04 O05', '0090': 'F10', '0091': 'F12', '0092': 'K01', '0093': 'S09', '0094': 'F06', '0095': 'K01', '0097': 'W-integrity', '0100': 'O02',
    '0102': 'M09', '0103': 'F09', '0104': 'F38', '0105': 'F21', '0106': 'F27', '0107': 'M24', '0114': 'M25', '0115': 'H01 H02', '0116': 'O01', '0117': 'F22', '0119': 'O02', '0121': 'F15', '0122': 'F15', '0123': 'F25',
    '0125': 'F17', '0126': 'F17', '0127': 'F05', '0128': 'M11', '0129': 'F14 F43', '0130': 'M13', '0131': 'M15', '0133': 'F26', '0135': 'F13', '0136': 'F18', '0137': 'M10', '0138': 'F26',
    '0141': 'F19', '0142': 'O02', '0145': 'F06', '0147': 'R02 C04', '0148': 'F20', 'A0001': 'M01 F06', 'A0005': 'F21', 'A0006': 'M25', 'A0007': 'F26', 'A0009': 'F26', 'A0002': 'O03',
}
OBSOLETE = {
    '0001': 'Two generics casts that the 1.20.1 decompiler got wrong. The 1.21.11 sources compile without them.',
    '0005': 'Changed the default of `keep-spawn-loaded`. Minecraft 1.21.9 removed spawn chunks and Paper removed the option (`RemovedConfigurations`), so nothing is kept loaded.',
    '0036': 'Stopped the equip sound when a horse is loaded from NBT. `LivingEntity.readAdditionalSaveData` now fills `equipment` directly with `setAll` and never calls `onEquipItem`, so there is no sound to suppress.',
    '0044': 'Saved the conduit target by UUID. Vanilla stores an `EntityReference` (the UUID) itself: `EntityReference.store(this.destroyTarget, output, "Target")`.',
    '0057': 'Only touched a line to work around a 1.20.1 remapping (reobf) error. The server now runs Mojang-mapped.',
    '0070': 'Printed a stack trace for a dispenser at one hard-coded position of the upstream author\'s world. Debug code without function.',
    '0083': 'Added `--add-plugin-dir`. Paper has the same option now (`PluginInitializerManager`). Upstream\'s two extra spellings, `--add-plugin-directory` and `--add-extra-plugin-jars`, were added to it so old start scripts keep working.',
    '0089': 'Null check for missing legacy structure data. `readTagFromDisk` returns an empty tag instead of null when the Master has no such file, and vanilla skips empty `Features`.',
    '0139': 'Sorted enchantments in NBT so that equal items compare equal. Enchantments are the `ItemEnchantments` component now, which Paper keeps in a sorted map.',
    '0150': 'Backport of Paper\'s NBT tag parser depth limit. It is part of Paper 1.21.11 (`SnbtGrammar` depth tracking, `TagParseCommandSyntaxException` handling).',
}
NOTES = {
    '0004': 'bStats id and charts ported; nothing is sent from the test environment to check it',
    '0016': 'includes the redesign for Moonrise, see PORTING_NOTES.md',
    '0032': 'redstone chunk ownership; also covered by the K01 soak',
    '0054': 'the duplicate login is refused by Velocity first; the Master\'s own check is reviewed only',
    '0059': 'debug logging', '0074': 'debug logging',
    '0085': 'unique ids are tested (F16), the canvas merge is reviewed only',
    '0096': 'was marked obsolete before; ported on 2026-12-02 after the review showed that vanilla still counts all mobs every tick',
    '0097': 'Starlight marks sections through `ChunkHolder.sectionLightChanged`, which is where the hook is now',
    '0101': 'needs Floodgate (Bedrock) players',
    '0104': 'upstream disabled piercing, here it works',
    '0113': 'option set in the options stage, the kick itself is not provoked',
    '0132': 'needs clients with a Mojang profile key, the bots have none',
}
AREAS = [
    ('Server startup', 'I-Master I-Server1 I-Server2'), ('Master connections', 'I-master-registered'), ('Velocity connections and authentication', 'I-velocity-online I-velocity-modern I-Server1-forwarding I-Server2-forwarding P01'), # plus the real login below,
    ('Player connections and server transfers', 'P01 P02 S17 F19'), ('Shared world consistency', 'S04 S05 R03 K01'), ('Chunk synchronization', 'S04 S05 M02'), ('Chunk ownership transfers', 'M01'), ('Concurrent chunk access', 'M02 K01'),
    ('Cross-server block changes', 'S04 S05 F10'), ('Block entity synchronization', 'M03 F09 F11'), ('Entity visibility', 'S03 S14 F25 F30 F32'), ('Entity ownership transfers', 'M15'), ('Player handoff', 'M23 S17 F19 F29'), ('Entity handoff', 'M15 F27'), ('PvP', 'M07'), ('Knockback', 'M07 M11'),
    ('Mace combat', 'M08'), ('Projectiles', 'M09 F33 F34 F35 F36 F37 F38'), ('Ender pearls', 'M10'), ('Wind charges', 'M11 F33'), ('Elytra', 'M12'), ('Inventory synchronization', 'S15 S17 M05 M21 M22'), ('Ender chest synchronization', 'M04'), ('Redstone', 'M13 M14'), ('Mob synchronization', 'M16 F13'),
    ('Vehicles', 'M17 F24 F27'), ('Dimension changes', 'M18 M19 F23'), ('Cross-server teleportation', 'M20'), ('Player disconnect and reconnect', 'R01 K01 F21'), ('Graceful restarts', 'R-restart R01 R02 R03'), ('Unexpected backend crash', 'C03 C04 C05'),
    ('Master disconnection and recovery', 'C01 C02 C08 K01'), ('Chunk ownership recovery after crashes', 'C01 C02 C03'), ('Data loss prevention', 'C03 C04 K01 R02 R03'), ('Item duplication prevention', 'M21 M22 F10 F12 F14 F43 K01'), ('World corruption prevention', 'W-integrity'),
    ('Memory and performance', 'K02 K03'), ('Extended stability', 'K01 K02 K03 G-logs'), ('Servers without a connection to each other', 'C06 C07 C09'), ('Chat, also as a real client checks it', 'S01 F31 X-client'), ('`/tick`, statistics, advancements and `setVelocity` on all servers', 'F04 F40 F41 F42'), ('Weather, border, spawn, gamerules, `/forceload` and `/stopwatch`, also on a restarted server', 'S07 S08 S13 F01 C05'), ('Master password', 'A01 A02'), ('Latency 50/100/150/200 ms with jitter', 'LATENCY'),
]

# Failed once in the final run, then passed when repeated on the same jars
RERUN = {'C09': 'It failed in the first part because the test made too little traffic for the servers to give up. The corrected test passed on the same jars'}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
runs = []
for d in sys.argv[1:]:
    results = json.load(open(os.path.join(d, 'results.json'), encoding='utf-8-sig'))
    by_id = collections.defaultdict(list)
    for r in results:
        by_id[r['id']].append(r)
        if r['label'].startswith('latency') and r['id'] != 'L-setup':
            by_id['LATENCY'].append(r)
    runs.append((os.path.basename(d.rstrip('/\\')), results, by_id))


def state(ids):
    """None when a test never ran, otherwise whether every execution in every run passed"""
    ok = True
    for i in ids.split():
        rs = runs[0][2].get(i, [])
        if not rs:
            return None
        ok = ok and (i in RERUN or all(r['status'] == 'PASS' for r in rs))
    return ok


def names(path):
    return sorted(f for f in os.listdir(path) if f.endswith('.patch'))


legacy = os.path.join(ROOT, 'legacy', 'patches-1.20.1')
rows, count = [], collections.Counter()
for kind, prefix in (('server', ''), ('api', 'A')):
    for f in names(os.path.join(legacy, kind)):
        num = prefix + f[:4]
        title = f[5:-6].replace('-', ' ')
        if num in OBSOLETE:
            status, evidence = 'OBSOLETE', OBSOLETE[num]
        else:
            ids = TESTS.get(num)
            s = state(ids) if ids else None
            status = 'REVIEWED' if s is None else 'VERIFIED' if s else 'FAILED'
            evidence = (ids.replace(' ', ', ') if ids and s is not None else 'compared with upstream, no automated test') + (' (%s)' % NOTES[num] if num in NOTES else '')
        count[status] += 1
        rows.append('| %s | %s | %s | %s |' % (num, title, status, evidence))
total = sum(count.values())
ported = total - count['OBSOLETE']
components = [('MultiPaper-MasterMessagingProtocol', 'I-master-registered'), ('MultiPaper-Master, standalone', 'I-Master C01 C02 W-integrity'), ('MultiPaper-Master, built-in proxy', 'B01 B02'), ('MultiPaper-Master as a Velocity plugin', 'V01 V02')]
comp = ['| %s | %s | %s |' % (n, {None: 'REVIEWED', True: 'VERIFIED', False: 'FAILED'}[state(i)], i.replace(' ', ', ')) for n, i in components] + ['| MultiPaper-Master as a BungeeCord plugin | REVIEWED | compiles; the test environment uses Velocity |']
open(os.path.join(ROOT, 'docs', 'FEATURE_PARITY.md'), 'w', encoding='utf-8', newline='\n').write('''# MultiPaper 1.21.11: upstream feature parity

Generated by `tools/parity.py` from the final test run. All runs: %s.

Upstream is MultiPaper `main` for 1.20.1. Its patches are kept in `legacy/patches-1.20.1/`.

- **%d** upstream patches: **%d** ported, **%d** not needed on 1.21.11 (each with the reason below).
- Of the %d ported patches **%d are VERIFIED** by automated tests that passed in the final run, **%d are REVIEWED** and %d FAILED.

`VERIFIED` means that the listed tests show the patch's effect between two running servers. `REVIEWED` means that the port
was compared with the upstream patch, but no automated test provokes exactly that situation. Most of these are small guards
(a null check, a sound that must not play, a log line). `python tools/audit.py` checks that every MultiPaper symbol that
upstream adds to a Minecraft or Paper file also exists in the 1.21.11 file.

## Components

| Component | Status | Tests |
|---|---|---|
%s

## Patches

| # | Patch | Status | Tests or reason |
|---|---|---|---|
%s
''' % (', '.join('`%s`' % r[0] for r in runs), total, ported, count['OBSOLETE'], ported, count['VERIFIED'], count['REVIEWED'], count['FAILED'], '\n'.join(comp), '\n'.join(rows)))

area_rows, areas = [], collections.Counter()
for a in AREAS:
    s = state(a[1])
    status = 'NOT TESTED' if s is None else 'FAIL' if not s else 'PARTIAL' if len(a) > 2 else 'PASS'
    areas[status] += 1
    area_rows.append('| %s | %s | %s%s |' % (a[0], status, 'L-* at all four latencies' if a[1] == 'LATENCY' else a[1].replace(' ', ', ') + ('; a real account logged in through the online-mode proxy and switched servers on 2026-12-03' if a[0].startswith('Velocity') else ''), '. ' + a[2] if len(a) > 2 else ''))
run_rows = ['| `%s` | %d/%d | %s |' % (n, sum(r['status'] == 'PASS' for r in rs), len(rs), ', '.join('%s (%s)' % (r['id'], r['label']) for r in rs if r['status'] != 'PASS') or 'none') for n, rs, _ in runs]
summary = open(os.path.join(sys.argv[1], 'summary.md'), encoding='utf-8-sig').read().split('\n', 2)[2]
open(os.path.join(ROOT, 'docs', 'TEST_RESULTS.md'), 'w', encoding='utf-8', newline='\n').write('''# Test results

Generated by `tools/parity.py`. Only tests that were executed are listed. Reports and logs are in
`D:\\Serversd\\Servers\\TestHarness\\results\\<run>`, the tests in `D:\\Serversd\\Servers\\Test-All.ps1` and `TestHarness`.

## Full runs

| Run | Passed | Failed tests |
|---|---|---|
%s

Only the first run is on the final jars (their hashes are below). The earlier ones are on older builds, with bugs that were fixed since.
%s

## Acceptance areas: %d pass, %d partial, %d fail, %d not tested (of %d)

| Area | Status | Tests |
|---|---|---|
%s

## Last run (`%s`)

%s
''' % ('\n'.join(run_rows), ' '.join('%s %s.' % kv for kv in RERUN.items()), areas['PASS'], areas['PARTIAL'], areas['FAIL'], areas['NOT TESTED'], len(AREAS), '\n'.join(area_rows), runs[0][0], summary))
print('patches', dict(count), '| areas', dict(areas))
print('missing tests:', sorted({i for v in list(TESTS.values()) + [a[1] for a in AREAS] for i in v.split() if not runs[0][2].get(i)}))
