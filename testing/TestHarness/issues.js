// Regression tests for bugs of the upstream tracker (github.com/MultiPaper/MultiPaper), named after the issue.
// Run through: node mechanics.js --suite issues. Player a is on server1 (west of the border), b on server2 (east).
'use strict';
const fs = require('fs'); const { sleep, cmd, probe, until, assert, logFile, Vec3 } = require('./lib');

module.exports = async (c) => {
    const { T, tp, ent, both, num, pl, block, home, clearTagged, S1, S2, W, BX, BZ, Y } = c;
    const A = () => c.a().username, B = () => c.b().username, E = 'world_the_end';
    const count = (file, text) => fs.readFileSync(file, 'utf8').split(text).length - 1;

    await T('G409', 'Wither: the boss bar shows its health to players of both servers (#409)', async () => {
        await cmd(S2, 'gamerule minecraft:mob_griefing false'); await cmd(S2, `summon minecraft:wither ${BX + 14} ${Y + 1} ${BZ + 8} {Silent:1b,Tags:["iw"]}`, /Summoned/); const out = []; await cmd(S1, `gamemode creative ${A()}`); await cmd(S2, `gamemode creative ${B()}`);
        const bars = () => [c.a(), c.b()].map((p) => p.bossBars.map((q) => q.health));
        try {
            for (const [s, n] of [[S2, B()], [S1, A()], [S2, B()]]) {
                await sleep(800); await cmd(s, `damage @e[tag=iw,limit=1] 60 minecraft:player_attack by ${n}`); let h;
                const ok = await until(async () => { h = num(await probe(S2, 'entity iw'), 'health') / 300; return h < 1 - 0.1 * (out.length + 1) && bars().every((q) => q.length === 1 && Math.abs(q[0] - h) < 0.02); }, 8000, 200); assert(ok, `after the hit from ${s}: health ${h}, bars ${JSON.stringify(bars())}`); out.push(h.toFixed(2));
            }
        } finally { await clearTagged('iw'); await cmd(S2, 'gamerule minecraft:mob_griefing true'); await home(); }
        assert(await until(() => bars().every((q) => q.length === 0), 25000), `bars stay: ${JSON.stringify(bars())}`); await both((s) => cmd(s, 'kill @e[type=item]')); return `health ${out.join(', ')} on both`;
    });

    await T('G400', 'A player who already glides when they come into view has the gliding pose (#400)', async () => {
        const a = c.a(), b = c.b(); await cmd(S1, `item replace entity ${A()} armor.chest with minecraft:elytra`, /Replaced/); await cmd(S2, `gamemode creative ${B()}`); await tp(S2, B(), BX + 600, Y + 60, BZ + 8); await until(() => !ent(b, a), 10000);
        await cmd(S1, `gamemode creative ${A()}`); await tp(S1, A(), BX - 8, Y + 150, BZ + 8); await sleep(400); a._client.write('entity_action', { entityId: a.entity.id, actionId: 'start_fall_flying', jumpBoost: 0 });
        assert(await until(async () => (await pl(S1, A())).gliding === 'true', 4000, 100), 'not gliding'); let flags, pose; const l = (p) => { const e = ent(b, a); for (const m of p.metadata) if (e && p.entityId === e.id) { if (m.key === 0) flags = m.value; if (m.key === 6) pose = m.value; } }; b._client.on('entity_metadata', l);
        await cmd(S2, `tp ${B()} ${BX + 8} ${Y + 100} ${BZ + 8}`, /Teleported/); const ok = await until(() => ent(b, a) && flags !== undefined, 10000, 50); await sleep(700); const still = (await pl(S1, A())).gliding; b._client.removeListener('entity_metadata', l);
        const other = (await pl(S2, A())).gliding; await cmd(S1, `clear ${A()}`); await home(); assert(ok, 'the player did not appear'); assert(still === 'true', 'landed too early'); assert(flags & 0x80 && (pose === 1 || pose === undefined || pose === 'fall_flying'), `flags ${flags}, pose ${pose}, server2 gliding=${other}`); return `flags ${flags}, pose ${pose}`;
    });

    await T('G398', 'A passenger of a boat that a player of the other server steers can get out (#398), the boat stays visible (#401)', async () => {
        const a = c.a(), b = c.b(), z = BZ + 4; await cmd(S1, `summon minecraft:oak_boat ${BX - 6} ${Y + 1} ${z} {Tags:["ib"]}`, /Summoned/); await sleep(700); const boat = (bot) => Object.values(bot.entities).filter((e) => e.name === 'oak_boat'), out = [];
        const getIn = async (s, bot, e, command) => { // like a player, and like a plugin
            if (command) return cmd(s, `ride ${bot.username} mount @e[tag=ib,limit=1]`, /riding|started/i);
            await cmd(s, `tp ${bot.username} ${BX - 4} ${Y + 1} ${z}`, /Teleported/); await sleep(800); await bot.activateEntity(e);
        };
        for (const [driver, sd, guest, sg] of [[a, S1, b, S2], [b, S2, a, S1]]) {
            await cmd(sd, `ride ${driver.username} mount @e[tag=ib,limit=1]`, /riding|started/i); await sleep(600); await getIn(sg, guest, boat(guest)[0], out.length);
            assert(await until(async () => (await both((s) => pl(s, guest.username))).every((q) => q.vehicle.includes('BOAT')), 8000), 'guest is not in the boat on both servers'); await sleep(500);
            guest._client.write('player_input', { inputs: { shift: true } }); const left = await until(async () => (await both((s) => pl(s, guest.username))).every((q) => q.vehicle === 'none'), 5000, 200); guest._client.write('player_input', { inputs: {} }); assert(left, `${guest.username} can't get out`); await sleep(500);
            assert((await both((s) => pl(s, driver.username))).every((q) => q.vehicle.includes('BOAT')), 'the driver fell out'); driver._client.write('player_input', { inputs: { shift: true } }); assert(await until(async () => (await both((s) => pl(s, driver.username))).every((q) => q.vehicle === 'none'), 5000, 200), 'the driver can not get out'); driver._client.write('player_input', { inputs: {} });
            assert(await until(() => boat(a).length === 1 && boat(b).length === 1, 5000), `boats seen: ${boat(a).length}, ${boat(b).length}`); out.push(sd);
        }
        // Over the border with a driver, and back into the view of a player who was away. Boats don't drive through players, so make room
        await tp(S2, B(), BX + 4.5, Y + 1, BZ + 12.5);
        await cmd(S1, `tp @e[tag=ib] ${BX - 6} ${Y + 1} ${z}`); await sleep(500); await cmd(S1, `ride ${A()} mount @e[tag=ib,limit=1]`, /riding|started/i); await sleep(500); const id = (await probe(S1, 'ents ib')).e[0].uuid;
        for (let x = BX - 6; x <= BX + 12; x += 0.4) { a._client.write('vehicle_move', { x, y: Y + 1, z, yaw: -90, pitch: 0, onGround: true }); await sleep(50); }
        assert(await until(async () => (await both((s) => probe(s, 'ents ib'))).every((r) => r.count === '1' && r.e[0].x > BX + 8 && r.e[0].uuid === id), 8000), `boat at ${(await both((s) => probe(s, 'ents ib'))).map((r) => `${r.count} ${r.e[0]?.x}`)}, started at ${BX - 6}, driver in ${(await both((s) => pl(s, A()))).map((q) => q.vehicle)}`);
        await cmd(S2, `gamemode creative ${B()}`); await tp(S2, B(), BX + 500, Y + 60, BZ + 8); await until(() => boat(b).length === 0, 8000); await tp(S2, B(), BX + 4.5, Y + 1, BZ + 8.5); const seen = await until(() => boat(b).length === 1 && boat(a).length === 1, 15000); const n = [boat(a).length, boat(b).length];
        await cmd(S1, `ride ${A()} dismount`); await clearTagged('ib'); await both((s) => cmd(s, 'kill @e[type=item]')); await home(); assert(seen, `boats seen after the border: ${n}`); return `drivers on ${out}, boat crossed the border and is seen by both`;
    });

    await T('G388', 'An entity riding on a player is seen by the other server, without errors (#388)', async () => {
        const a = c.a(), b = c.b(), before = [S1, S2].map((s) => count(logFile(s), 'Sending an empty entity')); await cmd(S1, `summon minecraft:armor_stand ${BX - 4} ${Y + 1} ${BZ + 8} {Tags:["ip"]}`, /Summoned/); await cmd(S2, `summon minecraft:armor_stand ${BX + 4} ${Y + 1} ${BZ + 8} {Tags:["ip2"]}`, /Summoned/); await sleep(600);
        await cmd(S1, `ride @e[tag=ip,limit=1] mount ${A()}`, /riding|started|players/i).catch(() => {}); let how = 'command'; if (!(await probe(S1, 'ents ip')).e.length || !(await probe(S1, `mount ip ${A()}`)).ok) how = 'plugin'; await probe(S2, `mount ip2 ${B()}`);
        const stands = (bot) => Object.values(bot.entities).filter((e) => e.name === 'armor_stand').length; assert(await until(() => stands(a) === 2 && stands(b) === 2, 8000), `stands seen ${stands(a)}, ${stands(b)}`);
        for (let i = 0; i < 2; i++) { // away, and back: both the rider and its player have to follow
            await cmd(S2, `gamemode creative ${B()}`); await tp(S2, B(), BX + 600, Y + 60, BZ + 8); await until(() => !ent(b, a), 10000); await sleep(1500); await tp(S2, B(), BX + 4.5, Y + 1, BZ + 8.5); await until(() => ent(b, a) && ent(a, b), 10000); await sleep(1500);
        }
        const r = await both(async (s) => `${(await probe(s, 'ents ip')).count}/${(await probe(s, 'ents ip2')).count}`), v = [stands(a), stands(b)]; await clearTagged('ip'); await clearTagged('ip2'); await home();
        const errors = [S1, S2].map((s, i) => count(logFile(s), 'Sending an empty entity') - before[i]); assert(errors.every((n) => n === 0), `${errors} errors in the logs`); assert(v[1] >= 1 && r.every((q) => q[0] === '1'), `stands on the servers ${r}, seen ${v}`); return `stands on the servers ${r}, seen ${v}, no errors`;
    });

    await T('G322', 'Monsters spawn in chunks of the other server around a player (#322)', async () => {
        const X = BX + 24, z = BZ - 8; // a dark room on server2's side; only the player of server1 is near enough for monsters, b keeps the chunks
        await cmd(S2, `fill ${X - 4} ${Y + 1} ${z - 6} ${X + 6} ${Y + 4} ${z + 20} minecraft:air`); await cmd(S2, `fill ${X - 5} ${Y + 5} ${z - 7} ${X + 7} ${Y + 5} ${z + 21} minecraft:stone`, /filled/i); await cmd(S2, `gamemode spectator ${B()}`); await cmd(S1, `gamemode creative ${A()}`);
        await tp(S1, A(), BX - 10, Y + 1, BZ + 8); await cmd(S1, 'time set 18000'); await cmd(S1, 'gamerule minecraft:spawn_mobs true'); let m; const own = (await probe(S2, `owner ${W} ${Math.floor(X / 16)} ${Math.floor(z / 16)}`)).owner;
        const ok = await until(async () => { m = num(await probe(S2, `near ${W} ${BX + 50} 60 ${BZ + 8} 49`), 'monsters') /* also in the caves below */; return m > 0; }, 60000, 1000); await cmd(S1, 'gamerule minecraft:spawn_mobs false'); await cmd(S1, 'time set 1000'); await both((s) => cmd(s, 'kill @e[type=!player]')); await cmd(S2, `fill ${X - 5} ${Y + 5} ${z - 7} ${X + 7} ${Y + 5} ${z + 21} minecraft:air`); await home();
        assert(own === 'local', `the room belongs to ${own}`); assert(ok, 'no monsters in 60 seconds'); return `${m} monsters in the chunks of server2 around the player of server1`;
    });

    await T('G205', 'Droppers across the border while a server lags: no item is duplicated or lost (#205)', async () => {
        const z = BZ + 6; await cmd(S1, `setblock ${BX - 1} ${Y + 1} ${z} minecraft:dropper[facing=east]{Items:[{Slot:0b,id:"minecraft:diamond",count:16}]}`, /Changed/); await cmd(S2, `setblock ${BX} ${Y + 1} ${z} minecraft:dropper[facing=west]`, /Changed/); await sleep(800);
        const total = async (s) => num(await block(s, BX - 1, Y + 1, z), 'items') + num(await block(s, BX, Y + 1, z), 'items') + num(await probe(s, 'items DIAMOND'), 'count'); const pulse = async (s, x) => { await cmd(s, `setblock ${x} ${Y + 2} ${z} minecraft:redstone_block`); await sleep(150); await cmd(s, `setblock ${x} ${Y + 2} ${z} minecraft:air`); };
        for (let i = 0; i < 12; i++) { if (i % 3 === 0) await probe(S1, 'lag 900'); if (i % 3 === 1) await probe(S2, 'lag 900'); await Promise.all([pulse(S1, i % 2 ? BX - 1 : BX), pulse(S2, i % 2 ? BX : BX - 1)]); }
        let t; const ok = await until(async () => { t = await both(total); return t.every((q) => q === 16); }, 8000, 500); await both((s) => cmd(s, `kill @e[type=item]`)); for (const x of [BX - 1, BX]) for (const y of [Y + 1, Y + 2]) await cmd(x < BX ? S1 : S2, `setblock ${x} ${y} ${z} minecraft:air`); await both((s) => cmd(s, `kill @e[type=item]`)); assert(ok, `16 diamonds became ${t}`); return '16 diamonds after 24 pulses with lag';
    });

    await T('G210', 'Fast clocks across the border: pistons, lamps, rails and dust end in the right state (#204, #207, #210, #213, #229, #231, #271)', async () => {
        const z = BZ - 6, y = Y + 1, kinds = ['PISTON', 'STICKY_PISTON', 'GOLD_BLOCK', 'PISTON_HEAD', 'MOVING_PISTON', 'REDSTONE_WIRE', 'POWERED_RAIL', 'REDSTONE_LAMP', 'REPEATER']; await both((s) => cmd(s, 'kill @e[type=item]'));
        // a line of dust from server1 to server2, powered from both ends. Pistons on both sides and one that pushes over the border
        await cmd(S1, `fill ${BX - 6} ${y} ${z} ${BX - 1} ${y} ${z} minecraft:redstone_wire`, /filled/i); await cmd(S2, `fill ${BX} ${y} ${z} ${BX + 5} ${y} ${z} minecraft:redstone_wire`, /filled/i);
        await cmd(S1, `setblock ${BX - 3} ${y} ${z + 1} minecraft:sticky_piston[facing=south]`); await cmd(S1, `setblock ${BX - 3} ${y} ${z + 2} minecraft:gold_block`); await cmd(S2, `setblock ${BX + 2} ${y} ${z + 1} minecraft:sticky_piston[facing=south]`); await cmd(S2, `setblock ${BX + 2} ${y} ${z + 2} minecraft:gold_block`);
        await cmd(S1, `setblock ${BX - 1} ${y} ${z - 1} minecraft:sticky_piston[facing=east]`); await cmd(S2, `setblock ${BX} ${y} ${z - 1} minecraft:gold_block`); await cmd(S2, `setblock ${BX + 4} ${y} ${z + 1} minecraft:powered_rail`); await cmd(S2, `setblock ${BX + 5} ${y} ${z + 1} minecraft:redstone_lamp`); await cmd(S1, `setblock ${BX - 5} ${y} ${z + 1} minecraft:redstone_lamp`); await sleep(800);
        const state = async (s) => { const t = []; for (let x = BX - 7; x <= BX + 7; x++) for (let k = -1; k <= 4; k++) { const q = await block(s, x, y, z + k); if (q.type !== 'AIR') t.push(`${x - BX},${k}:${q.type}${/(powered=true|lit=true|extended=true)/.test(q.data) || /power=[1-9]/.test(q.data) ? '+' : ''}`); } return t.join(' '); };
        const start = await both(state), out = []; assert(start[0] === start[1], `different from the start: ${start.join(' | ')}`); const ends = [[S1, BX - 7], [S2, BX + 6]];
        for (const [pause, lag] of [[100, 0], [160, 0], [60, 0], [110, 250]]) {
            for (let i = 0; i < 10; i++) { const [s, x] = ends[i % 2]; if (lag && i % 4 === 1) await probe(i % 8 === 1 ? S1 : S2, `lag ${lag}`); await cmd(s, `setblock ${x} ${y} ${z} minecraft:redstone_block`); await sleep(pause); await cmd(s, `setblock ${x} ${y} ${z} minecraft:air`); await sleep(pause); }
            let now; const ok = await until(async () => { now = await both(state); return now.every((q) => q === now[0] && !q.includes('+') && !/MOVING|HEAD/.test(q)) && (now[0].match(/GOLD/g) || []).length === 3 && now[0].replace(/\S+GOLD_BLOCK ?/g, '') === start[0].replace(/\S+GOLD_BLOCK ?/g, ''); }, 8000, 500); const items = (await both((s) => probe(s, 'items REDSTONE'))).map((q) => q.count).join();
            assert(ok && items === '0,0', `pause ${pause}, lag ${lag}: ${now.join(' | ')}, dust on the ground ${items}, at the start ${start[0]}`); const l = (await both((s) => probe(s, `light ${W} ${BX + 5} ${y + 1} ${z + 1}`))).map((q) => q.light).join(); assert(l === '0,0', `light stays: ${l}`); out.push(`${pause}${lag ? ' with lag' : ''}`);
        }
        await cmd(S1, `fill ${BX - 7} ${y} ${z - 1} ${BX - 1} ${y} ${z + 4} minecraft:air`); await cmd(S2, `fill ${BX} ${y} ${z - 1} ${BX + 7} ${y} ${z + 4} minecraft:air`); return `10 pulses each with ${out.join(', ')} ms`;
    });

    await T('G284', 'Mobs and items of both servers travel to the Nether and to the End, and stay there (#284)', async () => {
        const out = []; for (const [s, n, x] of [[S1, A(), BX - 10], [S2, B(), BX + 10]]) for (const [portal, w] of [['nether_portal[axis=x]', 'world_nether'], ['end_portal', 'world_the_end']]) {
            const z = BZ - 4, y = Y + 2; if (portal.startsWith('n')) { await cmd(s, `fill ${x - 1} ${y - 1} ${z} ${x + 2} ${y + 3} ${z} minecraft:obsidian`, /filled/i); await cmd(s, `fill ${x} ${y} ${z} ${x + 1} ${y + 2} ${z} minecraft:${portal}`, /filled/i); } else await cmd(s, `setblock ${x} ${y} ${z} minecraft:${portal}`, /Changed/);
            await cmd(s, `summon minecraft:pig ${x + 0.5} ${y} ${z + 0.5} {NoAI:1b,PersistenceRequired:1b,Tags:["it"]}`, /Summoned/); await cmd(s, `summon minecraft:item ${x + 0.5} ${y + 0.2} ${z + 0.5} {Item:{id:"minecraft:diamond",count:3},Tags:["it"]}`, /Summoned/);
            let r; const there = async () => { r = await both((q) => probe(q, 'ents it')); return r.some((q) => q.e.filter((e) => e.world === w).length === 2); }; const ok = await until(there, 30000, 500); await cmd(s, `fill ${x - 1} ${y - 1} ${z} ${x + 2} ${y + 3} ${z} minecraft:air`);
            assert(ok, `${s} ${w}: ${JSON.stringify(r.map((q) => q.e))}`); await sleep(5000); assert(await there() && r.every((q) => q.e.every((e) => e.world === w)), `${s} ${w}: gone or also here: ${JSON.stringify(r.map((q) => q.e))}`); await clearTagged('it'); await both((q) => cmd(q, `execute in minecraft:${w === 'world_nether' ? 'the_nether' : 'the_end'} run kill @e[type=!player]`)); out.push(`${s} ${w}`);
        }
        return out.join(', ');
    });

    await T('G283', 'A player opens the chest of a llama while riding it, on both servers (#283)', async () => {
        for (const [s, p, x] of [[S1, c.a(), BX + 6], [S2, c.b(), BX - 6]]) { // in the chunk of the other server
            await cmd(s === S1 ? S2 : S1, `summon minecraft:llama ${x} ${Y + 1} ${BZ + 8} {Tame:1b,ChestedHorse:1b,Strength:5,Tags:["il"],NoAI:1b}`, /Summoned/); await sleep(800); await tp(s, p.username, x + 1, Y + 1, BZ + 8); await sleep(800); await cmd(s, `ride ${p.username} mount @e[tag=il,limit=1]`, /riding|started/i); await sleep(1000);
            let w = null; const l = (d) => { w = d; }; p._client.on('open_horse_window', l); for (const e of ['open_window']) p._client.on(e, l); p._client.write('entity_action', { entityId: p.entity.id, actionId: 'open_vehicle_inventory', jumpBoost: 0 }); const ok = await until(() => w, 5000, 100); p._client.removeListener('open_horse_window', l); p._client.removeListener('open_window', l); await sleep(500);
            assert(!p.gone, p.gone); const v = await both((q) => pl(q, p.username)); await cmd(s, `ride ${p.username} dismount`); await clearTagged('il'); await home(); assert(ok, `${p.username}: no window`); assert(v.every((q) => q.vehicle.includes('LLAMA')), `vehicle ${v.map((q) => q.vehicle)}`);
        }
        return 'both windows opened';
    });

    await T('G272', 'Beds and lecterns at the border: no errors about points of interest (#272, #273)', async () => {
        const files = [S1, S2].map(logFile), n = () => files.map((f) => count(f, 'POI data mismatch')), before = n();
        for (let i = 0; i < 6; i++) { const [s, o] = i % 2 ? [S1, S2] : [S2, S1], z = BZ + 2 + i; await cmd(s, `setblock ${BX - 1} ${Y + 1} ${z} minecraft:red_bed[facing=east,part=foot]`); await cmd(s, `setblock ${BX} ${Y + 1} ${z} minecraft:red_bed[facing=east,part=head]`); await cmd(o, `setblock ${BX + 3} ${Y + 1} ${z} minecraft:lectern`); await cmd(s, `setblock ${BX + 3} ${Y + 1} ${z} minecraft:air destroy`); await cmd(o, `setblock ${BX} ${Y + 1} ${z} minecraft:air destroy`); await cmd(o, `setblock ${BX - 1} ${Y + 1} ${z} minecraft:air`); }
        await sleep(2000); await both((s) => cmd(s, 'kill @e[type=item]')); const d = n().map((q, i) => q - before[i]); assert(d.every((q) => q === 0), `${d} errors`); const left = []; for (let i = 0; i < 6; i++) for (const x of [BX - 1, BX, BX + 3]) for (const s of [S1, S2]) { const t = (await block(s, x, Y + 1, BZ + 2 + i)).type; if (t !== 'AIR') left.push(`${s} ${x - BX} ${t}`); } assert(!left.length, `left over: ${left}`); return 'no errors';
    });

    await T('G412', 'Plugins ask for blocks in chunks that are not loaded, on both servers at the same time (#412)', async () => {
        const out = []; for (const z of [BZ + 3000, BZ + 5000]) { const r = await both((s) => probe(s, `getblocks ${W} ${BX} ${z} 12`)); assert(r[0].types === r[1].types, `different blocks ${r[0].types} ${r[1].types}`); out.push(...r.map((q) => num(q, 'worst'))); }
        assert(Math.max(...out) < 10000, `one block took ${Math.max(...out)} ms`); return `48 chunks, slowest ${Math.max(...out)} ms`;
    });

    // PvP on an SMP: no keep_inventory, totems, clicking fast
    const near = async () => { await tp(S1, A(), BX - 1.2, Y + 1, BZ + 8.5); await tp(S2, B(), BX + 1.2, Y + 1, BZ + 8.5); await sleep(1500); };
    const hit = async (att, vic) => { await att.lookAt(ent(att, vic).position.offset(0, 1.5, 0), true); att.attack(ent(att, vic)); };
    await T('G901', 'A player killed by a player of the other server without keep_inventory drops the items once, the killer gets the kill', async () => {
        const a = c.a(), b = c.b(); await cmd(S1, 'gamerule minecraft:keep_inventory false'); await both((s) => cmd(s, 'kill @e[type=item]'));
        try {
            await cmd(S1, `give ${A()} minecraft:diamond 9`, /Gave/); await near(); await cmd(S1, `damage ${A()} 19`); await sleep(800); let died = false; a.once('death', () => { died = true; });
            for (let i = 0; i < 6 && !died; i++) { await hit(b, a); await sleep(700); } assert(died, `${A()} did not die, health ${a.health}`);
            let n; const one = await until(async () => { n = await both((s) => probe(s, 'items DIAMOND')); return n.every((q) => q.count === '9'); }, 8000, 500); await sleep(2000); n = await both((s) => probe(s, 'items DIAMOND'));
            assert(one && n.every((q) => q.count === '9'), `diamonds on the ground ${n.map((q) => q.count)}`);
            assert(await until(async () => (await both((s) => pl(s, A()))).every((q) => num(q, 'health') > 0), 15000), 'no respawn'); const inv = await both((s) => pl(s, A(), 'DIAMOND')); assert(inv.every((q) => q.inv === '0'), `inventory after death ${inv.map((q) => q.inv)}`);
            return '9 diamonds on the ground on both servers, none kept';
        } finally { await cmd(S1, 'gamerule minecraft:keep_inventory true'); await both((s) => cmd(s, 'kill @e[type=item]')); await home(); }
    });
    await T('G902', 'A totem of undying saves a player from a player of the other server, once', async () => {
        const a = c.a(), b = c.b(); await cmd(S1, `item replace entity ${A()} weapon.offhand with minecraft:totem_of_undying`, /Replaced/); await near(); await cmd(S1, `damage ${A()} 19`); await sleep(800);
        let died = false; a.once('death', () => { died = true; }); for (let i = 0; i < 3; i++) { await hit(b, a); await sleep(700); }
        const r = await both((s) => pl(s, A(), 'TOTEM_OF_UNDYING')); await cmd(S1, `clear ${A()}`); await home(); assert(!died, `${A()} died`); assert(r.every((q) => q.inv === '0'), `totems left ${r.map((q) => q.inv)}`);
        return `alive with ${a.health.toFixed(1)} health, totem used on both servers`;
    });
    await T('G903', 'Clicking fast on a player of the other server does no more damage than on one server', async () => {
        const a = c.a(), b = c.b(), out = []; await near();
        for (const [att, vic] of [[b, a], [a, b]]) { await cmd(S1, `effect give ${A()} minecraft:instant_health 1 10`); await cmd(S2, `effect give ${B()} minecraft:instant_health 1 10`); await sleep(1000); const h0 = vic.health; for (let i = 0; i < 20; i++) { await hit(att, vic); await sleep(50); } await sleep(1500); out.push(h0 - vic.health); await near(); }
        await home(); assert(out.every((d) => d > 0 && d <= 3), `damage from 20 fist hits in a second: ${out}`); return `damage ${out} (fists, 1 per hit that counts)`;
    });

    await T('G900', 'Fireballs fly the same way on both servers, without packets that can not be encoded', async () => {
        const before = [S1, S2].map((s) => count(logFile(s), 'Could not encode')), z0 = BZ - 6, y = Y + 12, out = [];
        for (const [s, x] of [[S1, BX - 8], [S2, BX + 8]]) {
            await cmd(s, `summon minecraft:wither_skull ${x} ${y} ${z0} {acceleration_power:0.01d,Motion:[0.0d,0.0d,0.1d],Tags:["if"]}`, /Summoned/); await sleep(2500);
            const r = await both((q) => probe(q, 'ents if')); const z = r.map((q) => q.e[0] && q.e[0].z); await clearTagged('if'); assert(z.every((v) => v > z0 + 1) && Math.abs(z[0] - z[1]) < 4, `${s}: skull at z ${z}, started at ${z0}`); out.push(z.map((v) => (v - z0).toFixed(1)).join('/'));
        }
        const errors = [S1, S2].map((s, i) => count(logFile(s), 'Could not encode') - before[i]); assert(errors.every((n) => n === 0), `${errors} packets could not be encoded`); return `flew ${out} blocks`;
    });

    await T('G397', 'Killing the dragon creates a gateway (#397), and players get through it into chunks of the other server (#405)', async () => {
        for (const [s, n, x] of [[S1, A(), 6], [S2, B(), -6]]) { await cmd(s, `gamemode creative ${n}`); await cmd(s, `effect give ${n} minecraft:slow_falling infinite 0 true`); await cmd(s, `execute in minecraft:the_end run tp ${n} ${x} 90 6`, /Teleported/); await sleep(3000); }
        const gates = () => both((s) => probe(s, 'gateways')), alive = () => both((s) => probe(s, `winfo ${E}`)); const n0 = num((await gates())[0], 'count');
        await until(async () => (await alive()).every((w) => w.dragon && w.dragon !== 'dead' || w.portal && w.portal !== 'none'), 20000, 1000); // a new End finds its portal and spawns the dragon a moment after the first player arrives
        if ((await alive()).some((w) => w.dragon === 'dead' || w.dragon === 'none')) { for (const [x, z] of [[3, 0], [-3, 0], [0, 3], [0, -3]]) { const p = (await alive())[0].portal, py = p && p !== 'none' ? num({ y: p.split(',')[2] }, 'y') : 63; await cmd(S1, `execute in minecraft:the_end run summon minecraft:end_crystal ${x + 0.5} ${py + 1} ${z + 0.5}`, /Summoned/); } await cmd(S1, 'execute in minecraft:the_end run time query gametime'); }
        const d = await until(async () => { const r = await alive(); return r.every((q) => q.dragon && q.dragon !== 'none' && q.dragon !== 'dead') ? r : null; }, 30000, 1000);
        if (d) { for (let i = 0; i < 4; i++) { await both((s) => cmd(s, 'execute in minecraft:the_end run kill @e[type=minecraft:end_crystal]')); await cmd(S1, `execute in minecraft:the_end run damage @e[type=minecraft:ender_dragon,limit=1] 1000 minecraft:player_attack by ${A()}`); await cmd(S2, `execute in minecraft:the_end run damage @e[type=minecraft:ender_dragon,limit=1] 1000 minecraft:player_attack by ${B()}`); await sleep(700); } }
        let g; const ok = await until(async () => { g = await gates(); return g.every((q) => num(q, 'count') > (d ? n0 : 0) && q.at === g[0].at); }, 60000, 1000); assert(ok, `gateways ${g.map((q) => q.count)}, before ${n0}, dragon ${d ? 'killed' : 'was dead'}`);
        // a holds the chunks around the place where the gateway leads to, b goes through
        const [gx, gy, gz] = g[0].at.split(',').map(Number), r = Math.hypot(gx, gz), far = [gx / r * 1024, gz / r * 1024].map(Math.round); await tp2(S1, A(), far[0], 120, far[1]); await sleep(6000);
        await tp2(S2, B(), gx + 0.5, gy + 0.3, gz + 0.5); let q; const through = await until(async () => { q = await pl(S2, B()); return Math.hypot(num(q, 'x'), num(q, 'z')) > 500; }, 40000, 500); const where = `${Math.round(num(q, 'x'))} ${Math.round(num(q, 'y'))} ${Math.round(num(q, 'z'))}`;
        const same = await until(async () => { const p = await both((s) => pl(s, B())); return Math.abs(num(p[0], 'x') - num(p[1], 'x')) < 3 && Math.abs(num(p[0], 'z') - num(p[1], 'z')) < 3; }, 10000);
        for (const [s, n, x] of [[S1, A(), BX - 4.5], [S2, B(), BX + 4.5]]) await cmd(s, `execute in minecraft:overworld run tp ${n} ${x} ${Y + 1} ${BZ + 8.5}`, /Teleported/); await sleep(3000); for (const p of [c.a(), c.b()]) assert(!p.gone, p.gone);
        assert(through, `${B()} is still at ${where}`); assert(same, 'the servers disagree where the player is'); return `gateway at ${g[0].at}, came out at ${where}`;
    });
    async function tp2(s, n, x, y, z) { await cmd(s, `execute in minecraft:the_end run tp ${n} ${x} ${y} ${z}`, /Teleported/); }
};
