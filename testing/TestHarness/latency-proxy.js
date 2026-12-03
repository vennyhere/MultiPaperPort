// TCP proxy that adds latency, jitter and forced disconnects, used by the tests to simulate NA/EU networks.
//
// usage: node latency-proxy.js <controlPort> <listenHost>:<listenPort>:<targetHost>:<targetPort>[:<localAddress>] [...]
//   localAddress is the optional source address used towards the target
// control (HTTP on 127.0.0.1:<controlPort>):
//   GET /set?latency=100&jitter=20   one-way delay in each direction in ms, jitter is +- uniformly random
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
const settings = { latency: 0, jitter: 0 };
const blocked = new Set();
const sockets = new Map(); // socket -> listen port
const stats = { accepted: 0, refused: 0, dropped: 0, bytes: {} };

function delay() {
    return Math.max(0, settings.latency + (Math.random() * 2 - 1) * settings.jitter);
}

function pipeDelayed(src, dst, port) {
    const queue = [];
    let lastRelease = 0;
    let timer = null;
    function drain() {
        timer = null;
        while (queue.length > 0 && queue[0].release <= Date.now()) {
            const item = queue.shift();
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
        lastRelease = Math.max(Date.now() + delay(), lastRelease);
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
        pipeDelayed(client, upstream, key);
        pipeDelayed(upstream, client, key);
    }).listen(Number(listenPort), listenHost, () => console.log(`proxy ${key} -> ${host}:${port}`));
}

http.createServer((req, res) => {
    const url = new URL(req.url, 'http://localhost');
    const q = url.searchParams;
    const ports = q.has('port') ? q.get('port').split(',') : routeArgs.map((r) => r.split(':')[1]);
    if (url.pathname === '/set') {
        if (q.has('latency')) settings.latency = Number(q.get('latency'));
        if (q.has('jitter')) settings.jitter = Number(q.get('jitter'));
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
