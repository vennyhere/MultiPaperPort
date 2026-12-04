// Resource packs with the real client: node packs-real.js <name>. Prints what the client did after every step.
'use strict';
const fs = require('fs'); const { sleep, probe } = require('./lib'); const { packServer } = require('./packs-lib');
const name = process.argv[2], out = `../../Source/work/client/${name}/out.log`;
(async () => {
    const s = await packServer(35398); let pos = fs.statSync(out).size, dl = 0;
    const step = async (title, fn, wait = 5000) => {
        try { await fn(); } catch (e) { console.log('  ERROR', e.message); } await sleep(wait); const t = fs.readFileSync(out, 'utf8').slice(pos); pos += Buffer.byteLength(t);
        console.log(`== ${title}\n  downloads ${s.downloads.slice(dl)}`); dl = s.downloads.length;
        for (const l of t.split('\n')) if (/Reloading|pack|Disconnect|joined|rror/i.test(l) && !/key pair/.test(l)) console.log('  client', l.trim().slice(0, 220));
        for (const x of ['Server1', 'Server2']) { const r = await probe(x, `packs ${name}`).catch((e) => e.message); console.log(`  ${x} status=${r.status} has=${r.has} events=${r.events}`); }
    };
    const pk = (srv, what, id, n, req) => probe(srv, `pack ${name} ${what}${id ? ` ${id} ${s.url(n)} ${s.sha(n)} ${!!req}` : ''}`);
    const local = async () => (await probe('Server1', `player ${name}`)).local === 'true' ? ['Server1', 'Server2'] : ['Server2', 'Server1'];
    const go = async () => { const [h, o] = await local(); await probe(h, `connect ${name} ${o.toLowerCase()}`); };
    if (process.argv[3] === 'join') { await step('joined', async () => {}, 25000); }
    let [h, o] = await local(); console.log('home', h);
    if (process.argv[3] !== 'join') {
    await step('set a on the home server', () => pk(h, 'set', 1, 'a'));
    await step('set b on the home server', () => pk(h, 'set', 2, 'b'));
    await step('set a from the other server', () => pk(o, 'set', 1, 'a'));
    await step('request b with callback on home', () => pk(h, 'request', 2, 'b'));
    await step('request c with callback from the other server', () => pk(o, 'request', 3, 'c'));
    }
    await step('switch', go, 12000);
    await step('switch back', go, 12000);
    await step('add d', () => pk(h, 'add', 4, 'd'));
    await step('remove 4', () => probe(h, `pack ${name} remove 4 x`));
    await step('broken', () => pk(h, 'add', 5, 'broken'));
    await step('missing', () => pk(h, 'add', 6, 'nothing'));
    await step('clear', () => probe(h, `pack ${name} clear`));
    process.exit();
})();
