// jsmu.app Study Rooms server.
// SHub (one instance): room directory, presence, follows, blocks, invites, reports, focus statistics, leaderboards, room challenges.
// SRoom (one per room code): participants, shared Pomodoro timer (server clock), check-ins, goals, chat, moderation.
import { DurableObject } from 'cloudflare:workers';

const now = () => Date.now();
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const H = 3600e3, D = 86400e3;
let MIN = 60e3; // STUDY_MIN_MS shortens minutes for local tests only
const setScale = env => { if (env && env.STUDY_MIN_MS) MIN = +env.STUDY_MIN_MS; };
const ADMINS = ['abdulbethere@gmail.com'];
const SMODS = ['F', 'L', 'H', 'R', 'C', 'G'];
const PRESETS = { '25': [25, 5], '50': [50, 10], '90': [90, 15] };
const DURS = [0, 60, 120, 180, 240, 360, 600];
const REACTS = ['👍', '🔥', '💯', '❤️', '😂', '🙏'];
const CODE_CH = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const newCode = () => Array.from(crypto.getRandomValues(new Uint8Array(6)), b => CODE_CH[b % CODE_CH.length]).join('');
const rid = () => Array.from(crypto.getRandomValues(new Uint8Array(9)), b => CODE_CH[b % CODE_CH.length]).join('');
// Days run on Pakistan time (UTC+5), the students' local day.
const dayKey = (t = now()) => new Date(t + 5 * H).toISOString().slice(0, 10);
const dayStart = (t = now()) => { const d = new Date(t + 5 * H); d.setUTCHours(0, 0, 0, 0); return d.getTime() - 5 * H; };
const weekStart = (t = now()) => { const s = dayStart(t), wd = (new Date(s + 5 * H).getUTCDay() + 6) % 7; return s - wd * D; };
const clean = (s, n) => String(s == null ? '' : s).replace(/[<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, n);
async function sha(s) { const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)); return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join(''); }

export function cleanStudySettings(s = {}) {
  const pre = PRESETS[s.preset] ? s.preset : 'custom';
  let f = +s.f, b = +s.b;
  if (pre !== 'custom') [f, b] = PRESETS[pre];
  f = clamp(Math.round(f) || 25, 5, 180); b = clamp(Math.round(b) || 5, 1, 60);
  return {
    name: clean(s.name, 40) || 'Study room',
    mod: SMODS.includes(s.mod) ? s.mod : 'G',
    priv: !!s.priv,
    max: clamp(Math.round(+s.max) || 8, 2, 20),
    dur: DURS.includes(+s.dur) ? +s.dur : 120,
    preset: pre, f, b,
    desc: clean(s.desc, 200),
  };
}

// ======================= SHUB =======================
export class SHub extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); setScale(env); this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS sp(uid TEXT PRIMARY KEY,name TEXT,av TEXT,col TEXT,share INT DEFAULT 1,seen INT);
      CREATE TABLE IF NOT EXISTS sday(uid TEXT,d TEXT,mod TEXT,ms INT DEFAULT 0,pomos INT DEFAULT 0,gms INT DEFAULT 0,PRIMARY KEY(uid,d,mod));
      CREATE TABLE IF NOT EXISTS ssess(uid TEXT,ts INT,ms INT,mod TEXT,room TEXT,rname TEXT);
      CREATE INDEX IF NOT EXISTS ssess_u ON ssess(uid,ts);
      CREATE TABLE IF NOT EXISTS sblk(uid TEXT,ts INT,ms INT);
      CREATE INDEX IF NOT EXISTS sblk_t ON sblk(ts);
      CREATE TABLE IF NOT EXISTS sflush(id TEXT PRIMARY KEY,ts INT);
      CREATE TABLE IF NOT EXISTS sgoal(uid TEXT,gid TEXT,ts INT,PRIMARY KEY(uid,gid));
      CREATE TABLE IF NOT EXISTS follows(a TEXT,b TEXT,ts INT,PRIMARY KEY(a,b));
      CREATE TABLE IF NOT EXISTS blocks(a TEXT,b TEXT,ts INT,PRIMARY KEY(a,b));
      CREATE TABLE IF NOT EXISTS sreports(id TEXT PRIMARY KEY,frm TEXT,fname TEXT,target TEXT,tname TEXT,code TEXT,msg TEXT,reason TEXT,ts INT,status TEXT);
      CREATE TABLE IF NOT EXISTS sinv(id TEXT PRIMARY KEY,frm TEXT,fname TEXT,fav TEXT,fcol TEXT,too TEXT,code TEXT,rname TEXT,mod TEXT,ts INT,status TEXT);
      CREATE TABLE IF NOT EXISTS sroom(code TEXT PRIMARY KEY,info TEXT,host TEXT,priv INT,n INT,upd INT,created INT);
      CREATE TABLE IF NOT EXISTS rfh(code TEXT,h INT,ms INT,name TEXT,PRIMARY KEY(code,h));
      CREATE TABLE IF NOT EXISTS chal(id TEXT PRIMARY KEY,a TEXT,an TEXT,b TEXT,bn TEXT,start INT,ends INT,status TEXT,ts INT);
      CREATE TABLE IF NOT EXISTS recent(uid TEXT,code TEXT,name TEXT,mod TEXT,ts INT,PRIMARY KEY(uid,code));`);
  }
  async fetch(req) {
    const me = { uid: req.headers.get('X-Uid'), name: decodeURIComponent(req.headers.get('X-Name') || 'Student'), av: decodeURIComponent(req.headers.get('X-Av') || ''), col: req.headers.get('X-Col') || '', email: (req.headers.get('X-Email') || '').toLowerCase() };
    const p = new WebSocketPair(); const proto = (req.headers.get('Sec-WebSocket-Protocol') || '').split(',')[0].trim();
    this.ctx.acceptWebSocket(p[1], [me.uid]); p[1].serializeAttachment(me);
    this.sql.exec(`INSERT INTO sp(uid,name,av,col,seen) VALUES(?,?,?,?,?) ON CONFLICT(uid) DO UPDATE SET name=excluded.name,av=excluded.av,col=excluded.col,seen=excluded.seen`, me.uid, me.name, me.av, me.col, now());
    return new Response(null, { status: 101, webSocket: p[0], headers: proto === 'jsmu.v1' ? { 'Sec-WebSocket-Protocol': 'jsmu.v1' } : {} });
  }
  send(uid, msg) { const s = JSON.stringify(msg); for (const w of this.ctx.getWebSockets(uid)) { try { w.send(s); } catch (e) { } } }
  online() { const u = new Set(); for (const w of this.ctx.getWebSockets()) { const a = w.deserializeAttachment(); if (a) u.add(a.uid); } return u; }
  sp(uid) { return this.sql.exec('SELECT * FROM sp WHERE uid=?', uid).toArray()[0] || null; }
  blockedBy(uid) { return new Set(this.sql.exec('SELECT a FROM blocks WHERE b=?', uid).toArray().map(r => r.a)); }
  myBlocks(uid) { return this.sql.exec('SELECT b FROM blocks WHERE a=?', uid).toArray().map(r => r.b); }
  rooms() {
    // rooms that have not reported for 3 minutes are gone (expired or crashed)
    this.sql.exec('DELETE FROM sroom WHERE upd<?', now() - 3 * MIN);
    return this.sql.exec('SELECT * FROM sroom').toArray().map(r => ({ ...JSON.parse(r.info), code: r.code }));
  }
  async webSocketMessage(ws, raw) {
    const me = ws.deserializeAttachment(); if (!me) return;
    if (typeof raw !== 'string' || raw.length > 4000) return;
    let m; try { m = JSON.parse(raw); } catch (e) { return; }
    const reply = d => { try { ws.send(JSON.stringify({ rid: m.rid, ...d })); } catch (e) { } };
    const err = msg => reply({ t: 'error', msg });
    try {
      switch (m.t) {
        case 'hello': {
          const p = this.sp(me.uid);
          reply({ t: 'hello', share: p ? !!p.share : true, follows: this.sql.exec('SELECT b FROM follows WHERE a=?', me.uid).toArray().map(r => r.b), blocks: this.myBlocks(me.uid), invites: this.invitesFor(me.uid), admin: ADMINS.includes(me.email) });
          break;
        }
        case 'dir': reply({ t: 'dir', ...this.directory(me.uid) }); break;
        case 'create': {
          const s = cleanStudySettings(m.settings);
          const pw = clean(m.pw, 40);
          let code; for (let i = 0; i < 6; i++) { code = newCode(); if (!this.sql.exec('SELECT 1 FROM sroom WHERE code=?', code).toArray().length) break; }
          const stub = this.env.SROOM.get(this.env.SROOM.idFromName(code));
          const ok = await stub.init({ code, host: me.uid, set: s, pw: pw ? await sha(code + ':' + pw) : '' });
          if (!ok) return err('Could not create the room. Try again.');
          reply({ t: 'created', code }); break;
        }
        case 'stats': reply({ t: 'stats', ...this.stats(me.uid) }); break;
        case 'lb': reply({ t: 'lb', kind: m.kind, rows: this.leaderboard(String(m.kind || 'day'), me.uid) }); break;
        case 'search': reply({ t: 'search', rows: this.search(String(m.q || ''), me.uid) }); break;
        case 'follow': {
          const to = String(m.uid || ''); if (!to || to === me.uid || !this.sp(to)) return err('Student not found');
          if (m.on) this.sql.exec('INSERT OR IGNORE INTO follows VALUES(?,?,?)', me.uid, to, now()); else this.sql.exec('DELETE FROM follows WHERE a=? AND b=?', me.uid, to);
          reply({ t: 'ok', follows: this.sql.exec('SELECT b FROM follows WHERE a=?', me.uid).toArray().map(r => r.b) }); break;
        }
        case 'block': {
          const to = String(m.uid || ''); if (!to || to === me.uid) return err('Not allowed');
          if (m.on) { this.sql.exec('INSERT OR IGNORE INTO blocks VALUES(?,?,?)', me.uid, to, now()); this.sql.exec('DELETE FROM follows WHERE (a=? AND b=?) OR (a=? AND b=?)', me.uid, to, to, me.uid); }
          else this.sql.exec('DELETE FROM blocks WHERE a=? AND b=?', me.uid, to);
          reply({ t: 'ok', blocks: this.myBlocks(me.uid) }); break;
        }
        case 'share': this.sql.exec('UPDATE sp SET share=? WHERE uid=?', m.on ? 1 : 0, me.uid); reply({ t: 'ok', share: !!m.on }); break;
        case 'report': {
          const n = this.sql.exec('SELECT COUNT(*) c FROM sreports WHERE frm=? AND ts>?', me.uid, now() - H).one().c;
          if (n >= 10) return err('Too many reports in an hour');
          const tp = this.sp(String(m.uid || ''));
          this.sql.exec('INSERT INTO sreports VALUES(?,?,?,?,?,?,?,?,?,?)', rid(), me.uid, me.name, String(m.uid || ''), tp ? tp.name : clean(m.name, 30), clean(m.code, 6), clean(m.msg, 300), clean(m.reason, 200) || 'No reason given', now(), 'open');
          reply({ t: 'ok' }); break;
        }
        case 'reports': {
          if (!ADMINS.includes(me.email)) return err('Admins only');
          if (m.resolve) this.sql.exec(`UPDATE sreports SET status='done' WHERE id=?`, String(m.resolve));
          reply({ t: 'reports', rows: this.sql.exec('SELECT * FROM sreports ORDER BY ts DESC LIMIT 100').toArray() }); break;
        }
        case 'invite': {
          const to = String(m.to || ''), code = String(m.code || '');
          const tp = this.sp(to); if (!tp || to === me.uid) return err('Student not found');
          const room = this.sql.exec('SELECT * FROM sroom WHERE code=?', code).toArray()[0]; if (!room) return err('That room has ended');
          const info = JSON.parse(room.info);
          if (!(info.members || []).some(x => x.uid === me.uid)) return err('Join the room first');
          if (this.sql.exec('SELECT COUNT(*) c FROM sinv WHERE frm=? AND ts>?', me.uid, now() - MIN).one().c >= 8) return err('Slow down: too many invites in a minute');
          const id = rid();
          if (!this.blockedBy(me.uid).has(to)) {
            this.sql.exec('INSERT INTO sinv VALUES(?,?,?,?,?,?,?,?,?,?,?)', id, me.uid, me.name, me.av, me.col, to, code, info.name, info.mod, now(), 'pending');
            try { await this.env.SROOM.get(this.env.SROOM.idFromName(code)).allow(to); } catch (e) { }
            this.send(to, { t: 'invite', invite: this.invPub(this.sql.exec('SELECT * FROM sinv WHERE id=?', id).one()) });
          }
          reply({ t: 'ok', online: this.online().has(to) }); break; // blocked invites look sent, so blocking stays private
        }
        case 'invite_reply': {
          const iv = this.sql.exec('SELECT * FROM sinv WHERE id=? AND too=?', String(m.id || ''), me.uid).toArray()[0]; if (!iv) return err('Invite not found');
          this.sql.exec('UPDATE sinv SET status=? WHERE id=?', m.accept ? 'accepted' : 'declined', iv.id);
          reply({ t: 'ok', code: m.accept ? iv.code : null }); break;
        }
        case 'challenge': {
          // host of room A challenges room B: total focus time for 24 hours decides it
          const a = String(m.code || ''), b = String(m.vs || '').toUpperCase();
          const ra = this.sql.exec('SELECT * FROM sroom WHERE code=?', a).toArray()[0], rb = this.sql.exec('SELECT * FROM sroom WHERE code=?', b).toArray()[0];
          if (!ra || ra.host !== me.uid) return err('Only the host can challenge another room');
          if (!rb || a === b) return err('No active room with that code');
          if (this.sql.exec(`SELECT 1 FROM chal WHERE (a IN (?,?) OR b IN (?,?)) AND ((status='active' AND ends>?) OR (status='pending' AND ts>?))`, a, b, a, b, now(), now() - 10 * MIN).toArray().length) return err('One of these rooms already has a challenge');
          const id = rid(), an = JSON.parse(ra.info).name, bn = JSON.parse(rb.info).name;
          this.sql.exec('INSERT INTO chal VALUES(?,?,?,?,?,?,?,?,?)', id, a, an, b, bn, 0, 0, 'pending', now());
          try { await this.env.SROOM.get(this.env.SROOM.idFromName(b)).challengeOffer({ id, from: a, name: an }); } catch (e) { }
          reply({ t: 'ok' }); break;
        }
        case 'chal_reply': {
          const c = this.sql.exec('SELECT * FROM chal WHERE id=?', String(m.id || '')).toArray()[0];
          const rb = c && this.sql.exec('SELECT * FROM sroom WHERE code=?', c.b).toArray()[0];
          if (!c || c.status !== 'pending' || !rb || rb.host !== me.uid) return err('Challenge not found');
          if (!m.accept) { this.sql.exec(`UPDATE chal SET status='declined' WHERE id=?`, c.id); reply({ t: 'ok' }); break; }
          const st = now(), en = st + D;
          this.sql.exec(`UPDATE chal SET status='active',start=?,ends=? WHERE id=?`, st, en, c.id);
          for (const [code, vs, vn] of [[c.a, c.b, c.bn], [c.b, c.a, c.an]]) { try { await this.env.SROOM.get(this.env.SROOM.idFromName(code)).setChallenge({ id: c.id, vs, vn, start: st, ends: en }); } catch (e) { } }
          reply({ t: 'ok' }); break;
        }
        case 'chal_score': {
          const c = this.sql.exec('SELECT * FROM chal WHERE id=?', String(m.id || '')).toArray()[0]; if (!c) return err('Challenge not found');
          const sum = code => this.sql.exec('SELECT COALESCE(SUM(ms),0) s FROM rfh WHERE code=? AND h>=?', code, Math.floor(c.start / H)).one().s;
          reply({ t: 'chal_score', a: c.a, an: c.an, as: sum(c.a), b: c.b, bn: c.bn, bs: sum(c.b), ends: c.ends }); break;
        }
        case 'ping': reply({ t: 'pong' }); break;
      }
    } catch (e) { err('Something went wrong'); }
  }
  async webSocketClose(ws) { try { ws.close(); } catch (e) { } }
  async webSocketError() { }
  invitesFor(uid) { return this.sql.exec(`SELECT * FROM sinv WHERE too=? AND status='pending' AND ts>?`, uid, now() - 2 * H).toArray().map(this.invPub); }
  invPub(r) { return { id: r.id, from: r.frm, name: r.fname, av: r.fav, col: r.fcol, code: r.code, rname: r.rname, mod: r.mod, ts: r.ts }; }
  directory(uid) {
    const all = this.rooms(), blockedMe = this.blockedBy(uid), mine = new Set(this.myBlocks(uid));
    const fol = new Set(this.sql.exec('SELECT b FROM follows WHERE a=?', uid).toArray().map(r => r.b));
    const share = new Map(this.sql.exec('SELECT uid,share FROM sp WHERE uid IN (SELECT b FROM follows WHERE a=?)', uid).toArray().map(r => [r.uid, r.share]));
    const pub = all.filter(r => !r.priv && r.n > 0 && !blockedMe.has(r.host) && !mine.has(r.host)).map(r => ({ ...r, members: undefined, fr: (r.members || []).filter(x => fol.has(x.uid) && share.get(x.uid)).map(x => x.name) }));
    const friends = [];
    for (const r of all) for (const x of (r.members || [])) if (fol.has(x.uid) && share.get(x.uid) && x.on) friends.push({ uid: x.uid, name: x.name, av: x.av, col: x.col, status: x.status, code: r.priv ? null : r.code, rname: r.priv ? null : r.name, mod: r.mod });
    const mineRooms = all.filter(r => (r.members || []).some(x => x.uid === uid) || r.host === uid).map(r => ({ ...r, members: undefined }));
    const live = new Set(all.map(r => r.code));
    const recent = this.sql.exec('SELECT * FROM recent WHERE uid=? ORDER BY ts DESC LIMIT 8', uid).toArray().map(r => ({ code: r.code, name: r.name, mod: r.mod, ts: r.ts, live: live.has(r.code) }));
    const chals = this.sql.exec(`SELECT * FROM chal WHERE status='pending' AND ts>?`, now() - 10 * MIN).toArray().filter(c => all.some(r => r.code === c.b && r.host === uid));
    const studying = all.reduce((s, r) => s + (r.members || []).filter(x => x.on).length, 0);
    return { rooms: pub.sort((a, b) => b.n - a.n || b.upd - a.upd), friends, mine: mineRooms, recent, chals, studying, online: this.online().size };
  }
  // ---------- RPC from rooms ----------
  roomUpdate(info) {
    this.sql.exec(`INSERT INTO sroom(code,info,host,priv,n,upd,created) VALUES(?,?,?,?,?,?,?) ON CONFLICT(code) DO UPDATE SET info=excluded.info,host=excluded.host,priv=excluded.priv,n=excluded.n,upd=excluded.upd`, info.code, JSON.stringify(info), info.host, info.priv ? 1 : 0, info.n, now(), now());
    for (const x of (info.members || [])) if (x.on) this.sql.exec('INSERT INTO recent VALUES(?,?,?,?,?) ON CONFLICT(uid,code) DO UPDATE SET name=excluded.name,ts=excluded.ts', x.uid, info.code, info.name, info.mod, now());
    return true;
  }
  roomGone(code) { this.sql.exec('DELETE FROM sroom WHERE code=?', code); return true; }
  canJoin(uid, host) { return !this.sql.exec('SELECT 1 FROM blocks WHERE a=? AND b=?', host, uid).toArray().length; }
  // A flush moves credited focus time from a room into the stats. Each flush id is applied once.
  record(f) {
    if (!f || !f.id || !f.uid) return false;
    if (this.sql.exec('SELECT 1 FROM sflush WHERE id=?', f.id).toArray().length) return true;
    this.sql.exec('INSERT INTO sflush VALUES(?,?)', f.id, now());
    const ms = clamp(Math.round(f.ms || 0), 0, 4 * H), pomos = clamp(f.pomos | 0, 0, 10), gms = clamp(Math.round(f.gms || 0), 0, ms);
    const d = dayKey(f.ts || now()), mod = SMODS.includes(f.mod) ? f.mod : 'G';
    if (ms || pomos) this.sql.exec(`INSERT INTO sday(uid,d,mod,ms,pomos,gms) VALUES(?,?,?,?,?,?) ON CONFLICT(uid,d,mod) DO UPDATE SET ms=ms+excluded.ms,pomos=pomos+excluded.pomos,gms=gms+excluded.gms`, f.uid, d, mod, ms, pomos, gms);
    if (ms) this.sql.exec(`INSERT INTO rfh(code,h,ms,name) VALUES(?,?,?,?) ON CONFLICT(code,h) DO UPDATE SET ms=ms+excluded.ms,name=excluded.name`, f.room, Math.floor(now() / H), ms, clean(f.rname, 40));
    if (f.blk && f.blk >= 5 * MIN) this.sql.exec('INSERT INTO sblk VALUES(?,?,?)', f.uid, now(), Math.round(f.blk));
    if (f.sit && f.sit >= MIN) this.sql.exec('INSERT INTO ssess VALUES(?,?,?,?,?,?)', f.uid, now(), Math.round(f.sit), mod, f.room, clean(f.rname, 40));
    if (Math.random() < 0.02) { this.sql.exec('DELETE FROM sflush WHERE ts<?', now() - 30 * D); this.sql.exec('DELETE FROM sblk WHERE ts<?', now() - 60 * D); this.sql.exec('DELETE FROM rfh WHERE h<?', Math.floor((now() - 30 * D) / H)); }
    return true;
  }
  goal(uid, gid) {
    // at most 10 completed goals count per day, so ticking boxes can't farm the leaderboard
    if (this.sql.exec('SELECT COUNT(*) c FROM sgoal WHERE uid=? AND ts>?', uid, dayStart()).one().c >= 10) return false;
    this.sql.exec('INSERT OR IGNORE INTO sgoal VALUES(?,?,?)', uid, gid, now()); return true;
  }
  // ---------- statistics ----------
  stats(uid) {
    const rows = this.sql.exec('SELECT d,mod,ms,pomos,gms FROM sday WHERE uid=? ORDER BY d', uid).toArray();
    const byDay = new Map(), byMod = {}; let total = 0, pomos = 0;
    for (const r of rows) { const x = byDay.get(r.d) || { ms: 0, pomos: 0, gms: 0 }; x.ms += r.ms; x.pomos += r.pomos; x.gms += r.gms; byDay.set(r.d, x); byMod[r.mod] = (byMod[r.mod] || 0) + r.ms; total += r.ms; pomos += r.pomos; }
    const t = now(), today = dayKey(t), ws = dayKey(weekStart(t)), ms30 = dayKey(t - 29 * D), mStart = today.slice(0, 8) + '01';
    const sumFrom = k => [...byDay].filter(([d]) => d >= k).reduce((s, [, x]) => s + x.ms, 0);
    const streak = key => { let n = 0, d = t; if (!((byDay.get(dayKey(d)) || {})[key] >= 25 * MIN)) d -= D; while (((byDay.get(dayKey(d)) || {})[key] || 0) >= 25 * MIN) { n++; d -= D; } return n; };
    const best = key => { let b = 0, run = 0, prev = null; for (const [d, x] of [...byDay].sort()) { if (x[key] >= 25 * MIN) { const cont = prev && (Date.parse(d) - Date.parse(prev)) === D; run = cont ? run + 1 : 1; prev = d; b = Math.max(b, run); } } return b; };
    const sess = this.sql.exec('SELECT COUNT(*) n,COALESCE(AVG(ms),0) a,COALESCE(MAX(ms),0) mx FROM ssess WHERE uid=?', uid).one();
    const longest = this.sql.exec('SELECT COALESCE(MAX(ms),0) m FROM sblk WHERE uid=?', uid).one().m;
    const goals = this.sql.exec('SELECT COUNT(*) c FROM sgoal WHERE uid=?', uid).one().c;
    let xp = 0; for (const x of byDay.values()) xp += Math.min(200, Math.floor(x.ms / (5 * MIN)) + 5 * x.pomos);
    const days = []; for (let i = 29; i >= 0; i--) { const k = dayKey(t - i * D); days.push([k, (byDay.get(k) || {}).ms || 0]); }
    const hist = this.sql.exec('SELECT ts,ms,mod,rname FROM ssess WHERE uid=? ORDER BY ts DESC LIMIT 10', uid).toArray();
    return { total, today: (byDay.get(today) || {}).ms || 0, week: sumFrom(ws), month: sumFrom(mStart), d30: sumFrom(ms30), pomos, streak: streak('ms'), best: best('ms'), gstreak: streak('gms'), avg: Math.round(sess.a), sessions: sess.n, longest, goals, byMod, days, xp, hist };
  }
  leaderboard(kind, uid) {
    const t = now(), ws = dayKey(weekStart(t)), today = dayKey(t), hide = this.blockedBy(uid), mine = new Set(this.myBlocks(uid));
    const named = rows => rows.filter(r => !hide.has(r.uid) && !mine.has(r.uid)).slice(0, 50).map(r => { const p = this.sp(r.uid) || {}; return { uid: r.uid, name: p.name || 'Student', av: p.av || '', col: p.col || '', v: r.v }; });
    if (kind === 'day') return named(this.sql.exec('SELECT uid,SUM(ms) v FROM sday WHERE d=? GROUP BY uid HAVING v>0 ORDER BY v DESC LIMIT 60', today).toArray());
    if (kind === 'week') return named(this.sql.exec('SELECT uid,SUM(ms) v FROM sday WHERE d>=? GROUP BY uid HAVING v>0 ORDER BY v DESC LIMIT 60', ws).toArray());
    if (kind === 'long') return named(this.sql.exec('SELECT uid,MAX(ms) v FROM sblk WHERE ts>=? GROUP BY uid ORDER BY v DESC LIMIT 60', weekStart(t)).toArray());
    if (kind === 'goals') return named(this.sql.exec('SELECT uid,COUNT(*) v FROM sgoal WHERE ts>=? GROUP BY uid ORDER BY v DESC LIMIT 60', weekStart(t)).toArray());
    if (kind === 'streak') {
      // group study streak: days in a row with 25+ minutes focused while studying with someone else
      const uids = this.sql.exec('SELECT DISTINCT uid FROM sday WHERE d>=? AND gms>0', dayKey(t - D)).toArray().map(r => r.uid);
      const rows = uids.map(u => ({ uid: u, v: this.stats(u).gstreak })).filter(r => r.v > 0).sort((a, b) => b.v - a.v);
      return named(rows);
    }
    if (kind === 'rooms') return this.sql.exec('SELECT code,MAX(name) name,SUM(ms) v FROM rfh WHERE h>=? GROUP BY code HAVING v>0 ORDER BY v DESC LIMIT 30', Math.floor(weekStart(t) / H)).toArray().map(r => ({ code: r.code, name: r.name || 'Study room', v: r.v }));
    return [];
  }
  search(q, uid) {
    const hide = this.blockedBy(uid), on = this.online(), fol = new Set(this.sql.exec('SELECT b FROM follows WHERE a=?', uid).toArray().map(r => r.b));
    q = q.trim().toLowerCase().slice(0, 30);
    const rows = q ? this.sql.exec(`SELECT uid,name,av,col FROM sp WHERE lower(name) LIKE ? AND uid<>? ORDER BY seen DESC LIMIT 30`, '%' + q.replace(/[%_]/g, '') + '%', uid).toArray()
      : this.sql.exec(`SELECT uid,name,av,col FROM sp WHERE uid<>? ORDER BY seen DESC LIMIT 30`, uid).toArray();
    return rows.filter(r => !hide.has(r.uid)).map(r => ({ ...r, on: on.has(r.uid), fol: fol.has(r.uid) }));
  }
}

// ======================= SROOM =======================
// State lives in storage key 'S'. Sockets hibernate between messages; the alarm drives phase changes, check-ins and expiry.
export class SRoom extends DurableObject {
  constructor(ctx, env) { super(ctx, env); setScale(env); this.S = null; ctx.blockConcurrencyWhile(async () => { this.S = (await ctx.storage.get('S')) || null; }); }
  hub() { return this.env.SHUB.get(this.env.SHUB.idFromName('shub')); }
  async save() { await this.ctx.storage.put('S', this.S); }
  async init(o) {
    if (this.S) return false;
    const t = now();
    this.S = { code: o.code, created: t, host: o.host, set: o.set, pw: o.pw || '', inv: [], banned: [], phase: 'idle', endAt: 0, remain: 0, cycle: 0, sessStart: 0, focusTotal: 0, P: {}, goals: [], chat: [], muted: false, chal: null, offer: null, expireAt: t + 30 * MIN, emptySince: t, seq: 0 };
    await this.save(); await this.arm(); return true;
  }
  async allow(uid) { if (!this.S || this.S.expired) return false; if (!this.S.inv.includes(uid)) this.S.inv.push(uid); this.S.inv = this.S.inv.slice(-200); await this.save(); return true; }
  async challengeOffer(o) { if (!this.S || this.S.expired) return false; this.S.offer = { ...o, ts: now() }; await this.save(); this.broadcast({ t: 'room', room: this.pub() }); return true; }
  async setChallenge(c) { if (!this.S || this.S.expired) return false; this.S.chal = c; this.S.offer = null; await this.save(); this.broadcast({ t: 'room', room: this.pub(), ev: 'chal' }); return true; }
  // ---------- connect ----------
  async fetch(req) {
    const url = new URL(req.url);
    const me = { uid: req.headers.get('X-Uid'), name: decodeURIComponent(req.headers.get('X-Name') || 'Student'), av: decodeURIComponent(req.headers.get('X-Av') || ''), col: req.headers.get('X-Col') || '' };
    const p = new WebSocketPair(); const proto = (req.headers.get('Sec-WebSocket-Protocol') || '').split(',')[0].trim();
    const hdr = proto === 'jsmu.v1' ? { 'Sec-WebSocket-Protocol': 'jsmu.v1' } : {};
    const S = this.S; const ws = p[1];
    const deny = msg => { this.ctx.acceptWebSocket(ws, ['x']); ws.send(JSON.stringify({ t: 'denied', msg })); ws.close(4001, 'denied'); return new Response(null, { status: 101, webSocket: p[0], headers: hdr }); };
    if (!S || S.expired) return deny('This room has ended or the code is wrong.');
    const known = S.P[me.uid];
    if (S.banned.includes(me.uid)) return deny('The host removed you from this room.');
    if (!known) {
      const onl = Object.values(S.P).filter(x => x.on).length;
      if (onl >= S.set.max) return deny('This room is full.');
      if (S.pw && me.uid !== S.host && !S.inv.includes(me.uid)) {
        const pw = clean(url.searchParams.get('pw'), 40);
        if (!pw) return deny('PASSWORD');
        // At most 5 wrong passwords per student per 10 minutes for this room (kept in memory).
        const pf = this.pwFail || (this.pwFail = new Map()), f = pf.get(me.uid);
        if (f && f.n >= 5 && now() - f.at < 10 * 60e3) { console.log(JSON.stringify({ sec: 'room_pw_locked', room: S.code })); return deny('Too many wrong passwords. Try again in 10 minutes.'); }
        if (await sha(S.code + ':' + pw) !== S.pw) { const g = f && now() - f.at < 10 * 60e3 ? f : { n: 0, at: now() }; g.n++; pf.set(me.uid, g); if (pf.size > 500) pf.clear(); return deny('Wrong password.'); }
        pf.delete(me.uid);
      }
      try { if (!(await this.hub().canJoin(me.uid, S.host))) return deny('You can’t join this room.'); } catch (e) { }
    }
    this.ctx.acceptWebSocket(ws, [me.uid]); ws.serializeAttachment(me);
    for (const w of this.ctx.getWebSockets(me.uid)) if (w !== ws) { try { w.close(4002, 'replaced'); } catch (e) { } }
    const t = now();
    if (!known) S.P[me.uid] = { uid: me.uid, name: me.name, av: me.av, col: me.col, on: true, away: false, stepped: false, since: null, acc: 0, blk: 0, sit: 0, sitStart: t, pomos: 0, goal: null, joined: t, chk: null, flushed: 0, fpomos: 0, gacc: 0, fg: 0 };
    else Object.assign(known, { name: me.name, av: me.av, col: me.col, on: true, offAt: null });
    const P = S.P[me.uid]; if (!P.sitStart) { P.sitStart = t; P.sit = 0; }
    S.emptySince = null; S.expireAt = this.hardEnd();
    this.settleAll(t); this.schedCheck(P, t);
    await this.save(); await this.arm();
    ws.send(JSON.stringify({ t: 'welcome', you: me.uid, room: this.pub(), chat: S.chat.slice(-80), now: t }));
    this.broadcast({ t: 'room', room: this.pub(), ev: 'join', who: me.name }, me.uid);
    this.dirUpdate();
    return new Response(null, { status: 101, webSocket: p[0], headers: hdr });
  }
  hardEnd() { return this.S.created + 24 * H; }
  // ---------- crediting ----------
  credited(p) { return this.S.phase === 'focus' && p.on && !p.away && !p.stepped; }
  // While a "Still studying?" check is waiting for an answer, time goes into p.pend: it counts only if they answer.
  settle(p, t) {
    if (p.since != null) {
      const d = Math.max(0, t - p.since);
      const others = Object.values(this.S.P).some(q => q !== p && q.since != null);
      if (p.chk && p.chk.dl) { p.pend = (p.pend || 0) + d; if (others) p.pendG = (p.pendG || 0) + d; }
      else this.credit(p, d, others ? d : 0);
      p.since = null;
    }
  }
  credit(p, d, g) { p.acc += d; p.blk += d; p.sit += d; this.S.focusTotal += d; p.gacc += g; }
  settleAll(t) { for (const p of Object.values(this.S.P)) { this.settle(p, t); if (this.credited(p)) p.since = t; } }
  schedCheck(p, t) {
    // "Still studying?" every 20–35 minutes of focus. Missing it for 3 minutes stops the credit from the moment it was asked.
    if (this.credited(p) && !p.chk) p.chk = { due: t + (20 + Math.random() * 15) * MIN, dl: 0 };
  }
  liveMs(p, t) { return p.acc + (p.since != null ? Math.max(0, t - p.since) : 0); }
  status(p) { if (!p.on) return 'offline'; if (p.away || p.stepped) return 'away'; return this.S.phase === 'focus' ? 'focus' : this.S.phase === 'break' ? 'break' : 'idle'; }
  pub() {
    const S = this.S, t = now();
    const players = Object.values(S.P).filter(p => p.on || t - (p.offAt || 0) < 15 * MIN).map(p => ({ uid: p.uid, name: p.name, av: p.av, col: p.col, on: p.on, status: this.status(p), ms: this.liveMs(p, t), live: p.since != null, pomos: p.pomos, goal: p.goal ? { t: p.goal.t, done: p.goal.done } : null, chk: p.chk && p.chk.dl ? p.chk.dl : 0 }));
    const live = Object.values(S.P).reduce((s, p) => s + (p.since != null ? t - p.since : 0), 0);
    return { code: S.code, host: S.host, set: S.set, haspw: !!S.pw, phase: S.phase, paused: S.paused || null, endAt: S.endAt, remain: S.remain, cycle: S.cycle, sessStart: S.sessStart, sessEnd: S.sessStart && S.set.dur ? S.sessStart + S.set.dur * MIN : 0, focusTotal: S.focusTotal + live, players, goals: S.goals, muted: S.muted, pins: S.chat.filter(m => m.pin).map(m => m.id), chal: S.chal, offer: S.offer && t - S.offer.ts < 10 * MIN ? S.offer : null, now: t, ended: S.phase === 'ended' };
  }
  dirInfo() {
    const S = this.S, on = Object.values(S.P).filter(p => p.on);
    const host = S.P[S.host];
    return { code: S.code, name: S.set.name, mod: S.set.mod, priv: S.set.priv, haspw: !!S.pw, max: S.set.max, n: on.length, host: S.host, hname: host ? host.name : '', phase: S.phase, endAt: S.endAt, remain: S.remain, f: S.set.f, b: S.set.b, sessStart: S.sessStart, dur: S.set.dur, desc: S.set.desc, upd: now(), members: Object.values(S.P).filter(p => p.on).map(p => ({ uid: p.uid, name: p.name, av: p.av, col: p.col, on: p.on, status: this.status(p) })) };
  }
  dirUpdate() { const info = this.dirInfo(); this.ctx.waitUntil(this.hub().roomUpdate(info).catch(() => { })); }
  broadcast(msg, except) { const s = JSON.stringify(msg); for (const w of this.ctx.getWebSockets()) { const a = w.deserializeAttachment(); if (!a || a.uid === except) continue; try { w.send(s); } catch (e) { } } }
  sendTo(uid, msg) { const s = JSON.stringify(msg); for (const w of this.ctx.getWebSockets(uid)) { try { w.send(s); } catch (e) { } } }
  // ---------- flush credited time to the stats hub (idempotent ids) ----------
  async flush(p, opts = {}) {
    const S = this.S, ms = p.acc - p.flushed, pomos = p.pomos - p.fpomos, gms = Math.min(ms, p.gacc - p.fg);
    if (ms < 1000 && !pomos && !opts.sit && !opts.blk) return;
    const id = `${S.code}:${p.uid}:${++S.seq}`;
    try {
      await this.hub().record({ id, uid: p.uid, ms, pomos, gms, mod: S.set.mod, room: S.code, rname: S.set.name, blk: opts.blk || 0, sit: opts.sit || 0, ts: now() });
      p.flushed += ms; p.fpomos += pomos; p.fg += gms;
    } catch (e) { S.seq--; }
  }
  // ---------- timer ----------
  startPhase(ph, t) {
    const S = this.S;
    S.phase = ph; S.endAt = t + (ph === 'focus' ? S.set.f : S.set.b) * MIN; S.remain = 0; S.paused = null;
    if (ph === 'focus') { S.cycle++; for (const p of Object.values(S.P)) p.blk = 0; }
    this.settleAll(t);
    for (const p of Object.values(S.P)) this.schedCheck(p, t);
  }
  async endFocusBlock(t) {
    const S = this.S, need = 0.8 * S.set.f * MIN;
    for (const p of Object.values(S.P)) {
      this.settle(p, t);
      if (p.blk >= need) p.pomos++;
      await this.flush(p, { blk: p.blk });
      p.blk = 0;
    }
  }
  sessionOver(t) { const S = this.S; return S.set.dur && S.sessStart && t >= S.sessStart + S.set.dur * MIN; }
  async endSession(t) {
    const S = this.S;
    if (S.phase === 'focus') await this.endFocusBlock(t);
    S.phase = 'ended'; S.endAt = 0; S.remain = 0; this.settleAll(t);
    for (const p of Object.values(S.P)) { p.chk = null; if (p.on) { await this.flush(p, { sit: p.sit }); p.sit = 0; p.sitStart = t; } }
    S.expireAt = Math.min(this.hardEnd(), t + 30 * MIN);
  }
  async tick(t) {
    const S = this.S; let ev = null;
    if (S.phase === 'focus' || S.phase === 'break') {
      if (this.sessionOver(t)) { await this.endSession(t); ev = 'ended'; }
      else if (t >= S.endAt) {
        if (S.phase === 'focus') { await this.endFocusBlock(S.endAt); this.startPhase('break', S.endAt); ev = 'break'; }
        else { this.startPhase('focus', S.endAt); ev = 'focus'; }
        if (t >= S.endAt) return this.tick(t); // caught up after a long sleep
      }
    }
    for (const p of Object.values(S.P)) {
      if (!p.chk) continue;
      if (!p.chk.dl && t >= p.chk.due && this.credited(p)) { this.settle(p, t); p.chk.dl = t + 3 * MIN; p.pend = 0; p.pendG = 0; this.settleAll(t); this.sendTo(p.uid, { t: 'check', dl: p.chk.dl, now: t }); ev = ev || 'chk'; }
      else if (p.chk.dl && t >= p.chk.dl) { this.settle(p, t); p.pend = 0; p.pendG = 0; p.away = true; p.chk = null; this.settleAll(t); this.sendTo(p.uid, { t: 'awaynow' }); ev = ev || 'away'; }
    }
    for (const p of Object.values(S.P)) if (!p.on && p.offAt && t - p.offAt > 2 * MIN && p.sit) { await this.flush(p, { sit: p.sit }); p.sit = 0; p.sitStart = 0; }
    return ev;
  }
  async arm() {
    const S = this.S; if (!S || S.expired) return;
    const c = [S.expireAt];
    if ((S.phase === 'focus' || S.phase === 'break') && S.endAt) c.push(S.endAt);
    if (S.sessStart && S.set.dur && S.phase !== 'ended') c.push(S.sessStart + S.set.dur * MIN);
    for (const p of Object.values(S.P)) { /* a check-in that is due waits until the student is focusing again; counting it here made the alarm fire twice a second */ if (p.chk && (p.chk.dl || this.credited(p))) c.push(p.chk.dl || p.chk.due); if (!p.on && p.offAt && p.sit) c.push(p.offAt + 2 * MIN + 1000); }
    if (Object.values(S.P).some(p => p.on)) c.push(now() + 2 * MIN); // keep the directory fresh
    await this.ctx.storage.setAlarm(Math.max(now() + 500, Math.min(...c)));
  }
  async alarm() {
    const S = this.S; if (!S || S.expired) return;
    const t = now();
    if (t >= S.expireAt) return this.expire(t);
    const ev = await this.tick(t);
    await this.save(); await this.arm();
    if (ev) this.broadcast({ t: 'room', room: this.pub(), ev });
    this.dirUpdate();
  }
  async expire(t) {
    const S = this.S;
    this.settleAll(t); S.phase = 'ended';
    for (const p of Object.values(S.P)) { this.settle(p, t); await this.flush(p, { sit: p.on ? p.sit : 0 }); }
    this.broadcast({ t: 'expired', msg: 'This room has closed.' });
    for (const w of this.ctx.getWebSockets()) { try { w.close(4000, 'expired'); } catch (e) { } }
    try { await this.hub().roomGone(S.code); } catch (e) { }
    this.S = { expired: true, code: S.code }; await this.save(); await this.ctx.storage.deleteAlarm();
  }
  // ---------- messages ----------
  async webSocketMessage(ws, raw) {
    const me = ws.deserializeAttachment(); const S = this.S; if (!me || !S || S.expired) return;
    if (typeof raw !== 'string' || raw.length > 2000) return;
    let m; try { m = JSON.parse(raw); } catch (e) { return; }
    const p = S.P[me.uid]; if (!p) return;
    const t = now(), host = me.uid === S.host, err = msg => this.sendTo(me.uid, { t: 'error', msg });
    let ev = null, dir = false, out = null;
    switch (m.t) {
      case 'ping': this.sendTo(me.uid, { t: 'pong', now: t }); return;
      case 'here': {
        this.settle(p, t);
        if (p.chk && p.chk.dl) { this.credit(p, p.pend || 0, p.pendG || 0); p.pend = 0; p.pendG = 0; }
        p.chk = null; if (p.away) { p.away = false; dir = true; }
        this.settleAll(t); this.schedCheck(p, t); ev = 'here'; break;
      }
      case 'step': this.settle(p, t); if (p.chk && p.chk.dl) { p.pend = 0; p.pendG = 0; } p.chk = null; p.stepped = !!m.on; this.settleAll(t); this.schedCheck(p, t); dir = true; ev = 'status'; break;
      case 'start': {
        if (!host) return err('Only the host can start the timer');
        if (S.phase === 'ended') { S.sessStart = 0; S.cycle = 0; S.expireAt = this.hardEnd(); }
        if (S.phase === 'paused') { S.phase = S.paused.ph; S.endAt = t + S.paused.left; S.paused = null; this.settleAll(t); for (const q of Object.values(S.P)) this.schedCheck(q, t); ev = 'resume'; }
        else if (S.phase === 'idle' || S.phase === 'ended') { if (!S.sessStart) S.sessStart = t; this.startPhase('focus', t); ev = 'focus'; }
        dir = true; break;
      }
      case 'pause': {
        if (!host) return err('Only the host can pause');
        if (S.phase !== 'focus' && S.phase !== 'break') return;
        S.paused = { ph: S.phase, left: Math.max(1000, S.endAt - t) }; S.phase = 'paused'; this.settleAll(t);
        for (const q of Object.values(S.P)) if (q.chk && !q.chk.dl) q.chk = null;
        ev = 'pause'; dir = true; break;
      }
      case 'skip': {
        if (!host) return err('Only the host can skip');
        if (S.phase === 'focus') { await this.endFocusBlock(t); this.startPhase('break', t); ev = 'break'; }
        else if (S.phase === 'break' || (S.phase === 'paused' && S.paused.ph === 'break')) { this.startPhase('focus', t); ev = 'focus'; }
        dir = true; break;
      }
      case 'reset': {
        if (!host) return err('Only the host can reset');
        if (S.phase === 'focus') await this.endFocusBlock(t);
        S.phase = 'idle'; S.endAt = 0; S.remain = 0; S.paused = null; S.cycle = 0; S.sessStart = 0; this.settleAll(t);
        for (const q of Object.values(S.P)) q.chk = null;
        ev = 'reset'; dir = true; break;
      }
      case 'settings': {
        if (!host) return err('Only the host can change settings');
        const ns = cleanStudySettings({ ...S.set, ...m.set });
        S.set = ns;
        if (m.pw !== undefined) S.pw = m.pw ? await sha(S.code + ':' + clean(m.pw, 40)) : '';
        ev = 'settings'; dir = true; break;
      }
      case 'kick': {
        if (!host || m.uid === S.host) return err('Only the host can remove people');
        const q = S.P[m.uid]; if (!q) return;
        this.settle(q, t); await this.flush(q, { sit: q.sit });
        delete S.P[m.uid]; if (!S.banned.includes(m.uid)) S.banned.push(m.uid);
        for (const w of this.ctx.getWebSockets(m.uid)) { try { w.send(JSON.stringify({ t: 'kicked' })); w.close(4003, 'removed'); } catch (e) { } }
        this.settleAll(t); ev = 'kick'; dir = true; break;
      }
      case 'host': {
        if (!host || !S.P[m.uid] || !S.P[m.uid].on) return; S.host = m.uid; ev = 'host'; dir = true; break;
      }
      case 'mute': if (!host) return err('Only the host can mute chat'); S.muted = !!m.on; ev = 'mute'; break;
      case 'goal': {
        const txt = clean(m.text, 120);
        if (m.done !== undefined && p.goal) {
          const was = p.goal.done; p.goal.done = !!m.done;
          // a goal counts once, and only if it was set at least 10 minutes earlier
          if (p.goal.done && !was && t - p.goal.ts >= 10 * MIN && !p.goal.counted) { try { p.goal.counted = await this.hub().goal(p.uid, p.goal.id); } catch (e) { } }
        } else if (txt) p.goal = { id: S.code + ':' + p.uid + ':' + t, t: txt, done: false, ts: t };
        else p.goal = null;
        ev = 'goal'; break;
      }
      case 'rgoal_add': { if (!host) return err('Only the host can set room goals'); const txt = clean(m.text, 120); if (!txt || S.goals.length >= 12) return; S.goals.push({ id: rid(), t: txt, done: [], ts: t }); ev = 'goal'; break; }
      case 'rgoal_del': { if (!host) return; S.goals = S.goals.filter(g => g.id !== m.id); ev = 'goal'; break; }
      case 'rgoal_done': {
        const g = S.goals.find(g => g.id === m.id); if (!g) return;
        const had = g.done.includes(me.uid);
        g.done = m.done ? [...new Set([...g.done, me.uid])] : g.done.filter(u => u !== me.uid);
        if (m.done && !had && t - g.ts >= 10 * MIN) { try { await this.hub().goal(me.uid, g.id); } catch (e) { } }
        ev = 'goal'; break;
      }
      case 'say': {
        if (S.muted && !host) return err('The host has turned chat off');
        const txt = clean(m.text, 400); if (!txt) return;
        const recent = S.chat.filter(x => x.uid === me.uid && t - x.ts < 10e3).length; if (recent >= 4) return err('Slow down a little');
        const kind = m.kind === 'res' ? 'res' : 'msg';
        out = { id: rid(), uid: me.uid, name: p.name, av: p.av, col: p.col, txt, kind, ts: t, re: {}, pin: false };
        S.chat.push(out); if (S.chat.length > 200) S.chat = S.chat.filter((x, i) => x.pin || i >= S.chat.length - 180);
        await this.save(); this.broadcast({ t: 'chat', m: out }); return;
      }
      case 'react': {
        const x = S.chat.find(x => x.id === m.id); if (!x || !REACTS.includes(m.e)) return;
        const l = x.re[m.e] || []; x.re[m.e] = l.includes(me.uid) ? l.filter(u => u !== me.uid) : [...l, me.uid]; if (!x.re[m.e].length) delete x.re[m.e];
        await this.save(); this.broadcast({ t: 'chat_upd', m: x }); return;
      }
      case 'pin': { if (!host) return; const x = S.chat.find(x => x.id === m.id); if (!x) return; x.pin = !x.pin; await this.save(); this.broadcast({ t: 'chat_upd', m: x }); this.broadcast({ t: 'room', room: this.pub() }); return; }
      case 'del': { const x = S.chat.find(x => x.id === m.id); if (!x || (!host && x.uid !== me.uid)) return; S.chat = S.chat.filter(y => y !== x); await this.save(); this.broadcast({ t: 'chat_del', id: x.id }); return; }
      case 'leave': {
        this.settle(p, t); p.on = false; p.offAt = t; p.chk = null;
        await this.flush(p, { sit: p.sit }); p.sit = 0; p.sitStart = 0;
        if (S.host === me.uid) { const nx = Object.values(S.P).find(q => q.on && q.uid !== me.uid); if (nx) S.host = nx.uid; }
        this.settleAll(t);
        try { ws.close(1000, 'left'); } catch (e) { }
        await this.afterEmpty(t); ev = 'leave'; dir = true; break;
      }
      default: return;
    }
    if (this.sessionOver(t) && S.phase !== 'ended') { await this.endSession(t); ev = 'ended'; }
    await this.save(); await this.arm();
    this.broadcast({ t: 'room', room: this.pub(), ev, by: p.name });
    if (dir) this.dirUpdate();
  }
  async afterEmpty(t) {
    const S = this.S;
    if (!Object.values(S.P).some(q => q.on)) { S.emptySince = t; S.expireAt = Math.min(this.hardEnd(), t + 30 * MIN); }
  }
  async webSocketClose(ws) { await this.gone(ws); }
  async webSocketError(ws) { await this.gone(ws); }
  async gone(ws) {
    const me = ws.deserializeAttachment(); const S = this.S; if (!me || !S || S.expired) return;
    if (this.ctx.getWebSockets(me.uid).some(w => w !== ws && w.readyState === 1)) return; // another tab still open
    const p = S.P[me.uid]; if (!p || !p.on) return;
    const t = now(); this.settle(p, t); p.on = false; p.offAt = t; if (p.chk && !p.chk.dl) p.chk = null;
    this.settleAll(t);
    await this.afterEmpty(t);
    await this.save(); await this.arm();
    this.broadcast({ t: 'room', room: this.pub(), ev: 'off', by: p.name }); this.dirUpdate();
  }
}
