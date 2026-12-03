// Long-running stability test: bots on both servers keep fighting, trading, building, walking across the server border,
// switching servers and reconnecting, while the latency proxy optionally drops the server links.
// Checks: every gold ingot is accounted for, both servers see the same world and entities, no bot is kicked,
// TPS stays up, memory and threads don't keep growing.
// usage: node soak.js --minutes 30 [--port 25575] [--control 35399 --drops 35354,35355,25566,25567] [--out file]
'use strict';
const http = require('http');
const { sleep, args, log, cmd, probe, createBot, until, test, finish, assert, Vec3 } = require('./lib');
const MIN = Number(args.minutes || 30), S = ['Server1', 'Server2'], W = 'world', BX = 30000, BZ = 30400, Y = 100, INGOTS = 64;
const ACTIONS = (args.actions || 'attack,attack,drop,walk,walk,walk,chest,build').split(','), ROUND = Number(args.round || 45) * 1000;
const rnd = (n) => Math.floor(Math.random() * n);
const both = (fn) => Promise.all(S.map(fn));
const control = (p) => new Promise((res, rej) => http.get(`http://127.0.0.1:${args.control}${p}`, (r) => { r.resume(); r.on('end', res); }).on('error', rej));
const players = []; // {name, home, bot, server}
const counts = { attack: 0, drop: 0, chest: 0, build: 0, walk: 0, switch: 0, reconnect: 0, linkDrop: 0 };
const problems = []; problems.push = function (m) { log('PROBLEM', m); return Array.prototype.push.call(this, m); };
let chest, lost = 0;

async function connect(p, server) {
    p.bot = await createBot(p.name, server);
    p.server = server;
    p.expected = false;
    p.bot.once('end', () => { if (!p.expected) problems.push(`${p.name} was disconnected: ${p.bot.gone}`); });
}
async function leave(p) { p.expected = true; p.bot.quit(); await sleep(1500); }
const srv = (p) => (p.server === 'server1' ? S[0] : S[1]);
const place = (p) => cmd(srv(p), `tp ${p.name} ${BX - 8 + rnd(16)} ${Y + 1} ${BZ + rnd(12)}`, /Teleported/);

const actions = {
    async attack(p) {
        const t = Object.values(p.bot.players).find((q) => q.entity && q.username !== p.name && q.entity.position.distanceTo(p.bot.entity.position) < 3.2);
        if (t) { await p.bot.lookAt(t.entity.position.offset(0, 1.2, 0), true); p.bot.attack(t.entity); counts.attack++; } else await actions.walk(p);
    },
    async drop(p) {
        const i = p.bot.inventory.items().find((q) => q.name === 'gold_ingot');
        if (i) { await p.bot.toss(i.type, null, 1 + rnd(Math.min(4, i.count))); counts.drop++; }
    },
    async walk(p) {
        const b = p.bot;
        await b.lookAt(new Vec3(BX - 8 + rnd(16), Y + 2.6, BZ + rnd(12)), true);
        b.setControlState('forward', true); b.setControlState('sprint', rnd(2) === 0); b.setControlState('jump', rnd(3) === 0);
        await sleep(400 + rnd(1200)); b.clearControlStates(); counts.walk++;
    },
    async chest(p) {
        await cmd(srv(p), `tp ${p.name} ${chest.x + 0.5 + (rnd(2) ? 1.5 : -1.5)} ${Y + 1} ${chest.z + 0.5}`, /Teleported/);
        await sleep(800);
        const bl = p.bot.blockAt(chest);
        if (bl?.name !== 'chest') return;
        const w = await Promise.race([p.bot.openContainer(bl), sleep(5000).then(() => { throw new Error('chest did not open'); })]);
        const gold = p.bot.registry.itemsByName.gold_ingot.id;
        const inChest = w.containerItems().filter((i) => i.type === gold).reduce((n, i) => n + i.count, 0);
        const mine = p.bot.inventory.items().filter((i) => i.type === gold).reduce((n, i) => n + i.count, 0);
        if (rnd(2) && inChest) await w.withdraw(gold, null, 1 + rnd(Math.min(16, inChest))); else if (mine) await w.deposit(gold, null, 1 + rnd(mine));
        await sleep(300); w.close(); counts.chest++;
    },
    async build(p) {
        const x = BX - 8 + rnd(16), z = BZ + 14 + rnd(4);
        await cmd(srv(p), `setblock ${x} ${Y + 1 + rnd(3)} ${z} minecraft:${['air', 'stone', 'red_wool', 'oak_fence', 'redstone_block'][rnd(5)]}`); counts.build++;
    },
};

async function totals() { // ingots as counted by each server
    const cursor = {}; // an item on the cursor only exists on the server that handles the player's open window
    const t = await both(async (s) => {
        let n = Number((await probe(s, 'items GOLD_INGOT')).count) + Number((await probe(s, `block ${W} ${chest.x} ${chest.y} ${chest.z}`)).items || 0);
        for (const p of players) { const q = await probe(s, `player ${p.name} GOLD_INGOT`); if (q.online !== 'true') return `missing ${p.name}`; n += Number(q.inv); cursor[p.name] = (cursor[p.name] || 0) + Number(q.cursor); }
        return n;
    });
    const held = Object.values(cursor).reduce((m, n) => m + n, 0);
    return t.map((n) => (typeof n === 'number' ? n + held : n));
}

async function check(label) { // everything pauses, then both servers must agree
    const expected = players.length * INGOTS - lost;
    let t, h;
    const ok = await until(async () => {
        t = await totals();
        h = await both((s) => probe(s, `hash ${W} ${BX - 8} ${Y} ${BZ} ${BX + 7} ${Y + 4} ${BZ + 18}`));
        return t.every((n) => n === expected) && h[0].hash === h[1].hash;
    }, 25000, 1000);
    if (args.ledger) log(label, ok ? 'ok' : 'BAD', Date.now());
    if (ok) return ok;
    const detail = await both(async (s) => [...await Promise.all(players.map(async (p) => `${p.name}@${p.server}=${(await probe(s, `player ${p.name} GOLD_INGOT`).then((q) => q.inv + (q.cursor !== '0' ? `+cursor${q.cursor}` : '')))}`)), `ground=${(await probe(s, 'items GOLD_INGOT')).count}`, `chest=${(await probe(s, `block ${W} ${chest.x} ${chest.y} ${chest.z}`)).items}`].join(' '));
    log(label, 'DETAIL', detail.join(' || '));
    for (const [cx, cz] of [[-1, 0], [0, 0], [-1, 1], [0, 1]]) log(`chunk ${cx},${cz}`, (await both(async (s) => { const o = await probe(s, `owner ${W} ${BX / 16 + cx} ${BZ / 16 + cz}`), q = await probe(s, `subs ${W} ${BX / 16 + cx} ${BZ / 16 + cz}`); return `${o.owner} chunk${q.externalSubscribers} entities${q.externalEntitiesSubscribers} ${q.entitychunk}`; })).join(' || '));
    problems.push(`${label}: ingots ${t} (expected ${expected}), world ${h[0].hash === h[1].hash ? 'identical' : 'DIFFERENT'}`);
    // What really exists is what the players' own servers have
    const real = Number(t[0]) === Number(t[1]) ? Number(t[0]) : (await both(async (s) => { let n = 0; for (const p of players) if (srv(p) === s) { const q = await probe(s, `player ${p.name} GOLD_INGOT`); n += Number(q.inv); } return n; })).reduce((m, n) => m + n) + Math.max(...(await both((s) => probe(s, 'items GOLD_INGOT'))).map((q) => Number(q.count))) + Math.max(...(await both((s) => probe(s, `block ${W} ${chest.x} ${chest.y} ${chest.z}`))).map((q) => Number(q.items) || 0));
    if (real !== expected) problems.push(`${label}: ${expected - real} ingots really lost`);
    lost += expected - real; // only report further losses after this
    return ok;
}

(async () => {
    const samples = [];
    await test('K00', 'Soak setup', async () => {
        for (const [i, s] of [[1, 'server1'], [2, 'server2'], [3, 'server1'], [4, 'server2']]) { const p = { name: `mpSoak${i}` }; players.push(p); await connect(p, s); }
        for (const c of ['gamerule minecraft:spawn_mobs false', 'gamerule minecraft:keep_inventory true', 'time set 1000']) await cmd(S[0], c);
        for (const p of players) await cmd(srv(p), `gamemode creative ${p.name}`);
        for (const p of players) await cmd(srv(p), `tp ${p.name} ${p.server === 'server1' ? BX - 8 : BX + 8} 130 ${BZ}`, /Teleported/);
        await until(async () => (await both((s) => probe(s, `owner ${W} ${BX / 16} ${BZ / 16}`))).every((q) => q.owner !== 'unloaded' && q.owner !== 'none'), 60000, 1000);
        await sleep(4000);
        await cmd(S[0], `fill ${BX - 24} ${Y} ${BZ - 8} ${BX + 23} ${Y} ${BZ + 24} minecraft:stone`, /filled|No blocks/i);
        for (let y = Y + 1; y < Y + 13; y += 6) await cmd(S[0], `fill ${BX - 24} ${y} ${BZ - 8} ${BX + 23} ${y + 5} ${BZ + 24} minecraft:air`, /filled|No blocks/i);
        for (const [x1, z1, x2, z2] of [[-10, -2, 10, -2], [-10, 20, 10, 20], [-10, -2, -10, 20], [10, -2, 10, 20]]) await cmd(S[0], `fill ${BX + x1} ${Y + 1} ${BZ + z1} ${BX + x2} ${Y + 6} ${BZ + z2} minecraft:glass`, /filled|No blocks/i);
        chest = new Vec3(BX, Y + 1, BZ + 6);
        await cmd(S[0], `setblock ${chest.x} ${chest.y} ${chest.z} minecraft:chest`, /Changed/);
        await both((s) => cmd(s, 'kill @e[type=item]'));
        for (const p of players) { await cmd(srv(p), `clear ${p.name}`); await cmd(srv(p), `give ${p.name} minecraft:gold_ingot ${INGOTS}`, /Gave/); await cmd(srv(p), `gamemode survival ${p.name}`); await cmd(srv(p), `spawnpoint ${p.name} ${BX - 4 + players.indexOf(p) * 2} ${Y + 1} ${BZ + 10}`); /* players that die must not drop items anywhere else */ await cmd(srv(p), `effect give ${p.name} minecraft:resistance infinite 3 true`); await place(p); }
        if (args.ledger) await both((s) => probe(s, `ledger ${chest.x} ${chest.y} ${chest.z}`));
        await sleep(3000);
        assert(await check('setup'), problems.pop());
        return `${players.length} players, ${players.length * INGOTS} ingots`;
    });
    if (problems.length || players.length < 4 || players.some((p) => !p.bot)) return finish();

    const end = Date.now() + MIN * 60000;
    let round = 0;
    while (Date.now() < end && problems.length < 10) {
        round++;
        const until_ = Date.now() + ROUND;
        await Promise.all(players.map(async (p) => {
            while (Date.now() < until_) {
                const a = ACTIONS[rnd(ACTIONS.length)];
                try { await Promise.race([actions[a](p), sleep(15000).then(() => { throw new Error('timed out'); })]); } catch (e) { if (!p.bot.gone) log(p.name, a, String(e.message || e).slice(0, 140)); }
                if (p.bot.gone) { await sleep(2000); try { await connect(p, p.server); await place(p); } catch (e) { problems.push(`${p.name} could not rejoin: ${e.message}`); return; } }
                await sleep(100 + rnd(500));
            }
            p.bot.clearControlStates();
        }));
        if (args.control && round % 4 === 0) { // the servers lose the Master or each other for a moment
            const ports = args.drops.split(',');
            await control(`/drop?port=${round % 8 === 0 ? ports.slice(2).join(',') : ports.slice(0, 2).join(',')}`); counts.linkDrop++;
            await sleep(12000);
        }
        for (const p of players) { if (p.bot.currentWindow) p.bot.closeWindow(p.bot.currentWindow); } // puts items on the cursor back
        await sleep(500);
        // Vanilla removes items on the ground after 5 minutes, that isn't a loss
        for (const s of S) await cmd(s, 'execute as @e[type=item] run data merge entity @s {Age:-32768s}');
        for (const p of players) await place(p).catch(() => {});
        await sleep(2500);
        await check(`round ${round}`);
        const perf = await both((s) => probe(s, `perf${round % 5 === 0 ? ' gc' : ''}`));
        samples.push(perf);
        if (round % 5 === 0) log(`round ${round}`, perf.map((q) => `tps ${q.tps} mspt ${q.mspt} mem ${q.mem}MB threads ${q.threads}`).join(' | '), JSON.stringify(counts), `problems ${problems.length}`);
        const p = players[rnd(players.length)]; // one player moves to the other server or reconnects
        // A server without players unloads the area, so always leave somebody on each server
        const target = rnd(2) && players.filter((q) => q.server === p.server).length > 1 ? (p.server === 'server1' ? 'server2' : 'server1') : p.server;
        counts[target === p.server ? 'reconnect' : 'switch']++;
        await leave(p);
        try { await connect(p, target); await place(p); } catch (e) { problems.push(`round ${round}: ${p.name} could not join ${target}: ${e.message}`); await sleep(5000); await connect(p, target).catch((e2) => problems.push(`${p.name} still cannot join: ${e2.message}`)); }
    }

    await test('K01', `Item conservation, world consistency and connections over ${MIN} minutes`, async () => { assert(problems.length === 0, () => `${problems.length} problems: ${problems.slice(0, 6).join(' ; ')}`); return `${round} rounds checked, ${JSON.stringify(counts)}`; });
    await test('K02', 'TPS stays at 19+', async () => { const low = samples.flat().filter((q) => Number(q.tps) < 19).length; const mspt = samples.flat().map((q) => Number(q.mspt)); assert(low <= samples.length * 0.05, `${low} of ${samples.length * 2} samples below 19 TPS`); return `average MSPT ${(mspt.reduce((a, b) => a + b, 0) / mspt.length).toFixed(2)}, worst ${Math.max(...mspt).toFixed(2)}`; });
    await test('K03', 'Memory and threads do not keep growing', async () => {
        const gc = samples.filter((_, i) => (i + 1) % 5 === 0); const out = [];
        for (let i = 0; i < 2; i++) { const m = gc.map((q) => Number(q[i].mem)), t = samples.map((q) => Number(q[i].threads)); if (m.length >= 4) { const h = Math.floor(m.length / 2), first = Math.min(...m.slice(0, h)), last = Math.min(...m.slice(h)); assert(last < first * 1.3 + 100, `${S[i]} memory after GC grew from ${first} to ${last} MB`); out.push(`${S[i]} ${first} -> ${last} MB`); } assert(t[t.length - 1] < t[0] + 40, `${S[i]} threads ${t[0]} -> ${t[t.length - 1]}`); }
        return out.join(', ') || 'run too short to judge memory';
    });
    for (const p of players) await leave(p);
    finish();
})().catch((e) => { log('fatal', e); problems.push(String(e)); test('K99', 'Soak run', async () => { throw e; }).then(finish); });
