// Shared helpers for mechanics.js and soak.js (console access, test probe, bots)
'use strict';
const fs = require('fs');
const path = require('path');
const mineflayer = require('mineflayer');
const { Vec3 } = require('vec3');
const ROOT = path.resolve(__dirname, '..');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const args = {};
process.argv.slice(2).forEach((a, i, arr) => { if (a.startsWith('--')) args[a.slice(2)] = arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : 'true'; });
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);
const logFile = (s) => path.join(ROOT, s, 'console.log');

async function cmd(server, command, expect, timeoutMs = 15000) {
    const f = logFile(server);
    const start = fs.existsSync(f) ? fs.statSync(f).size : 0;
    fs.mkdirSync(path.join(ROOT, '.control'), { recursive: true });
    for (let i = 0; ; i++) { // the supervisor may be reading the file
        try { fs.appendFileSync(path.join(ROOT, '.control', `${server}.cmd`), command + '\n'); break; } catch (e) { if (i > 50) throw e; await sleep(20); }
    }
    if (!expect) { await sleep(400); return null; }
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
        await sleep(60);
        const size = fs.statSync(f).size;
        if (size <= start) continue;
        const fd = fs.openSync(f, 'r');
        const buf = Buffer.alloc(size - start);
        fs.readSync(fd, buf, 0, buf.length, start);
        fs.closeSync(fd);
        const m = buf.toString('utf8').split(/\r?\n/).filter((l) => !l.startsWith('[supervisor]')).join('\n').match(expect);
        if (m) return m;
    }
    throw new Error(`${server}: no output matching ${expect} after '${command}'`);
}

let nonce = 0;
async function probe(server, command) { // runs the MPTest plugin on a server, returns {key: value, e: [...]}
    const id = `${process.pid}x${++nonce}`;
    const m = await cmd(server, `mpt ${id} ${command}`, new RegExp(`MPT ${id} (.*)`));
    const out = { e: [] };
    for (const part of m[1].trim().split(';')) {
        const i = part.indexOf('=');
        if (part.slice(0, i) === 'e') { const [uuid, type, world, x, y, z, p] = part.slice(2).split(','); out.e.push({ uuid, type, world, x: +x, y: +y, z: +z, passengers: +p }); } else out[part.slice(0, i)] = part.slice(i + 1);
    }
    if (out.error) throw new Error(`${server} probe ${command}: ${out.error}`);
    return out;
}

// The bot library accepts things that the real client disconnects for, or silently draws wrong. Check those here.
const violations = [];
function strictClient(bot, username) {
    const c = bot._client; let chatIndex = 0; const known = new Set(), objectives = new Set(), teams = new Set();
    const bad = (m) => { if (violations.length < 200) violations.push(`${username}: ${m}`); log('CLIENT ERROR', username, m); };
    let lastData = Date.now(); c.on('raw', () => { const t = Date.now() - lastData; lastData = Date.now(); if (t > 30000) bad(`nothing received for ${t} ms (the client times out after 30 seconds)`); });
    c.on('login', () => { chatIndex = 0; objectives.clear(); teams.clear(); }); c.on('start_configuration', () => { chatIndex = 0; known.clear(); objectives.clear(); teams.clear(); });
    c.on('player_chat', (p) => { if (p.globalIndex !== chatIndex) bad(`missed or reordered chat message, expected ${chatIndex} got ${p.globalIndex}`); chatIndex = p.globalIndex + 1; });
    c.on('player_info', (p) => { for (const d of p.data || []) if (d.player || (p.action && (p.action.add_player || p.action === 1))) known.add(d.uuid); });
    c.on('player_remove', (p) => { for (const u of p.players || []) known.delete(u); });
    c.on('spawn_entity', (p) => { if (bot.registry.entities[p.type]?.name === 'player' && !known.has(p.objectUUID)) bad(`player ${p.objectUUID} spawned before the player list knows them (stays invisible)`); });
    c.on('scoreboard_objective', (p) => { if (p.action === 0) { if (objectives.has(p.name)) bad(`objective ${p.name} already exists`); objectives.add(p.name); } else if (p.action === 1) objectives.delete(p.name); });
    c.on('teams', (p) => { const m = p.mode; if (m === 'add' || m === 0) teams.add(p.team); else if (m === 'remove' || m === 1) teams.delete(p.team); else if (!teams.has(p.team)) bad(`update of unknown team ${p.team}`); });
}

function createBot(username, server, port) {
    let created; const promise = new Promise((resolve, reject) => {
        const bot = created = mineflayer.createBot({ host: '127.0.0.1', port: Number(port || args.port || 25575), username, version: '1.21.11', auth: 'offline', fakeHost: `${server}.localhost`, checkTimeoutInterval: 300000, hideErrors: true });
        const timer = setTimeout(() => { bot.end(); reject(new Error(`${username} did not spawn on ${server} within 60s`)); }, 60000);
        bot.msgs = [];
        strictClient(bot, username);
        // The library divides self knockback by 8000, but 1.21.9+ already sends blocks per tick
        bot.once('spawn', () => { bot._client.on('entity_velocity', (p) => { const e = bot.entities[p.entityId]; if (e) e.velocity.set(p.velocity.x, p.velocity.y, p.velocity.z); }); clearTimeout(timer); resolve(bot); });
        bot.once('kicked', (r) => { clearTimeout(timer); bot.gone = `kicked ${JSON.stringify(r).slice(0, 300)}`; reject(new Error(`${username} ${bot.gone}`)); });
        bot.on('error', (e) => { clearTimeout(timer); bot.gone = bot.gone || String(e); reject(e); });
        bot.on('end', (r) => { bot.gone = bot.gone || `ended ${r}`; clearTimeout(timer); reject(new Error(`${username} ${bot.gone}`)); });
        bot.on('messagestr', (m) => bot.msgs.push(m));
    });
    promise.bot = created; return promise; // for who needs the packets before the spawn
}

async function until(fn, timeoutMs = 15000, interval = 150) {
    const deadline = Date.now() + timeoutMs;
    let err;
    while (Date.now() < deadline) {
        try { const v = await fn(); if (v) return v; } catch (e) { err = e; }
        await sleep(interval);
    }
    if (err) throw err;
    return null;
}

const results = [];
async function test(id, name, fn, ms = 240000) {
    const t0 = Date.now();
    let r;
    try {
        r = { status: 'PASS', detail: String(await Promise.race([fn(), sleep(ms).then(() => { throw new Error(`test timed out after ${ms / 1000}s`); })]) || '') };
    } catch (e) { r = { status: 'FAIL', detail: String((e && e.message) || e) }; }
    results.push({ id, name, label: args.label || 'mechanics', ms: Date.now() - t0, ...r });
    log(r.status, id, name, r.detail);
}
function finish() {
    if (args.out) fs.writeFileSync(args.out, JSON.stringify(results, null, 2));
    if (violations.length || results.length) results.push({ id: 'X-client', name: 'A real client would accept everything the bots received', label: args.label || 'mechanics', ms: 0, status: violations.length ? 'FAIL' : 'PASS', detail: [...new Set(violations)].slice(0, 6).join(' ; ') });
    if (args.out) fs.writeFileSync(args.out, JSON.stringify(results, null, 2));
    const failed = results.filter((r) => r.status !== 'PASS').length;
    log(`${results.length - failed}/${results.length} passed`);
    process.exit(failed ? 1 : 0);
}
const assert = (c, m) => { if (!c) throw new Error(typeof m === 'function' ? m() : m); };
const invCount = (bot, name) => bot.inventory.items().filter((i) => i.name === name).reduce((n, i) => n + i.count, 0);
// Bot libraries can throw on packets that arrive during a server switch; that must not kill the whole run
process.on('uncaughtException', (e) => log('client library error:', String(e.stack || e).split('\n').slice(0, 3).join(' | ')));
module.exports = { ROOT, sleep, args, log, cmd, probe, createBot, until, test, finish, results, assert, invCount, Vec3, logFile };
