// Cross-server gameplay tests. Layout: server1 owns the chunks west of x=30000, server2 owns those east of it.
// usage: node mechanics.js [--suite features|issues] [--only M01,F02] [--port 25575] [--out file] [--label text]
'use strict';
const { sleep, args, log, cmd, probe, createBot, until, test, finish, assert, invCount, Vec3 } = require('./lib');
const S1 = 'Server1', S2 = 'Server2', W = 'world', BX = 30000, BZ = 30000, Y = 100, BC = BX / 16, ZC = BZ / 16;
const only = args.only ? args.only.split(',') : null;
const T = async (id, name, fn) => {
    if (only ? !only.includes(id) : (args.suite || 'mechanics') !== ({ F: 'features', G: 'issues' }[id[0]] || 'mechanics')) return;
    await reset().catch((e) => log('reset before', id, 'failed:', String(e.message || e)));
    await test(id, name, fn, id === 'G210' ? 480000 : undefined);
};
const ownersSplit = async () => (await probe(S1, `owner ${W} ${BC - 1} ${ZC}`)).owner === 'local' && (await probe(S2, `owner ${W} ${BC} ${ZC}`)).owner === 'local';
async function resetOwners() { // redstone and pistons move ownership between servers, give each side its chunks back
    if (await ownersSplit()) return;
    await cmd(S1, `gamemode spectator ${a.username}`); await cmd(S2, `gamemode spectator ${b.username}`);
    await tp(S1, a.username, BX - 2000, 200, BZ);
    await tp(S2, b.username, BX + 6 * 16 + 8, 130, BZ + 8);
    // server1 still owns the west chunks until they stop ticking there, then nobody does
    await until(async () => (await probe(S2, `owner ${W} ${BC} ${ZC}`)).owner === 'local', 60000, 500);
    await tp(S1, a.username, BX - 8, 130, BZ + 8);
    assert(await until(ownersSplit, 60000, 500), 'could not split the chunk ownership');
    await home();
    await cmd(S1, `gamemode survival ${a.username}`); await cmd(S2, `gamemode survival ${b.username}`);
}
async function reset() { // a failed test must not affect the next one
    for (const [s, p, x] of [[S1, a, BX - 4.5], [S2, b, BX + 4.5]]) {
        if (p.gone) throw new Error(`${p.username} ${p.gone}`);
        p.clearControlStates();
        await cmd(s, `execute in minecraft:overworld run tp ${p.username} ${x} ${Y + 1} ${BZ + 8.5} 0 0`, /Teleported/);
        await cmd(s, `clear ${p.username}`); await cmd(s, `gamemode survival ${p.username}`); await cmd(s, `effect clear ${p.username}`);
    }
    await resetOwners();
    await until(() => ent(a, b) && ent(b, a), 20000);
}
let a, b;
const tp = async (s, n, x, y, z) => { await cmd(s, `tp ${n} ${x} ${y} ${z}`, /Teleported/); };
const ent = (bot, other) => bot.players[other.username]?.entity;
const both = (fn) => Promise.all([fn(S1), fn(S2)]);
const num = (o, k) => Number(o[k]);
const pl = (s, n, m) => probe(s, `player ${n}${m ? ' ' + m : ''}`);
const block = (s, x, y, z, w = W) => probe(s, `block ${w} ${x} ${y} ${z}`);
const heal = async () => { for (const [s, p] of [[S1, a], [S2, b]]) { await cmd(s, `effect give ${p.username} minecraft:instant_health 1 10`); await cmd(s, `effect clear ${p.username}`); } };
async function clearTagged(tag) { await both((s) => cmd(s, `kill @e[tag=${tag}]`)); await sleep(500); }

async function home() { // a on server1's side, b on server2's side of the border
    await tp(S1, a.username, BX - 4.5, Y + 1, BZ + 8.5);
    await tp(S2, b.username, BX + 4.5, Y + 1, BZ + 8.5);
    await until(() => a.entity.onGround && b.entity.onGround && Math.abs(a.entity.position.x - (BX - 4.5)) < 1 && Math.abs(b.entity.position.x - (BX + 4.5)) < 1, 10000);
}

async function setup() {
    a = await createBot('mpMechA', 'server1');
    b = await createBot('mpMechB', 'server2');
    for (const c of ['gamerule minecraft:spawn_mobs false', 'gamerule minecraft:natural_health_regeneration false', 'gamerule minecraft:advance_weather false', 'difficulty normal', 'time set 1000', 'weather clear', 'gamerule minecraft:keep_inventory true']) await cmd(S1, c);
    for (const [s, p] of [[S1, a], [S2, b]]) { await cmd(s, `gamemode creative ${p.username}`); await cmd(s, `clear ${p.username}`); }
    // b goes first, far enough east that its simulation distance (6) starts exactly at the border chunk
    await tp(S1, a.username, BX - 2000, 200, BZ);
    await tp(S2, b.username, BX + 6 * 16 + 8, 130, BZ + 8);
    await until(async () => (await probe(S2, `owner ${W} ${BC} ${ZC}`)).owner === 'local', 60000, 1000);
    await tp(S1, a.username, BX - 8, 130, BZ + 8);
    await until(async () => (await probe(S1, `owner ${W} ${BC - 1} ${ZC}`)).owner === 'local', 60000, 1000);
    await cmd(S1, `fill ${BX - 32} ${Y - 1} ${BZ - 16} ${BX - 1} ${Y} ${BZ + 31} minecraft:stone`, /filled|No blocks/i);
    await cmd(S2, `fill ${BX} ${Y - 1} ${BZ - 16} ${BX + 31} ${Y} ${BZ + 31} minecraft:stone`, /filled|No blocks/i);
    for (let y = Y + 1; y < Y + 21; y += 10) {
        await cmd(S1, `fill ${BX - 32} ${y} ${BZ - 16} ${BX - 1} ${y + 9} ${BZ + 31} minecraft:air`, /filled|No blocks/i);
        await cmd(S2, `fill ${BX} ${y} ${BZ - 16} ${BX + 31} ${y + 9} ${BZ + 31} minecraft:air`, /filled|No blocks/i);
    }
    await both((s) => cmd(s, 'kill @e[type=!player]'));
    await home();
    await cmd(S1, `gamemode survival ${a.username}`); await cmd(S2, `gamemode survival ${b.username}`);
    await until(() => ent(a, b) && ent(b, a), 20000);
}

(async () => {
    await test('M00', 'Players join, border chunks are owned by different servers', async () => {
        await setup();
        await resetOwners(); // in case the world spawn or an earlier test gave them to one server
        const o = [await probe(S1, `owner ${W} ${BC - 1} ${ZC}`), await probe(S1, `owner ${W} ${BC} ${ZC}`), await probe(S2, `owner ${W} ${BC - 1} ${ZC}`), await probe(S2, `owner ${W} ${BC} ${ZC}`)].map((x) => x.owner).join();
        assert(o === 'local,external,external,local', `owners ${o}`);
        return 'server1 owns the west chunk, server2 the east chunk, both servers agree';
    });
    if (!a || !b) return finish();

    await T('M01', 'Chunk ownership transfers when the owner leaves', async () => {
        const c = BC - 60;
        await tp(S1, a.username, c * 16 + 8, 200, BZ); await cmd(S1, `gamemode creative ${a.username}`);
        await until(async () => (await probe(S1, `owner ${W} ${c} ${ZC}`)).owner === 'local', 30000, 500);
        await tp(S2, b.username, c * 16 + 8, 200, BZ); await cmd(S2, `gamemode creative ${b.username}`);
        await until(async () => (await probe(S2, `owner ${W} ${c} ${ZC}`)).owner === 'external', 30000, 500);
        await tp(S1, a.username, BX - 5000, 200, BZ);
        const t0 = Date.now();
        const ok = await until(async () => (await probe(S2, `owner ${W} ${c} ${ZC}`)).owner === 'local', 60000, 300);
        assert(ok, 'server2 never took over the chunk');
        const ms = Date.now() - t0;
        await tp(S2, b.username, BX + 6 * 16 + 8, 130, BZ + 8);
        await until(async () => (await probe(S2, `owner ${W} ${BC} ${ZC}`)).owner === 'local', 30000, 500);
        await tp(S1, a.username, BX - 8, 130, BZ + 8);
        await until(async () => (await probe(S1, `owner ${W} ${BC - 1} ${ZC}`)).owner === 'local', 30000, 500);
        await home(); await cmd(S1, `gamemode survival ${a.username}`); await cmd(S2, `gamemode survival ${b.username}`);
        return `server2 took over ${ms} ms after server1's player left`;
    });

    await T('M02', 'Concurrent block changes in one chunk converge', async () => {
        const p = [];
        for (let i = 0; i < 64; i++) {
            const x = BX + (i % 8), z = BZ + 16 + Math.floor(i / 8);
            p.push(cmd(i % 2 ? S1 : S2, `setblock ${x} ${Y + 1} ${z} minecraft:${i % 2 ? 'red' : 'blue'}_wool`));
            p.push(cmd(i % 2 ? S2 : S1, `setblock ${x} ${Y + 2} ${z} minecraft:${i % 2 ? 'lime' : 'pink'}_wool`));
        }
        for (let i = 0; i < 8; i++) { p.push(cmd(S1, `setblock ${BX + i} ${Y + 3} ${BZ + 16} minecraft:stone`)); p.push(cmd(S2, `setblock ${BX + i} ${Y + 3} ${BZ + 16} minecraft:dirt`)); } // same block from both
        await Promise.all(p);
        const q = `hash ${W} ${BX} ${Y + 1} ${BZ + 16} ${BX + 7} ${Y + 3} ${BZ + 23}`;
        let h;
        const ok = await until(async () => { h = await both((s) => probe(s, q)); return h[0].hash === h[1].hash; }, 15000, 500);
        assert(ok, () => `servers differ ${JSON.stringify(h)}`);
        await sleep(2000); h = await both((s) => probe(s, q)); assert(h[0].hash === h[1].hash, 'servers diverged again');
        const c = await block(S1, BX + 1, Y + 1, BZ + 16); assert(c.type === 'RED_WOOL', `expected RED_WOOL, got ${c.type}`);
        await cmd(S2, `fill ${BX} ${Y + 1} ${BZ + 16} ${BX + 7} ${Y + 3} ${BZ + 23} minecraft:air`, /filled/i);
        return `identical after ${p.length} interleaved changes, including 8 blocks changed by both servers`;
    });

    await T('M03', 'Containers and signs sync, and can be used from the other server', async () => {
        const x = BX + 2, z = BZ + 4;
        await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:chest{Items:[{Slot:0b,id:"minecraft:diamond",count:20}]}`, /Changed/);
        await cmd(S2, `setblock ${x} ${Y + 1} ${z + 2} minecraft:oak_sign{front_text:{messages:["hello","","",""]}}`, /Changed/);
        await until(async () => (await block(S1, x, Y + 1, z)).items === '20', 10000);
        await until(async () => (await block(S1, x, Y + 1, z + 2)).line === 'hello', 10000);
        await cmd(S1, `data merge block ${x} ${Y + 1} ${z + 2} {front_text:{messages:["changed","","",""]}}`, /Modified/);
        assert(await until(async () => (await block(S2, x, Y + 1, z + 2)).line === 'changed', 10000), 'sign edited on server1 did not reach server2');
        await tp(S1, a.username, BX - 0.5, Y + 1, z + 0.5); await sleep(1500);
        const win = await a.openContainer(await until(() => { const bl = a.blockAt(new Vec3(x, Y + 1, z)); return bl?.name === 'chest' ? bl : null; }));
        await win.withdraw(a.registry.itemsByName.diamond.id, null, 5);
        await sleep(1000); win.close(); await sleep(1000);
        const inv = num(await pl(S1, a.username, 'DIAMOND'), 'inv');
        const c = await both(async (s) => num(await block(s, x, Y + 1, z), 'items'));
        assert(inv === 5 && c[0] === 15 && c[1] === 15, `player ${inv}, chest ${c}`);
        await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:air`); await cmd(S2, `setblock ${x} ${Y + 1} ${z + 2} minecraft:air`); await both((s) => cmd(s, 'kill @e[type=item]')); await cmd(S1, `clear ${a.username}`); await home();
        return 'server1 player took 5 of 20 diamonds from a chest owned by server2; both servers show 15';
    });

    await T('M04', 'Ender chest contents sync', async () => {
        await cmd(S1, `item replace entity ${a.username} enderchest.3 with minecraft:emerald 11`, /Replaced/);
        assert(await until(async () => (await pl(S2, a.username, 'EMERALD')).ender === '11', 10000), 'server2 does not see the ender chest item');
        await cmd(S2, `item replace entity ${a.username} enderchest.3 with minecraft:emerald 7`, /Replaced/);
        assert(await until(async () => (await pl(S1, a.username, 'EMERALD')).ender === '7', 10000), 'change from server2 did not reach server1');
        await cmd(S1, `item replace entity ${a.username} enderchest.3 with minecraft:air`);
        return 'synced in both directions';
    });

    await T('M05', 'Armor and offhand sync', async () => {
        await cmd(S1, `item replace entity ${a.username} armor.head with minecraft:diamond_helmet`, /Replaced/);
        await cmd(S2, `item replace entity ${a.username} weapon.offhand with minecraft:shield`, /Replaced/);
        const ok = await until(async () => { const r = await both((s) => pl(s, a.username)); return r.every((q) => q.helmet === 'DIAMOND_HELMET' && q.offhand === 'SHIELD'); }, 10000);
        assert(ok, 'equipment differs');
        assert(await until(() => ent(b, a)?.equipment?.some((i) => i?.name === 'diamond_helmet'), 10000), "server2's player does not see the helmet");
        await cmd(S1, `clear ${a.username}`);
        return 'set from both servers, visible to the other player';
    });

    await T('M06', 'Experience, hunger, effects and game mode sync', async () => {
        await cmd(S1, `xp set ${a.username} 12 levels`); await cmd(S2, `effect give ${a.username} minecraft:speed 60 1`, /Applied/);
        const ok = await until(async () => { const r = await both((s) => pl(s, a.username)); return r.every((q) => q.xp === '12' && q.effects === '1'); }, 10000);
        assert(ok, async () => 'not synced'); await cmd(S2, `effect clear ${a.username}`);
        assert(await until(async () => (await both((s) => pl(s, a.username))).every((q) => q.effects === '0'), 10000), 'effect removal not synced');
        return 'level 12 and the speed effect seen by both servers';
    });

    await T('M07', 'PvP and knockback across servers', async () => {
        await tp(S1, a.username, BX - 1.2, Y + 1, BZ + 8.5); await tp(S2, b.username, BX + 1.2, Y + 1, BZ + 8.5); await sleep(1500); await heal(); await sleep(800);
        const out = [];
        for (const [att, vic, s] of [[a, b, S2], [b, a, S1]]) {
            const h0 = vic.health, x0 = vic.entity.position.x; let vel = 0;
            const l = (p) => { if (p.entityId === vic.entity.id) vel = Math.max(vel, Math.hypot(p.velocity?.x ?? 0, p.velocity?.z ?? 0)); };
            vic._client.on('entity_velocity', l);
            await att.lookAt(ent(att, vic).position.offset(0, 1.5, 0), true); await sleep(700);
            const t0 = Date.now(); att.attack(ent(att, vic));
            assert(await until(() => vic.health < h0, 5000, 20), `${vic.username} was not hurt by ${att.username}`);
            const ms = Date.now() - t0; await sleep(1200); vic._client.removeListener('entity_velocity', l);
            const moved = Math.abs(vic.entity.position.x - x0);
            assert(moved > 0.3, `${vic.username} was hurt but not knocked back (moved ${moved.toFixed(2)})`);
            assert(Math.abs(num(await pl(s, vic.username), 'x') - vic.entity.position.x) < 0.5, 'server and client positions differ after knockback');
            out.push(`${att.username}->${vic.username}: ${(h0 - vic.health).toFixed(1)} damage in ${ms} ms, knocked ${moved.toFixed(1)} blocks`);
            await home(); await tp(S1, a.username, BX - 1.2, Y + 1, BZ + 8.5); await tp(S2, b.username, BX + 1.2, Y + 1, BZ + 8.5); await sleep(1500);
        }
        await heal(); await home();
        return out.join('; ');
    });

    await T('M08', 'Mace smash attack on a player of the other server', async () => {
        await cmd(S1, `give ${a.username} minecraft:mace`, /Gave/); await until(() => invCount(a, 'mace') > 0);
        await a.equip(a.registry.itemsByName.mace.id, 'hand');
        await tp(S2, b.username, BX + 1.5, Y + 1, BZ + 8.5); await heal(); await sleep(1000);
        const h0 = b.health;
        await tp(S1, a.username, BX + 0.5, Y + 8, BZ + 8.5);
        await until(() => a.entity.position.y < Y + 2.5 && a.entity.position.y > Y + 1.2, 5000, 5); // Just before the landing
        a.attack(ent(a, b));
        assert(await until(() => b.health < h0, 5000, 20), 'no damage');
        const dmg = h0 - b.health; await sleep(800);
        assert(dmg > 6.5, `only ${dmg} damage, a smash attack must exceed the base 6`);
        assert(a.health > 18, `attacker took fall damage (${a.health})`);
        await cmd(S1, `clear ${a.username}`); await heal(); await home();
        return `${dmg.toFixed(1)} damage after a fall, attacker's fall damage cancelled`;
    });

    await T('M09', 'Bow shot hits a player of the other server', async () => {
        await cmd(S1, `give ${a.username} minecraft:bow`, /Gave/); await cmd(S1, `give ${a.username} minecraft:arrow 5`, /Gave/); await until(() => invCount(a, 'bow') > 0 && invCount(a, 'arrow') > 0);
        await a.equip(a.registry.itemsByName.bow.id, 'hand'); await heal(); await sleep(500);
        const h0 = b.health;
        await a.lookAt(b.entity.position.offset(0, 1.5, 0), true); a.activateItem(); await sleep(1500); a.deactivateItem();
        assert(await until(() => b.health < h0, 6000, 30), 'arrow did not hurt the player');
        await sleep(500); const n = num(await pl(S1, a.username, 'ARROW'), 'inv'); assert(n === 4, `arrows left ${n}`);
        const dmg = h0 - b.health; await cmd(S1, `clear ${a.username}`); await both((s) => cmd(s, 'kill @e[type=arrow]')); await heal(); await home();
        return `${dmg.toFixed(1)} damage`;
    });

    await T('M10', 'Ender pearls teleport across the server border', async () => {
        const out = [];
        for (const [p, s, dir] of [[a, S1, 1], [b, S2, -1]]) {
            await cmd(s, `give ${p.username} minecraft:ender_pearl 2`, /Gave/); await until(() => invCount(p, 'ender_pearl') > 0);
            await p.equip(p.registry.itemsByName.ender_pearl.id, 'hand'); await sleep(300);
            const x0 = p.entity.position.x;
            await p.lookAt(p.entity.position.offset(dir * 10, 3.5, 0), true); await sleep(200); p.activateItem();
            assert(await until(() => dir * (p.entity.position.x - BX) > 2, 8000, 50), `${p.username} was not teleported (x ${p.entity.position.x.toFixed(1)})`);
            await sleep(1000);
            const r = await both((q) => pl(q, p.username)); assert(r.every((q) => Math.abs(num(q, 'x') - p.entity.position.x) < 1), 'servers disagree on the position');
            assert(num(await pl(s, p.username, 'ENDER_PEARL'), 'inv') === 1, 'wrong pearl count');
            out.push(`${p.username} ${x0.toFixed(0)} -> ${p.entity.position.x.toFixed(1)}`);
            await cmd(s, `clear ${p.username}`);
        }
        await heal(); await home(); return out.join('; ');
    });

    await T('M11', 'Wind charge knocks back a player of the other server', async () => {
        await cmd(S1, `give ${a.username} minecraft:wind_charge 2`, /Gave/); await until(() => invCount(a, 'wind_charge') > 0);
        await a.equip(a.registry.itemsByName.wind_charge.id, 'hand'); await tp(S2, b.username, BX + 3.5, Y + 1, BZ + 8.5); await sleep(1200);
        const p0 = b.entity.position.clone(); let top = 0; const l = () => { top = Math.max(top, b.entity.position.y - p0.y); }; b.on('move', l);
        await a.lookAt(b.entity.position.offset(0, 0.4, 0), true); await sleep(200); a.activateItem(); await sleep(2500); b.removeListener('move', l);
        const moved = b.entity.position.xzDistanceTo(p0); assert(moved > 0.5 || top > 0.5, `moved ${moved.toFixed(2)}, rose ${top.toFixed(2)}`);
        await cmd(S1, `clear ${a.username}`); await heal(); await home(); return `pushed ${moved.toFixed(1)} blocks, rose ${top.toFixed(1)}`;
    });

    await T('M12', 'Elytra flight across the server border', async () => {
        await cmd(S1, `item replace entity ${a.username} armor.chest with minecraft:elytra`, /Replaced/);
        await cmd(S1, `fill ${BX - 30} ${Y + 20} ${BZ + 6} ${BX - 28} ${Y + 20} ${BZ + 10} minecraft:glass`, /filled/i);
        await tp(S1, a.username, BX - 28.5, Y + 21, BZ + 8.5); await sleep(1500);
        await a.look(-Math.PI / 2, -0.15, true);
        a.setControlState('forward', true); a.setControlState('sprint', true); a.setControlState('jump', true); await sleep(250); a.setControlState('jump', false);
        await until(() => !a.entity.onGround && a.entity.velocity.y < 0, 4000, 20); a.setControlState('forward', false);
        a._client.write('entity_action', { entityId: a.entity.id, actionId: 'start_fall_flying', jumpBoost: 0 });
        assert(await until(async () => (await pl(S1, a.username)).gliding === 'true', 4000, 100), 'not gliding on server1');
        const seen = await until(async () => { const q = await pl(S2, a.username); return q.gliding === 'true' && num(q, 'x') > BX - 12 ? q : null; }, 15000, 80);
        assert(seen, 'server2 never saw the player gliding'); const crossed = await until(() => a.entity.position.x > BX + 3, 15000, 50);
        assert(crossed, `did not cross the border (x ${a.entity.position.x.toFixed(1)})`); a.clearControlStates(); await sleep(1500); assert(!a.gone, a.gone);
        let r; assert(await until(async () => { r = await both((q) => pl(q, a.username)); return Math.abs(num(r[0], 'x') - num(r[1], 'x')) < 2; }, 10000), () => `servers disagree on the position ${r[0].x} ${r[1].x}`);
        await cmd(S1, `fill ${BX - 30} ${Y + 20} ${BZ + 6} ${BX - 28} ${Y + 20} ${BZ + 10} minecraft:air`); await cmd(S1, `clear ${a.username}`); await heal(); await home(); return `crossed to x=${num(r[0], 'x').toFixed(1)}, gliding seen by server2`;
    });

    await T('M13', 'Redstone, repeaters and pistons work across the border', async () => {
        const z = BZ - 4;
        await cmd(S1, `fill ${BX - 6} ${Y + 1} ${z} ${BX - 1} ${Y + 1} ${z} minecraft:redstone_wire`, /filled/i); await cmd(S2, `fill ${BX} ${Y + 1} ${z} ${BX + 2} ${Y + 1} ${z} minecraft:redstone_wire`, /filled/i);
        await cmd(S2, `setblock ${BX + 3} ${Y + 1} ${z} minecraft:repeater[facing=west,delay=4]`, /Changed/); await cmd(S2, `setblock ${BX + 4} ${Y + 1} ${z} minecraft:redstone_lamp`, /Changed/);
        const lit = async () => both(async (s) => /lit=true/.test((await block(s, BX + 4, Y + 1, z)).data));
        for (let i = 0; i < 5; i++) {
            await cmd(S1, `setblock ${BX - 7} ${Y + 1} ${z} minecraft:redstone_block`, /Changed/); assert(await until(async () => (await lit()).every((v) => v), 8000), `round ${i}: lamp did not turn on on both servers: ${await lit()}`);
            await cmd(S1, `setblock ${BX - 7} ${Y + 1} ${z} minecraft:air`, /Changed/); assert(await until(async () => (await lit()).every((v) => !v), 8000), `round ${i}: lamp did not turn off`);
        }
        await cmd(S1, `fill ${BX - 7} ${Y + 1} ${z} ${BX - 1} ${Y + 1} ${z} minecraft:air`); await cmd(S2, `fill ${BX} ${Y + 1} ${z} ${BX + 4} ${Y + 1} ${z} minecraft:air`);
        const pz = BZ - 8; await cmd(S1, `setblock ${BX - 1} ${Y + 1} ${pz} minecraft:sticky_piston[facing=east]`, /Changed/); await cmd(S2, `setblock ${BX} ${Y + 1} ${pz} minecraft:gold_block`, /Changed/); await sleep(500);
        const at = async (x) => (await both((s) => block(s, x, Y + 1, pz))).map((q) => q.type).join();
        const rounds = Number(args.rounds || 8); for (let i = 0; i < rounds; i++) { await resetOwners(); await both((q) => probe(q, `pistonlag ${i < 5 ? 0 : 50 * (i % 9)}`)); const far = i > 4 && i % 2 === 1; if (far) { await cmd(S1, `gamemode spectator ${a.username}`); await tp(S1, a.username, BX - 8 - 96, 130, BZ + 8); await sleep(3000); } /* server1 doesn't tick the chunk of the head then, and doesn't take it over */ // the last rounds with a server that lags right after the piston has moved
            await cmd(S1, `setblock ${BX - 2} ${Y + 1} ${pz} minecraft:redstone_block`, /Changed/); assert(await until(async () => await at(BX + 1) === 'GOLD_BLOCK,GOLD_BLOCK' && await at(BX) === 'PISTON_HEAD,PISTON_HEAD', 8000), `round ${i}: extend gave ${await at(BX)} ${await at(BX + 1)}`);
            await cmd(S1, `setblock ${BX - 2} ${Y + 1} ${pz} minecraft:air`, /Changed/); assert(await until(async () => await at(BX) === 'GOLD_BLOCK,GOLD_BLOCK' && await at(BX + 1) === 'AIR,AIR', 8000), `round ${i}: retract gave ${await at(BX)} ${await at(BX + 1)}`);
            if (far) { await home(); await cmd(S1, `gamemode survival ${a.username}`); }
        }
        await both((q) => probe(q, 'pistonlag 0'));
        await cmd(S1, `fill ${BX - 2} ${Y + 1} ${pz} ${BX - 1} ${Y + 1} ${pz} minecraft:air`); await cmd(S2, `fill ${BX} ${Y + 1} ${pz} ${BX + 2} ${Y + 1} ${pz} minecraft:air`); await both((s) => cmd(s, 'kill @e[type=item]'));
        return `5 lamp cycles through a repeater and ${rounds} sticky piston cycles (${rounds - 5} with lag spikes), no lost or duplicated blocks`;
    });

    await T('M14', 'Hoppers move items across the border without loss', async () => {
        const z = BZ - 12; await cmd(S2, `setblock ${BX} ${Y + 1} ${z} minecraft:chest`, /Changed/);
        await cmd(S1, `setblock ${BX - 1} ${Y + 1} ${z} minecraft:hopper[facing=east]`, /Changed/); await cmd(S1, `setblock ${BX - 1} ${Y + 2} ${z} minecraft:chest{Items:[{Slot:0b,id:"minecraft:iron_ingot",count:32}]}`, /Changed/);
        const n = async () => (await both(async (s) => [num(await block(s, BX - 1, Y + 2, z), 'items'), num(await block(s, BX - 1, Y + 1, z), 'items'), num(await block(s, BX, Y + 1, z), 'items')].join('/')));
        const ok = await until(async () => (await n()).every((v) => v === '0/0/32'), 40000, 1000); assert(ok, `source/hopper/target on each server: ${(await n()).join(' , ')}`);
        for (const [s, x, y] of [[S1, BX - 1, Y + 2], [S1, BX - 1, Y + 1], [S2, BX, Y + 1]]) { await cmd(s, `data modify block ${x} ${y} ${z} Items set value []`); await cmd(s, `setblock ${x} ${y} ${z} minecraft:air`); }
        return 'all 32 items arrived, both servers agree';
    });

    await T('M15', 'Entities cross the border once, without duplicates', async () => {
        await clearTagged('mx');
        for (let i = 0; i < 5; i++) { await cmd(S1, `summon minecraft:snowball ${BX - 10} ${Y + 3} ${BZ + 20 + i} {NoGravity:1b,Motion:[0.5d,0d,0d],Tags:["mx"]}`, /Summoned/); await cmd(S2, `summon minecraft:item ${BX + 3} ${Y + 1.2} ${BZ + 20 + i} {Item:{id:"minecraft:coal",count:1},PickupDelay:32767,Motion:[-0.7d,0.3d,0d],Tags:["mx"]}`, /Summoned/); }
        await sleep(3000); const r = await both((s) => probe(s, 'ents mx')); const items = r.map((q) => q.e.filter((e) => e.type === 'ITEM'));
        assert(items.every((q) => q.length === 5 && new Set(q.map((e) => e.uuid)).size === 5), `items ${items.map((q) => q.length)}`);
        for (const e of items[0]) { const o = items[1].find((f) => f.uuid === e.uuid); assert(o && Math.hypot(o.x - e.x, o.z - e.z) < 0.6, 'item positions differ between servers'); }
        assert(items[0].some((e) => e.x < BX), `no item crossed the border (x ${items[0].map((e) => e.x.toFixed(1))})`);
        assert(r.every((q) => q.e.filter((e) => e.type === 'SNOWBALL').every((e) => e.x > BX)), 'a snowball got stuck at the border'); const sx = r[1].e.filter((e) => e.type === 'SNOWBALL').map((e) => e.x.toFixed(0)); assert(sx.length === 5, `snowballs left: ${sx.length}`);
        await clearTagged('mx'); return `5 items server2->server1 and 5 projectiles server1->server2 (now at x=${sx[0]})`;
    });

    await T('M16', 'Mobs target, follow and attack players of the other server', async () => {
        await clearTagged('mz'); await tp(S1, a.username, BX - 12.5, Y + 8, BZ + 8.5); await cmd(S1, `gamemode spectator ${a.username}`); await heal();
        const h0 = b.health; await cmd(S1, `summon minecraft:husk ${BX - 5} ${Y + 1} ${BZ + 8} {Tags:["mz"],PersistenceRequired:1b,Health:20f}`, /Summoned/);
        assert(await until(() => b.health < h0, 30000, 200), 'the husk did not reach and hurt the player'); const r = await both((s) => probe(s, 'ents mz'));
        assert(r.every((q) => q.count === '1') && r[0].e[0].uuid === r[1].e[0].uuid, `husk count ${r.map((q) => q.count)}`); assert(Math.hypot(r[0].e[0].x - r[1].e[0].x, r[0].e[0].z - r[1].e[0].z) < 1.5, 'positions differ');
        const x = r[0].e[0].x.toFixed(1); await clearTagged('mz'); const left = await both((s) => probe(s, 'ents mz')); assert(left.every((q) => q.count === '0'), `husks left after kill ${left.map((q) => q.count)}`);
        await cmd(S1, `gamemode survival ${a.username}`); await cmd(S2, `effect clear ${b.username}`); await heal(); await home(); return `husk from server1's chunk hurt server2's player at x=${x}, one copy on both servers`;
    });

    await T('M17', 'Vehicles with passengers cross the border', async () => {
        await clearTagged('mv'); const z = BZ + 26; await cmd(S1, `fill ${BX - 12} ${Y + 1} ${z} ${BX - 1} ${Y + 1} ${z} minecraft:rail`, /filled/i); await cmd(S2, `fill ${BX} ${Y + 1} ${z} ${BX + 12} ${Y + 1} ${z} minecraft:rail`, /filled/i);
        await cmd(S1, `summon minecraft:minecart ${BX - 10} ${Y + 1.1} ${z} {Tags:["mv"]}`, /Summoned/); await sleep(700);
        await cmd(S1, `ride ${a.username} mount @e[tag=mv,limit=1]`, /riding|started/i);
        assert(await until(async () => (await pl(S2, a.username)).vehicle === 'MINECART', 8000), 'server2 does not see the player riding'); const cart = (await probe(S1, 'ents mv')).e[0].uuid;
        await cmd(S1, `data merge entity ${cart} {Motion:[0.6d,0d,0d]}`); const ok = await until(async () => { const q = await both((s) => probe(s, 'ents mv')); return q.every((r) => r.count === '1' && r.e[0].x > BX + 2 && r.e[0].passengers === 1) ? q : null; }, 15000, 300);
        assert(ok, async () => 'cart did not cross'); await cmd(S1, `ride ${a.username} dismount`); assert(await until(async () => (await both((s) => pl(s, a.username))).every((q) => q.vehicle === 'none'), 8000), 'dismount not synced'); assert(!a.gone, a.gone);
        await clearTagged('mv'); for (const s of [S1, S2]) await cmd(s, `fill ${s === S1 ? BX - 12 : BX} ${Y + 1} ${z} ${s === S1 ? BX - 1 : BX + 12} ${Y + 1} ${z} minecraft:air`); await both((s) => cmd(s, 'kill @e[type=item]')); await home();
        return `minecart with a rider crossed to x=${ok[1].e[0].x.toFixed(1)}`;
    });

    await T('M18', 'Dimension changes: Nether and End', async () => {
        for (const p of [a, b]) await cmd(p === a ? S1 : S2, `gamemode creative ${p.username}`);
        for (const p of [a, b]) await cmd(p === a ? S1 : S2, `effect give ${p.username} minecraft:slow_falling infinite 0 true`); // there may be nothing but void here
        const out = [];
        for (const [dim, w] of [['the_nether', 'world_nether'], ['the_end', 'world_the_end']]) {
            await cmd(S1, `execute in minecraft:${dim} run tp ${a.username} 2000 100 2000`, /Teleported/); await cmd(S2, `execute in minecraft:${dim} run tp ${b.username} 2004 100 2000`, /Teleported/);
            assert(await until(async () => (await both((s) => pl(s, a.username))).concat(await both((s) => pl(s, b.username))).every((q) => q.world === w), 20000, 500), `${dim}: servers disagree on the dimension`);
            assert(await until(() => ent(a, b) && ent(b, a), 20000), `${dim}: players do not see each other`);
            await cmd(S1, `execute in minecraft:${dim} run setblock 2002 100 2002 minecraft:gold_block`, /Changed/); assert(await until(async () => (await block(S2, 2002, 100, 2002, w)).type === 'GOLD_BLOCK', 10000), `${dim}: block not synced`); await cmd(S1, `execute in minecraft:${dim} run setblock 2002 100 2002 minecraft:air`); out.push(dim);
        }
        for (const [p, s, x] of [[a, S1, BX - 4.5], [b, S2, BX + 4.5]]) await cmd(s, `execute in minecraft:overworld run tp ${p.username} ${x} ${Y + 1} ${BZ + 8.5}`, /Teleported/);
        assert(await until(async () => (await both((s) => pl(s, b.username))).every((q) => q.world === W), 20000, 500), 'return to the overworld not synced'); assert(await until(() => ent(a, b) && ent(b, a), 20000), 'not visible after returning'); await home();
        return `players, visibility and blocks synced in ${out.join(' and ')}, and back`;
    });

    await T('M19', 'Nether portal travel', async () => {
        const x = BX + 8, z = BZ - 2; await cmd(S2, `gamemode creative ${b.username}`); await cmd(S2, `gamerule minecraft:players_nether_portal_creative_delay 0`);
        await cmd(S2, `fill ${x - 1} ${Y} ${z} ${x + 2} ${Y + 4} ${z} minecraft:obsidian`, /filled/i); await cmd(S2, `fill ${x} ${Y + 1} ${z} ${x + 1} ${Y + 3} ${z} minecraft:nether_portal[axis=x]`, /filled/i);
        await tp(S2, b.username, x + 0.5, Y + 1, z + 0.5); assert(await until(async () => (await both((s) => pl(s, b.username))).every((q) => q.world === 'world_nether'), 40000, 500), 'player did not reach the Nether on both servers');
        const n = await pl(S2, b.username); await sleep(1500); await cmd(S2, `execute in minecraft:overworld run tp ${b.username} ${BX + 4.5} ${Y + 1} ${BZ + 8.5}`, /Teleported/); await until(async () => (await pl(S1, b.username)).world === W, 15000);
        await cmd(S2, `fill ${x - 1} ${Y + 1} ${z} ${x + 2} ${Y + 4} ${z} minecraft:air`); await cmd(S2, `fill ${x - 1} ${Y} ${z} ${x + 2} ${Y} ${z} minecraft:stone`); await home(); return `arrived at ${num(n, 'x').toFixed(0)}, ${num(n, 'z').toFixed(0)} in the Nether`;
    });

    await T('M20', 'Teleporting players to and from players of the other server', async () => {
        await tp(S1, a.username, BX - 300, 200, BZ); await sleep(2500); await cmd(S1, `tp ${a.username} ${b.username}`, /Teleported/); assert(await until(() => a.entity.position.distanceTo(b.entity.position) < 2, 15000), 'local player to external player failed');
        await tp(S1, a.username, BX - 300, 200, BZ); await sleep(2500); await cmd(S2, `tp ${a.username} ${b.username}`, /Teleported/); assert(await until(() => a.entity.position.distanceTo(b.entity.position) < 2, 15000), 'external player teleported by the other server failed');
        await sleep(1000); assert((await both((s) => pl(s, a.username))).every((q) => Math.abs(num(q, 'x') - a.entity.position.x) < 1), 'servers disagree'); await home(); return 'both directions';
    });

    await T('M21', 'Contested item pickup never duplicates', async () => {
        for (const [p, s] of [[a, S1], [b, S2]]) { await cmd(s, `gamemode survival ${p.username}`); await cmd(s, `clear ${p.username}`); }
        await both((s) => cmd(s, 'kill @e[type=item]')); await tp(S1, a.username, BX - 0.7, Y + 1, BZ + 8.5); await tp(S2, b.username, BX + 0.7, Y + 1, BZ + 8.5); await sleep(1500);
        for (let i = 0; i < 20; i++) { await cmd(i % 2 ? S1 : S2, `summon minecraft:item ${BX + (i % 3 - 1) * 0.2} ${Y + 2.5} ${BZ + 8.5} {Item:{id:"minecraft:netherite_ingot",count:1},PickupDelay:5}`, /Summoned/); await sleep(150); }
        await sleep(4000); const tot = async (s) => { const x = num(await pl(s, a.username, 'NETHERITE_INGOT'), 'inv'), y = num(await pl(s, b.username, 'NETHERITE_INGOT'), 'inv'), g = num(await probe(s, 'items NETHERITE_INGOT'), 'count'); return { x, y, g, t: x + y + g }; };
        const r = await both(tot); assert(r.every((q) => q.t === 20), `expected 20, servers count ${JSON.stringify(r)}`); assert(invCount(a, 'netherite_ingot') + invCount(b, 'netherite_ingot') + r[0].g === 20, 'clients hold a different total');
        await cmd(S1, `clear ${a.username}`); await cmd(S2, `clear ${b.username}`); await both((s) => cmd(s, 'kill @e[type=item]')); await home(); return `20 items: ${r[0].x} to server1's player, ${r[0].y} to server2's`;
    });

    await T('M22', 'Contested chest never duplicates or loses items', async () => {
        const x = BX, z = BZ + 6; await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:chest{Items:[${Array.from({ length: 9 }, (_, i) => `{Slot:${i}b,id:"minecraft:gold_ingot",count:64}`).join()}]}`, /Changed/);
        await tp(S1, a.username, BX - 1.5, Y + 1, z + 0.5); await tp(S2, b.username, BX + 2.5, Y + 1, z + 0.5); await sleep(1500);
        for (let round = 0; round < 3; round++) {
            const w = []; for (const p of [a, b]) w.push(await p.openContainer(await until(() => { const q = p.blockAt(new Vec3(x, Y + 1, z)); return q?.name === 'chest' ? q : null; })));
            await Promise.all([a, b].map(async (p, i) => { for (let s = 0; s < 9; s++) { p.clickWindow(s, 0, 1).catch(() => {}); await sleep(20 + i * 3); } })); await sleep(1500); w.forEach((q) => q.close()); await sleep(1000);
            const t = await both(async (s) => num(await pl(s, a.username, 'GOLD_INGOT'), 'inv') + num(await pl(s, b.username, 'GOLD_INGOT'), 'inv') + num(await block(s, x, Y + 1, z), 'items') + num(await probe(s, 'items GOLD_INGOT'), 'count')); assert(t.every((q) => q === 576), `round ${round}: total ${t}, expected 576`);
            for (const p of [a, b]) { const c = await p.openContainer(p.blockAt(new Vec3(x, Y + 1, z))); for (const i of p.inventory.items().filter((q) => q.name === 'gold_ingot').slice(0, 2)) await c.deposit(i.type, null, i.count).catch(() => {}); await sleep(500); c.close(); await sleep(500); }
        }
        await cmd(S2, `data modify block ${x} ${Y + 1} ${z} Items set value []`); await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:air`); await cmd(S1, `clear ${a.username}`); await cmd(S2, `clear ${b.username}`); await home(); return 'total stayed 576 through 3 rounds of simultaneous shift-clicks';
    });

    await T('M23', 'Walking across the border keeps the player in sync', async () => {
        for (const [p, s] of [[a, S1], [b, S2]]) await cmd(s, `gamemode survival ${p.username}`);
        await home(); let resets = 0; const l = () => resets++; a._client.on('position', l); let maxDiff = 0;
        for (const dir of [1, -1, 1, -1]) {
            await a.lookAt(a.entity.position.offset(dir * 20, 1.6, 0), true); a.setControlState('forward', true); a.setControlState('sprint', true); await until(() => dir * (a.entity.position.x - BX) > 6, 10000, 30); a.clearControlStates(); await sleep(600);
            const q = await pl(S2, a.username); maxDiff = Math.max(maxDiff, Math.abs(num(q, 'x') - a.entity.position.x)); const v = ent(b, a); assert(v, 'lost sight of the player'); maxDiff = Math.max(maxDiff, Math.abs(v.position.x - a.entity.position.x));
        }
        a._client.removeListener('position', l); assert(maxDiff < 0.6, `positions differ by ${maxDiff.toFixed(2)}`); assert(resets === 0, `${resets} rubber-bands`); await home(); return `4 crossings, largest difference ${maxDiff.toFixed(2)} blocks, no rubber-banding`;
    });

    await T('M24', 'Death and respawn of a player killed by the other server', async () => {
        await cmd(S1, `give ${a.username} minecraft:lapis_lazuli 9`, /Gave/); let died = false; a.once('death', () => { died = true; }); await cmd(S2, `damage ${a.username} 100 minecraft:player_attack by ${b.username}`, /Applied/);
        assert(await until(() => died, 8000), 'player did not die'); assert(await until(async () => { const r = await both((s) => pl(s, a.username)); return a.health > 0 && r.every((q) => num(q, 'health') > 0); }, 15000), 'player did not respawn on both servers');
        const r = await both((s) => pl(s, a.username, 'LAPIS_LAZULI')); assert(r.every((q) => q.inv === '9'), `inventory after respawn ${r.map((q) => q.inv)}`); await cmd(S1, `clear ${a.username}`); await home(); assert(await until(() => ent(b, a), 10000), 'not visible after respawn'); return 'died, respawned, inventory kept on both servers (keep_inventory)';
    });

    await T('M25', 'Plugin key-value storage is shared', async () => { const v = `v${Date.now()}`; await probe(S1, `datastorage set mptest ${v}`); assert(await until(async () => (await probe(S2, 'datastorage get mptest')).value === v, 8000), 'value not visible on server2'); return 'written on server1, read on server2'; });

    const shared = { T, a: () => a, b: () => b, setA: (v) => { a = v; }, setB: (v) => { b = v; }, tp, ent, both, num, pl, block, home, clearTagged, S1, S2, W, BX, BZ, Y, BC, ZC };
    await require('./features')(shared); await require('./issues')(shared);
    a.quit(); b.quit(); await sleep(1500); finish();
})().catch((e) => { log('fatal', e); finish(); });
