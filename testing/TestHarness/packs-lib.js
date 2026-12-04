// A web server with valid resource packs that remembers who downloaded what
'use strict';
const http = require('http'), zlib = require('zlib'), crypto = require('crypto');
function zip(files) { // without compression
    const parts = [], dir = []; let offset = 0;
    for (const [name, text] of Object.entries(files)) {
        const n = Buffer.from(name), d = Buffer.from(text), h = Buffer.alloc(26); h.writeUInt16LE(20, 0); h.writeUInt32LE(zlib.crc32(d), 10); h.writeUInt32LE(d.length, 14); h.writeUInt32LE(d.length, 18); h.writeUInt16LE(n.length, 22);
        parts.push(Buffer.from('PK\x03\x04', 'latin1'), h, n, d); const c = Buffer.alloc(14); c.writeUInt32LE(offset, 10); dir.push(Buffer.from('PK\x01\x02\x14\x00', 'latin1'), h, c.subarray(4 - 4, 14), n); offset += 30 + n.length + d.length;
    }
    const cd = Buffer.concat(dir), end = Buffer.alloc(22); end.write('PK\x05\x06', 0, 'latin1'); end.writeUInt16LE(Object.keys(files).length, 8); end.writeUInt16LE(Object.keys(files).length, 10); end.writeUInt32LE(cd.length, 12); end.writeUInt32LE(offset, 16);
    return Buffer.concat([...parts, cd, end]);
}
const pack = (text) => zip({ 'pack.mcmeta': JSON.stringify({ pack: { description: text, min_format: 75, max_format: 75, pack_format: 75 } }), 'assets/minecraft/lang/en_us.json': JSON.stringify({ 'block.minecraft.stone': text }) });
async function packServer(port) {
    const packs = {}, downloads = []; for (const n of 'abcd') packs[n] = pack(`Pack ${n}`); packs.broken = Buffer.from('not a zip');
    const server = http.createServer((q, r) => { const n = q.url.slice(1, -4); downloads.push(`${q.headers['x-minecraft-username'] || '?'}:${n}`); if (!packs[n]) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': 'application/zip', 'content-length': packs[n].length }); r.end(packs[n]); });
    await new Promise((ok) => server.listen(port, '127.0.0.1', ok));
    const url = (n) => `http://127.0.0.1:${port}/${n}.zip`, sha = (n) => crypto.createHash('sha1').update(packs[n] || '').digest('hex'); return { url, sha, downloads, packs, close: () => server.close() };
}
module.exports = { packServer };
