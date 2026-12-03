// Tests for MultiPaper's configuration options and the other ways to run the Master. Started by Test-All.ps1, which
// restarts the servers with the needed options first.
// usage: node options.js --stage sync|builtin|haproxy|plugin|password [--port 25575] [--out file]
'use strict';
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { ROOT, sleep, args, cmd, probe, createBot, until, test, finish, assert, logFile } = require('./lib');
const S1 = 'Server1', S2 = 'Server2';
const both = (fn) => Promise.all([fn(S1), fn(S2)]);
const ps = (script, ...a) => execFileSync('pwsh', ['-ExecutionPolicy', 'Bypass', '-NoProfile', '-File', path.join(ROOT, script), ...a], { stdio: 'ignore', env: process.env });
const file = (s, f) => path.join(ROOT, s, 'mptest', f);
const read = (f) => (fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : null);
const write = (f, t) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, t); };
let a, b;

async function join(prefix, p1, p2) {
    a = await createBot(`${prefix}A`, 'server1', p1); b = await createBot(`${prefix}B`, 'server2', p2);
    await cmd(S1, `gamemode creative ${a.username}`); await cmd(S2, `gamemode creative ${b.username}`);
}
async function gameplay() { // the basics must keep working with every option
    const home = [S1, S2];
    const on = async (p) => { for (const s of home) if ((await probe(s, `player ${p.username}`)).local === 'true') return s; return null; };
    const sa = await on(a), sb = await on(b);
    assert(sa && sb, `players are on ${sa} and ${sb}`);
    await cmd(sa, `tp ${a.username} 3000 150 3000`, /Teleported/); await cmd(sb, `tp ${b.username} 3006 150 3000`, /Teleported/);
    assert(await until(() => a.players[b.username]?.entity && b.players[a.username]?.entity, 30000), 'players do not see each other');
    const m = `hi${Date.now()}`; a.chat(m); assert(await until(() => b.msgs.some((q) => q.includes(m)), 8000), 'chat');
    for (const [s, o, x] of [[S1, S2, 3002], [S2, S1, 3004]]) {
        await until(async () => (await probe(s, 'owner world 187 187')).owner.match(/local|external/), 30000, 500);
        await cmd(s, `setblock ${x} 148 3000 minecraft:air`);
        await cmd(s, `setblock ${x} 148 3000 minecraft:gold_block`, /Changed/);
        assert(await until(async () => (await probe(o, `block world ${x} 148 3000`)).type === 'GOLD_BLOCK', 8000), `block placed on ${s} is missing on ${o}`);
        await cmd(s, `setblock ${x} 148 3000 minecraft:air`);
    }
    await cmd(sb, `tp ${b.username} 3000 160 3003`, /Teleported/);
    const ok = await until(async () => (await both((s) => probe(s, `player ${b.username}`))).every((q) => Math.abs(q.x - 3000.5) < 1 && Math.abs(q.z - 3003.5) < 1), 10000);
    assert(ok, `positions ${JSON.stringify((await both((s) => probe(s, `player ${b.username}`))).map((q) => [q.x, q.z]))}`);
    return `player A on ${sa}, player B on ${sb}`;
}

const stages = {
    async sync() {
        await test('O01', 'Options set on the command line are used and saved', async () => {
            await join('mpOpt'); const y = read(path.join(ROOT, S1, 'multipaper.yml')); assert(/sync-permissions: true/.test(y), 'option not applied'); return 'sync-permissions, files, compression and optimizations';
        });
        await test('O02', 'Gameplay sync with compression, consolidation and all optimizations', gameplay);
        await test('O03', 'Permissions sync', async () => {
            assert((await both((s) => probe(s, `pinfo ${a.username}`))).every((q) => q.perm === 'false'), 'already has the permission'); await probe(S1, `perm ${a.username}`);
            assert(await until(async () => (await both((s) => probe(s, `pinfo ${a.username}`))).every((q) => q.perm === 'true'), 10000), 'not synced'); return 'attachment added on server1, seen on server2';
        });
        await test('O04', 'Files sync in real time', async () => {
            const t = `live ${Date.now()}`; write(file(S1, 'live/a/one.txt'), t); assert(await until(() => read(file(S2, 'live/a/one.txt')) === t, 15000), 'server1 to server2');
            await sleep(2500); write(file(S2, 'live/a/one.txt'), `${t}b`); assert(await until(() => read(file(S1, 'live/a/one.txt')) === `${t}b`, 15000), 'server2 to server1');
            await sleep(1500); write(file(S1, 'live/secret/no.txt'), t); await sleep(3000); assert(read(file(S2, 'live/secret/no.txt')) === null, 'an excluded file was synced'); return 'both directions, excluded directory stays local';
        });
        await test('O05', 'Files sync on startup and on server stop', async () => {
            const t = `start ${Date.now()}`; write(file(S1, 'start/s.txt'), t); write(file(S1, 'live/stop.txt'), t); await sleep(3000);
            assert(read(file(S2, 'start/s.txt')) !== t, 'startup file synced too early'); assert(read(file(S2, 'live/stop.txt')) !== t, 'stop file synced too early');
            assert(read(path.join(ROOT, 'Master', 'synced-server-files', 'mptest', 'live', 'stop.txt')) !== t, 'the Master already has the stop file'); a.quit(); b.quit(); await sleep(1500);
            ps('Stop-All.ps1', '-Only', 'Server1'); assert(read(path.join(ROOT, 'Master', 'synced-server-files', 'mptest', 'live', 'stop.txt')) === t, 'not uploaded on stop');
            ps('Stop-All.ps1', '-Only', 'Server2'); ps('Start-All.ps1', '-Only', 'Server2'); assert(read(file(S2, 'start/s.txt')) === t, 'startup file missing after a restart'); assert(read(file(S2, 'live/stop.txt')) === t, 'stop file missing after a restart'); ps('Start-All.ps1', '-Only', 'Server1'); return 'downloaded by server2 at its next start';
        });
        await test('O06', 'Shutdown command on the Master stops all servers', async () => {
            const pids = ['Server1', 'Server2', 'Master'].map((n) => Number(fs.readFileSync(path.join(ROOT, '.run', `${n}.java.pid`), 'utf8'))); await cmd('Master', 'shutdown');
            const alive = () => pids.filter((q) => { try { process.kill(q, 0); return true; } catch { return false; } }); await until(() => alive().length === 0, 90000, 500); assert(alive().length === 0, `${alive().length} processes are still running`); return 'both servers and the Master stopped';
        });
    },
    async builtin() {
        await test('B01', 'Players join through the Master\'s built-in proxy and are balanced over the servers', async () => {
            await join('mpBlt', 25595, 25595);
            const where = async (p) => ((await probe(S1, `player ${p.username}`)).local === 'true' ? S1 : S2); // the proxy picks the server with the lowest tick time
            for (let i = 0; i < 12 && (await where(a)) === (await where(b)); i++) { b.quit(); await sleep(2500); b = await createBot('mpBltB', 'x', 25595); }
            assert((await where(a)) !== (await where(b)), 'all players were sent to the same server');
            for (const s of [S1, S2]) for (const p of [a, b]) await cmd(s, `gamemode creative ${p.username}`); const l = fs.readFileSync(logFile(S1), 'utf8') + fs.readFileSync(logFile(S2), 'utf8'); assert(/mpBltA\[\/127\.0\.0\.1:/.test(l), 'player address not forwarded'); return 'address forwarded';
        });
        await test('B02', 'Gameplay sync through the built-in proxy', gameplay);
    },
    async haproxy() { // a load balancer that sends PROXY headers, like HAProxy or TCPShield, straight in front of the servers
        const net = require('net');
        const relay = (port, target, ip) => new Promise((r) => net.createServer((c) => { const u = net.connect(target, '127.0.0.1'); u.write(`PROXY TCP4 ${ip} 127.0.0.1 50000 ${target}` + String.fromCharCode(13, 10)); c.pipe(u); u.pipe(c); for (const q of [c, u]) { q.on('error', () => {}); q.on('close', () => { c.destroy(); u.destroy(); }); } }).listen(port, '127.0.0.1', r));
        await relay(25596, 25566, '203.0.113.7'); await relay(25597, 25567, '203.0.113.8');
        await test('H01', 'Proxy protocol: players and servers connect, real addresses are known', async () => {
            await join('mpHap', 25596, 25597); const l = [S1, S2].map((s) => fs.readFileSync(logFile(s), 'utf8')); assert(l[0].includes('mpHapA[/203.0.113.7:') && l[1].includes('mpHapB[/203.0.113.8:'), 'player address not used'); return 'addresses 203.0.113.7 and 203.0.113.8';
        });
        await test('H02', 'Gameplay sync with the proxy protocol', gameplay);
    },
    async plugin() {
        await test('V01', 'Master running as a Velocity plugin', async () => { await join('mpVel'); return 'both servers connected to it, players joined'; });
        await test('V02', 'Gameplay sync with the Velocity plugin', gameplay);
    },
    async password() {
        await test('A01', 'Master with a password: servers that know it connect', async () => { assert(/with a password/.test(fs.readFileSync(logFile('Master'), 'utf8')), 'the Master has no password'); await join('mpPwd'); return gameplay(); });
        await test('A02', 'Servers with a wrong password or without one are refused', async () => {
            a.quit(); b.quit(); await sleep(1500); /* starting servers blocks this process, the bots would time out */ const jvm = process.env.MULTIPAPER_TEST_JVM, master = () => fs.readFileSync(logFile('Master'), 'utf8'), started = () => (master().match(/server2 \(.*\) has started/g) || []).length, refused = () => (master().match(/Refused the connection from .*server2.*wrong password/g) || []).length, n = started();
            for (const wrong of ['-Dmultipaper.master-connection.password=other', '-Dmultipaper.master-connection.password=']) {
                ps('Stop-All.ps1', '-Only', S2); process.env.MULTIPAPER_TEST_JVM = wrong; const r = refused();
                try { ps('Start-All.ps1', '-Only', S2, '-TimeoutSeconds', '25'); assert(false, 'server2 started'); } catch (e) { if (!e.status) throw e; }
                assert(refused() > r, 'nothing in the log of the Master'); assert(/has refused the password/.test(fs.readFileSync(logFile(S2), 'utf8')), 'nothing in the log of server2'); ps('Stop-All.ps1', '-Only', S2, '-TimeoutSeconds', '5');
            }
            assert(started() === n, 'the Master accepted server2');
            process.env.MULTIPAPER_TEST_JVM = jvm; ps('Start-All.ps1', '-Only', S2); await join('mpPwd'); await gameplay(); return 'both logs say why, the right password works again';
        });
    },
};

(async () => {
    await stages[args.stage]();
    for (const p of [a, b]) if (p && !p.gone) p.quit();
    await sleep(1500);
    finish();
})().catch((e) => { console.log('fatal', e); finish(); });
