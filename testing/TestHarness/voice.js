// Simple Voice Chat between two servers: node voice.js --port <proxy>. Needs the official voicechat plugin on both servers.
// The players are connected to different servers, they speak and hear through the plugin of their own server.
'use strict';
const { sleep, args, cmd, probe, createBot, until, test, finish, assert } = require('./lib');
const { VoiceClient, toneOf } = require('./voice-client');
const S1 = 'Server1', S2 = 'Server2', Y = 150, LAG = Number(args.lag || 0); // round trip between the servers in ms
const X = 4000, Z = 4000;
const bots = {}, voice = {};
const tp = async (n, x, z = Z, world = 'overworld', y = Y) => {
    await cmd(bots[n].server, `execute in minecraft:${world} run tp ${n} ${x} ${y} ${z}`, new RegExp(`Teleported ${n} to`)); const other = bots[n].server === S1 ? S2 : S1;
    assert(await until(async () => Math.abs((await probe(other, `player ${n}`)).x - x) < 2, 8000 + LAG * 4), `${other} doesn't know where ${n} is`); await sleep(300 + LAG);
};

async function join(name, server) {
    const bot = await createBot(name, server.toLowerCase()); bot.server = server; bots[name] = bot; voice[name] = new VoiceClient(bot);
    await sleep(500); await cmd(server, `gamemode creative ${name}`); await cmd(server, `effect give ${name} minecraft:levitation 1 0 true`); bot.creative.startFlying();
    await voice[name].connect(); return voice[name];
}
async function leave(name) { voice[name].close(); bots[name].quit(); await sleep(1500 + LAG); }

// Lets `from` speak and returns what every other player heard
async function talk(from, opts) {
    for (const v of Object.values(voice)) v.heard = [];
    const sent = await voice[from].speak(opts); await sleep(400 + LAG); const heard = {};
    for (const [n, v] of Object.entries(voice)) heard[n] = v.heard.filter((h) => h.sender === voice[from].uuid);
    heard.sent = sent; return heard;
}
// Every packet arrives once, in order and unchanged, and it's the right tone
function clear(heard, name, hz = 440, what = 'entity') {
    const h = heard[name]; assert(h.length >= heard.sent.length * 0.96, `${name} heard ${h.length} of ${heard.sent.length} packets (${Object.keys(voice).map((n) => `${n} ${heard[n]?.length}`)}) at ${new Date().toISOString()}`);
    assert(new Set(h.map((p) => p.seq)).size === h.length, `${name} heard packets twice: ${h.map((p) => p.seq)}`); for (let i = 1; i < h.length; i++) assert(h[i].seq > h[i - 1].seq, `${name}: order ${h.map((p) => p.seq)}`);
    const bySeq = new Map(heard.sent.map((p) => [p.seq, p])); for (const p of h) assert(p.data.equals(bySeq.get(p.seq).data), `${name}: audio ${p.seq} was changed`);
    assert(h.every((p) => p.type === what), `${name}: expected ${what}, got ${[...new Set(h.map((p) => p.type))]}`);
    const t = toneOf(h); assert(Math.abs(t.hz - hz) < hz * 0.05 && t.rms > 2000, `${name} heard ${t.hz.toFixed(0)} Hz, volume ${t.rms.toFixed(0)}`);
    return h.map((p) => p.at - bySeq.get(p.seq).at).sort((a, b) => a - b)[h.length >> 1];
}
const silent = (heard, ...names) => { for (const n of names) assert(heard[n].length === 0, `${n} heard ${heard[n].length} packets`); };
const sees = (a, b, what, pred) => until(() => { const s = voice[a].states.get(voice[b].uuid); return s && pred(s); }, 8000 + LAG * 4).then((ok) => assert(ok, () => `${a} doesn't see that ${b} ${what}: ${JSON.stringify(voice[a].states.get(voice[b].uuid))}`));

(async () => {
    await cmd(S1, `fill ${X - 3} ${Y - 1} ${Z - 3} ${X + 3} ${Y - 1} ${Z + 3} air`).catch(() => {});
    await test('V01', 'Players of both servers connect to the voice chat of their own server', async () => {
        await join('VoiceA', S1); await join('VoiceB', S2); await join('VoiceC', S1); await join('VoiceD', S2); let i = 0; for (const n of Object.keys(bots)) await tp(n, X + i++ * 2);
        return `distance ${voice.VoiceA.distance}, voice port of both servers ${voice.VoiceA.target().port} and ${voice.VoiceB.target().port}`;
    });
    await test('V02', 'Everybody has the voice state of everybody (icons)', async () => {
        for (const a of Object.keys(voice)) for (const b of Object.keys(voice)) if (a !== b) await sees(a, b, 'is connected', (s) => !s.disconnected && !s.disabled);
        return '12 pairs';
    });
    await test('V03', 'Local and cross-server proximity chat in both directions', async () => {
        const ms = []; for (const [from, hz] of [['VoiceA', 440], ['VoiceB', 600]]) { const h = await talk(from, { hz }); for (const n of Object.keys(voice)) if (n !== from) ms.push(`${from}>${n} ${clear(h, n, hz)} ms`); silent(h, from); }
        return `every packet once, unchanged, tone correct; median delay ${ms.join(', ')}`;
    });
    await test('V04', 'Distance: heard within the range, not beyond it, in all directions', async () => {
        const d = voice.VoiceA.distance; await tp('VoiceC', X + 200); await tp('VoiceD', X + 200); await tp('VoiceA', X);
        for (const [dx, dz] of [[d - 2, 0], [0, -(d - 2)]]) { await tp('VoiceB', X + dx, Z + dz); clear(await talk('VoiceA'), 'VoiceB'); const h = await talk('VoiceB'); clear(h, 'VoiceA'); assert(h.VoiceA[0].distance === d, `distance ${h.VoiceA[0].distance}`); }
        await tp('VoiceB', X + d + 5); silent(await talk('VoiceA'), 'VoiceB'); silent(await talk('VoiceB'), 'VoiceA'); await tp('VoiceB', X + 2); clear(await talk('VoiceA'), 'VoiceB'); return `${d} blocks`;
    });
    await test('V05', 'Positional audio: the listener has the speaker as an entity at the right place', async () => {
        await tp('VoiceB', X + 12, Z - 9); clear(await talk('VoiceB'), 'VoiceA'); const near = () => { const e = Object.values(bots.VoiceA.entities).find((x) => x.uuid === voice.VoiceB.uuid); return e && Math.hypot(e.position.x - (X + 12), e.position.z - (Z - 9)) < 1.1 && e; }; await until(near, 5000); const e = Object.values(bots.VoiceA.entities).find((x) => x.uuid === voice.VoiceB.uuid); // the spawn of the player can arrive after the first sound assert(e, 'VoiceA does not have VoiceB as an entity');
        assert(Math.hypot(e.position.x - (X + 12), e.position.z - (Z - 9)) < 1.1, `at ${e.position}`); return `${e.position}`;
    });
    await test('V06', 'Whispering has its own range', async () => {
        await tp('VoiceB', X + 5); const h = await talk('VoiceA', { whisper: true }); clear(h, 'VoiceB'); assert(h.VoiceB.every((p) => p.whisper) && h.VoiceB[0].distance < voice.VoiceA.distance, `distance ${h.VoiceB[0].distance}`); return `${h.VoiceB[0].distance} blocks`;
    });
    await test('V07', 'Disabled voice chat: icon on the other server, no audio', async () => {
        voice.VoiceB.setDisabled(true); await sees('VoiceA', 'VoiceB', 'is disabled', (s) => s.disabled); silent(await talk('VoiceA'), 'VoiceB'); voice.VoiceB.setDisabled(false); await sees('VoiceA', 'VoiceB', 'is enabled', (s) => !s.disabled); clear(await talk('VoiceA'), 'VoiceB'); return 'off and on again';
    });
    await test('V08', 'A group with password across servers', async () => {
        voice.VoiceA.createGroup('A group name of 24 chars', 'secret'); const g = await until(() => [...voice.VoiceB.groups.values()].find((x) => x.name === 'A group name of 24 chars'), 8000 + LAG * 4); assert(g && g.password, 'VoiceB does not see the group');
        voice.VoiceB.joinGroup(g.id, 'wrong'); await until(() => voice.VoiceB.joined, 5000); assert(voice.VoiceB.joined?.wrongPassword, `wrong password: ${JSON.stringify(voice.VoiceB.joined)}`);
        voice.VoiceB.joinGroup(g.id, 'secret'); await until(() => voice.VoiceB.joined, 5000); assert(voice.VoiceB.joined?.id === g.id, 'could not join'); await sees('VoiceA', 'VoiceB', 'is in the group', (s) => s.group === g.id); await sees('VoiceC', 'VoiceB', 'is in the group', (s) => s.group === g.id);
        await tp('VoiceB', X + 2000); const ms = [clear(await talk('VoiceA'), 'VoiceB', 440, 'static'), clear(await talk('VoiceB'), 'VoiceA', 440, 'static')]; await tp('VoiceC', X + 1); await tp('VoiceD', X + 1); silent(await talk('VoiceA'), 'VoiceC', 'VoiceD');
        return `heard 2000 blocks away (${ms} ms), not by others`;
    });
    await test('V09', 'A group exists until its last member has left, on both servers', async () => {
        const id = voice.VoiceB.joined.id; voice.VoiceA.leaveGroup(); await sees('VoiceB', 'VoiceA', 'left', (s) => !s.group); assert(voice.VoiceA.groups.has(id) && voice.VoiceB.groups.has(id), 'removed too early'); voice.VoiceA.joinGroup(id, 'secret'); await until(() => voice.VoiceA.joined, 5000); assert(voice.VoiceA.joined?.id === id, 'could not join again');
        voice.VoiceA.leaveGroup(); voice.VoiceB.leaveGroup(); assert(await until(() => !voice.VoiceA.groups.has(id) && !voice.VoiceB.groups.has(id), 8000 + LAG * 4), 'the empty group is still there'); await tp('VoiceB', X + 2); clear(await talk('VoiceA'), 'VoiceB'); return 'removed';
    });
    await test('V10', 'Open and isolated groups', async () => {
        voice.VoiceA.createGroup('Open', null, 1); await until(() => voice.VoiceA.joined, 5000); await sees('VoiceB', 'VoiceA', 'is in a group', (s) => s.group); await sleep(300); clear(await talk('VoiceA'), 'VoiceB'); clear(await talk('VoiceB'), 'VoiceA'); voice.VoiceA.leaveGroup(); await sees('VoiceB', 'VoiceA', 'left', (s) => !s.group);
        voice.VoiceA.createGroup('Isolated', null, 2); await until(() => voice.VoiceA.joined, 5000); await sees('VoiceB', 'VoiceA', 'is in a group', (s) => s.group); silent(await talk('VoiceA'), 'VoiceB'); silent(await talk('VoiceB'), 'VoiceA'); voice.VoiceA.leaveGroup(); await sees('VoiceB', 'VoiceA', 'left', (s) => !s.group); return 'open is heard nearby, isolated neither speaks nor hears';
    });
    await test('V11', 'Dimensions are separate', async () => {
        await tp('VoiceB', X, Z, 'the_nether'); await sleep(2000); silent(await talk('VoiceA'), 'VoiceB'); silent(await talk('VoiceB'), 'VoiceA'); await tp('VoiceA', X, Z, 'the_nether'); await sleep(2000); clear(await talk('VoiceA'), 'VoiceB'); clear(await talk('VoiceB'), 'VoiceA');
        await tp('VoiceA', X); await tp('VoiceB', X + 2); await sleep(2000); clear(await talk('VoiceA'), 'VoiceB'); return 'same position in overworld and nether';
    });
    await test('V12', 'Spectators are not seen, but heard according to the configuration', async () => {
        await tp('VoiceC', X + 3); await cmd(S1, 'gamemode spectator VoiceA'); await sleep(800 + LAG); const h = await talk('VoiceA'), b = h.VoiceB.length, c = h.VoiceC.length; assert((b > 0) === (c > 0) && (b === 0 || h.VoiceB[0].type === h.VoiceC[0].type), `VoiceB (other server) ${b}, VoiceC (same server) ${c}`); clear(await talk('VoiceB'), 'VoiceA');
        await cmd(S2, 'gamemode spectator VoiceB'); await cmd(S1, 'gamemode creative VoiceA'); await sleep(800 + LAG); clear(await talk('VoiceA'), 'VoiceB'); await cmd(S2, 'gamemode creative VoiceB'); await sleep(500); bots.VoiceA.creative.startFlying(); bots.VoiceB.creative.startFlying(); return `${b} packets on both servers, same as with one server`;
    });
    await test('V13', 'Permissions to speak and listen', async () => {
        const perm = (s, n, p, v) => cmd(s, `mpt 0 setperm ${n} ${p} ${v}`, /MPT 0 ok/); await tp('VoiceA', X); await tp('VoiceB', X + 2);
        await perm(S1, 'VoiceA', 'voicechat.speak', 'false'); silent(await talk('VoiceA'), 'VoiceB', 'VoiceC'); await perm(S1, 'VoiceA', 'voicechat.speak', 'true'); clear(await talk('VoiceA'), 'VoiceB');
        await perm(S2, 'VoiceB', 'voicechat.listen', 'false'); silent(await talk('VoiceA'), 'VoiceB'); await perm(S2, 'VoiceB', 'voicechat.listen', 'true'); clear(await talk('VoiceA'), 'VoiceB'); return 'checked by the own server of the player';
    });
    await test('V14', 'Disconnecting and joining again', async () => {
        const id = voice.VoiceB.uuid; await leave('VoiceB'); assert(await until(() => !voice.VoiceA.states.has(id), 8000), 'VoiceA still has the voice state'); silent(await talk('VoiceA'), 'VoiceB'); await join('VoiceB', S2); await tp('VoiceB', X + 2); await sees('VoiceA', 'VoiceB', 'is back', (s) => !s.disconnected); clear(await talk('VoiceA'), 'VoiceB'); clear(await talk('VoiceB'), 'VoiceA'); return 'heard again';
    });
    await test('V15', 'Switching servers through the proxy, with a group', async () => {
        voice.VoiceA.createGroup('Travel'); await until(() => voice.VoiceA.joined, 5000); const id = voice.VoiceA.joined.id; await sees('VoiceB', 'VoiceA', 'is in the group', (s) => s.group === id);
        const go = async (n, s) => { const spawned = new Promise((r) => bots[n]._client.once('login', r)); bots[n].chat(`/server ${s.toLowerCase()}`); await Promise.race([spawned, sleep(20000)]); bots[n].server = s; await sleep(2000); bots[n].creative.startFlying(); await voice[n].connect(); await sleep(500 + LAG); };
        await go('VoiceA', S2); await tp('VoiceA', X); await tp('VoiceC', X + 2); voice.VoiceA.joined && assert(voice.VoiceA.joined.id === id, `group after the switch: ${JSON.stringify(voice.VoiceA.joined)}`); await sees('VoiceC', 'VoiceA', 'is still in the group', (s) => s.group === id && !s.disconnected);
        voice.VoiceA.leaveGroup(); await sees('VoiceC', 'VoiceA', 'left the group', (s) => !s.group); const h = await talk('VoiceA'); clear(h, 'VoiceB'); clear(h, 'VoiceC'); clear(await talk('VoiceC'), 'VoiceA'); await go('VoiceA', S1); await tp('VoiceA', X); const h2 = await talk('VoiceA'); clear(h2, 'VoiceB'); clear(h2, 'VoiceC'); return 'to server2 and back, still in the group, heard once by both servers';
    });
    await test('V16', 'Four players speak at the same time for 10 seconds', async () => {
        let i = 0; for (const n of Object.keys(bots)) await tp(n, X + i++ * 2); for (const v of Object.values(voice)) v.heard = [];
        const sent = {}; await Promise.all(Object.keys(voice).map(async (n, k) => { sent[n] = await voice[n].speak({ hz: 300 + 100 * k, ms: 10000 }); })); await sleep(500 + LAG);
        for (const n of Object.keys(voice)) for (const [k, m] of Object.keys(voice).entries()) if (n !== m) clear({ sent: sent[m], [n]: voice[n].heard.filter((h) => h.sender === voice[m].uuid) }, n, 300 + 100 * k); return '12 pairs, 500 packets each';
    });
    if (args.control) await test('V17', 'After an interruption between the servers old audio is not replayed', async () => {
        const net = (q) => fetch(`http://127.0.0.1:${args.control}/${q}`); for (const v of Object.values(voice)) v.heard = []; const speaking = voice.VoiceA.speak({ ms: 12000 }); await sleep(2000); const dropped = async () => (await (await net('stats')).json()).stats.dropped, before = await dropped(); await net('drop?port=35354,35355,25566,25567'); assert(await dropped() > before, 'no connection was interrupted'); await sleep(3000); await net('stall?ms=3000'); const sent = await speaking; await sleep(1500);
        const h = voice.VoiceB.heard.filter((x) => x.sender === voice.VoiceA.uuid), by = new Map(sent.map((p) => [p.seq, p.at])), late = Math.max(...h.map((p) => p.at - by.get(p.seq))); assert(late < 1000 + LAG * 2, `audio arrived ${late} ms late`); assert(h.length < sent.length - 50, `the line was blocked for 3 s, but ${h.length} of ${sent.length} packets arrived`); assert(h.at(-1).seq === sent.at(-1).seq, 'not heard any more after the interruption');
        assert(new Set(h.map((p) => p.seq)).size === h.length, 'heard twice'); return `${sent.length - h.length} of ${sent.length} packets lost, the latest was ${late} ms late`;
    });
    for (const n of Object.keys(bots)) { try { voice[n].close(); bots[n].quit(); } catch {} }
    await sleep(500); finish();
})();
