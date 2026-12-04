// A voice chat client for the test bots: speaks the protocol of the Simple Voice Chat mod 2.6 (compatibility version 20),
// encodes a tone with Opus and decodes what it hears, so the tests check the sound itself.
'use strict';
const dgram = require('dgram');
const crypto = require('crypto');
const OpusScript = require('opusscript');
const { sleep } = require('./lib');
const RATE = 48000, FRAME = 960;

const uuidBuf = (u) => Buffer.from(u.replace(/-/g, ''), 'hex');
const uuidStr = (b) => b.toString('hex').replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, '$1-$2-$3-$4-$5');
const varint = (n) => { const o = []; do { let b = n & 127; n >>>= 7; if (n) b |= 128; o.push(b); } while (n); return Buffer.from(o); };
const utf = (s) => Buffer.concat([varint(Buffer.byteLength(s)), Buffer.from(s)]);
class Reader {
    constructor(b) { this.b = b; this.o = 0; }
    take(n) { const r = this.b.subarray(this.o, this.o + n); this.o += n; return r; }
    byte() { return this.b[this.o++]; } bool() { return this.byte() !== 0; }
    varint() { let n = 0, s = 0, b; do { b = this.byte(); n |= (b & 127) << s; s += 7; } while (b & 128); return n; }
    int() { return this.take(4).readInt32BE(0); } short() { return this.take(2).readInt16BE(0); } long() { return Number(this.take(8).readBigInt64BE(0)); }
    float() { return this.take(4).readFloatBE(0); } double() { return this.take(8).readDoubleBE(0); }
    uuid() { return uuidStr(this.take(16)); } bytes() { return Buffer.from(this.take(this.varint())); } utf() { return this.bytes().toString(); }
    state() { const s = { disabled: this.bool(), disconnected: this.bool(), uuid: this.uuid(), name: this.utf() }; s.group = this.bool() ? this.uuid() : null; return s; }
}

class VoiceClient {
    constructor(bot) {
        this.bot = bot; this.c = bot._client; this.states = new Map(); this.groups = new Map(); this.heard = []; this.joined = undefined; this.seq = 0;
        this.socket = dgram.createSocket('udp4'); this.socket.on('message', (m) => this.onUdp(m)); this.socket.on('error', () => {});
        this.c.on('custom_payload', (p) => { if (p.channel.startsWith('voicechat:')) this.onPlugin(p.channel.slice(10), new Reader(Buffer.from(p.data))); });
        this.c.on('start_configuration', () => { this.connected = false; this.secret = null; this.states.clear(); this.groups.clear(); this.seq = 0; });
    }
    send(channel, ...parts) { this.c.write('custom_payload', { channel: `voicechat:${channel}`, data: Buffer.concat(parts) }); }
    onPlugin(ch, r) {
        if (ch === 'secret') {
            this.secret = Buffer.from(r.take(16)); this.port = r.int(); this.uuid = r.uuid(); r.byte(); r.int(); this.distance = r.double(); this.keepAlive = r.int(); r.bool(); this.voiceHost = r.utf();
        } else if (ch === 'state') { const s = r.state(); this.states.set(s.uuid, s); (this.stateLog ||= []).push(s); } else if (ch === 'states') { this.states.clear(); for (let n = r.int(); n > 0; n--) { const s = r.state(); this.states.set(s.uuid, s); } } else if (ch === 'remove_state') this.states.delete(r.uuid());
        else if (ch === 'add_group') { const g = { id: r.uuid(), name: r.utf(), password: r.bool(), persistent: r.bool(), hidden: r.bool(), type: r.short() }; this.groups.set(g.id, g); } else if (ch === 'remove_group') this.groups.delete(r.uuid());
        else if (ch === 'joined_group') { const id = r.bool() ? r.uuid() : null; this.joined = { id, wrongPassword: r.bool() }; }
    }
    udp(type, ...parts) {
        if (!this.secret) return;
        const iv = crypto.randomBytes(12), c = crypto.createCipheriv('aes-128-gcm', this.secret, iv);
        const payload = Buffer.concat([iv, c.update(Buffer.concat([Buffer.from([type]), ...parts])), c.final(), c.getAuthTag()]);
        this.socket.send(Buffer.concat([Buffer.from([255]), uuidBuf(this.uuid), varint(payload.length), payload]), this.target().port, this.target().host);
    }
    target() { const [h, p] = (this.voiceHost || '').split(':'); return { host: h || '127.0.0.1', port: Number(p || this.port) }; }
    onUdp(m) {
        if (!this.secret || m[0] !== 255) return;
        let r = new Reader(m.subarray(1)); const p = r.bytes();
        try { const d = crypto.createDecipheriv('aes-128-gcm', this.secret, p.subarray(0, 12)); d.setAuthTag(p.subarray(-16)); r = new Reader(Buffer.concat([d.update(p.subarray(12, -16)), d.final()])); } catch { return; }
        const type = r.byte();
        if (type === 6) this.authenticated = true; else if (type === 10) this.connected = true; else if (type === 8) this.udp(8); else if (type === 7) this.udp(7, r.b.subarray(1));
        else if (type >= 2 && type <= 4) {
            const h = { at: Date.now(), type: { 2: 'entity', 3: 'static', 4: 'location' }[type], channel: r.uuid(), sender: r.uuid() };
            if (type === 4) h.pos = [r.double(), r.double(), r.double()];
            h.data = r.bytes(); h.seq = r.long(); if (type !== 3) h.distance = r.float(); const f = r.byte(); h.whisper = (f & 1) !== 0; if (f & 2) h.category = r.utf();
            this.heard.push(h);
        }
    }
    async connect(ms = 15000) {
        this.connected = this.authenticated = false; this.secret = null; this.send('request_secret', Buffer.from([0, 0, 0, 20]));
        for (const end = Date.now() + ms; Date.now() < end;) {
            await sleep(100);
            if (this.secret && !this.authenticated) this.udp(5, uuidBuf(this.uuid), this.secret); else if (this.authenticated && !this.connected) this.udp(9);
            if (this.connected) { this.setDisabled(false); return this; }
        }
        throw new Error(`${this.bot.username} could not connect to the voice chat (secret ${!!this.secret}, authenticated ${this.authenticated})`);
    }
    setDisabled(d) { this.send('update_state', Buffer.from([d ? 1 : 0])); }
    createGroup(name, password, type = 0) { this.joined = undefined; this.send('create_group', utf(name), Buffer.from([password ? 1 : 0]), password ? utf(password) : Buffer.alloc(0), Buffer.from([0, type])); }
    joinGroup(id, password) { this.joined = undefined; this.send('set_group', uuidBuf(id), Buffer.from([password ? 1 : 0]), password ? utf(password) : Buffer.alloc(0)); }
    leaveGroup() { this.joined = undefined; this.send('leave_group'); }
    // Speaks a tone in real time, 50 packets per second, and returns the packets that were sent
    async speak({ hz = 440, ms = 1000, whisper = false } = {}) {
        const enc = new OpusScript(RATE, 1, OpusScript.Application.VOIP), sent = [], start = Date.now();
        for (let i = 0; i < ms / 20; i++) {
            const pcm = Buffer.alloc(FRAME * 2); for (let s = 0; s < FRAME; s++) pcm.writeInt16LE(Math.round(12000 * Math.sin(2 * Math.PI * hz * (i * FRAME + s) / RATE)), s * 2);
            const data = Buffer.from(enc.encode(pcm, FRAME)); const seq = Buffer.alloc(8); seq.writeBigInt64BE(BigInt(this.seq));
            sent.push({ at: Date.now(), seq: this.seq, data }); this.udp(1, varint(data.length), data, seq, Buffer.from([whisper ? 1 : 0])); this.seq++;
            const wait = start + (i + 1) * 20 - Date.now(); if (wait > 0) await sleep(wait);
        }
        enc.delete(); return sent;
    }
    close() { this.socket.close(); }
}

// Frequency of what a player heard, decoded with Opus
function toneOf(packets) {
    const dec = new OpusScript(RATE, 1), pcm = []; for (const p of packets) { const b = Buffer.from(dec.decode(p.data)); for (let i = 0; i < b.length; i += 2) pcm.push(b.readInt16LE(i)); }
    dec.delete(); const s = pcm.slice(FRAME * 5); let crossings = 0, sum = 0; for (let i = 1; i < s.length; i++) { if (s[i - 1] < 0 && s[i] >= 0) crossings++; sum += s[i] * s[i]; }
    return { hz: crossings * RATE / s.length, rms: Math.sqrt(sum / s.length) };
}
module.exports = { VoiceClient, toneOf };
