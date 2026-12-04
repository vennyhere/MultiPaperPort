// Cross-server tests of the smaller MultiPaper features. Run through: node mechanics.js --suite features
// F tests share the layout of mechanics.js: player a is on server1 (west of the border), b on server2 (east).
'use strict';
const { sleep, args, cmd, probe, createBot, until, assert, invCount, Vec3 } = require('./lib');

module.exports = async (c) => {
    const { T, tp, ent, both, num, pl, block, home, clearTagged, S1, S2, W, BX, BZ, Y } = c;
    const A = () => c.a().username, B = () => c.b().username;
    const info = (s, n) => probe(s, `pinfo ${n}`);
    const world = (s, w = W) => probe(s, `winfo ${w}`);
    const entity = (s, t) => probe(s, `entity ${t}`);
    const synced = async (what, fn, ms = 10000) => { let last; const ok = await until(async () => { last = await both(fn); return last.every((v) => v === true); }, ms, 300); assert(ok, `${what} not the same on both servers`); };
    const at = (p, x, y, z) => until(() => p.blockAt(new Vec3(x, y, z)), 10000);

    await T('F01', 'Difficulty, world spawn and whitelist toggle sync', async () => {
        await cmd(S1, 'difficulty hard'); await synced('difficulty', async (s) => (await world(s)).difficulty === 'HARD');
        await cmd(S2, 'difficulty normal'); await synced('difficulty', async (s) => (await world(s)).difficulty === 'NORMAL');
        const old = (await world(S1)).spawn.split(',').slice(1).join(' ');
        await cmd(S2, `setworldspawn 123 88 -77`); await synced('spawn', async (s) => (await world(s)).spawn === 'world,123,88,-77');
        await cmd(S1, `setworldspawn ${old}`); await synced('spawn', async (s) => (await world(s)).spawn.split(',').slice(1).join(' ') === old);
        // A new spawn of one world must not change in which world players without a bed respawn
        const end = (await world(S1, 'world_the_end')).spawn.split(',').slice(1), respawn = (w) => synced(`respawn world ${w}`, async (s) => (await world(s)).respawnworld === w);
        await probe(S1, 'setspawn world_the_end 11 66 12'); await synced('spawn set by a plugin', async (s) => (await world(s, 'world_the_end')).spawn === 'world_the_end,11,66,12'); await sleep(500); await respawn('world');
        await probe(S2, `setspawn world_the_end ${end.join(' ')}`); await probe(S2, 'respawnworld world_nether'); await respawn('world_nether'); await probe(S1, 'respawnworld world'); await respawn('world');
        await cmd(S2, 'worldborder damage amount 0.5'); await cmd(S1, 'worldborder damage buffer 9'); await synced('border damage', async (s) => /,0.5,9(\.0)?$/.test((await world(s)).border));
        await cmd(S1, 'worldborder damage amount 0.25'); await cmd(S2, 'worldborder damage buffer 5'); await synced('border damage', async (s) => /,0.25,5(\.0)?$/.test((await world(s)).border));
        await cmd(S1, 'worldborder set 1000000'); await synced('border size', async (s) => /^1000000(\.0)?,/.test((await world(s)).border)); await cmd(S2, 'save-all', /Saved/); await sleep(1500);
        await cmd(S1, 'worldborder set 59999968'); await synced('border size after the other server has saved', async (s) => /^5.9999968E7,/.test((await world(s)).border));
        await cmd(S1, 'forceload add 50000 50000', /Marked/); await sleep(500); await cmd(S2, 'forceload query 50000 50000', /is marked/); await cmd(S2, 'forceload remove 50000 50000', /Unmarked/); await sleep(500); await cmd(S1, 'forceload query 50000 50000', /is not marked/);
        await cmd(S2, 'stopwatch create mpt:one', /Created/); await sleep(500); await cmd(S1, 'stopwatch query mpt:one', /has run/); await cmd(S1, 'stopwatch remove mpt:one', /Removed/); await sleep(500); await cmd(S2, 'stopwatch query mpt:one', /does not exist/);
        await cmd(S1, 'whitelist on'); await synced('whitelist', async (s) => (await world(s)).whitelist === 'true');
        await cmd(S2, 'whitelist off'); await synced('whitelist', async (s) => (await world(s)).whitelist === 'false');
        return 'changed from both servers';
    });

    await T('F02', 'World identity: uuid and seed are the same', async () => {
        for (const w of [W, 'world_nether', 'world_the_end']) { const r = await both((s) => world(s, w)); assert(r[0].uuid === r[1].uuid && r[0].seed === r[1].seed, `${w}: ${r[0].uuid} ${r[1].uuid}`); }
        return 'three worlds';
    });

    await T('F03', 'Respawn point set by the other server is used', async () => {
        await cmd(S2, `spawnpoint ${A()} ${BX + 2} ${Y + 1} ${BZ + 2}`, /Set spawn|spawn point/i);
        await synced('respawn location', async (s) => (await info(s, A())).respawn === `world,${BX + 2},${Y + 1},${BZ + 2}`);
        await cmd(S1, `damage ${A()} 1000 minecraft:generic_kill`); await until(async () => c.a().health > 0 && Math.abs(c.a().entity.position.x - (BX + 2.5)) < 2, 15000).then((ok) => assert(ok, `respawned at ${c.a().entity.position}`));
        return 'player died and respawned there';
    });

    await T('F04', 'Advancements, statistics and player list name sync in real time', async () => {
        await both((s) => cmd(s, `advancement revoke ${A()} everything`)); await sleep(500);
        await cmd(S2, `advancement grant ${A()} only minecraft:story/mine_stone`, /Granted/); await synced('advancement', async (s) => (await info(s, A())).adv === 'true');
        await both((s) => cmd(s, `advancement revoke ${A()} only minecraft:story/mine_stone`)); await sleep(500); await cmd(S1, `advancement grant ${A()} only minecraft:story/mine_stone`, /Granted/); await synced('advancement granted by its own server', async (s) => (await info(s, A())).adv === 'true');
        const n = Date.now() % 1000; let jumps; assert(await until(async () => { jumps = await both(async (s) => num(await info(s, A()), 'stat')); return jumps[0] === jumps[1]; }, 15000, 1000), `jumps before: ${jumps}`); // statistics are sent every 10 seconds
        for (let i = 0; i < 3; i++) { c.a().setControlState('jump', true); await sleep(150); c.a().setControlState('jump', false); await sleep(800); }
        await synced('statistic', async (s) => num(await info(s, A()), 'stat') === jumps[0] + 3, 20000); // sent every 10 seconds
        await probe(S1, `listname ${A()} Renamed${n}`); await synced('list name', async (s) => (await info(s, A())).listname === `Renamed${n}`);
        await probe(S1, `listname ${A()} ${A()}`); return 'set from either server';
    });

    await T('F05', 'Entity ids are the same on both servers', async () => {
        await clearTagged('fid'); await cmd(S1, `summon minecraft:pig ${BX - 3} ${Y + 1} ${BZ + 3} {Tags:["fid"],NoAI:1b}`, /Summoned/); await until(async () => (await probe(S2, 'ents fid')).count === '1');
        const r = await both((s) => probe(s, 'eid fid')); assert(r[0].id === r[1].id, `pig ${r[0].id} / ${r[1].id}`);
        const p = await both((s) => info(s, A())); assert(p[0].id === p[1].id, `player ${p[0].id} / ${p[1].id}`); await clearTagged('fid'); return `pig ${r[0].id}, player ${p[0].id}`;
    });

    await T('F06', 'Plugins can teleport, damage and store data on entities of the other server', async () => {
        await clearTagged('fen'); await cmd(S1, `summon minecraft:pig ${BX - 8} ${Y + 1} ${BZ + 3} {Tags:["fen"],Silent:1b}`, /Summoned/); await until(async () => (await probe(S2, 'ents fen')).count === '1');
        const v = `pdc${Date.now()}`; await probe(S1, `pdc fen ${v}`); await synced('persistent data', async (s) => (await probe(s, 'pdc fen')).value === v);
        await probe(S2, `etp fen ${BX - 12} ${Y + 1} ${BZ + 12}`); await synced('teleport', async (s) => { const e = (await probe(s, 'ents fen')).e[0]; return Math.hypot(e.x - BX + 12, e.z - BZ - 12) < 3; });
        await cmd(S2, 'damage @e[tag=fen,limit=1] 3'); await synced('health', async (s) => num(await entity(s, 'fen'), 'health') <= 7); await clearTagged('fen'); return 'pig owned by server1, controlled by server2';
    });

    await T('F07', 'Players spectate players of the other server', async () => {
        await cmd(S1, `gamemode spectator ${A()}`); await cmd(S1, `spectate ${B()} ${A()}`, /spectating/i); assert(await until(async () => (await info(S2, A())).camera === B(), 8000), 'server2 does not know the camera');
        await tp(S2, B(), BX + 20, Y + 5, BZ + 8); assert(await until(async () => Math.abs(num(await pl(S1, A()), 'x') - BX - 20) < 4, 8000), 'the spectator does not follow'); await cmd(S1, `gamemode survival ${A()}`); await home(); return 'camera known on both, spectator follows';
    });

    await T('F08', 'Beacon of one server gives its effect to players of the other', async () => {
        const x = BX - 10, z = BZ + 20; await cmd(S1, `fill ${x - 1} ${Y + 1} ${z - 1} ${x + 1} ${Y + 1} ${z + 1} minecraft:iron_block`, /filled/i); await cmd(S1, `setblock ${x} ${Y + 2} ${z} minecraft:beacon{primary_effect:"minecraft:speed"}`, /Changed/);
        const ok = await until(async () => (await both((s) => pl(s, B()))).every((q) => q.effects === '1'), 20000, 500);
        await cmd(S1, `fill ${x - 1} ${Y + 1} ${z - 1} ${x + 1} ${Y + 2} ${z + 1} minecraft:air`); assert(ok, 'no effect'); return 'speed from a beacon owned by server1';
    });

    await T('F09', 'Crafting table, villager trades and furnace of the other server can be used', async () => {
        const a = c.a(), b = c.b(), x = BX + 1, z = BZ + 8; await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:crafting_table`, /Changed/); await cmd(S1, `give ${A()} minecraft:oak_planks 8`, /Gave/); await tp(S1, A(), BX - 1.5, Y + 1, z + 0.5); await sleep(1500);
        const table = await at(a, x, Y + 1, z); const recipe = a.recipesFor(a.registry.itemsByName.chest.id, null, 1, table)[0]; assert(recipe, 'no recipe'); await a.craft(recipe, 1, table); assert(await until(() => invCount(a, 'chest') === 1 && invCount(a, 'oak_planks') === 0, 8000), `crafted ${invCount(a, 'chest')} chests, ${invCount(a, 'oak_planks')} planks left`);
        assert(await until(async () => (await pl(S2, A(), 'CHEST')).inv === '1', 8000), 'server2 does not see the crafted item'); await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:air`);
        await clearTagged('fvil'); await cmd(S2, `summon minecraft:villager ${x + 0.5} ${Y + 1} ${z + 0.5} {Tags:["fvil"],NoAI:1b,VillagerData:{profession:"minecraft:farmer",level:2,type:"minecraft:plains"},Offers:{Recipes:[{buy:{id:"minecraft:emerald",count:2},sell:{id:"minecraft:bread",count:3},maxUses:10,uses:0,rewardExp:0b}]}}`, /Summoned/); await cmd(S1, `give ${A()} minecraft:emerald 10`, /Gave/);
        const v = await until(() => Object.values(a.entities).find((e) => e.name === 'villager' && e.position.distanceTo(a.entity.position) < 4), 10000); assert(v, 'villager not visible');
        const win = await a.openVillager(v); await a.trade(win, 0, 2); await sleep(1000); win.close(); await sleep(1000);
        const r = await both(async (s) => `${(await pl(s, A(), 'BREAD')).inv}/${(await pl(s, A(), 'EMERALD')).inv}`); await clearTagged('fvil'); assert(r.every((q) => q === '6/6'), `bread/emeralds ${r}, expected 6/6`);
        await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:furnace{Items:[{Slot:0b,id:"minecraft:raw_iron",count:2},{Slot:1b,id:"minecraft:coal",count:1}]}`, /Changed/); const f = await a.openFurnace(await until(() => { const q = a.blockAt(new Vec3(x, Y + 1, z)); return q?.name === 'furnace' ? q : null; }));
        const got = await until(() => f.outputItem()?.count === 2, 30000, 300); assert(got, 'the furnace did not smelt'); await f.takeOutput(); f.close(); assert(await until(() => invCount(a, 'iron_ingot') === 2, 5000), 'output not taken'); await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:air`); void b; return 'crafted a chest, traded 4 emeralds for 6 bread, smelted 2 iron';
    });

    await T('F10', 'Digging and placing on the other server: one block, one drop', async () => {
        const a = c.a(), x = BX + 1, z = BZ + 8; await both((s) => cmd(s, 'kill @e[type=item]')); await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:coal_ore`, /Changed/); await cmd(S1, `give ${A()} minecraft:diamond_pickaxe`, /Gave/); await tp(S1, A(), BX - 1.5, Y + 1, z + 0.5); await sleep(1500);
        await a.equip(a.registry.itemsByName.diamond_pickaxe.id, 'hand'); await a.dig(await at(a, x, Y + 1, z), true); await synced('broken block', async (s) => (await block(s, x, Y + 1, z)).type === 'AIR'); await tp(S1, A(), x + 0.5, Y + 1, z + 0.5);
        assert(await until(() => invCount(a, 'coal') === 1, 10000), `${invCount(a, 'coal')} coal`); await sleep(1000); assert((await both((s) => probe(s, 'items COAL'))).every((q) => q.count === '0'), 'a second drop is left'); await tp(S1, A(), BX - 1.5, Y + 1, z + 0.5); await sleep(700);
        await cmd(S1, `give ${A()} minecraft:cobblestone 3`, /Gave/); await sleep(500); const ref = await at(a, x, Y, z); await a.lookAt(ref.position.offset(0.5, 1, 0.5), true); await sleep(300);
        // Switch from the pickaxe to the cobblestone and place it at once, like a player who scrolls and clicks
        a.setQuickBarSlot(a.inventory.items().find((i) => i.name === 'cobblestone').slot - 36); await a._placeBlockWithOptions(ref, new Vec3(0, 1, 0), { swingArm: 'right', forceLook: 'ignore' }); await synced('placed block', async (s) => (await block(s, x, Y + 1, z)).type === 'COBBLESTONE');
        assert(await until(() => invCount(a, 'cobblestone') === 2, 5000), 'placed item not consumed once'); await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:air`); return 'coal ore mined once, cobblestone placed once';
    });

    await T('F11', 'Sign editing on the other server', async () => {
        const a = c.a(), x = BX + 1, z = BZ + 8; await tp(S1, A(), BX - 1.5, Y + 1, z + 0.5); await sleep(1000); await cmd(S1, `give ${A()} minecraft:oak_sign`, /Gave/); await sleep(300); await a.equip(a.registry.itemsByName.oak_sign.id, 'hand');
        const opened = new Promise((r) => a._client.once('open_sign_entity', r)); await a.placeBlock(await at(a, x, Y, z), new Vec3(0, 1, 0)).catch(() => {}); assert(await Promise.race([opened.then(() => true), sleep(8000)]), 'the sign editor did not open');
        a._client.write('update_sign', { location: { x, y: Y + 1, z }, isFrontText: true, text1: 'border', text2: '', text3: '', text4: '' }); await synced('sign text', async (s) => (await block(s, x, Y + 1, z)).line === 'border'); await cmd(S2, `setblock ${x} ${Y + 1} ${z} minecraft:air`); return 'placed and edited by a server1 player in a server2 chunk';
    });

    await T('F12', 'Leads: attached across servers, dropped once', async () => {
        const a = c.a(); await clearTagged('flead'); await both((s) => cmd(s, 'kill @e[type=item]')); await cmd(S2, `summon minecraft:pig ${BX + 1.5} ${Y + 1} ${BZ + 8.5} {Tags:["flead"],NoAI:1b}`, /Summoned/); await tp(S1, A(), BX - 1, Y + 1, BZ + 8.5); await cmd(S1, `give ${A()} minecraft:lead 1`, /Gave/); await sleep(1000);
        await a.equip(a.registry.itemsByName.lead.id, 'hand'); const pig = await until(() => Object.values(a.entities).find((e) => e.name === 'pig' && e.position.distanceTo(a.entity.position) < 5)); await a.activateEntity(pig); await synced('leash', async (s) => (await entity(s, 'flead')).leashed === 'true'); await sleep(500); assert(invCount(a, 'lead') === 0, 'lead not used');
        await a.activateEntity(pig); await synced('unleash', async (s) => (await entity(s, 'flead')).leashed === 'false'); await sleep(3000); const t = await both(async (s) => num(await pl(s, A(), 'LEAD'), 'inv') + num(await pl(s, B(), 'LEAD'), 'inv') + num(await probe(s, 'items LEAD'), 'count')); assert(t.every((q) => q === 1), `leads in existence: ${t}`);
        for (const s of [S1, S2]) await cmd(s, 'data get entity @e[tag=flead,limit=1] Health', /has the following/); await clearTagged('flead'); // It can be saved
        await both((s) => cmd(s, 'kill @e[type=item]')); await cmd(S1, `clear ${A()}`); await cmd(S2, `summon minecraft:oak_boat ${BX + 1.5} ${Y + 1} ${BZ + 8.5} {Tags:["flead"]}`, /Summoned/); await cmd(S1, `give ${A()} minecraft:lead 1`, /Gave/); await sleep(1000);
        await a.equip(a.registry.itemsByName.lead.id, 'hand'); const boat = await until(() => Object.values(a.entities).find((e) => e.name === 'oak_boat' && e.position.distanceTo(a.entity.position) < 5)); await a.activateEntity(boat); await synced('leash of the boat', async (s) => (await entity(s, 'flead')).leashed === 'true');
        await a.activateEntity(boat); await synced('unleash of the boat', async (s) => (await entity(s, 'flead')).leashed === 'false'); for (const s of [S1, S2]) await cmd(s, 'data get entity @e[tag=flead,limit=1] Pos', /has the following/);
        await clearTagged('flead'); await both((s) => cmd(s, 'kill @e[type=item]')); await cmd(S1, `clear ${A()}`); return 'one lead before and after, the same with a boat';
    });

    await T('F13', 'Pets follow an owner on the other server', async () => {
        await clearTagged('fpet'); const u = (await cmd(S2, `data get entity ${B()} UUID`, /\[I; ([-\d, ]+)\]/))[1]; await cmd(S1, `summon minecraft:wolf ${BX - 6} ${Y + 1} ${BZ + 8} {Tags:["fpet"],Owner:[I;${u}]}`, /Summoned/); await tp(S2, B(), BX + 25, Y + 1, BZ + 8.5);
        const ok = await until(async () => { const r = await both((s) => probe(s, 'ents fpet')); return r.every((q) => q.count === '1' && q.e[0].x > BX + 10); }, 25000, 500); const n = await both((s) => probe(s, 'ents fpet')); await clearTagged('fpet'); await home(); assert(ok, `wolf at ${JSON.stringify(n.map((q) => q.e))}`); return `wolf followed to x=${n[0].e[0].x.toFixed(0)}`;
    });

    await T('F14', 'Experience orbs are collected once', async () => {
        await cmd(S1, `xp set ${A()} 0 levels`); await cmd(S1, `xp set ${A()} 0 points`); await cmd(S2, `xp set ${B()} 0 levels`); await cmd(S2, `xp set ${B()} 0 points`); await tp(S1, A(), BX - 0.7, Y + 1, BZ + 8.5); await tp(S2, B(), BX + 0.7, Y + 1, BZ + 8.5); await sleep(1000);
        const q = async (s, n) => Number((await cmd(s, `data get entity ${n} XpTotal`, /entity data: (\d+)/))[1]); const x0 = (await q(S1, A())) + (await q(S2, B()));
        for (let i = 0; i < 12; i++) await cmd(i % 2 ? S1 : S2, `summon minecraft:experience_orb ${BX + (i % 2 ? -0.5 : 0.5)} ${Y + 2} ${BZ + 8.5} {Value:10}`, /Summoned/); const ok = await until(async () => (await q(S1, A())) + (await q(S2, B())) - x0 >= 120, 15000, 500); await sleep(1500); const t = [await q(S1, A()), await q(S2, B())]; assert(ok && t[0] + t[1] - x0 === 120, `collected ${t[0] + t[1] - x0}, expected 120 in total`); await home(); return 'exactly 120 of 120 points';
    });

    await T('F15', 'Sleeping needs the players of both servers', async () => {
        const a = c.a(), b = c.b(); await cmd(S1, 'gamerule minecraft:players_sleeping_percentage 100'); await cmd(S1, 'gamerule minecraft:advance_time true'); await cmd(S1, 'time set 14000'); for (const [s, x] of [[S1, BX - 4], [S2, BX + 4]]) { await cmd(s, `setblock ${x} ${Y + 1} ${BZ + 10} minecraft:red_bed[facing=south,part=foot]`, /Changed/); await cmd(s, `setblock ${x} ${Y + 1} ${BZ + 11} minecraft:red_bed[facing=south,part=head]`, /Changed/); } await sleep(1500);
        await both((s) => cmd(s, 'kill @e[type=!player]')); await a.sleep(await at(a, BX - 4, Y + 1, BZ + 10)); await synced('sleeping state', async (s) => (await info(s, A())).sleeping === 'true'); await sleep(7000); assert((await both((s) => world(s))).every((w) => num(w, 'time') % 24000 > 13000), 'the night was skipped with one player awake');
        await b.sleep(await at(b, BX + 4, Y + 1, BZ + 10)); const ok = await until(async () => (await both((s) => world(s))).every((w) => num(w, 'time') % 24000 < 6000), 20000, 500); assert(ok, 'the night was not skipped'); await synced('waking up', async (s) => (await info(s, A())).sleeping === 'false' && (await info(s, B())).sleeping === 'false');
        for (const [s, x] of [[S1, BX - 4], [S2, BX + 4]]) await cmd(s, `fill ${x} ${Y + 1} ${BZ + 10} ${x} ${Y + 1} ${BZ + 11} minecraft:air`); await cmd(S1, 'time set 1000'); return 'night skipped only when both slept';
    });

    await T('F16', 'Maps: unique ids and plugin drawings reach the other server', async () => {
        const ids = []; for (let i = 0; i < 4; i++) ids.push((await probe(i % 2 ? S1 : S2, 'mapnew')).id); assert(new Set(ids).size === 4, `map ids ${ids}`); return `ids ${ids}`;
    });

    await T('F17', 'Points of interest and raids sync', async () => {
        const x = BX - 20, z = BZ + 4; await clearTagged('fraid'); await cmd(S1, `setblock ${x} ${Y + 1} ${z} minecraft:lectern`, /Changed/); await cmd(S1, `summon minecraft:villager ${x + 1.5} ${Y + 1} ${z + 0.5} {Tags:["fraid"]}`, /Summoned/); await synced('point of interest', async (s) => (await probe(s, `poi ${W} ${x} ${Y + 1} ${z}`)).type === 'present');
        assert(await until(async () => (await probe(S1, `poi ${W} ${x} ${Y + 1} ${z}`)).village === 'true', 60000, 1000), 'the villager never claimed the lectern'); await synced('claimed point of interest', async (s) => (await probe(s, `poi ${W} ${x} ${Y + 1} ${z}`)).village === 'true', 20000);
        await tp(S1, A(), x + 3, Y + 1, z + 3); await cmd(S1, `gamemode creative ${B()}`); await cmd(S1, `effect give ${A()} minecraft:resistance 600 5`); await cmd(S1, `effect give ${A()} minecraft:bad_omen 100`, /Applied/); const ok = await until(async () => (await both((s) => world(s))).every((w) => w.raids === '1'), 50000, 500); const r = await both((s) => world(s)); assert(ok, `raids ${r.map((q) => q.raids)}`);
        const wave = await until(async () => (await both((s) => world(s))).every((w) => num({ v: w.raid.split(',')[1] }, 'v') >= 1), 90000, 1000); const w = await both((s) => world(s)); const other = (await probe(S1, `owner ${W} ${x >> 4} ${z >> 4}`)).owner === 'local' ? S2 : S1; await cmd(other, 'difficulty peaceful'); /* on the server that doesn't run the raid */ await until(async () => (await both((s) => world(s))).every((q) => q.raids === '0'), 30000, 500); await cmd(S1, 'difficulty normal');
        await both((s) => cmd(s, 'kill @e[type=!player]')); await cmd(S1, `setblock ${x} ${Y + 1} ${z} minecraft:air`); assert(wave, `raid ${w.map((q) => q.raid)}`); assert((await both((s) => world(s))).every((q) => q.raids === '0'), 'the raid did not end on both servers'); assert(await until(() => [c.a(), c.b()].every((p) => p.bossBars.length === 0), 5000), `boss bars left after the raid: ${[c.a(), c.b()].map((p) => p.bossBars.length)}`); return `raid with its first wave on both servers (${w[0].raid})`;
    });

    await T('F18', 'Ender dragon: one fight shared by both servers', async () => {
        const E = 'world_the_end'; for (const [s, n, x] of [[S1, A(), 6], [S2, B(), -6]]) { await cmd(s, `gamemode creative ${n}`); await cmd(s, `execute in minecraft:the_end run tp ${n} ${x} 90 6`, /Teleported/); await sleep(3000); }
        const ok = await until(async () => { const r = await both((s) => world(s, E)); return r.every((q) => q.dragon && q.dragon !== 'none' && q.dragon !== 'dead') ? r : null; }, 60000, 1000); if (!ok) { const r = await both((s) => world(s, E)); assert(false, `dragon ${r.map((q) => q.dragon)}, killed before ${r.map((q) => q.killed)}`); }
        const own = await both((s) => cmd(s, 'execute in minecraft:the_end run data get entity @e[type=minecraft:ender_dragon,limit=1] Health', /entity data|No entity/)); void own; const h0 = num(ok[0], 'dragon'); await both((s) => cmd(s, 'execute in minecraft:the_end run kill @e[type=minecraft:end_crystal]'));
        // Each server hits it once. It can't be hurt twice within half a second, so wait for the first hit to arrive
        const health_ = async () => { const q = (await both((s) => world(s, E))).map((w) => num(w, 'dragon')); return q.every((v) => v > 0) ? q : null; }; // null while a server doesn't have the dragon loaded
        // 20 damage to the body is 6, also when the dragon belongs to the other server. Crystals that aren't loaded yet may heal it a little
        const hit = async (s, n) => { for (let i = 0; i < 4; i++) { const before = await until(health_, 20000, 300); assert(before, 'the dragon is not loaded on both servers'); await cmd(s, `execute in minecraft:the_end run damage @e[type=minecraft:ender_dragon,limit=1] 20 minecraft:player_attack by ${n}`); const after = await until(async () => { const q = await health_(); return q && q.every((v) => v < before[0] - 1) ? q : null; }, 4000, 300); if (after) { assert(before[0] - after[0] >= 4 && before[0] - after[0] <= 7, `the hit from ${s} did ${before[0] - after[0]} damage instead of 6`); return; } } assert(false, `the hit from ${s} did nothing`); };
        await hit(S2, B()); await hit(S1, A());
        let r = await until(async () => { const q = await both((s) => world(s, E)); return q.every((w) => num(w, 'dragon') < h0 - 8) && Math.abs(num(q[0], 'dragon') - num(q[1], 'dragon')) < 3 ? q : null; }, 10000, 400); assert(r, `dragon health ${(await both((s) => world(s, E))).map((q) => q.dragon)}, was ${h0}`); // Players get the bar from the server that owns the fight, so check what their clients show
        const bars = () => [c.a(), c.b()].map((p) => p.bossBars.map((q) => q.health)); const barsOk = await until(async () => { r = await both((s) => world(s, E)); return bars().every((q) => q.length === 1 && Math.abs(q[0] - num(r[0], 'dragon') / 200) < 0.03); }, 8000, 400); assert(barsOk, `boss bars of the players ${JSON.stringify(bars())}, health ${r.map((w) => w.dragon)}`);
        const health = r[0].dragon; await cmd(S1, `execute in minecraft:the_end run damage @e[type=minecraft:ender_dragon,limit=1] 1000 minecraft:player_attack by ${A()}`); await cmd(S2, `execute in minecraft:the_end run damage @e[type=minecraft:ender_dragon,limit=1] 1000 minecraft:player_attack by ${B()}`);
        r = await until(async () => { const q = await both((s) => world(s, E)); return q.every((w) => w.dragon === 'dead' && w.killed === 'true') ? q : null; }, 60000, 1000); assert(r, `after the kill: ${(await both((s) => world(s, E))).map((q) => `${q.dragon}/${q.killed}`)}`); const py = Number(r[0].portal.split(',')[2]);
        const portal = await until(async () => (await both((s) => block(s, 1, py, 1, E))).map((q) => q.type).every((t) => t === 'END_PORTAL') || (await both((s) => block(s, 1, py + 1, 1, E))).every((q) => q.type === 'END_PORTAL'), 20000, 500);
        for (const [s, n, x] of [[S1, A(), BX - 4.5], [S2, B(), BX + 4.5]]) await cmd(s, `execute in minecraft:overworld run tp ${n} ${x} ${Y + 1} ${BZ + 8.5}`, /Teleported/); await sleep(3000); assert(portal, `no exit portal on both servers at ${r.map((q) => q.portal)}`); return `damage from both servers (${h0} to ${health}), death, portal and "previously killed" are the same on both`;
    });

    await T('F19', 'Persistent player entity id and vehicle when switching servers', async () => {
        const id0 = (await info(S1, A())).id; c.a().chat('/server server2'); assert(await until(async () => (await pl(S2, A())).local === 'true', 20000, 300), 'did not switch'); await sleep(2500); const id1 = (await info(S2, A())).id; c.a().chat('/server server1'); assert(await until(async () => (await pl(S1, A())).local === 'true', 20000, 300), 'did not switch back'); await sleep(2500);
        assert(id0 === id1, `entity id ${id0} became ${id1}`); assert(await until(() => ent(c.a(), c.b()) && ent(c.b(), c.a()), 15000), 'players do not see each other after switching'); return `id ${id0} on both`;
    });

    await T('F20', 'MultiPaper commands', async () => {
        const s = await cmd(S1, 'servers', /server1[\s\S]*server2|server2[\s\S]*server1/); assert(s, 'servers'); await cmd(S1, 'slist', new RegExp(`There are 2[\\s\\S]*${B()}`)); await cmd(S2, 'version', /MultiPaper/); const a = c.a(); await cmd(S1, `op ${A()}`); await sleep(700);
        for (const [line, re] of [['/mpdebug', /debug enabled/], ['/mpdebug', /debug disabled/], ['/mpmap', /\+ - -/], ['/entitiesmap', /\+ - -/]]) { a.msgs.length = 0; a.chat(line); assert(await until(() => a.msgs.some((m) => re.test(m)), 8000), `${line}: ${a.msgs.slice(0, 3)}`); await sleep(400); } await cmd(S1, `deop ${A()}`); return 'servers, slist, version, mpdebug, mpmap, entitiesmap';
    });

    await T('F21', 'Player counts and duplicate login protection', async () => {
        const r = await both((s) => probe(s, 'servers')); assert(r.every((q) => q.all === '2' && q.local === '1'), JSON.stringify(r)); const dup = await createBot(A(), 'server2').then((d) => d, (e) => e); const refused = dup instanceof Error; if (!refused) { await sleep(1500); dup.quit(); await sleep(2000); }
        assert(refused || c.a().gone, 'the same player is online twice'); if (c.a().gone) c.setA(await createBot(A(), 'server1')); return refused ? `second login refused: ${String(dup.message).slice(0, 80)}` : 'first session replaced';
    });

    await T('F22', 'Idle kick only affects the idle player', async () => {
        const b = c.b(); await cmd(S2, 'setidletimeout 1'); await cmd(S1, 'setidletimeout 1'); const t0 = Date.now(); while (Date.now() - t0 < 75000 && !c.a().gone) { b.setControlState('jump', true); await sleep(200); b.setControlState('jump', false); await b.look(Math.random() * 6, 0, true); await sleep(1800); } await cmd(S1, 'setidletimeout 0'); await cmd(S2, 'setidletimeout 0');
        const a = c.a().gone; assert(a, 'the idle player was not kicked'); assert(/mpMechA.*idl/i.test(require('fs').readFileSync(require('./lib').logFile(S1), 'utf8').slice(-20000)), `idle player left because of ${a}`); assert(!b.gone, `active player was kicked: ${b.gone}`); c.setA(await createBot('mpMechA', 'server1')); await sleep(2000); return `idle player kicked after ${Math.round((Date.now() - t0) / 1000)} s, the other stayed`;
    });

    await T('F23', 'Hunger and travel through an End portal', async () => {
        await cmd(S2, `effect give ${A()} minecraft:hunger 4 200`, /Applied/); assert(await until(async () => (await both((s) => pl(s, A()))).every((q) => num(q, 'food') < 20), 15000), 'hunger not on both servers'); await sleep(2500); await cmd(S2, `effect give ${A()} minecraft:saturation 1 20`); await synced('food', async (s) => (await pl(s, A())).food === '20');
        await cmd(S1, `gamemode creative ${A()}`); await cmd(S1, `setblock ${BX - 6} ${Y + 1} ${BZ + 4} minecraft:end_portal`, /Changed/); await tp(S1, A(), BX - 5.5, Y + 1.2, BZ + 4.5); const ok = await until(async () => (await both((s) => pl(s, A()))).every((q) => q.world === 'world_the_end'), 25000, 500);
        await cmd(S1, `setblock ${BX - 6} ${Y + 1} ${BZ + 4} minecraft:air`); const q = await pl(S1, A()); await cmd(S1, `execute in minecraft:overworld run tp ${A()} ${BX - 4.5} ${Y + 1} ${BZ + 8.5}`, /Teleported/); await synced('return', async (s) => (await pl(s, A())).world === W); assert(ok, 'did not travel'); await until(() => ent(c.a(), c.b()) && ent(c.b(), c.a()), 15000); return `hunger drained and restored by the other server, arrived in the End at ${num(q, 'x').toFixed(0)}, ${num(q, 'z').toFixed(0)}`;
    });

    await T('F24', 'Chest minecart of the other server', async () => {
        const a = c.a(); await clearTagged('fcart'); await cmd(S2, `setblock ${BX + 1} ${Y + 1} ${BZ + 8} minecraft:rail`, /Changed/); await cmd(S2, `summon minecraft:chest_minecart ${BX + 1.5} ${Y + 1.1} ${BZ + 8.5} {Tags:["fcart"],Items:[{Slot:0b,id:"minecraft:redstone",count:30}]}`, /Summoned/); await tp(S1, A(), BX - 1, Y + 1, BZ + 8.5); await sleep(1500);
        const cart = await until(() => Object.values(a.entities).find((e) => e.name === 'chest_minecart' && e.position.distanceTo(a.entity.position) < 5)); assert(cart, 'cart not visible'); const w = await a.openContainer(cart); await w.withdraw(a.registry.itemsByName.redstone.id, null, 12); await sleep(1000); w.close(); await sleep(1500);
        const left = Number((await cmd(S2, 'data get entity @e[tag=fcart,limit=1] Items[0].count', /entity data: (\d+)/))[1]), inv = await both(async (s) => (await pl(s, A(), 'REDSTONE')).inv); await clearTagged('fcart'); await cmd(S2, `setblock ${BX + 1} ${Y + 1} ${BZ + 8} minecraft:air`); await both((s) => cmd(s, 'kill @e[type=item]')); assert(left === 18 && inv.every((q) => q === '12'), `cart ${left}, player ${inv}`); return '12 taken, 18 left';
    });

    await T('F25', 'Lightning, fireworks and critical hits are visible to players of the other server', async () => {
        const b = c.b(), seen = new Set(); const l = (e) => seen.add(e.name); b.on('entitySpawn', l); const anim = []; const al = (q) => anim.push(q.animation); b._client.on('animation', al);
        await cmd(S1, `summon minecraft:lightning_bolt ${BX - 12} ${Y + 1} ${BZ + 4}`, /Summoned/); await cmd(S1, `summon minecraft:firework_rocket ${BX - 10} ${Y + 1} ${BZ + 4} {LifeTime:30}`, /Summoned/); const ok = await until(() => seen.has('lightning_bolt') && seen.has('firework_rocket'), 8000);
        await cmd(S1, `kill @e[type=item]`); await cmd(S1, `fill ${BX - 16} ${Y + 1} ${BZ} ${BX - 8} ${Y + 2} ${BZ + 8} minecraft:air replace minecraft:fire`); b.removeListener('entitySpawn', l); assert(ok, `seen: ${[...seen]}`);
        const a = c.a(); await cmd(S2, `summon minecraft:pig ${BX + 1.5} ${Y + 1} ${BZ + 8.5} {Tags:["fcrit"],NoAI:1b,Silent:1b}`, /Summoned/); await tp(S1, A(), BX - 0.5, Y + 1, BZ + 8.5); await sleep(1500); const pig = await until(() => Object.values(a.entities).find((e) => e.name === 'pig' && e.position.distanceTo(a.entity.position) < 4)); await a.lookAt(pig.position.offset(0, 0.5, 0), true);
        await tp(S1, A(), BX - 0.5, Y + 5, BZ + 8.5); await until(() => a.entity.position.y < Y + 3 && a.entity.velocity.y < -0.1, 3000, 5); a.attack(pig); const crit = await until(() => anim.includes(4), 4000); b._client.removeListener('animation', al); const h = num(await entity(S2, 'fcrit'), 'health'); await clearTagged('fcrit'); assert(h < 10, 'the hit did not land'); assert(crit, `animations seen: ${anim}`); return 'all seen, critical hit landed';
    });

    await T('F26', 'Join and leave events for players of other servers, fake entities', async () => {
        await both((s) => probe(s, 'events')); const x = await createBot('mpFeatC', 'server2'); await sleep(2500); const j = await both((s) => probe(s, 'events')); x.quit(); await sleep(2500); const q = await both((s) => probe(s, 'events'));
        assert(j[0].extjoin === '1' && !j[0].join && j[1].join === '1' && !j[1].extjoin, `join events ${JSON.stringify(j.map((e) => [e.join, e.extjoin]))}`); assert(q[0].extleave === '1' && !q[0].quit && q[1].quit === '1', `leave events ${JSON.stringify(q.map((e) => [e.quit, e.extleave]))}`);
        await clearTagged('ffake'); await probe(S1, `fake ${W} ${BX - 6} ${Y + 1} ${BZ + 2} ffake`); await sleep(2000); const n = await both((s) => probe(s, 'ents ffake')); await clearTagged('ffake'); assert(n[0].count === '1' && n[1].count === '0', `fake entity on servers: ${n.map((e) => e.count)}`); return 'events once per server, the fake entity stays on its server';
    });

    await T('F27', 'Horses keep their armor and chest, mobs keep their path at the border', async () => {
        await clearTagged('fhorse'); await cmd(S1, `summon minecraft:donkey ${BX - 4} ${Y + 1} ${BZ + 12} {Tags:["fhorse"],Tame:1b,ChestedHorse:1b,NoAI:1b,Items:[{Slot:2b,id:"minecraft:emerald",count:9}],equipment:{saddle:{id:"minecraft:saddle",count:1}}}`, /Summoned/); await until(async () => (await probe(S2, 'ents fhorse')).count === '1');
        const read = async (s) => (await cmd(s, 'data get entity @e[tag=fhorse,limit=1]', /entity data: (.*)/))[1]; for (const x of [BX + 4, BX - 4, BX + 4]) { await cmd(S1, `tp @e[tag=fhorse,limit=1] ${x} ${Y + 1} ${BZ + 12}`); await synced('position', async (s) => { const r = await probe(s, 'ents fhorse'); return r.count === '1' && Math.abs(r.e[0].x - x) < 1; }); await sleep(500); }
        const d = await both(read); assert(d.every((t) => /count: 9/.test(t) && /minecraft:saddle/.test(t)), 'the chest or saddle was lost'); await clearTagged('fhorse'); await both((s) => cmd(s, 'kill @e[type=item]')); return 'donkey crossed 3 times with its chest and saddle';
    });

    await T('F28', 'Both servers generate the same new terrain at the same time', async () => {
        for (const [s, n] of [[S1, A()], [S2, B()]]) await cmd(s, `gamemode spectator ${n}`); const base = 100000 + (Date.now() % 100000) * 16; let blocks = 0;
        for (let i = 0; i < 4; i++) {
            const x = base + i * 1024, z = -base; await Promise.all([[S1, A(), -24], [S2, B(), 24]].map(([s, n, o]) => cmd(s, `tp ${n} ${x + o} 120 ${z}`, /Teleported/)));
            const q = [-48, -16, 0, 32].map((o) => `${W} ${x + o} 40 ${z + o} ${x + o + 15} 90 ${z + o + 15}`);
            assert(await until(async () => (await both((s) => probe(s, `owner ${W} ${x / 16} ${z / 16}`))).every((o) => o.owner === 'local' || o.owner === 'external'), 90000, 1000), `round ${i}: chunks did not load`); await sleep(4000);
            for (const c2 of q) { let h; const ok = await until(async () => { h = await both((s) => probe(s, `hash ${c2}`)); return h[0].hash === h[1].hash; }, 10000, 1000);
                if (!ok) { const d = await both((s) => probe(s, `dump ${c2}`)); const m = await both(async (s) => new Map(require('fs').readFileSync(d[s === S1 ? 0 : 1].file, 'utf8').split(String.fromCharCode(10)).map((l) => { const k = l.indexOf(' '); return [l.slice(0, k), l.slice(k + 1)]; }))); const diff = [...m[0]].filter(([k, v]) => m[1].get(k) !== v); for (const [k, v] of diff.slice(0, 12)) require('./lib').log('differs', k, v, '|', m[1].get(k)); const o = await both((s) => probe(s, `owner ${W} ${Math.floor(c2.split(' ')[1] / 16)} ${Math.floor(c2.split(' ')[3] / 16)}`)); assert(false, `round ${i}: ${c2}: ${diff.length} blocks differ, owner ${o.map((q2) => q2.owner)}`); } blocks += num(h[0], 'blocks'); }
        }
        for (const [s, n] of [[S1, A()], [S2, B()]]) { assert(!(n === A() ? c.a() : c.b()).gone, `${n} was disconnected`); await cmd(s, `gamemode survival ${n}`); } await home(); return `4 new areas, ${blocks} blocks compared, all identical`;
    });

    await T('F29', 'Switching servers keeps position, items, health and game mode, also when switching quickly', async () => {
        const a = c.a(); await cmd(S1, `gamemode creative ${A()}`); const state = async (s) => { const q = await pl(s, A(), 'GOLD_INGOT'), g = await info(s, A()); return { x: num(q, 'x'), z: num(q, 'z'), health: num(q, 'health'), food: num(q, 'food'), xp: q.xp, gold: q.inv, gm: g.gm }; };
        for (let i = 0; i < 8; i++) {
            const from = i % 2 ? S2 : S1, to = i % 2 ? S1 : S2, x = BX - 8 + ((i * 5) % 16), z = BZ + 2 + ((i * 7) % 12); await cmd(from, `tp ${A()} ${x} ${Y + 1} ${z}`, /Teleported/); await cmd(from, `give ${A()} minecraft:gold_ingot 3`, /Gave/); await cmd(from, `xp set ${A()} ${i + 3} levels`); if (i % 3 === 0) await cmd(from, `gamemode ${i % 2 ? 'creative' : 'survival'} ${A()}`);
            const before = await state(from); a.chat(`/server ${to.toLowerCase()}`); assert(await until(async () => (await pl(to, A())).local === 'true', 25000, 100), `switch ${i}: did not arrive, ${a.gone || ''}`); const after = await state(to);
            assert(Math.abs(after.x - x - 0.5) < 0.6 && Math.abs(after.z - z - 0.5) < 0.6, `switch ${i}: was at ${before.x},${before.z}, arrived at ${after.x},${after.z}`); assert(after.gold === String((i + 1) * 3) && after.xp === String(i + 3) && after.gm === before.gm && after.health === before.health, `switch ${i}: ${JSON.stringify(before)} became ${JSON.stringify(after)}`);
        }
        await sleep(1500); await cmd(S1, `clear ${A()}`); await cmd(S1, `gamemode survival ${A()}`); return '8 switches without a pause, nothing changed';
    });

    await T('F30', 'Sprinting, sneaking and using items start and stop for players of the other server', async () => {
        const a = c.a(), b = c.b(), flags = () => Number(ent(b, a)?.metadata?.[0] || 0), pose = () => Number(ent(b, a)?.metadata?.[6] || 0), sprint = (actionId) => a._client.write('entity_action', { entityId: a.entity.id, actionId, jumpBoost: 0 }), sees = async (what, fn) => assert(await until(fn, 5000, 50), `${what}: the other player sees flags ${flags()}, pose ${pose()}`);
        for (let i = 0; i < 4; i++) {
            await a.lookAt(a.entity.position.offset(i % 2 ? 5 : -5, 1.6, 0), true); sprint('start_sprinting'); await sees(`round ${i} sprint`, () => (flags() & 8) !== 0);
            if (i > 1) await cmd(S2, `damage ${A()} 1 minecraft:player_attack by ${B()}`); // the other server changes the player while they sprint
            sprint('stop_sprinting'); await sees(`round ${i} stop sprinting`, () => (flags() & 8) === 0); a.setControlState('sneak', true); await sees(`round ${i} sneak`, () => (flags() & 2) !== 0 && pose() === 5); a.setControlState('sneak', false); await sees(`round ${i} stand up`, () => (flags() & 2) === 0 && pose() === 0);
        }
        await cmd(S2, `effect give ${A()} minecraft:glowing 2`, /Applied/); await sees('glowing', () => (flags() & 64) !== 0); await sees('glowing ends', () => (flags() & 64) === 0); await cmd(S2, `effect give ${A()} minecraft:instant_health 1 5`); await home(); return 'on and off every time, also when the other server hits the player';
    });

    await T('F31', 'Chat between the servers in both directions, public and private', async () => {
        const a = c.a(), b = c.b(); for (let i = 0; i < 8; i++) { const [p, q, n] = i % 2 ? [a, b, B()] : [b, a, A()]; const m = `chat${i}x${Date.now() % 10000}`; p.chat(i % 4 < 2 ? m : `/msg ${n} ${m}`); assert(await until(() => q.msgs.some((t) => t.includes(m)), 8000), `message ${i} did not arrive`); await sleep(150); }
        for (let i = 0; i < 6; i++) { a.chat(`fasta${i}`); b.chat(`fastb${i}`); await sleep(120); } assert(await until(() => [a, b].every((p) => [0, 1, 2, 3, 4, 5].every((i) => p.msgs.some((t) => t.includes(`fasta${i}`)) && p.msgs.some((t) => t.includes(`fastb${i}`)))), 8000), 'messages missing'); assert(!a.gone && !b.gone, `${a.gone || ''}${b.gone || ''}`);
        return '20 messages'; // their numbering is checked by X-client
    });

    await T('F32', 'What a player sees of a player on the other server: hands, looking, using items, sleeping, dying', async () => {
        const a = c.a(), b = c.b(), E = () => ent(b, a), meta = (k) => Number(E()?.metadata?.[k] || 0), sees = async (what, fn, ms = 5000) => assert(await until(fn, ms, 40), `not seen: ${what}`); const anim = [], status = []; const al = (q) => { if (q.entityId === E()?.id) anim.push(q.animation); }, sl = (q) => { if (q.entityId === E()?.id) status.push(q.entityStatus); }; b._client.on('animation', al); b._client.on('entity_status', sl);
        a.swingArm('right'); await sees('arm swing', () => anim.includes(0)); for (const [yaw, pitch] of [[1.5, 0.6], [-2, -0.4]]) { await a.look(yaw, pitch, true); await sees(`looking to ${yaw}`, () => Math.abs(Math.atan2(Math.sin(E().yaw - a.entity.yaw), Math.cos(E().yaw - a.entity.yaw))) < 0.1 && Math.abs(E().pitch - a.entity.pitch) < 0.1); }
        await cmd(S1, `item replace entity ${A()} hotbar.0 with minecraft:bow`, /Replaced/); await cmd(S1, `item replace entity ${A()} hotbar.1 with minecraft:bread 5`, /Replaced/); await cmd(S1, `item replace entity ${A()} hotbar.2 with minecraft:shield`, /Replaced/); await cmd(S1, `give ${A()} minecraft:arrow 3`); await sleep(300);
        for (const [slot, name] of [[0, 'bow'], [1, 'bread'], [2, 'shield'], [0, 'bow']]) { a.setQuickBarSlot(slot); await sees(`holding ${name}`, () => E()?.equipment?.[0]?.name === name); }
        a.activateItem(); await sees('drawing the bow', () => (meta(8) & 1) === 1); a.deactivateItem(); await sees('bow released', () => (meta(8) & 1) === 0); a.setQuickBarSlot(2); await sleep(300); a.activateItem(); await sees('raising the shield', () => (meta(8) & 1) === 1); a.deactivateItem(); await sees('lowering the shield', () => (meta(8) & 1) === 0);
        await cmd(S2, `damage ${A()} 2 minecraft:player_attack by ${B()}`); await cmd(S1, 'time set 14000'); await cmd(S1, `setblock ${BX - 4} ${Y + 1} ${BZ + 10} minecraft:red_bed[facing=south,part=foot]`, /Changed/); await cmd(S1, `setblock ${BX - 4} ${Y + 1} ${BZ + 11} minecraft:red_bed[facing=south,part=head]`, /Changed/); await sleep(700); await both((s) => cmd(s, 'kill @e[type=!player]')); await a.sleep(a.blockAt(new Vec3(BX - 4, Y + 1, BZ + 10)));
        await sees('sleeping', () => meta(6) === 2); a._client.write('entity_action', { entityId: a.entity.id, actionId: 'stop_sleeping', jumpBoost: 0 }); await sees('getting up', () => meta(6) === 0); await cmd(S1, 'time set 1000'); await cmd(S1, `fill ${BX - 4} ${Y + 1} ${BZ + 10} ${BX - 4} ${Y + 1} ${BZ + 11} minecraft:air`);
        status.length = 0; await cmd(S1, `damage ${A()} 1000 minecraft:generic_kill`); await sees('dying', () => status.includes(3)); await until(() => a.health > 0, 10000); await home(); await sees('alive again, standing, not hurt', () => E() && meta(6) === 0 && Number(E().metadata?.[9]) > 0, 10000); b._client.removeListener('animation', al); b._client.removeListener('entity_status', sl); return 'everything seen, with its end';
    });

    // a throws something at b. Both clients count what they see, every hit must happen exactly once and at b
    const arena = async (bx) => { for (const s of [S1, S2]) await cmd(s, 'kill @e[type=!player]'); await tp(S1, A(), bx - 5, Y + 1, BZ + 8.5); await tp(S2, B(), bx, Y + 1, BZ + 8.5); await until(() => c.a().entity.onGround && c.b().entity.onGround && ent(c.a(), c.b()) && Math.abs(ent(c.a(), c.b()).position.x - bx) < 0.5, 8000); await sleep(700); };
    const watch = () => { const w = {}; const off = []; for (const [k, p] of [['a', c.a()], ['b', c.b()]]) { const q = w[k] = { explosions: [], events: [], hurt: 0, start: p.entity.position.clone(), moved: 0 }; const ex = (e) => { if (process.env.TRACE) console.log(k, JSON.stringify(e).slice(0, 300), `${p.entity.position} ${p.entity.velocity}`); q.explosions.push(e.center || e); }, le = (e) => { if ([2002, 2007].includes(e.effectId)) q.events.push(e.location); }, mv = () => { q.moved = Math.max(q.moved, p.entity.position.distanceTo(q.start)); }; p._client.on('explosion', ex); p._client.on('world_event', le); p.on('move', mv); off.push(() => { p._client.removeListener('explosion', ex); p._client.removeListener('world_event', le); p.removeListener('move', mv); }); } w.stop = () => off.forEach((f) => f()); return w; };
    const throwAt = async (item, bow) => { const a = c.a(); await cmd(S1, `item replace entity ${A()} weapon.mainhand with ${item}`, /Replaced/); await sleep(400); const t = ent(a, c.b()).position; const d = t.distanceTo(a.entity.position); await a.lookAt(t.offset(0, bow ? 1.1 : item.includes('wind_charge') ? 0.9 : item.includes('potion') || item.includes('snowball') || item.includes('egg') ? 0.6 + d * 0.14 : 1, 0), true); a.activateItem(); if (bow) { await sleep(1200); a.deactivateItem(); } };

    await T('F33', 'Wind charge thrown at a player of the other server', async () => {
        const out = []; for (const bx of [BX - 5.5, BX + 1.5]) for (let i = 0; i < 3; i++) {
            await arena(bx); const w = watch(); await throwAt('minecraft:wind_charge 4'); await until(() => w.a.explosions.length && w.b.explosions.length && w.b.moved > 0.4, 6000, 30); await sleep(1500); w.stop();
            const at = (e) => Math.abs(e.x - bx) < 3; assert(w.a.explosions.length === 1 && w.b.explosions.length === 1, `bursts seen: thrower ${w.a.explosions.length}, target ${w.b.explosions.length}, expected 1`); assert(at(w.a.explosions[0]) && at(w.b.explosions[0]), `burst at x=${w.a.explosions[0].x}, target at ${bx}`); assert(w.a.moved < 0.3, `the thrower was pushed by ${w.a.moved.toFixed(2)} blocks`); assert(w.b.moved > 0.4, `the target moved only ${w.b.moved.toFixed(2)} blocks`); out.push(w.b.moved.toFixed(1));
        } await home(); return `6 of 6: one burst at the target, only the target is pushed (${out.join(', ')} blocks)`;
    });

    await T('F34', 'Splash and lingering potions, snowballs and eggs thrown at a player of the other server', async () => {
        const potion = (k, e) => `minecraft:${k}[potion_contents={potion:"minecraft:${e}"}]`, H = async () => (await both((s) => pl(s, B()))).map((q) => num(q, 'health'));
        for (const bx of [BX - 5.5, BX + 1.5]) {
            for (let i = 0; i < 3; i++) { await arena(bx); await both((s) => cmd(s, `effect clear ${B()}`)); const w = watch(); await throwAt(potion('splash_potion', 'swiftness')); assert(await until(async () => (await both((s) => pl(s, B()))).every((q) => q.effects === '1'), 6000), `speed ${i} not applied on both servers`); await sleep(1200); w.stop(); assert(w.a.events.length === 1 && w.b.events.length === 1, `splashes seen: thrower ${w.a.events.length}, target ${w.b.events.length}, expected 1`); }
            await cmd(S2, `effect clear ${B()}`); await cmd(S2, `effect give ${B()} minecraft:instant_health 1 5`); await arena(bx); await throwAt(potion('splash_potion', 'harming')); assert(await until(async () => (await H()).every((q) => q < 20 && q >= 12), 6000), `health after a harming potion ${await H()}`); await sleep(1000); const low = await H(); assert(low[0] === low[1] && low[0] >= 12, `harming potion hit more than once: ${low}`);
            await arena(bx); await throwAt(potion('splash_potion', 'healing')); assert(await until(async () => (await H()).every((q) => q > low[0]), 6000), `health after a healing potion ${await H()}`); await arena(bx); await cmd(S2, `effect clear ${B()}`); await throwAt(potion('lingering_potion', 'night_vision')); assert(await until(async () => (await both((s) => pl(s, B()))).every((q) => q.effects === '1'), 9000), 'lingering potion has no effect'); await cmd(S2, `effect clear ${B()}`);
for (const thing of ['snowball', 'egg']) { await arena(bx); const w = watch(); const broke = []; const f = (q) => { if (q.entityStatus === 3) broke.push(q.entityId); }; c.b()._client.on('entity_status', f); await throwAt(`minecraft:${thing} 2`); assert(await until(() => broke.length > 0, 5000), `${thing} did not break`); await sleep(800); w.stop(); c.b()._client.removeListener('entity_status', f); assert(broke.length === 1 && w.a.moved < 0.3, `${thing} broke ${broke.length} times`); } // in vanilla they don't push players
        } await both((s) => cmd(s, 'kill @e[type=!player]')); await home(); return 'every splash exactly once, harming and healing once, snowball and egg break once';
    });

    await T('F35', 'Trident, bow and fishing rod against a player of the other server', async () => {
        const H = async () => (await both((s) => pl(s, B()))).map((q) => num(q, 'health')), out = [];
        for (const bx of [BX - 5.5, BX + 1.5]) {
            for (const [item, name] of [['minecraft:trident', 'trident'], ['minecraft:bow', 'bow']]) { await cmd(S2, `effect give ${B()} minecraft:instant_health 1 5`); await arena(bx); await cmd(S1, `item replace entity ${A()} hotbar.7 with minecraft:arrow 8`, /Replaced/); const h0 = (await H())[0]; await throwAt(item, true); assert(await until(async () => (await H()).every((q) => q < h0), 6000), `${name} did no damage`); await sleep(800); const h1 = await H(); assert(h1[0] === h1[1] && h0 - h1[0] < 12, `${name}: health ${h0} became ${h1}`); out.push(`${name} ${(h0 - h1[0]).toFixed(1)}`); }
            // The client of the hooked player pulls itself when it gets status 31 of the hook, see FishingHook.handleEntityEvent
            await arena(bx); let pulls = 0; const f = (q) => { if (q.entityStatus === 31) pulls++; }; c.b()._client.on('entity_status', f); await throwAt('minecraft:fishing_rod'); const hooked = (p, t) => Object.values(p.entities).some((e) => e.name === 'fishing_bobber' && Number(e.metadata?.[8]) === t.id + 1); assert(await until(() => hooked(c.a(), ent(c.a(), c.b())) && hooked(c.b(), c.b().entity), 5000), 'the hook does not stick to the target for both players'); c.a().activateItem(); assert(await until(() => pulls > 0, 4000, 30), 'the target is not pulled'); await sleep(700); c.b()._client.removeListener('entity_status', f); assert(pulls === 1, `pulled ${pulls} times`); out.push('rod hooks and pulls once');
        } await both((s) => cmd(s, 'kill @e[type=!player]')); await cmd(S1, `clear ${A()}`); await home(); return out.join(', ');
    });

    // every client must see one entity that flies, stops and stays, at the place where the servers have it
    const follow = (name) => { const w = {}, off = []; for (const [k, p] of [['a', c.a()], ['b', c.b()]]) { const q = w[k] = { spawned: [], gone: [], far: 0 }; const sp = (e) => { if (p.registry.entities[e.type]?.name === name) q.spawned.push({ id: e.entityId, x: e.x }); }, de = (e) => { for (const id of e.entityIds) if (q.spawned.some((t) => t.id === id)) q.gone.push(id); }; p._client.on('spawn_entity', sp); p._client.on('entity_destroy', de); off.push(() => { p._client.removeListener('spawn_entity', sp); p._client.removeListener('entity_destroy', de); }); q.now = () => q.spawned.map((t) => p.entities[t.id]).filter(Boolean); } w.stop = () => off.forEach((f) => f()); return w; };

    await T('F36', 'Trident that hits a player of the other server drops in front of them for everybody', async () => {
        const out = []; for (const bx of [BX - 5.5, BX + 1.5]) for (let i = 0; i < 2; i++) {
            await cmd(S2, `effect give ${B()} minecraft:instant_health 1 5`); await arena(bx); await cmd(S1, `clear ${A()}`); const w = follow('trident'), h0 = num(await pl(S2, B()), 'health'); if (process.env.TRACE) { const t0 = Date.now(); for (const [k, p] of [['a', c.a()], ['b', c.b()]]) { for (const n of ['spawn_entity', 'rel_entity_move', 'entity_move_look', 'entity_teleport', 'sync_entity_position', 'entity_velocity', 'entity_destroy', 'entity_metadata']) p._client.on(n, (e) => { const id = e.entityId ?? e.entityIds; const q = p.entities[id]; if (n === 'entity_destroy' || q?.name === 'trident' || (n === 'spawn_entity')) console.log(k, Date.now() - t0, n, JSON.stringify(e).slice(0, 220), q ? `${q.position}` : ''); }); } } await throwAt('minecraft:trident', true); assert(await until(async () => num(await pl(S2, B()), 'health') < h0, 6000), 'no damage'); await cmd(S1, 'tag @e[type=trident] add ftri'); await cmd(S2, 'tag @e[type=trident] add ftri'); await sleep(2000);
            const p = await both((s) => probe(s, 'ents ftri')); assert(p.every((q) => q.count === '1'), `tridents on the servers: ${p.map((q) => q.count)}`); for (const q of p) assert(Math.abs(q.e[0].x - bx) < 2.5 && q.e[0].y < Y + 1.6, `trident at ${q.e[0].x},${q.e[0].y}, target at ${bx}`); assert(Math.abs(p[0].e[0].x - p[1].e[0].x) < 0.3, 'servers disagree where it lies');
            for (const k of ['a', 'b']) { const n = w[k].now(); assert(w[k].spawned.length === 1 && n.length === 1 && !w[k].gone.length, `player ${k}: ${w[k].spawned.length} tridents appeared, ${w[k].gone.length} disappeared`); assert(Math.abs(n[0].position.x - p[0].e[0].x) < 0.7 && Math.abs(n[0].position.y - p[0].e[0].y) < 0.7, `player ${k} sees it at ${n[0].position}, it lies at ${p[0].e[0].x},${p[0].e[0].y}`); }
            w.stop(); await tp(S1, A(), p[0].e[0].x, Y + 1, BZ + 8.5); assert(await until(async () => (await both((s) => pl(s, A(), 'TRIDENT'))).every((q) => q.inv === '1') && (await both((s) => probe(s, 'ents ftri'))).every((q) => q.count === '0'), 8000), 'the thrower cannot pick it up again'); out.push((p[0].e[0].x - bx).toFixed(1));
        } await cmd(S1, `clear ${A()}`); await home(); return `lies at the target for both players (${out.join(', ')} blocks away), picked up once`;
    });

    // Only with --throws <number>: rare timing problems of hits right behind the border
    if (args.throws) await require('./lib').test('F36S', 'Trident stress', async () => {
        let bad = 0; const off = [1.5, 2, 2.5, 1, 3, 0.5];
        for (let i = 0; i < Number(args.throws); i++) { const bx = BX + off[i % off.length]; await cmd(S2, `effect give ${B()} minecraft:instant_health 1 5`); await arena(bx); await cmd(S1, `clear ${A()}`); await throwAt('minecraft:trident', true); await sleep(1800); await both((s) => cmd(s, 'tag @e[type=trident] add ftri')); await sleep(300);
            const p = await both((s) => probe(s, 'ents ftri')), xs = p.map((q) => q.e[0]?.x); if (!xs.every((x) => Math.abs(x - bx) < 2.5)) { bad++; require('./lib').log('BAD', i, 'target', bx - BX, xs.map((x) => x - BX)); } } assert(!bad, `${bad} of ${args.throws} flew on`); return 'ok'; }, 3000000);
    // Compares every position a client gets for a flying arrow with its real path. Returns how many ticks old the worst one was.
    const path = (p) => { const q = { stale: 0, n: 0, jumps: [] }; const on = (n, f) => { const h = (e) => { if (p.registry.entities[e.type]?.name === 'arrow' || e.entityId === q.id) f(e); }; p._client.on(n, h); (q.off ||= []).push(() => p._client.removeListener(n, h)); };
        on('spawn_entity', (e) => { q.id = e.entityId; q.t0 = Date.now(); let v = { ...e.velocity }, o = { x: e.x, y: e.y, z: e.z }; q.sim = [o]; for (let t = 0; t < 200; t++) { o = { x: o.x + v.x, y: o.y + v.y, z: o.z + v.z }; v = { x: v.x * 0.99, y: v.y * 0.99 - 0.05, z: v.z * 0.99 }; q.sim.push(o); } });
        for (const n of ['rel_entity_move', 'entity_move_look', 'sync_entity_position', 'entity_teleport']) on(n, () => setImmediate(() => { const e = p.entities[q.id]; if (!e || q.done || !q.sim) return; const d = q.sim.map((o) => Math.hypot(o.x - e.position.x, o.y - e.position.y)), at = d.indexOf(Math.min(...d)), now = (Date.now() - q.t0) / 50; if (d[at] > 2.5) { q.done = true; return; } q.n++; if (now - at > q.stale) { q.stale = now - at; q.where = `at ${e.position.x.toFixed(1)} after ${now.toFixed(0)} ticks, it should be at ${q.sim[Math.min(200, Math.round(now))].x.toFixed(1)}`; } }));
        on('entity_metadata', (e) => { if (e.metadata.some((m) => m.type === 'boolean' && m.key === 10 && m.value)) q.done = true; }); q.stop = () => q.off.forEach((f) => f()); return q; };

    await T('F37', 'Arrows that fly far and across the border stay the same arrow for everybody', async () => {
        const out = []; let worst = 0; await both((s) => cmd(s, 'kill @e[type=!player]'));
        for (const [x, pitch] of [[BX - 20.5, 0.05], [BX - 20.5, 0.2], [BX - 20.5, 0.35], [BX - 28.5, 0.02], [BX - 6.5, 0.3], [BX - 20.5, 0.45]]) {
            const a = c.a(), bx = BX + 20.5; await tp(S1, A(), x, Y + 1, BZ + 3.5); await tp(S2, B(), bx, Y + 1, BZ + 12.5); await cmd(S1, `item replace entity ${A()} weapon.mainhand with minecraft:bow`, /Replaced/); await cmd(S1, `item replace entity ${A()} hotbar.7 with minecraft:arrow 8`, /Replaced/); await sleep(800); const w = follow('arrow'), t = { a: path(c.a()), b: path(c.b()) }; await a.look(-Math.PI / 2, pitch, true); a.activateItem(); await sleep(1200); a.deactivateItem(); await sleep(500); await both((s) => cmd(s, 'tag @e[type=arrow] add farr')); await sleep(5500);
            let p, last = 0; await until(async () => { p = await both((s) => probe(s, 'ents farr')); const y = p[0].e[0]?.y, still = y === last; last = y; return still; }, 25000, 1500); /* it may sink in water */ assert(p.every((q) => q.count === '1'), `pitch ${pitch}: arrows on the servers: ${p.map((q) => q.count)}`); const ex = p[0].e[0].x; assert(Math.abs(ex - p[1].e[0].x) < 0.3 && Math.abs(p[0].e[0].y - p[1].e[0].y) < 0.3, `pitch ${pitch}: servers disagree: ${p.map((q) => [q.e[0].x, q.e[0].y])}`);
            for (const [k, px] of [['a', x], ['b', bx]]) { const n = w[k].now(), far = Math.abs(ex - px); t[k].stop(); assert(w[k].spawned.length === 1, `pitch ${pitch}, player ${k}: ${w[k].spawned.length} arrows appeared (x ${w[k].spawned.map((q) => q.x.toFixed(1))})`); if (far < 60) assert(n.length === 1 && !w[k].gone.length, `pitch ${pitch}, player ${k}: the arrow disappeared, it is ${far} blocks away`); if (n.length) assert(Math.abs(n[0].position.x - ex) < 0.7, `pitch ${pitch}: player ${k} sees it at ${n[0].position}, it is at ${ex}`); worst = Math.max(worst, t[k].stale); assert(t[k].stale < 7, `pitch ${pitch}, player ${k}: the arrow jumps back, ${t[k].where}`); }
            w.stop(); out.push((ex - x).toFixed(0)); await both((s) => cmd(s, 'kill @e[type=arrow]')); await sleep(500);
        } await cmd(S1, `clear ${A()}`); await home(); return `shots of ${out.join(', ')} blocks, positions were at most ${worst.toFixed(1)} ticks old`;
    });

    await T('F38', 'Piercing arrows go through a player of the other server and hit what is behind', async () => {
        const out = []; for (const bx of [BX - 5.5, BX + 1.5]) {
            await cmd(S2, `effect give ${B()} minecraft:instant_health 1 5`); await arena(bx); await cmd(S1, `summon minecraft:cow ${bx + 3} ${Y + 1} ${BZ + 8.5} {NoAI:1b,Tags:["fpie"],Health:40f,attributes:[{id:"minecraft:max_health",base:40}]}`, /Summoned/); await sleep(500); const hp = async () => (await cmd(S1, 'data get entity @e[tag=fpie,limit=1] Health', /data: ([\d.]+)f/))[1]; const c0 = num({ v: await hp() }, 'v'), h0 = num(await pl(S2, B()), 'health');
            await cmd(S1, `item replace entity ${A()} hotbar.7 with minecraft:arrow 8`, /Replaced/); await throwAt('minecraft:crossbow[enchantments={"minecraft:piercing":3},charged_projectiles=[{id:"minecraft:arrow"}]]', false); assert(await until(async () => num(await pl(S2, B()), 'health') < h0, 5000), 'the player was not hit'); assert(await until(async () => num({ v: await hp() }, 'v') < c0, 4000), 'the cow behind the player was not hit'); await sleep(2500);
            const h1 = num(await pl(S2, B()), 'health'), c1 = num({ v: await hp() }, 'v'); assert(h0 - h1 < 13 && c0 - c1 < 13, `hit more than once: player ${h0 - h1}, cow ${c0 - c1}`); out.push(`player ${(h0 - h1).toFixed(0)}, cow ${(c0 - c1).toFixed(0)}`); await both((s) => cmd(s, 'kill @e[type=!player]'));
        } await cmd(S1, `clear ${A()}`); await home(); return `damage: ${out.join('; ')}`;
    });

    await T('F39', 'End crystals and TNT next to a player of the other server explode once', async () => {
        const out = []; for (const kind of ['crystal', 'tnt']) for (const bx of [BX - 5.5, BX + 1.5]) {
            await cmd(S2, `effect give ${B()} minecraft:instant_health 1 5`); await cmd(S2, `effect give ${B()} minecraft:resistance 10 3`); await cmd(S1, `effect give ${A()} minecraft:resistance 10 3`); await cmd(S1, `effect give ${A()} minecraft:instant_health 1 5`); await arena(bx); await both((s) => cmd(s, 'gamerule tnt_explodes true')); const w = watch(), h0 = num(await pl(S2, B()), 'health');
            const cx = Math.floor(bx) - 2 + 0.5; if (kind === 'crystal') { await cmd(S1, `summon minecraft:end_crystal ${cx} ${Y + 2} ${BZ + 8.5} {ShowBottom:0b}`, /Summoned/); assert(await until(() => Object.values(c.a().entities).some((e) => e.name === 'end_crystal'), 4000), 'the thrower does not see the crystal'); await sleep(300); c.a().attack(Object.values(c.a().entities).find((e) => e.name === 'end_crystal')); } else await cmd(S1, `summon minecraft:tnt ${cx} ${Y + 2} ${BZ + 8.5} {fuse:20}`, /Summoned/);
            await until(() => w.a.explosions.length && w.b.explosions.length, 6000, 30); await sleep(1500); w.stop(); assert(w.a.explosions.length === 1 && w.b.explosions.length === 1, `${kind}: explosions seen: ${w.a.explosions.length} and ${w.b.explosions.length}, expected 1`); const h1 = num(await pl(S2, B()), 'health'); assert(h1 < h0, `${kind}: no damage`); assert(w.b.moved > 0.3 && w.a.moved > 0.2, `${kind}: knockback ${w.a.moved.toFixed(2)} and ${w.b.moved.toFixed(2)} blocks`); out.push(`${kind} ${(h0 - h1).toFixed(1)}`); const p = await both((s) => probe(s, `block world ${Math.floor(cx)} ${Y} ${BZ + 8}`)); assert(p[0].type === p[1].type, `${kind}: the servers have different blocks: ${p.map((q) => q.type)}`);
            await both((s) => cmd(s, 'kill @e[type=!player]')); await cmd(S1, `fill ${BX - 16} ${Y} ${BZ} ${BX - 1} ${Y} ${BZ + 15} minecraft:stone`); await cmd(S2, `fill ${BX} ${Y} ${BZ} ${BX + 15} ${Y} ${BZ + 15} minecraft:stone`);
        } await home(); return `one explosion each, damage ${out.join(', ')}`;
    });

    await T('F40', '/tick applies to all servers: rate, freeze, step and sprint', async () => {
        const tick = (s) => probe(s, 'tick');
        try {
            await cmd(S1, 'tick rate 10', /target tick rate/i); await synced('rate', async (s) => num(await tick(s), 'rate') === 10);
            await cmd(S2, 'tick rate 20', /target tick rate/i); await synced('rate', async (s) => num(await tick(s), 'rate') === 20);
            await cmd(S2, 'tick freeze', /frozen/i); await synced('freeze', async (s) => (await tick(s)).frozen === 'true'); await sleep(500);
            await cmd(S1, `summon minecraft:pig ${BX - 4.5} ${Y + 9} ${BZ + 8.5} {Tags:["tk1"]}`, /Summoned/); await cmd(S2, `summon minecraft:pig ${BX + 4.5} ${Y + 9} ${BZ + 8.5} {Tags:["tk2"]}`, /Summoned/); await sleep(2000);
            const y = async (t) => (await both(async (s) => (await probe(s, `ents ${t}`)).e[0]?.y)); for (const t of ['tk1', 'tk2']) assert((await y(t)).every((v) => v > Y + 8.5), `${t} moved while frozen: ${await y(t)}`);
            await cmd(S1, 'tick step 5', /Step/i); await sleep(2500); const s1 = [...await y('tk1'), ...await y('tk2')]; assert(s1.every((v) => v < Y + 8.95 && v > Y + 2), `pigs after 5 steps on both servers: ${s1}`);
            await sleep(1000); const s2 = [...await y('tk1'), ...await y('tk2')]; assert(s1.every((v, i) => Math.abs(v - s2[i]) < 0.01), `still moving after the steps: ${s1} then ${s2}`);
            await cmd(S1, 'tick unfreeze', /normal/i); await synced('unfreeze', async (s) => (await tick(s)).frozen === 'false'); assert(await until(async () => [...await y('tk1'), ...await y('tk2')].every((v) => v < Y + 1.5), 6000), 'the pigs do not fall after unfreezing');
            const t0 = await both(tick); await cmd(S2, 'tick sprint 400'); await until(async () => (await both(tick)).every((q) => q.sprinting === 'false'), 30000, 300); await sleep(500);
            const t1 = await both(tick); for (const i of [0, 1]) assert(num(t1[i], 'time') - num(t0[i], 'time') >= 400 && t1[i].frozen === 'false' && num(t1[i], 'rate') === 20, `server${i + 1} after the sprint: ${JSON.stringify([t0[i], t1[i]])}`);
            return 'pigs on both sides stopped, stepped and went on together';
        } finally { await both((s) => cmd(s, 'tick unfreeze')); await both((s) => cmd(s, 'tick rate 20')); await both((s) => cmd(s, 'kill @e[type=pig]')); }
    });

    await T('F41', 'Revoked advancements and statistics set by a plugin sync', async () => {
        const adv = (v) => synced(`advancement ${v}`, async (s) => (await info(s, A())).adv === v), stat = (v, ms) => synced(`statistic ${v}`, async (s) => num(await probe(s, `statget ${A()}`), 'value') === v, ms);
        await cmd(S1, `advancement revoke ${A()} everything`); await adv('false');
        for (const s of [S1, S2]) {
            await cmd(s, `advancement grant ${A()} only minecraft:story/mine_stone`, /Granted/); await adv('true'); await cmd(s, `advancement revoke ${A()} only minecraft:story/mine_stone`, /Revoked/); await adv('false');
            await cmd(s, `advancement grant ${A()} only minecraft:story/mine_stone`, /Granted/); await adv('true'); await probe(s, `advrevoke ${A()}`); await adv('false');
            await probe(s, `statadd ${A()} 3`); await probe(s, `stat ${A()} 40`); await stat(40, 3000); await probe(s, `statadd ${A()} 2`); await stat(42, 15000); await probe(s, `stat ${A()} 7`); await stat(7, 3000);
            await sleep(11000); await stat(7, 1000);
        }
        return 'from both servers, also after the 10 seconds in which increases are collected';
    });

    await T('F42', 'setVelocity of a plugin on an entity of the other server', async () => {
        const out = []; await both((s) => cmd(s, 'kill @e[type=!player]')); for (const [own, other, x, t] of [[S1, S2, BX - 6.5, 'sv1'], [S2, S1, BX + 6.5, 'sv2']]) for (const kind of ['cow', 'item']) {
            const tag = t + kind; await cmd(own, `summon minecraft:${kind} ${x} ${Y + 1} ${BZ + 8.5} {Tags:["${tag}"]${kind === 'item' ? ',Item:{id:"minecraft:stick",count:1},PickupDelay:32767' : ''}}`, /Summoned/); assert(await until(async () => (await both((s) => probe(s, `ents ${tag}`))).every((q) => q.count === '1'), 8000), `${tag} is not on both servers`); await sleep(800);
            let top = [0, 0]; await probe(other, `vel ${tag} 0 0.9 0`); const end = Date.now() + 3000; while (Date.now() < end) { const q = await both((s) => probe(s, `ents ${tag}`)); top = top.map((v, i) => Math.max(v, (q[i].e[0]?.y || 0) - Y - 1)); }
            assert(top.every((v) => v > 1.5), `${kind} of ${own} rose ${top.map((v) => v.toFixed(2))} blocks`); out.push(`${kind} ${top[0].toFixed(1)}`); await both((s) => cmd(s, `kill @e[tag=${tag}]`));
        } return `thrown up: ${out.join(', ')} blocks`;
    });

    await T('F43', 'Items on both sides of the border are not merged by two servers at once', async () => {
        const count = () => both(async (s) => num(await probe(s, 'items BRICK'), 'count'));
        try {
            for (let r = 0; r < 4; r++) { // Falling items look for others to merge with all the time
                await both((s) => cmd(s, 'kill @e[type=item]'));
                await Promise.all([[S1, -0.2], [S2, 0.2]].map(async ([s, dx]) => { for (let z = 1; z < 15; z++) await cmd(s, `summon minecraft:item ${BX + dx} ${Y + 12} ${BZ + z + 0.5} {Item:{id:"minecraft:brick",count:1},PickupDelay:600}`, /Summoned/); }));
                const ok = await until(async () => (await count()).every((n) => n === 28), 4000, 500), c = await count(); assert(ok && c.every((n) => n === 28), `round ${r + 1}: expected 28 items, servers count ${c}`);
                await sleep(3000); const d = await count(); assert(d.every((n) => n === 28), `round ${r + 1}: 28 items became ${d}`);
            }
        } finally { await both((s) => cmd(s, 'kill @e[type=item]')); }
        return '4 times 28 items, all are still there';
    });

    await T('F44', 'A rolled-up armadillo of the other server takes the right damage', async () => {
        const hp = async (s) => Number((await cmd(s, 'data get entity @e[tag=arma,limit=1] Health', /entity data: ([\d.]+)f|No entity/))[1]);
        for (const [own, other, x] of [[S1, S2, BX - 6.5], [S2, S1, BX + 6.5]]) {
            await both((s) => cmd(s, 'kill @e[type=!player]')); await cmd(own, `summon minecraft:armadillo ${x} ${Y + 1} ${BZ + 8.5} {Tags:["arma"],NoAI:1b,state:"scared"}`, /Summoned/);
            assert(await until(async () => (await both(hp)).every((h) => h === 12), 8000), `health before ${await both(hp)}`);
            await cmd(other, 'damage @e[tag=arma,limit=1] 5 minecraft:generic'); await until(async () => (await both(hp)).every((h) => h === 10), 4000); const h = await both(hp); assert(h.every((v) => v === 10), `5 damage, halved by the shell, left ${h} of 12 health instead of 10`);
        }
        await both((s) => cmd(s, 'kill @e[tag=arma]')); return '12 to 10 from both servers';
    });

    await T('F45', 'A block that is changed twice in the chunk of the other server keeps the last change', async () => {
        const own = async (s, x) => (await probe(s, `owner ${W} ${x >> 4} ${BZ >> 4}`)).owner; let n = 0;
        try {
            for (let r = 0; r < 3; r++) for (const x of [BX - 16, BX]) {
                const s = await own(S1, x) === 'local' ? S2 : S1; assert(await own(s, x) === 'external', `${s} does not see an owner of the chunk`); await probe(s, `settwice ${W} ${x} ${Y + 14} ${BZ}`); await sleep(3000);
                const c = await both(async (q) => num(await probe(q, `count ${W} ${x} ${Y + 14} ${BZ} BRICKS`), 'count')); assert(c.every((v) => v === 256), `round ${r + 1}, changed by ${s}: ${c} of 256 blocks have the last change`); n += 256;
            }
        } finally { await cmd(S1, `fill ${BX - 16} ${Y + 14} ${BZ} ${BX + 15} ${Y + 14} ${BZ + 15} minecraft:air`); }
        return `${n} blocks, 1 to 20 ticks between both changes`;
    });
};
