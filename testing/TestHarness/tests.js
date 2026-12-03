// Automated MultiPaper acceptance tests, driven by Test-All.ps1.
// Bots join through the offline-mode test proxy (VelocityTest) because they have no Mojang accounts; the
// online-mode Velocity on 25565 is unchanged. Server consoles are driven through the supervisor command files
// (.control/<Server>.cmd) and read back from <Server>/console.log.
//
// usage: node tests.js --phase <main|verify|latency|reconnect> [--latency 100 --jitter 20] [--out results.json]
'use strict';
const fs = require('fs');
const path = require('path');
const mineflayer = require('mineflayer');

const ROOT = path.resolve(__dirname, '..');
const args = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, arr) => {
    if (a.startsWith('--')) acc.push([a.slice(2), arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : 'true']);
    return acc;
}, []));
const PHASE = args.phase || 'main';
const PROXY_PORT = Number(args.port || 25575);
const OUT = args.out || path.join(__dirname, `results-${PHASE}.json`);
const LABEL = args.label || PHASE;
const VERSION = '1.21.11';
// A remote test area so tests never touch spawn
const AREA = { x: 20000, z: 20000 };

const results = [];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function log(...a) { console.log(new Date().toISOString().slice(11, 19), ...a); }

// ---------- console helpers ----------
function consoleLog(server) { return path.join(ROOT, server, 'console.log'); }

async function consoleCmd(server, cmd, expect, timeoutMs = 10000) {
    const logFile = consoleLog(server);
    const start = fs.existsSync(logFile) ? fs.statSync(logFile).size : 0;
    fs.mkdirSync(path.join(ROOT, '.control'), { recursive: true });
    fs.appendFileSync(path.join(ROOT, '.control', `${server}.cmd`), cmd + '\n');
    if (!expect) return '';
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
        await sleep(200);
        const size = fs.statSync(logFile).size;
        if (size > start) {
            const fd = fs.openSync(logFile, 'r');
            const buf = Buffer.alloc(size - start);
            fs.readSync(fd, buf, 0, buf.length, start);
            fs.closeSync(fd);
            const text = buf.toString('utf8');
            const m = text.match(expect);
            if (m) return m;
        }
    }
    throw new Error(`${server}: no output matching ${expect} after '${cmd}'`);
}

// ---------- bot helpers ----------
function createBot(username, server) {
    return new Promise((resolve, reject) => {
        const bot = mineflayer.createBot({
            host: '127.0.0.1', port: PROXY_PORT, username, version: VERSION, auth: 'offline',
            fakeHost: `${server}.localhost`, hideErrors: false, checkTimeoutInterval: 60000,
        });
        const timer = setTimeout(() => reject(new Error(`${username} did not spawn on ${server} within 60s`)), 60000);
        bot.once('spawn', () => { clearTimeout(timer); resolve(bot); });
        bot.once('kicked', (reason) => { clearTimeout(timer); reject(new Error(`${username} kicked: ${JSON.stringify(reason)}`)); });
        bot.once('error', (err) => { clearTimeout(timer); reject(err); });
        bot.on('messagestr', (msg) => { (bot._messages = bot._messages || []).push(msg); });
    });
}

async function waitFor(fn, timeoutMs = 10000, interval = 200) {
    const deadline = Date.now() + timeoutMs;
    let last;
    while (Date.now() < deadline) {
        try { last = await fn(); if (last) return last; } catch (e) { last = e; }
        await sleep(interval);
    }
    return null;
}

async function test(id, name, fn) {
    const started = Date.now();
    try {
        const detail = await fn();
        results.push({ id, name, label: LABEL, status: 'PASS', ms: Date.now() - started, detail: detail || '' });
        log('PASS', id, name, detail || '');
    } catch (e) {
        results.push({ id, name, label: LABEL, status: 'FAIL', ms: Date.now() - started, detail: String(e && e.message || e) });
        log('FAIL', id, name, String(e && e.message || e));
    }
}

function itemCount(bot, name) {
    return bot.inventory.items().filter((i) => i.name === name).reduce((a, i) => a + i.count, 0);
}

async function placeBots(a, b) {
    // Put both bots next to each other in the test area: A in its own server's chunk, B 20 blocks away
    await consoleCmd('Server1', `tp ${a.username} ${AREA.x} 200 ${AREA.z}`, /Teleported|Teleporting/);
    await consoleCmd('Server2', `tp ${b.username} ${AREA.x + 20} 200 ${AREA.z}`, /Teleported|Teleporting/);
    await sleep(3000);
}

// ---------- phases ----------
async function phaseMain() {
    const tag = Date.now().toString(36);
    let a, b;
    await test('P01', 'Bot joins server1 through the proxy', async () => { a = await createBot('mpTestA', 'server1'); return `spawned at ${a.entity.position.floored()}`; });
    await test('P02', 'Bot joins server2 through the proxy', async () => { b = await createBot('mpTestB', 'server2'); return `spawned at ${b.entity.position.floored()}`; });
    if (!a || !b) return;

    await consoleCmd('Server1', `gamemode creative ${a.username}`, /Set .* game mode|gamemode/i).catch(() => {});
    await consoleCmd('Server2', `gamemode creative ${b.username}`, /Set .* game mode|gamemode/i).catch(() => {});

    await test('S01', 'Player list shows players from the other server', async () => {
        const ok = await waitFor(() => a.players[b.username] && b.players[a.username], 15000);
        if (!ok) throw new Error(`A sees [${Object.keys(a.players)}], B sees [${Object.keys(b.players)}]`);
        return 'both tab lists contain both players';
    });

    await test('S02', 'Chat is delivered across servers', async () => {
        const text = `mp-chat-${tag}`;
        a.chat(text);
        const ok = await waitFor(() => (b._messages || []).some((m) => m.includes(text)), 10000);
        if (!ok) throw new Error('server2 player did not receive chat from server1 player');
        return 'chat from server1 reached server2';
    });

    await placeBots(a, b);

    await test('S03', 'Players on different servers see each other', async () => {
        const ok = await waitFor(() => a.players[b.username]?.entity && b.players[a.username]?.entity, 20000);
        if (!ok) throw new Error(`A sees B entity: ${!!a.players[b.username]?.entity}, B sees A entity: ${!!b.players[a.username]?.entity}`);
        return `A sees B at ${a.players[b.username].entity.position.floored()}`;
    });

    await test('S04', 'Block change on server1 is visible on server2', async () => {
        const pos = { x: AREA.x + 2, y: 150, z: AREA.z + 2 };
        await consoleCmd('Server1', `setblock ${pos.x} ${pos.y} ${pos.z} minecraft:gold_block`, /Changed the block|Could not set/);
        const ok = await waitFor(() => b.blockAt(new (require('vec3'))(pos.x, pos.y, pos.z))?.name === 'gold_block', 15000);
        if (!ok) throw new Error(`server2 sees ${b.blockAt(new (require('vec3'))(pos.x, pos.y, pos.z))?.name}`);
        return 'gold_block visible to server2 player';
    });

    await test('S05', 'Block change on server2 is visible on server1', async () => {
        const pos = { x: AREA.x + 18, y: 150, z: AREA.z + 2 };
        await consoleCmd('Server2', `setblock ${pos.x} ${pos.y} ${pos.z} minecraft:diamond_block`, /Changed the block|Could not set/);
        const ok = await waitFor(() => a.blockAt(new (require('vec3'))(pos.x, pos.y, pos.z))?.name === 'diamond_block', 15000);
        if (!ok) throw new Error(`server1 sees ${a.blockAt(new (require('vec3'))(pos.x, pos.y, pos.z))?.name}`);
        return 'diamond_block visible to server1 player';
    });

    await test('S06', 'Time is synced', async () => {
        await consoleCmd('Server1', 'time set 1234', /Set the time/);
        const m = await waitFor(async () => {
            const r = await consoleCmd('Server2', 'time query daytime', /The time is (\d+)/);
            const t = Number(r[1]);
            return t >= 1234 && t < 1234 + 400 ? t : null;
        }, 10000, 1000);
        if (!m) throw new Error('server2 time did not follow server1');
        return `server2 daytime ${m}`;
    });

    await test('S07', 'Weather is synced', async () => {
        const events = [], levels = [[], []], onLevel = [a, b].map((bot, i) => (p) => { if (p.reason === 'rain_level_change' || p.reason === 7) levels[i].push(p.gameMode); });
        let packets = 0, longestPause = 0, last = Date.now();
        const onPacket = (data, meta) => {
            packets++; longestPause = Math.max(longestPause, Date.now() - last); last = Date.now();
            if (meta.name === 'game_state_change' && events.length < 10) events.push(`${JSON.stringify(data.reason)}=${data.gameMode}`);
        };
        const raining = (server) => consoleCmd(server, 'execute if predicate {condition:"minecraft:weather_check",raining:true}', /Test (passed|failed)/, 5000).then((m) => m[1], () => 'no answer');
        b._client.on('packet', onPacket); [a, b].forEach((bot, i) => bot._client.on('game_state_change', onLevel[i]));
        try {
            await consoleCmd('Server1', 'weather rain', /Set the weather|Changing to rain/i);
            const started = Date.now();
            const ok = await waitFor(() => b.rainState > 0, 15000);
            if (!ok) {
                const state = `rain on server1: ${await raining('Server1')}, on server2: ${await raining('Server2')}, player got ${packets} packets, longest pause ${longestPause} ms, weather packets [${events}]`;
                const late = await waitFor(() => b.rainState > 0, 30000);
                throw new Error(`server2 player does not see rain (${state}, ${late ? 'seen after ' + (Date.now() - started) + ' ms' : 'never seen'})`);
            }
            await sleep(3000); // It becomes stronger step by step. When both servers send it, it jumps up and down
            levels.forEach((l, i) => { if (l.length < 20 || l.some((v, j) => j > 0 && v <= l[j - 1])) throw new Error(`rain levels of server${i + 1}'s player: ${l.slice(0, 60).map((v) => v.toFixed(2))}`); });
        } finally {
            b._client.removeListener('packet', onPacket); [a, b].forEach((bot, i) => bot._client.removeListener('game_state_change', onLevel[i]));
            await consoleCmd('Server1', 'weather clear', /Set the weather|Changing to clear/i);
        }
        return 'rain visible on server2';
    });

    await test('S08', 'Gamerules are synced', async () => {
        await consoleCmd('Server1', 'gamerule fire_spread_radius_around_player 0', /Gamerule|set to/i).catch(async () => {
            await consoleCmd('Server1', 'gamerule doFireTick false', /Gamerule|set to/i);
        });
        const r = await consoleCmd('Server2', 'gamerule fire_spread_radius_around_player', /currently set to: (\S+)|Incorrect|Unknown/i, 5000).catch(() => null);
        if (r && r[1] !== undefined) {
            if (r[1].replace(/\D/g, '') !== '0') throw new Error(`server2 value ${r[1]}`);
            await consoleCmd('Server1', 'gamerule fire_spread_radius_around_player 128', /Gamerule|set to/i).catch(() => {});
            return 'fire_spread_radius_around_player synced';
        }
        const r2 = await consoleCmd('Server2', 'gamerule doFireTick', /currently set to: (\S+)/i);
        if (!r2[1].startsWith('false')) throw new Error(`server2 doFireTick ${r2[1]}`);
        await consoleCmd('Server1', 'gamerule doFireTick true', /Gamerule|set to/i);
        return 'doFireTick synced';
    });

    await test('S09', 'Op list is synced', async () => {
        await consoleCmd('Server1', 'op Notch', /Made .* a server operator|already is an operator/);
        const r = await waitFor(() => consoleCmd('Server2', 'op Notch', /already is an operator|Made .* a server operator/).then((m) => /already/.test(m[0]) ? m : null), 10000, 1500);
        await consoleCmd('Server1', 'deop Notch', /no longer|isn't an operator|not an operator/i).catch(() => {});
        if (!r) throw new Error('server2 did not know Notch was op');
        return 'server2 reports Notch already op';
    });

    await test('S10', 'Whitelist is synced', async () => {
        await consoleCmd('Server1', 'whitelist add jeb_', /Added .* to the whitelist|already whitelisted/i);
        const r = await waitFor(() => consoleCmd('Server2', 'whitelist list', /whitelisted player.*/i).then((m) => /jeb_/i.test(m[0]) ? m : null), 10000, 1500);
        await consoleCmd('Server1', 'whitelist remove jeb_', /Removed|not whitelisted/i).catch(() => {});
        if (!r) throw new Error('server2 whitelist does not contain jeb_');
        return 'whitelist entry visible on server2';
    });

    await test('S11', 'Ban list is synced', async () => {
        await consoleCmd('Server1', 'ban Dinnerbone test', /Banned|already banned/i);
        const r = await waitFor(() => consoleCmd('Server2', 'banlist players', /ban\(s\):?[\s\S]*|There are no bans/i).then((m) => /Dinnerbone/i.test(m[0]) ? m : null), 10000, 1500);
        await consoleCmd('Server1', 'pardon Dinnerbone', /Unbanned|Nothing changed/i).catch(() => {});
        if (!r) throw new Error('server2 ban list does not contain Dinnerbone');
        return 'ban visible on server2';
    });

    await test('S12', 'Scoreboards are synced', async () => {
        const obj = `mp${tag}`.slice(0, 16);
        await consoleCmd('Server1', `scoreboard objectives add ${obj} dummy`, /Created new objective|already exists/i);
        // Like upstream MultiPaper, objectives are synced through the packets vanilla sends for displayed objectives
        await consoleCmd('Server1', `scoreboard objectives setdisplay sidebar ${obj}`, /Set display slot|now showing|Nothing changed/i);
        await consoleCmd('Server1', `scoreboard players set ${a.username} ${obj} 42`, /Set \[?.*\]? for|Set .* to 42/i);
        const r = await waitFor(() => consoleCmd('Server2', `scoreboard players get ${a.username} ${obj}`, /has (\d+) \[|Unknown scoreboard objective|has no score|Can't get value/i).then((m) => m[1] === '42' ? m : null), 10000, 1500);
        await consoleCmd('Server1', `scoreboard objectives remove ${obj}`, /Removed objective/i).catch(() => {});
        if (!r) throw new Error('server2 does not see the score');
        return 'objective and score visible on server2';
    });

    await test('S13', 'World border is synced', async () => {
        await consoleCmd('Server1', 'worldborder set 59000000', /Set the world border|Nothing changed/i);
        await consoleCmd('Server1', 'worldborder set 1000000', /Set the world border/i);
        const r = await waitFor(() => consoleCmd('Server2', 'worldborder get', /world border is currently (\d+)/i).then((m) => m[1] === '1000000' ? m : null), 10000, 1500);
        await consoleCmd('Server1', 'worldborder set 59999968', /Set the world border|Nothing changed/i).catch(() => {});
        if (!r) throw new Error('server2 world border did not change');
        return 'border 1000000 on server2';
    });

    await test('S14', 'Entities spawned on one server are visible on the other', async () => {
        await consoleCmd('Server1', `summon minecraft:pig ${AREA.x + 4} 150 ${AREA.z + 4} {NoAI:1b,NoGravity:1b,Tags:["mptest"],CustomName:"mpPig"}`, /Summoned new/i);
        const ok = await waitFor(() => Object.values(b.entities).find((e) => e.name === 'pig' && Math.abs(e.position.x - (AREA.x + 4.5)) < 1.5 && Math.abs(e.position.y - 150) < 1.5 && Math.abs(e.position.z - (AREA.z + 4.5)) < 1.5), 15000);
        if (!ok) throw new Error('server2 player does not see the pig');
        return `pig seen by server2 player at ${ok.position.floored()}`;
    });

    await test('S15', 'Item given by the other server reaches the player (inventory sync)', async () => {
        const before = itemCount(a, 'emerald');
        await consoleCmd('Server2', `give ${a.username} minecraft:emerald 3`, /Gave 3|Gave/i);
        const ok = await waitFor(() => itemCount(a, 'emerald') >= before + 3, 15000);
        if (!ok) throw new Error(`emeralds ${itemCount(a, 'emerald')} (before ${before})`);
        return `emeralds now ${itemCount(a, 'emerald')}`;
    });

    await test('S16', 'Damage from the other server reaches the player', async () => {
        await consoleCmd('Server1', `gamemode survival ${a.username}`, /Set .* game mode|gamemode/i).catch(() => {});
        await sleep(500);
        const before = a.health;
        let lowest = before;
        const onHealth = () => { lowest = Math.min(lowest, a.health); };
        a.on('health', onHealth);
        await consoleCmd('Server2', `damage ${a.username} 4`, /Applied 4|damage/i);
        const ok = await waitFor(() => lowest < before, 10000);
        a.removeListener('health', onHealth);
        await consoleCmd('Server1', `effect give ${a.username} minecraft:instant_health 1 5`, /Applied effect|Gave/i).catch(() => {});
        await consoleCmd('Server1', `gamemode creative ${a.username}`, /Set .* game mode|gamemode/i).catch(() => {});
        if (!ok) throw new Error(`health stayed at ${a.health}`);
        return `health ${before} -> ${lowest}`;
    });

    await test('S17', 'Inventory survives switching servers', async () => {
        await consoleCmd('Server1', `give ${a.username} minecraft:diamond 7`, /Gave/i);
        await waitFor(() => itemCount(a, 'diamond') >= 7, 10000);
        const before = itemCount(a, 'diamond');
        const proxyLog = path.join(ROOT, 'VelocityTest', 'console.log');
        const offset = fs.statSync(proxyLog).size;
        a.chat('/server server2');
        const switched = await waitFor(() => fs.readFileSync(proxyLog, 'utf8').slice(offset).includes(`${a.username} -> server2 has connected`), 20000, 500);
        if (!switched) throw new Error('player did not arrive on server2');
        await sleep(3000);
        const after = itemCount(a, 'diamond');
        if (after !== before) throw new Error(`diamonds ${before} on server1, ${after} on server2`);
        return `${after} diamonds after switching to server2`;
    });

    fs.writeFileSync(path.join(__dirname, 'state.json'), JSON.stringify({ tag, diamonds: itemCount(a, 'diamond'), emeralds: itemCount(a, 'emerald') }));
    a.quit(); b.quit();
    await sleep(2000);
}

function consoleLogContains(server, re) {
    const text = fs.readFileSync(consoleLog(server), 'utf8');
    return re.test(text.slice(-200000));
}

async function phaseVerify() {
    // Run after Restart-All: data written in phaseMain must have been persisted by the master
    const state = JSON.parse(fs.readFileSync(path.join(__dirname, 'state.json'), 'utf8'));
    let a;
    await test('R01', 'Player rejoins after a full restart', async () => { a = await createBot('mpTestA', 'server1'); return 'spawned'; });
    if (!a) return;
    await sleep(3000);
    await test('R02', 'Inventory persisted across restart', async () => {
        const d = itemCount(a, 'diamond');
        if (d !== state.diamonds) throw new Error(`diamonds ${d}, expected ${state.diamonds}`);
        return `${d} diamonds`;
    });
    await test('R03', 'Blocks persisted across restart', async () => {
        await consoleCmd('Server1', `tp ${a.username} ${AREA.x} 200 ${AREA.z}`, /Teleported|Teleporting/);
        const Vec3 = require('vec3');
        const ok = await waitFor(() => a.blockAt(new Vec3(AREA.x + 2, 150, AREA.z + 2))?.name === 'gold_block' && a.blockAt(new Vec3(AREA.x + 18, 150, AREA.z + 2))?.name === 'diamond_block', 20000);
        if (!ok) throw new Error(`blocks: ${a.blockAt(new Vec3(AREA.x + 2, 150, AREA.z + 2))?.name}, ${a.blockAt(new Vec3(AREA.x + 18, 150, AREA.z + 2))?.name}`);
        return 'gold_block and diamond_block still there';
    });
    a.quit();
    await sleep(1000);
}

async function phaseLatency() {
    // Subset of sync tests, run while the latency proxy delays master and player traffic
    const tag = Date.now().toString(36);
    let a, b;
    const L = `${args.latency}ms+-${args.jitter || 0}`;
    await test(`L-${L}-join`, `Join both servers with ${L}`, async () => {
        a = await createBot('mpLatA', 'server1');
        b = await createBot('mpLatB', 'server2');
        return 'both spawned';
    });
    if (!a || !b) return;
    await test(`L-${L}-chat`, `Cross-server chat with ${L}`, async () => {
        const text = `mp-lat-${tag}`;
        const t0 = Date.now();
        a.chat(text);
        const ok = await waitFor(() => (b._messages || []).some((m) => m.includes(text)), 15000, 50);
        if (!ok) throw new Error('not delivered');
        return `delivered in ${Date.now() - t0} ms`;
    });
    await test(`L-${L}-block`, `Cross-server block sync with ${L}`, async () => {
        // Creative so the bots aren't killed by the fall after teleporting (a respawn would unload the test chunk)
        await consoleCmd('Server1', `gamemode creative ${a.username}`, /game mode|gamemode/i).catch(() => {});
        await consoleCmd('Server2', `gamemode creative ${b.username}`, /game mode|gamemode/i).catch(() => {});
        await sleep(1000);
        await consoleCmd('Server1', `tp ${a.username} ${AREA.x - 300} 200 ${AREA.z}`, /Teleported|Teleporting/);
        await consoleCmd('Server2', `tp ${b.username} ${AREA.x - 280} 200 ${AREA.z}`, /Teleported|Teleporting/);
        const Vec3 = require('vec3');
        const pos = new Vec3(AREA.x - 298, 150, AREA.z + 2);
        // Wait until both clients have received the chunk before changing the block
        const loaded = await waitFor(() => a.blockAt(pos) && b.blockAt(pos), 45000);
        if (!loaded) throw new Error(`test chunk not loaded: server1 client ${!!a.blockAt(pos)}, server2 client ${!!b.blockAt(pos)}`);
        const block = ['emerald_block', 'lapis_block', 'redstone_block', 'iron_block'][Math.floor(Math.random() * 4)];
        const t0 = Date.now();
        await consoleCmd('Server1', `setblock ${pos.x} ${pos.y} ${pos.z} minecraft:${block}`, /Changed the block|Could not set/);
        const ok = await waitFor(() => b.blockAt(pos)?.name === block, 20000, 50);
        if (!ok) {
            const has = async (server) => (await consoleCmd(server, `execute if block ${pos.x} ${pos.y} ${pos.z} minecraft:${block}`, /Test (passed|failed)/).catch(() => ['?', '?']))[1];
            throw new Error(`wanted ${block}: server1 client ${a.blockAt(pos)?.name}, server2 client ${b.blockAt(pos)?.name}, server1 world ${await has('Server1')}, server2 world ${await has('Server2')}`);
        }
        return `${block} visible on server2 after ${Date.now() - t0} ms`;
    });
    await test(`L-${L}-give`, `Cross-server inventory update with ${L}`, async () => {
        const before = itemCount(a, 'gold_ingot');
        const t0 = Date.now();
        await consoleCmd('Server2', `give ${a.username} minecraft:gold_ingot 2`, /Gave/i);
        const ok = await waitFor(() => itemCount(a, 'gold_ingot') >= before + 2, 20000, 50);
        if (!ok) throw new Error('item did not arrive');
        return `arrived after ${Date.now() - t0} ms`;
    });
    a.quit(); b.quit();
    await sleep(2000);
}

async function phaseReconnect() {
    // Run after the latency proxy dropped every master connection: the servers must reconnect and keep syncing
    let a, b;
    await test('D01', 'Servers keep accepting players after master link drop', async () => {
        a = await createBot('mpDropA', 'server1');
        b = await createBot('mpDropB', 'server2');
        return 'both spawned';
    });
    if (!a || !b) return;
    await test('D02', 'Cross-server chat works after master link drop', async () => {
        const text = `mp-drop-${Date.now().toString(36)}`;
        a.chat(text);
        const ok = await waitFor(() => (b._messages || []).some((m) => m.includes(text)), 15000);
        if (!ok) throw new Error('not delivered');
        return 'delivered';
    });
    a.quit(); b.quit();
    await sleep(2000);
}

(async () => {
    const phases = { main: phaseMain, verify: phaseVerify, latency: phaseLatency, reconnect: phaseReconnect };
    if (!phases[PHASE]) { console.error('unknown phase', PHASE); process.exit(2); }
    const watchdog = setTimeout(() => { log('phase timed out'); finish(); }, 10 * 60 * 1000);
    function finish() {
        fs.writeFileSync(OUT, JSON.stringify(results, null, 2));
        const failed = results.filter((r) => r.status !== 'PASS').length;
        log(`${results.length - failed}/${results.length} passed`);
        process.exit(failed ? 1 : 0);
    }
    try { await phases[PHASE](); } catch (e) { log('phase error', e); }
    clearTimeout(watchdog);
    finish();
})();
