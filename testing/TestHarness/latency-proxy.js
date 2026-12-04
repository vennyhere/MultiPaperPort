// TCP proxy that adds latency, jitter and forced disconnects, used by the tests to simulate NA/EU networks.
//
// usage: node latency-proxy.js <controlPort> <listenHost>:<listenPort>:<targetHost>:<targetPort>[:<localAddress>] [...]
//   localAddress is the optional source address used towards the target
// control (HTTP on 127.0.0.1:<controlPort>):
//   GET /set?latency=100&jitter=20   one-way delay in each direction in ms, jitter is +- uniformly random
//       back=150    other delay from the server to the one who connected (empty: the same)
//       loss=1      percent of the 1460 byte segments that are lost. TCP sends them again, so everything behind them waits too
//       rate=1000   bandwidth per direction in KB/s, shared by all connections (0: no limit)
//   GET /stall?ms=3000       nothing gets through for this long, the connections stay open
//   GET /drop[?port=35354,35355]     closes the open connections (of these listen ports)
//   GET /block?on=1[&port=...]       refuse new connections (on=0 to accept again)
//   GET /stats                       settings, connection counts and bytes per listen port
// Data order is preserved: chunks go through one FIFO queue per direction, like a real TCP stream.
'use strict';
const net = require('net');
const http = require('http');

const [controlPort, ...routeArgs] = process.argv.slice(2);
if (!controlPort || routeArgs.length === 0) {
    console.error('usage: node latency-proxy.js <controlPort> <listenHost>:<listenPort>:<host>:<port>[:<localAddress>] [...]');
    process.exit(2);
}
const settings = { latency: 0, jitter: 0, back: null, loss: 0, rate: 0 };
const blocked = new Set();
const sockets = new Map(); // socket -> listen port
const stats = { accepted: 0, refused: 0, dropped: 0, bytes: {} };

const lineFree = [0, 0]; // when the line has sent everything, per direction
let stalledUntil = 0;

// direction 0: towards the server, 1: back
function arrival(direction, bytes) {
    const oneWay = direction === 1 && settings.back !== null ? settings.back : settings.latency;
    const rtt = settings.latency + (settings.back ?? settings.latency);
    let at = Math.max(Date.now(), stalledUntil);
    if (settings.rate > 0) at = lineFree[direction] = Math.max(at, lineFree[direction]) + bytes / settings.rate;
    at += Math.max(0, oneWay + (Math.random() * 2 - 1) * settings.jitter);
    // Noticed after a round trip with enough data behind it, otherwise after a timeout of at least 200 ms
    for (let left = bytes; left > 0; left -= 1460) if (Math.random() * 100 < settings.loss) return at + (bytes > 4380 ? rtt : Math.max(200, rtt * 1.5));
    return at;
}

function pipeDelayed(src, dst, port, direction) {
    const queue = [];
    let lastRelease = 0;
    let timer = null;
    let queued = 0;
    function drain() {
        timer = null;
        while (queue.length > 0 && queue[0].release <= Date.now()) {
            const item = queue.shift();
            queued -= item.chunk?.length ?? 0;
            if (queued < 1e6 && src.isPaused()) src.resume();
            if (dst.destroyed) continue;
            if (item.chunk === null) dst.end(); else dst.write(item.chunk);
        }
        if (queue.length > 0) timer = setTimeout(drain, Math.max(1, queue[0].release - Date.now()));
    }
    function push(chunk, release) {
        queue.push({ chunk, release });
        if (timer === null) drain();
    }
    src.on('data', (chunk) => {
        stats.bytes[port] = (stats.bytes[port] || 0) + chunk.length;
        lastRelease = Math.max(arrival(direction, chunk.length), lastRelease);
        queued += chunk.length;
        if (queued > 4e6) src.pause(); // like a full TCP window, the sender has to wait
        push(chunk, lastRelease);
    });
    src.on('end', () => push(null, Math.max(Date.now(), lastRelease)));
}

for (const route of routeArgs) {
    const [listenHost, listenPort, host, port, localAddress] = route.split(':');
    const key = `${listenHost}:${listenPort}`;
    net.createServer((client) => {
        if (blocked.has(listenPort)) {
            stats.refused++;
            client.destroy();
            return;
        }
        stats.accepted++;
        const upstream = net.connect({ host, port: Number(port), localAddress });
        for (const s of [client, upstream]) {
            s.setNoDelay(true);
            sockets.set(s, listenPort);
        }
        const cleanup = () => {
            for (const s of [client, upstream]) { sockets.delete(s); s.destroy(); }
        };
        for (const s of [client, upstream]) { s.on('error', cleanup); s.on('close', cleanup); }
        pipeDelayed(client, upstream, key, 0);
        pipeDelayed(upstream, client, key, 1);
    }).listen(Number(listenPort), listenHost, () => console.log(`proxy ${key} -> ${host}:${port}`));
}

http.createServer((req, res) => {
    const url = new URL(req.url, 'http://localhost');
    const q = url.searchParams;
    const ports = q.has('port') ? q.get('port').split(',') : routeArgs.map((r) => r.split(':')[1]);
    if (url.pathname === '/set') {
        for (const key of Object.keys(settings)) if (q.has(key)) settings[key] = key === 'back' && q.get(key) === '' ? null : Number(q.get(key));
    } else if (url.pathname === '/stall') {
        stalledUntil = Date.now() + Number(q.get('ms'));
    } else if (url.pathname === '/drop') {
        for (const [s, p] of [...sockets]) if (ports.includes(p)) { stats.dropped++; s.destroy(); }
    } else if (url.pathname === '/block') {
        for (const p of ports) { if (q.get('on') === '1') blocked.add(p); else blocked.delete(p); }
    } else if (url.pathname !== '/stats') {
        res.writeHead(404);
        res.end();
        return;
    }
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ settings, blocked: [...blocked], open: sockets.size, stats }));
}).listen(Number(controlPort), '127.0.0.1', () => console.log(`control on 127.0.0.1:${controlPort}`));
