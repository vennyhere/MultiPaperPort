// Server resource packs on two servers: node packs.js --port <proxy> [--stage same|different|required]
// The bots answer like the client does. The stages need the same pack, different packs or a required pack in server.properties,
// `--configure <stage>` writes that. What a real client does with the packets is checked with packs-real.js
'use strict';
const fs = require('fs'), path = require('path');
const { ROOT, sleep, args, probe, createBot, until, test, finish, assert } = require('./lib');
const { packServer } = require('./packs-lib');
const S1 = 'Server1', S2 = 'Server2', LAG = Number(args.lag || 0), RESULT = { SUCCESSFULLY_LOADED: 0, DECLINED: 1, FAILED_DOWNLOAD: 2, ACCEPTED: 3, DOWNLOADED: 4 };
const id = (n) => `0000000${n}-0000-0000-0000-000000000001`;

// Keeps what the client has loaded, and what it was told to do
async function packBot(name, server, answer = ['ACCEPTED', 'DOWNLOADED', 'SUCCESSFULLY_LOADED']) {
    const joining = createBot(name, server.toLowerCase()); let bot; const p = { log: [], loaded: new Map(), answer };
    const hook = (b) => {
        b._client.on('add_resource_pack', (k) => { p.log.push(`+${k.uuid[7]}${k.forced ? '!' : ''}`); p.last = k; p.loaded.delete(k.uuid); for (const r of p.answer) b._client.write('resource_pack_receive', { uuid: k.uuid, result: RESULT[r] }); if (p.answer.includes('SUCCESSFULLY_LOADED')) p.loaded.set(k.uuid, k); });
        b._client.on('remove_resource_pack', (k) => { p.log.push(`-${k.uuid ? k.uuid[7] : '*'}`); if (k.uuid) p.loaded.delete(k.uuid); else p.loaded.clear(); });
    };
    hook(joining.bot); bot = await joining; p.bot = bot; p.name = name; p.server = server; return p;
}
const take = (p) => p.log.splice(0).join(' ');
const state = (srv, name) => probe(srv, `packs ${name}`);
const ALL = (n, k) => k.map((s) => `${n}:${s}`).join(','), OK3 = ['ACCEPTED', 'DOWNLOADED', 'SUCCESSFULLY_LOADED'];
async function clean(name) { await state(S1, name); await state(S2, name); }
async function switchTo(p, server) { const other = server === S1 ? S2 : S1; await probe(other, `connect ${p.name} ${server.toLowerCase()}`); assert(await until(async () => (await probe(server, `player ${p.name}`)).local === 'true', 20000), `${p.name} didn't get to ${server}`); await sleep(800 + LAG * 2); p.server = server; }
async function both(name, status) { for (const s of [S1, S2]) assert(await until(async () => { const r = await state(s, name); return r.status === status && r.has === String(status === 'SUCCESSFULLY_LOADED'); }, 5000 + LAG * 4), `${s} doesn't have status ${status}`); }

(async () => {
    const s = await packServer(35398), pack = (srv, name, what, n, file, req = false) => probe(srv, `pack ${name} ${what} ${n} ${s.url(file)} ${s.sha(file)} ${req}`);
    if (args.configure) {
        for (const srv of [S1, S2]) {
            const f = path.join(ROOT, srv, 'server.properties'), file = args.configure === 'different' && srv === S2 ? 'b' : 'a'; let t = fs.readFileSync(f, 'utf8');
            for (const [k, v] of Object.entries({ 'resource-pack': s.url(file).replace(/:/g, '\\:'), 'resource-pack-id': id(1), 'resource-pack-sha1': s.sha(file), 'resource-pack-prompt': '{"text"\\:"Our pack"}', 'require-resource-pack': String(args.configure === 'required') })) t = t.replace(new RegExp(`^${k}=.*$`, 'm'), () => `${k}=${v}`);
            fs.writeFileSync(f, t);
        }
        process.exit();
    }
    if (args.stage) {
        await test(`RP-${args.stage}`, { same: 'The pack of server.properties is loaded once, also after switching servers', different: 'A server with another pack gets it loaded', required: 'Declining a required pack disconnects' }[args.stage], async () => {
            if (args.stage === 'required') { const bot = createBot('PackNo', 'server1'); const r = await packBot('PackNo2', S2, ['DECLINED']).then(() => 'joined', (e) => e.message); bot.bot.quit(); bot.catch(() => {}); assert(r !== 'joined' && (await probe(S2, 'player PackNo2')).online === 'false', r); return `not let in: ${r.slice(0, 120)}`; }
            const p = await packBot('PackA', S1), join = take(p); assert(join === '+1', `join: ${join}`); assert(/Our pack/.test(JSON.stringify(p.last.promptMessage)) && p.last.url === s.url('a') && p.last.hash === s.sha('a'), JSON.stringify(p.last));
            await both('PackA', 'SUCCESSFULLY_LOADED'); await switchTo(p, S2); const first = take(p); await both('PackA', 'SUCCESSFULLY_LOADED'); await switchTo(p, S1); const second = take(p); await both('PackA', 'SUCCESSFULLY_LOADED'); p.bot.quit();
            if (args.stage === 'same') assert(first === '' && second === '', `sent again: ${first} / ${second}`); else assert(/\+1/.test(first) && /\+1/.test(second), `not updated: ${first} / ${second}`); return `join ${join}, switch "${first}", back "${second}"`;
        });
        finish(); return;
    }
    const A = await packBot('PackA', S1), B = await packBot('PackB', S2); await clean('PackA'); take(A); take(B);
    for (const [code, title, srv] of [['RP01', 'A second setResourcePack replaces the first (upstream #408)', S1], ['RP02', 'The same from another server', S2]]) await test(code, title, async () => {
        for (const [n, f] of [[1, 'a'], [2, 'b']]) { await pack(srv, 'PackA', 'set', n, f); await sleep(700 + LAG * 2); const log = take(A); assert(log === `-* +${n}`, log); assert(A.last.url === s.url(f) && A.last.hash === s.sha(f), 'wrong pack'); }
        const home = await state(S1, 'PackA'), other = await state(S2, 'PackA'); assert(home.events === `${ALL('PackA:1', OK3)},${ALL('PackA:2', OK3)}`, `events ${home.events}`); assert(other.events === '', `event on the other server: ${other.events}`); await both('PackA', 'SUCCESSFULLY_LOADED'); return 'events once, only on the own server';
    });
    await test('RP03', 'Pack requests with a callback, from both servers', async () => {
        for (const srv of [S1, S2]) { await probe(S1, 'pack PackA clear'); await sleep(500 + LAG); take(A); await clean('PackA'); await pack(srv, 'PackA', 'request', 3, 'c', true); await sleep(700 + LAG * 2); const log = take(A); assert(log === '+3!', `${srv}: ${log}`); const r = await state(srv, 'PackA'); assert(r.events.split(',').filter((e) => e.startsWith('callback')).join() === ALL('callback:3', OK3), `${srv}: ${r.events}`); } return 'all answers reach the callback';
    });
    await test('RP04', 'Stacked packs are added in order and removed one by one, from both servers', async () => {
        for (const srv of [S1, S2]) { await probe(srv, 'pack PackA clear'); for (const [n, f] of [[1, 'a'], [2, 'b'], [3, 'c']]) await pack(srv, 'PackA', 'add', n, f); await probe(srv, 'pack PackA remove 2'); await sleep(700 + LAG * 2); const log = take(A); assert(log === '-* +1 +2 +3 -2', log); assert([...A.loaded.keys()].join() === `${id(1)},${id(3)}`, [...A.loaded.keys()].join()); } return '-* +1 +2 +3 -2';
    });
    await test('RP05', 'Declined and failed packs', async () => {
        for (const [answer, status] of [[['DECLINED'], 'DECLINED'], [['ACCEPTED', 'FAILED_DOWNLOAD'], 'FAILED_DOWNLOAD']]) { await clean('PackA'); A.answer = answer; await pack(S2, 'PackA', 'set', 4, 'd'); await sleep(500 + LAG * 2); const r = await state(S1, 'PackA'); assert(r.events === ALL('PackA:4', answer), r.events); await both('PackA', status); } A.answer = OK3; return 'same status on both servers';
    });
    await test('RP06', 'Switching servers keeps the packs and their status, without sending them again', async () => {
        await pack(S1, 'PackA', 'set', 1, 'a'); await pack(S1, 'PackA', 'add', 2, 'b'); await both('PackA', 'SUCCESSFULLY_LOADED'); await clean('PackA'); take(A);
        for (const to of [S2, S1]) { await switchTo(A, to); const log = take(A); assert(log === '', `sent again: ${log}`); await both('PackA', 'SUCCESSFULLY_LOADED'); for (const x of [S1, S2]) { const r = await state(x, 'PackA'); assert(!r.events, r.events); } } return 'there and back';
    });
    await test('RP07', 'Events after a switch come on the new server, once', async () => {
        await switchTo(A, S2); await clean('PackA'); await pack(S1, 'PackA', 'set', 3, 'c'); await sleep(700 + LAG * 2); const n = await state(S2, 'PackA'), o = await state(S1, 'PackA'); assert(n.events === ALL('PackA:3', OK3) && !o.events, `${n.events} / ${o.events}`); return n.events;
    });
    await test('RP08', 'A player who leaves and joins again has no pack', async () => {
        A.bot.quit(); await sleep(1500 + LAG * 2); const again = await packBot('PackA', S1); for (const x of [S1, S2]) assert(await until(async () => (await state(x, 'PackA')).status === 'null', 5000 + LAG * 4), `${x} still has a status`); assert(take(again) === '', 'got a pack'); again.bot.quit(); return 'status null';
    });
    B.bot.quit(); s.close(); await sleep(500); finish();
})();
