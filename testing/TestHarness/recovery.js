// Crash and recovery tests with players online: Master restart, Master crash, server crash, chunk takeover, saved data.
// Only kills the test environment's own java processes, found through .run\<Name>.java.pid.
// usage: node recovery.js [--port 25575] [--out file]
'use strict';
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { ROOT, sleep, args, log, cmd, probe, createBot, until, test, finish, assert, invCount, logFile } = require('./lib');
const S1 = 'Server1', S2 = 'Server2', W = 'world', BX = 30000, BZ = 31200, Y = 100, BC = BX / 16, ZC = BZ / 16;
const both = (fn) => Promise.all([fn(S1), fn(S2)]);
const start = (n) => execFileSync('pwsh', ['-ExecutionPolicy', 'Bypass', '-NoProfile', '-File', path.join(ROOT, 'Start-All.ps1'), '-Only', n], { stdio: 'ignore', env: process.env });
const pidOf = (n) => Number(fs.readFileSync(path.join(ROOT, '.run', `${n}.java.pid`), 'utf8'));
async function kill(n, exitCommand) {
    const pid = pidOf(n);
    if (exitCommand) await cmd(n, exitCommand); else process.kill(pid, 'SIGKILL');
    await until(() => { try { process.kill(pid, 0); return false; } catch { return true; } }, 20000);
    await until(() => !fs.existsSync(path.join(ROOT, '.run', `${n}.supervisor.pid`)), 20000);
}
const count = (n, re) => (fs.readFileSync(logFile(n), 'utf8').match(re) || []).length;
let a, b;
const only = args.only ? args.only.split(',') : null;

async function setup() {
    a = await createBot('mpRecA', 'server1');
    b = await createBot('mpRecB', 'server2');
    // The players may have logged out here: move both away first, so that each server gets its own side
    await cmd(S1, `gamemode creative ${a.username}`); await cmd(S1, `tp ${a.username} ${BX - 2000} 200 ${BZ}`, /Teleported/); await cmd(S2, `gamemode creative ${b.username}`); await cmd(S2, `tp ${b.username} ${BX + 2000} 200 ${BZ}`, /Teleported/);
    await until(async () => (await both((s) => probe(s, `owner ${W} ${BC} ${ZC}`))).every((q) => q.owner !== 'local'), 60000, 500);
    for (const [s, p, x] of [[S2, b, BX + 104], [S1, a, BX - 8]]) {
        await cmd(s, `gamemode creative ${p.username}`); await cmd(s, `clear ${p.username}`);
        await cmd(s, `tp ${p.username} ${x} 160 ${BZ}`, /Teleported/);
        await until(async () => (await probe(s, `owner ${W} ${x < BX ? BC - 1 : BC} ${ZC}`)).owner === 'local', 60000, 500);
    }
    await cmd(S1, `fill ${BX - 16} ${Y} ${BZ} ${BX - 1} ${Y} ${BZ + 15} minecraft:stone`, /filled|No blocks/i);
    await cmd(S2, `fill ${BX} ${Y} ${BZ} ${BX + 15} ${Y} ${BZ + 15} minecraft:stone`, /filled|No blocks/i);
    await cmd(S1, `fill ${BX - 16} ${Y + 1} ${BZ} ${BX - 1} ${Y + 12} ${BZ + 15} minecraft:air`, /filled|No blocks/i); await cmd(S2, `fill ${BX} ${Y + 1} ${BZ} ${BX + 15} ${Y + 12} ${BZ + 15} minecraft:air`, /filled|No blocks/i);
    await cmd(S2, `tp ${b.username} ${BX + 4} ${Y + 1} ${BZ + 4}`, /Teleported/); await cmd(S1, `tp ${a.username} ${BX - 4} ${Y + 1} ${BZ + 4}`, /Teleported/);
    await until(() => a.players[b.username]?.entity && b.players[a.username]?.entity, 20000);
}

async function syncWorks(tag) {
    assert(!a.gone && !b.gone, `a player was disconnected: ${a.gone || ''} ${b.gone || ''}`);
    const n = Date.now() % 100000;
    a.chat(`${tag}${n}`);
    assert(await until(() => b.msgs.some((m) => m.includes(`${tag}${n}`)), 15000), 'chat does not cross servers');
    for (const [s, o, x, block] of [[S1, S2, BX - 6, 'gold_block'], [S2, S1, BX + 6, 'diamond_block']]) {
        await cmd(s, `setblock ${x} ${Y + 1} ${BZ + 8} minecraft:air`);
        await cmd(s, `setblock ${x} ${Y + 1} ${BZ + 8} minecraft:${block}`, /Changed/);
        assert(await until(async () => (await probe(o, `block ${W} ${x} ${Y + 1} ${BZ + 8}`)).type === block.toUpperCase(), 15000), `${block} placed on ${s} is missing on ${o}`);
    }
    const before = invCount(a, 'emerald');
    await cmd(S2, `give ${a.username} minecraft:emerald 1`, /Gave/);
    if (!await until(() => invCount(a, 'emerald') === before + 1, 15000)) {
        const q = await both((s) => probe(s, `player ${a.username} EMERALD`));
        assert(false, `inventory does not sync: client ${invCount(a, 'emerald')}, server1 ${q[0].inv}, server2 ${q[1].inv}, expected ${before + 1}`);
    }
}

async function masterOutage(how) {
    const c = [count(S1, /Connected to \//g), count(S2, /Connected to \//g)];
    await how();
    start('Master');
    assert(await until(() => count(S1, /Connected to \//g) > c[0] && count(S2, /Connected to \//g) > c[1], 60000), 'servers did not reconnect');
    await sleep(4000);
    const owners = async () => (await both(async (s) => `${(await probe(s, `owner ${W} ${BC - 1} ${ZC}`)).owner}/${(await probe(s, `owner ${W} ${BC} ${ZC}`)).owner}`));
    const ok = await until(async () => { const o = await owners(); const f = (i) => o.map((q) => q.split('/')[i]).sort().join(); return f(0) === 'external,local' && f(1) === 'external,local'; }, 40000, 1000);
    assert(ok, `ownership after the outage (server1 / server2): ${await owners()}`);
    await syncWorks('m');
    return `players stayed online, ownership restored (${(await owners()).join(' , ')})`;
}

(async () => {
    await test('C00', 'Recovery test setup', async () => { await setup(); await syncWorks('s'); return 'two players, each server owns its side'; });
    if (!a || !b || a.gone || b.gone) return finish();

    if (!only || only.includes('C01')) await test('C01', 'Master restart with players online', () => masterOutage(() => kill('Master', 'exit')) /* 'shutdown' would also stop the servers */);
    if (!only || only.includes('C02')) await test('C02', 'Master crash with players online', () => masterOutage(() => kill('Master')));

    if (!only || only.includes('C03')) await test('C03', 'Server crash: the other server takes over its chunks with all block changes', async () => {
        const p = [];
        for (let i = 0; i < 48; i++) p.push(cmd(S2, `setblock ${BX + (i % 12)} ${Y + 2 + Math.floor(i / 12)} ${BZ + 12} minecraft:${['red', 'lime', 'blue'][i % 3]}_wool`));
        await cmd(S2, `setblock ${BX + 2} ${Y + 1} ${BZ + 10} minecraft:chest{Items:[{Slot:4b,id:"minecraft:diamond",count:33}]}`, /Changed/);
        await Promise.all(p);
        await sleep(1500);
        const q = `hash ${W} ${BX} ${Y} ${BZ} ${BX + 15} ${Y + 8} ${BZ + 15}`;
        const h = await both((s) => probe(s, q));
        assert(h[0].hash === h[1].hash, 'servers differed before the crash');
        await cmd(S2, `give ${b.username} minecraft:nether_star 21`, /Gave/); await sleep(500);
        await cmd(S2, 'save-all flush', /Saved the game/, 60000); await sleep(1000);
        await kill('Server2');
        const t0 = Date.now();
        assert(await until(async () => (await probe(S1, `owner ${W} ${BC} ${ZC}`)).owner === 'local', 60000, 300), 'server1 never took over the chunk');
        const ms = Date.now() - t0;
        assert((await probe(S1, q)).hash === h[0].hash, 'the chunk changed during the takeover');
        assert((await probe(S1, `block ${W} ${BX + 2} ${Y + 1} ${BZ + 10}`)).items === '33', 'chest contents lost');
        assert(await until(async () => (await probe(S1, `player ${b.username}`)).online === 'false', 20000), 'the crashed server\'s player is still on server1');
        assert(!a.gone, `server1's player was disconnected: ${a.gone}`);
        await cmd(S1, `setblock ${BX + 3} ${Y + 1} ${BZ + 10} minecraft:emerald_block`, /Changed/);
        return `server1 owns the chunk after ${ms} ms, all 48 blocks and the chest intact`;
    });

    if (!only || only.includes('C04')) await test('C04', 'Player of the crashed server rejoins elsewhere with their saved data, once', async () => {
        b = await createBot('mpRecB', 'server1');
        await sleep(2000);
        assert(invCount(b, 'nether_star') === 21, `has ${invCount(b, 'nether_star')} nether stars, expected 21`);
        const ground = (await probe(S1, 'items NETHER_STAR')).count; assert(ground === '0', `${ground} of the items were also left on the ground: ${ground === '0' ? '' : (await cmd(S1, 'execute as @e[type=item,nbt={Item:{id:"minecraft:nether_star"}},limit=1] run data get entity @s', /entity data: (.*)/))[1]}`);
        b.quit(); await sleep(1500);
        return 'inventory restored from the Master';
    });

    if (!only || only.includes('C05')) await test('C05', 'Crashed server rejoins and sees the changes made while it was down', async () => {
        start('Server2');
        assert(await until(() => count(S2, /Connected to external server server1/g) > 0, 60000), 'not connected to server1');
        b = await createBot('mpRecB', 'server2');
        await cmd(S2, `gamemode creative ${b.username}`); await cmd(S2, `tp ${b.username} ${BX + 4} ${Y + 1} ${BZ + 4}`, /Teleported/);
        assert(await until(async () => (await probe(S2, `owner ${W} ${BC} ${ZC}`)).owner !== 'unloaded' && (await probe(S2, `block ${W} ${BX + 3} ${Y + 1} ${BZ + 10}`)).type === 'EMERALD_BLOCK', 30000, 500), 'change made during the downtime is missing');
        assert((await probe(S2, `block ${W} ${BX + 2} ${Y + 1} ${BZ + 10}`)).items === '33', 'chest contents differ');
        const h = await both((s) => probe(s, `hash ${W} ${BX - 16} ${Y} ${BZ} ${BX + 15} ${Y + 8} ${BZ + 15}`));
        assert(h[0].hash === h[1].hash, 'servers see different worlds');
        assert(await until(() => a.players[b.username]?.entity, 20000), 'players do not see each other');
        await syncWorks('r'); // also: a server that learned about a player by starting must not duplicate their items
        return 'both servers see the same world again';
    });

    if (!only || only.includes('C06')) await test('C06', 'Disconnected server-to-server link recovers', async () => {
        if (!args.control) return 'skipped, needs the latency proxy (covered by the WAN run)';
        const ctl = (q) => fetch(`http://127.0.0.1:${args.control}/${q}`);
        const before = invCount(b, 'amethyst_shard');
        await ctl('block?on=1&port=25566,25567'); await ctl('drop?port=25566,25567');
        await sleep(300);
        // Everything that happens during the outage must arrive afterwards, exactly once
        for (let i = 0; i < 40; i++) {
            await cmd(S1, `setblock ${BX - 14 + (i % 10)} ${Y + 5 + Math.floor(i / 10)} ${BZ + 3} minecraft:${['red', 'lime', 'blue'][i % 3]}_wool`);
            await cmd(S2, `setblock ${BX + 2 + (i % 10)} ${Y + 5 + Math.floor(i / 10)} ${BZ + 3} minecraft:${['red', 'lime', 'blue'][i % 3]}_wool`);
        }
        await cmd(S1, `give ${b.username} minecraft:amethyst_shard 5`, /Gave/);
        await sleep(3000);
        await ctl('block?on=0&port=25566,25567');
        assert(await until(() => invCount(b, 'amethyst_shard') === before + 5, 20000), `items given during the outage: ${invCount(b, 'amethyst_shard') - before}, expected 5`);
        await sleep(2000);
        assert(invCount(b, 'amethyst_shard') === before + 5, 'items were given twice');
        const h = await both((s) => probe(s, `hash ${W} ${BX - 16} ${Y} ${BZ} ${BX + 15} ${Y + 10} ${BZ + 15}`));
        if (h[0].hash !== h[1].hash) {
            const d = [];
            for (let y = Y; y <= Y + 10; y++) for (let x = BX - 16; x <= BX + 15; x++) { const q = `hash ${W} ${x} ${y} ${BZ} ${x} ${y} ${BZ + 15}`; const r = await both((s) => probe(s, q)); if (r[0].hash !== r[1].hash) d.push([x, y]); }
            for (const [x, y] of d.slice(0, 5)) for (let z = BZ; z < BZ + 16; z++) { const r = await both((s) => probe(s, `block ${W} ${x} ${y} ${z}`)); if (r[0].data !== r[1].data) log('differs', x - BX, y - Y, z - BZ, r[0].data, r[1].data); }
            assert(false, `servers see different worlds (${d.length} rows), owners ${(await both(async (s) => [-1, 0].map(async (c) => (await probe(s, `owner ${W} ${BC + c} ${ZC}`)).owner).reduce(async (m, o) => `${await m}/${await o}`)))}`);
        }
        assert(!a.gone && !b.gone, 'a player was disconnected');
        assert(a.players[b.username]?.entity && b.players[a.username]?.entity, 'players do not see each other');
        await syncWorks('l');
        return 'link resumed, nothing lost or repeated, players stayed online';
    });

    for (const p of [a, b]) if (!p.gone) p.quit();
    await sleep(2000);
    finish();
})().catch((e) => { log('fatal', e); finish(); });
