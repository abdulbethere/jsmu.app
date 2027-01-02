// jsmu.app Battle Mode server — Cloudflare Worker + Durable Objects.
// Hub (one instance per academic year): presence, matchmaking, invites, ratings, history, leaderboards, badges (SQLite).
// Room (one per battle code): lobby, server-timed questions, answer checking and scoring.
import { DurableObject } from 'cloudflare:workers';
export { SHub, SRoom } from './study.js';

const PROJECT = 'jsmu-app';
const ORIGINS = [/^https:\/\/(www\.)?jsmu\.app$/, /^https:\/\/([a-z0-9-]+\.)?jsmu-app\.pages\.dev$/, /^https:\/\/claude\.ai$/, /^https:\/\/[a-z0-9-]+\.claudeusercontent\.com$/];
// One entry per academic year that has battles. Each year has its own question bank and its own Hub, so players, matchmaking,
// challenges, ratings and leaderboards never mix. Year 1 keeps the original Hub name and the unprefixed paths (/hub, /room/CODE);
// other years use /yN/hub and /yN/room/CODE. To add a year: an entry here and a bank from build_bank.js.
const YRS = {
  1: { name: 'First Year', hub: 'hub', bank: 'battle-bank.json', mods: ['F', 'L', 'H', 'C', 'R'] },
  2: { name: 'Second Year', hub: 'hub-y2', bank: 'battle-bank-y2.json', mods: ['G', 'N', 'P', 'S', 'E', 'U'] },
};
const yrOf = y => YRS[y] ? +y : 1;
const hubOf = (env, yr) => env.HUB.get(env.HUB.idFromName(YRS[yrOf(yr)].hub));
// The question banks are files the site serves; each is fetched once per isolate, when a battle needs it, and refreshed every 6 hours.
const BANKS = {};
async function loadBank(env, yr) {
  yr = yrOf(yr); const B = BANKS[yr] || (BANKS[yr] = { list: [], by: new Map(), at: 0, p: null });
  if (B.list.length && Date.now() - B.at < 6 * 3600e3) return B;
  if (!B.p) B.p = (async () => {
    try {
      const u = ((env && env.BANK_URL) || 'https://jsmu.app/data/battle-bank.json').replace(/battle-bank\.json/, YRS[yr].bank);
      const r = await fetch(u, { cf: { cacheTtl: 600 } });
      if (!r.ok) throw new Error('bank ' + r.status);
      const b = await r.json();
      if (!Array.isArray(b) || b.length <= 100 || b.some(x => !YRS[yr].mods.includes(x[1]))) throw new Error('bank content');
      // questions of battles already running stay known, even if a new bank no longer has them
      for (const x of b) B.by.set(x[0], x); B.list = b; B.at = Date.now();
    } catch (e) { if (!B.list.length) throw e; B.at = Date.now() - 5.9 * 3600e3; } finally { B.p = null; }
  })();
  await B.p; return B;
}
const ADMINS = ['abdulbethere@gmail.com'];
const SEASON = /^20\d\d[a-z]?$/;
const SUBJ_BADGE = { Anatomy: 'anat', Physiology: 'phys' };
const now = () => Date.now();
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const json = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { 'content-type': 'application/json', 'access-control-allow-origin': '*' } });

// ---------------- auth: Firebase ID token (RS256) ----------------
let JWKS = null, JWKS_AT = 0;
async function jwks() {
  if (JWKS && now() - JWKS_AT < 3600e3) return JWKS;
  const r = await fetch('https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com');
  if (!r.ok) throw new Error('jwks');
  JWKS = (await r.json()).keys; JWKS_AT = now(); return JWKS;
}
const b64u = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/').padEnd(Math.ceil(s.length / 4) * 4, '=')), c => c.charCodeAt(0));
async function verifyToken(tok, env) {
  if (!tok) return null;
  if (env.DEV_AUTH === '1' && tok.startsWith('dev.')) { const uid = tok.slice(4, 60); return { uid, email: env.DEV_ADMIN === uid ? ADMINS[0] : '' }; }
  const p = tok.split('.'); if (p.length !== 3) return null;
  let h, c; try { h = JSON.parse(new TextDecoder().decode(b64u(p[0]))); c = JSON.parse(new TextDecoder().decode(b64u(p[1]))); } catch (e) { return null; }
  if (h.alg !== 'RS256') return null;
  const t = Math.floor(now() / 1000);
  if (c.aud !== PROJECT || c.iss !== 'https://securetoken.google.com/' + PROJECT || !c.sub || c.exp < t || c.iat > t + 300) return null;
  const k = (await jwks()).find(k => k.kid === h.kid); if (!k) return null;
  const key = await crypto.subtle.importKey('jwk', k, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64u(p[2]), new TextEncoder().encode(p[0] + '.' + p[1]));
  // Only a verified email counts (admin checks in Study Rooms, special avatars).
  return ok ? { uid: c.sub, email: c.email_verified === true ? String(c.email || '').toLowerCase() : '' } : null;
}
// Personal avatars only their owners may show (same list as JSMU_SPECIAL_AV in js/config.js and firestore.rules).
const SPECIAL_AV = { '👑': 'abdulbethere@gmail.com', '💎': 'cvito8049@gmail.com' };
function cleanId(u, email) {
  const name = String(u.get('n') || 'Student').replace(/[<>&"'`]/g, '').trim().slice(0, 30) || 'Student';
  let av = String(u.get('a') || '').replace(/[<>&"'`]/g, '').slice(0, 4);
  if (SPECIAL_AV[av] && SPECIAL_AV[av] !== email) av = '';
  const col = /^#[0-9a-fA-F]{6}$/.test(u.get('c') || '') ? u.get('c') : '';
  return { name, av, col };
}

// Security events go to Workers Logs (turn on in wrangler.toml / dashboard). Never log tokens, emails or names.
export function log(ev, d = {}) { try { console.log(JSON.stringify({ sec: ev, ...d })); } catch (e) { } }

// ---------------- App Check for the server's own Firestore read ----------------
// Once App Check is enforced for Firestore, reads need an App Check token. Set the worker secret APPCHECK_DEBUG_TOKEN
// (a debug token made in Firebase console > App Check > Apps > Manage debug tokens) and the worker exchanges it here.
const FB_API_KEY = 'AIzaSyB5DG4cgQquLbpxz2xY9ozNURMQTRa4sbE', FB_APP_ID = '1:603452987332:web:43d732346f113f308df691', FB_PROJECT_NO = '603452987332';
let AC = null, AC_EXP = 0;
async function appCheckHeader(env) {
  if (!env || !env.APPCHECK_DEBUG_TOKEN) return {};
  if (!AC || now() > AC_EXP) {
    try {
      const r = await fetch(`https://firebaseappcheck.googleapis.com/v1/projects/${FB_PROJECT_NO}/apps/${FB_APP_ID}:exchangeDebugToken?key=${FB_API_KEY}`, { method: 'POST', headers: { 'content-type': 'application/json', referer: 'https://jsmu.app/' }, body: JSON.stringify({ debugToken: env.APPCHECK_DEBUG_TOKEN }) });
      if (!r.ok) { log('appcheck_fail', { status: r.status }); return {}; }
      const d = await r.json(); AC = d.token; AC_EXP = now() + Math.max(60, (parseInt(d.ttl, 10) || 3600) - 300) * 1000;
    } catch (e) { return {}; }
  }
  return AC ? { 'X-Firebase-AppCheck': AC } : {};
}

// ---------------- hidden questions (admin "Remove from site") ----------------
let HID = new Set(), HID_AT = 0;
async function hidden(env) {
  if (now() - HID_AT < 600e3) return HID;
  HID_AT = now();
  try {
    const r = await fetch(`https://firestore.googleapis.com/v1/projects/${PROJECT}/databases/(default)/documents/config/mcq`, { headers: await appCheckHeader(env) });
    if (r.ok) { const d = await r.json(); const v = d.fields && d.fields.hidden && d.fields.hidden.arrayValue && d.fields.hidden.arrayValue.values || []; HID = new Set(v.map(x => Number(x.integerValue ?? x.doubleValue))); }
  } catch (e) { }
  return HID;
}

// ---------------- settings ----------------
const DEF = { n: 10, tpq: 15, mod: 'all', diff: 'mixed', type: 'mixed' };
function cleanSettings(s = {}, yr = 1) {
  return {
    n: [5, 10, 15, 20].includes(+s.n) ? +s.n : DEF.n,
    tpq: [10, 15, 20, 30].includes(+s.tpq) ? +s.tpq : DEF.tpq,
    mod: YRS[yrOf(yr)].mods.includes(s.mod) ? s.mod : 'all',
    diff: ['easy', 'medium', 'hard', 'mixed'].includes(s.diff) ? s.diff : 'mixed',
    type: ['clinical', 'conceptual', 'mixed'].includes(s.type) ? s.type : 'mixed',
  };
}
function shuffle(a, rnd = Math.random) { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1));[a[i], a[j]] = [a[j], a[i]]; } return a; }
async function pickQuestions(s, env, yr) {
  const hid = await hidden(env), BANK = (await loadBank(env, yr)).list;
  let pool = BANK.filter(r => !hid.has(r[0]) && (s.mod === 'all' || r[1] === s.mod) && (s.type === 'mixed' || (s.type === 'clinical' ? r[7] === 1 : r[7] === 0)));
  if (pool.length < s.n) pool = BANK.filter(r => !hid.has(r[0]) && (s.mod === 'all' || r[1] === s.mod));
  // some past papers repeat a question word for word: one battle never asks it twice
  const stems = new Set(); pool = shuffle(pool).filter(r => !stems.has(r[3]) && stems.add(r[3]));
  const lab = { easy: ['E'], medium: ['M'], hard: ['H', 'M'] }[s.diff];
  let out = [];
  if (lab) { for (const L of lab) out = out.concat(shuffle(pool.filter(r => r[8] === L && !out.includes(r)))); out = out.slice(0, s.n); }
  if (out.length < s.n) out = out.concat(shuffle(pool.filter(r => !out.includes(r))).slice(0, s.n - out.length));
  return out.slice(0, s.n).map(r => r[0]);
}

// ================= Worker entry =================
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === 'OPTIONS') return new Response(null, { headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*' } });
    if (url.pathname === '/' || url.pathname === '/health') {
      const q = {}; for (const y of Object.keys(YRS)) { try { q[y] = (await loadBank(env, y)).list.length; } catch (e) { q[y] = 0; } }
      return json({ ok: true, service: 'jsmu.app battle', questions: q[1], byYear: q });
    }
    const yp = url.pathname.match(/^\/y(\d)(\/(?:hub|room\/[A-Z0-9]{6}))$/), yr = yp ? +yp[1] : 1;
    const m = (yp ? yp[2] : url.pathname).match(/^\/(hub|room\/([A-Z0-9]{6})|study|sroom\/([A-Z0-9]{6}))$/);
    if (!m || !YRS[yr]) return json({ error: 'not found' }, 404);
    if (req.headers.get('Upgrade') !== 'websocket') return json({ error: 'websocket only' }, 426);
    const origin = req.headers.get('Origin') || '';
    if (env.DEV_AUTH !== '1' && !ORIGINS.some(r => r.test(origin))) { log('reject_origin', { origin: origin.slice(0, 80), path: url.pathname }); return json({ error: 'origin' }, 403); }
    const proto = (req.headers.get('Sec-WebSocket-Protocol') || '').split(',').map(s => s.trim());
    const tok = proto[0] === 'jsmu.v1' ? proto[1] : url.searchParams.get('token');
    let who = null; try { who = await verifyToken(tok, env); } catch (e) { }
    if (!who) { log('reject_token', { path: url.pathname, has: !!tok }); return json({ error: 'auth' }, 401); }
    const id = cleanId(url.searchParams, who.email);
    const h = new Headers(req.headers); h.set('X-Uid', who.uid); h.set('X-Name', encodeURIComponent(id.name)); h.set('X-Av', encodeURIComponent(id.av)); h.set('X-Col', id.col); h.set('X-Email', who.email || ''); h.set('X-Yr', String(yr));
    const fwd = new Request(req.url, { headers: h, method: 'GET' });
    const stub = m[3] ? env.SROOM.get(env.SROOM.idFromName(m[3])) : m[1] === 'study' ? env.SHUB.get(env.SHUB.idFromName('shub')) : m[2] ? env.ROOM.get(env.ROOM.idFromName(m[2])) : hubOf(env, yr);
    return stub.fetch(fwd);
  }
};
function idFrom(req) { return { uid: req.headers.get('X-Uid'), name: decodeURIComponent(req.headers.get('X-Name') || 'Student'), av: decodeURIComponent(req.headers.get('X-Av') || ''), col: req.headers.get('X-Col') || '', yr: yrOf(req.headers.get('X-Yr')) }; }
function wsPair(req) { const p = new WebSocketPair(); const proto = (req.headers.get('Sec-WebSocket-Protocol') || '').split(',')[0].trim(); const hdr = proto === 'jsmu.v1' ? { 'Sec-WebSocket-Protocol': 'jsmu.v1' } : {}; return { client: p[0], server: p[1], hdr }; }
const CODE_CH = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const newCode = () => Array.from(crypto.getRandomValues(new Uint8Array(6)), b => CODE_CH[b % CODE_CH.length]).join('');

// ================= HUB =================
export class Hub extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS players(uid TEXT PRIMARY KEY,name TEXT,av TEXT,col TEXT,rating REAL DEFAULT 1200,n INT DEFAULT 0,wins INT DEFAULT 0,losses INT DEFAULT 0,draws INT DEFAULT 0,streak INT DEFAULT 0,best INT DEFAULT 0,xp INT DEFAULT 0,correct INT DEFAULT 0,answered INT DEFAULT 0,anat INT DEFAULT 0,phys INT DEFAULT 0,seen INT DEFAULT 0);
      CREATE TABLE IF NOT EXISTS modr(uid TEXT,mod TEXT,rating REAL DEFAULT 1200,n INT DEFAULT 0,wins INT DEFAULT 0,PRIMARY KEY(uid,mod));
      CREATE TABLE IF NOT EXISTS battles(id TEXT PRIMARY KEY,mode TEXT,mod TEXT,ts INT,players TEXT,counted INT);
      CREATE TABLE IF NOT EXISTS bp(bid TEXT,uid TEXT,rank INT,score INT,correct INT,answered INT,qn INT,rb REAL,ra REAL,xp INT,win INT,ts INT,mode TEXT,mod TEXT,opp TEXT,PRIMARY KEY(bid,uid));
      CREATE INDEX IF NOT EXISTS bp_uid ON bp(uid,ts); CREATE INDEX IF NOT EXISTS bp_ts ON bp(ts);
      CREATE TABLE IF NOT EXISTS badges(uid TEXT,badge TEXT,ts INT,PRIMARY KEY(uid,badge));
      CREATE TABLE IF NOT EXISTS invites(id TEXT PRIMARY KEY,frm TEXT,fname TEXT,fav TEXT,fcol TEXT,too TEXT,code TEXT,settings TEXT,ts INT,status TEXT);
      CREATE TABLE IF NOT EXISTS queue(uid TEXT PRIMARY KEY,mod TEXT,rating REAL,ts INT);
      CREATE INDEX IF NOT EXISTS battles_p ON battles(players,ts); CREATE INDEX IF NOT EXISTS inv_too ON invites(too,ts); CREATE INDEX IF NOT EXISTS inv_frm ON invites(frm,ts); CREATE INDEX IF NOT EXISTS players_seen ON players(seen);
      CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT);
      CREATE TABLE IF NOT EXISTS seasons(id TEXT PRIMARY KEY,start INT,ends INT,players INT);
      CREATE TABLE IF NOT EXISTS arch(season TEXT,uid TEXT,rank INT,name TEXT,av TEXT,col TEXT,rating REAL,n INT,wins INT,losses INT,draws INT,best INT,xp INT,correct INT,answered INT,PRIMARY KEY(season,uid));
      CREATE INDEX IF NOT EXISTS arch_uid ON arch(uid);
      CREATE TABLE IF NOT EXISTS arch_mod(season TEXT,uid TEXT,mod TEXT,rating REAL,n INT,wins INT,PRIMARY KEY(season,uid,mod));`);
    this.cache = new Map();
  }
  // Leaderboard queries read many rows, so each result is shared by everyone for 45 seconds.
  cached(key, f) { const c = this.cache.get(key); if (c && now() - c.at < 45e3) return c.v; const v = f(); this.cache.set(key, { at: now(), v }); return v; }
  // ---------- seasons ----------
  season() { if (this.sea === undefined) { const r = this.sql.exec(`SELECT v FROM meta WHERE k='season'`).toArray()[0]; this.sea = r ? JSON.parse(r.v) : null; } return this.sea; }
  seasonInfo() { return { season: this.season(), players: this.sql.exec('SELECT COUNT(*) c FROM players WHERE n>0').one().c, past: this.sql.exec('SELECT * FROM seasons ORDER BY ends DESC').toArray() }; }
  // Ends the running season and starts a new one. Final standings are copied to arch/arch_mod first, in the same transaction as the
  // reset, so either both happen or neither. Battle history, badges and best streaks are never touched. Repeating it changes nothing.
  seasonStart(id, prev) {
    const cur = this.season(); if (cur && cur.id === id) return { ...this.seasonInfo(), already: true };
    prev = cur ? cur.id : prev;
    if (!SEASON.test(id) || !SEASON.test(prev) || id <= prev) throw new Error('The new session must come after the last one');
    if (this.sql.exec('SELECT 1 FROM seasons WHERE id IN (?,?)', id, prev).toArray().length) throw new Error('That session has already been archived');
    const t = now(), next = { id, at: t };
    this.ctx.storage.transactionSync(() => {
      this.sql.exec(`INSERT INTO arch SELECT ?,uid,RANK() OVER (ORDER BY (n<10),rating DESC),name,av,col,rating,n,wins,losses,draws,best,xp,correct,answered FROM players WHERE n>0`, prev);
      this.sql.exec('INSERT INTO arch_mod SELECT ?,uid,mod,rating,n,wins FROM modr', prev);
      this.sql.exec('INSERT INTO seasons SELECT ?,?,?,COUNT(*) FROM arch WHERE season=?', prev, cur ? cur.at : 0, t, prev);
      this.sql.exec('UPDATE players SET rating=1200,n=0,wins=0,losses=0,draws=0,streak=0,xp=0,correct=0,answered=0 WHERE n>0 OR xp>0 OR rating!=1200');
      this.sql.exec('DELETE FROM modr'); this.sql.exec('DELETE FROM queue');
      this.sql.exec(`INSERT OR REPLACE INTO meta VALUES('season',?)`, JSON.stringify(next));
    });
    this.sea = next; this.cache.clear(); log('season_start', { id, prev });
    return this.seasonInfo();
  }
  // ---------- sockets ----------
  async fetch(req) {
    const me = idFrom(req); const { client, server, hdr } = wsPair(req);
    me.adm = ADMINS.includes(req.headers.get('X-Email') || '');
    this.ctx.acceptWebSocket(server, [me.uid]);
    server.serializeAttachment(me);
    this.upsert(me);
    return new Response(null, { status: 101, webSocket: client, headers: hdr });
  }
  upsert(me) {
    this.sql.exec(`INSERT INTO players(uid,name,av,col,seen) VALUES(?,?,?,?,?) ON CONFLICT(uid) DO UPDATE SET name=excluded.name,av=excluded.av,col=excluded.col,seen=excluded.seen`, me.uid, me.name, me.av, me.col, now());
  }
  socks(uid) { return this.ctx.getWebSockets(uid); }
  send(uid, msg) { const s = JSON.stringify(msg); for (const w of this.socks(uid)) { try { w.send(s); } catch (e) { } } }
  online() { const u = new Set(); for (const w of this.ctx.getWebSockets()) { const a = w.deserializeAttachment(); if (a) u.add(a.uid); } return u; }
  player(uid) { return this.sql.exec('SELECT * FROM players WHERE uid=?', uid).toArray()[0] || null; }
  async webSocketMessage(ws, raw) {
    const me = ws.deserializeAttachment(); if (!me) return;
    let m; try { m = JSON.parse(raw); } catch (e) { return; }
    if (typeof raw === 'string' && raw.length > 4000) return;
    const reply = d => { try { ws.send(JSON.stringify({ rid: m.rid, ...d })); } catch (e) { } };
    try {
      switch (m.t) {
        case 'hello': {
          const p = this.player(me.uid);
          const inv = this.sql.exec(`SELECT * FROM invites WHERE too=? AND status='pending' AND ts>?`, me.uid, now() - 600e3).toArray();
          reply({ t: 'hello', yr: yrOf(me.yr), season: this.season(), me: this.pub(p), online: this.online().size, invites: inv.map(this.invPub) });
          break;
        }
        case 'stats': reply({ t: 'stats', ...this.stats(me.uid) }); break;
        case 'lb': reply({ t: 'lb', kind: m.kind, mod: m.mod, rows: this.leaderboard(m.kind, m.mod, me.uid, yrOf(me.yr)) }); break;
        case 'season_info': case 'season_start': case 'season_lb': {
          if (!me.adm) return reply({ t: 'error', msg: 'Admins only' });
          if (m.t === 'season_info') reply({ t: m.t, yr: yrOf(me.yr), ...this.seasonInfo() });
          else if (m.t === 'season_lb') reply({ t: m.t, rows: this.sql.exec('SELECT * FROM arch WHERE season=? ORDER BY rank LIMIT 2000', String(m.season || '')).toArray().map(r => ({ ...r, rating: Math.round(r.rating) })) });
          else { let d; try { d = this.seasonStart(String(m.id || ''), String(m.prev || '')); } catch (e) { return reply({ t: 'error', msg: e.message }); } reply({ t: m.t, yr: yrOf(me.yr), ...d }); }
          break;
        }
        case 'search': reply({ t: 'search', rows: this.search(String(m.q || ''), me.uid) }); break;
        case 'queue': await this.enqueue(me, m.mod, yrOf(me.yr)); break;
        case 'unqueue': this.sql.exec('DELETE FROM queue WHERE uid=?', me.uid); reply({ t: 'unqueued' }); break;
        case 'create': {
          const code = await this.makeRoom({ yr: yrOf(me.yr), mode: m.group ? 'group' : 'private', host: me.uid, settings: cleanSettings(m.settings, me.yr), allowed: null, max: m.group ? 10 : 10 });
          reply({ t: 'goto', code }); break;
        }
        case 'invite': {
          const to = String(m.to || ''); if (!to || to === me.uid) return reply({ t: 'error', msg: "You can't challenge yourself" });
          const tp = this.player(to); if (!tp) return reply({ t: 'error', msg: 'That student has not opened Battle Mode yet' });
          const recent = this.sql.exec(`SELECT COUNT(*) c FROM invites WHERE frm=? AND ts>?`, me.uid, now() - 60e3).one().c;
          if (recent >= 5) return reply({ t: 'error', msg: 'Slow down: too many challenges in a minute' });
          const settings = cleanSettings(m.settings, me.yr);
          const code = await this.makeRoom({ yr: yrOf(me.yr), mode: 'friend', host: me.uid, settings, allowed: [me.uid, to], max: 2 });
          const id = newCode() + newCode();
          this.sql.exec(`INSERT INTO invites VALUES(?,?,?,?,?,?,?,?,?,'pending')`, id, me.uid, me.name, me.av, me.col, to, code, JSON.stringify(settings), now());
          const inv = this.invPub(this.sql.exec('SELECT * FROM invites WHERE id=?', id).one());
          this.send(to, { t: 'invite', invite: inv });
          reply({ t: 'goto', code, invite: inv, online: this.online().has(to) }); break;
        }
        case 'invite_reply': {
          const inv = this.sql.exec(`SELECT * FROM invites WHERE id=? AND too=?`, String(m.id || ''), me.uid).toArray()[0];
          if (!inv || inv.status !== 'pending') return reply({ t: 'error', msg: 'That challenge has expired' });
          const st = m.accept ? 'accepted' : 'declined';
          this.sql.exec('UPDATE invites SET status=? WHERE id=?', st, inv.id);
          this.send(inv.frm, { t: 'invite_status', id: inv.id, status: st, name: me.name });
          if (m.accept) reply({ t: 'goto', code: inv.code }); else reply({ t: 'ok' });
          break;
        }
        case 'ping': reply({ t: 'pong', ts: now(), online: this.online().size }); break;
      }
    } catch (e) { reply({ t: 'error', msg: 'Something went wrong. Please try again' }); }
  }
  async webSocketClose(ws) { const me = ws.deserializeAttachment(); if (me && this.socks(me.uid).filter(w => w !== ws && w.readyState === 1).length === 0) this.sql.exec('DELETE FROM queue WHERE uid=?', me.uid); try { ws.close(); } catch (e) { } }
  async webSocketError(ws) { return this.webSocketClose(ws); }
  invPub(i) { return { id: i.id, from: i.frm, name: i.fname, av: i.fav, col: i.fcol, code: i.code, settings: JSON.parse(i.settings), ts: i.ts }; }
  pub(p) { if (!p) return null; const { uid, name, av, col, rating, n, wins, losses, draws, streak, best, xp } = p; return { uid, name, av, col, rating: Math.round(rating), prov: n < 10, n, wins, losses, draws, streak, best, xp, wr: n ? Math.round(wins / n * 100) : 0 }; }
  // ---------- rooms ----------
  async makeRoom(o) {
    for (let k = 0; k < 5; k++) {
      const code = newCode(); const stub = this.env.ROOM.get(this.env.ROOM.idFromName(code));
      const ok = await stub.init({ code, ...o, ratings: Object.fromEntries((o.allowed || [o.host]).map(u => [u, Math.round((this.player(u) || { rating: 1200 }).rating)])) });
      if (ok) return code;
    }
    throw new Error('room');
  }
  rating(uid) { const p = this.player(uid); return p ? Math.round(p.rating) : 1200; }
  // ---------- quick match ----------
  async enqueue(me, mod, yr) {
    mod = YRS[yr].mods.includes(mod) ? mod : 'all';
    const r = this.rating(me.uid), t = now();
    this.sql.exec('DELETE FROM queue WHERE ts<?', t - 120e3);
    const live = this.online();
    const cand = this.sql.exec('SELECT * FROM queue WHERE uid!=?', me.uid).toArray().filter(q => live.has(q.uid) && (q.mod === mod || q.mod === 'all' || mod === 'all'));
    // rating window widens the longer the other student has waited
    let best = null, bd = 1e9;
    for (const q of cand) { const win = 150 + (t - q.ts) / 1000 * 40, d = Math.abs(q.rating - r); if (d <= win && d < bd) { best = q; bd = d; } }
    if (!best && cand.length) { const old = cand.sort((a, b) => a.ts - b.ts)[0]; if (t - old.ts > 8000) best = old; }
    if (!best) { this.sql.exec('INSERT OR REPLACE INTO queue VALUES(?,?,?,?)', me.uid, mod, r, t); this.send(me.uid, { t: 'queued', online: live.size }); return; }
    this.sql.exec('DELETE FROM queue WHERE uid IN (?,?)', me.uid, best.uid);
    const m2 = best.mod !== 'all' ? best.mod : mod;
    const code = await this.makeRoom({ yr, mode: 'quick', host: null, settings: cleanSettings({ n: 10, tpq: 15, mod: m2, diff: 'mixed', type: 'mixed' }, yr), allowed: [me.uid, best.uid], max: 2 });
    this.send(me.uid, { t: 'matched', code }); this.send(best.uid, { t: 'matched', code });
  }
  // ---------- results (called by Room, the only place scores come from) ----------
  async record(b) {
    const exists = this.sql.exec('SELECT id FROM battles WHERE id=?', b.id).toArray()[0];
    if (exists) return this.sql.exec('SELECT uid,rb,ra,xp FROM bp WHERE bid=?', b.id).toArray().reduce((o, r) => (o[r.uid] = { rb: Math.round(r.rb), ra: Math.round(r.ra), xp: r.xp, badges: [] }, o), {});
    const t = now(), P = b.players; const uids = P.map(p => p.uid);
    for (const p of P) this.upsert({ uid: p.uid, name: p.name, av: p.av, col: p.col });
    // anti-farming: same group more than 3 times in 24 h, or a solo-AFK opponent, earns nothing
    const key = uids.slice().sort().join(',');
    const rep = this.sql.exec(`SELECT COUNT(*) c FROM battles WHERE players=? AND ts>? AND counted=1`, key, t - 86400e3).one().c;
    const active = P.filter(p => p.answered >= Math.ceil(b.qn * 0.3) || p.left);
    const counted = P.length >= 2 && rep < 3 && active.length >= 2 ? 1 : 0;
    this.sql.exec('INSERT INTO battles VALUES(?,?,?,?,?,?)', b.id, b.mode, b.mod, t, key, counted);
    const R = {}; for (const p of P) { const pl = this.player(p.uid); R[p.uid] = { r: pl.rating, n: pl.n, mr: (this.sql.exec('SELECT rating FROM modr WHERE uid=? AND mod=?', p.uid, b.mod).toArray()[0] || { rating: 1200 }).rating }; }
    const out = {};
    const today = new Date(); today.setUTCHours(0, 0, 0, 0);
    for (const p of P) {
      const opp = P.filter(q => q.uid !== p.uid);
      let S = 0, E = 0, ms = 0, me_ = 0;
      for (const q of opp) {
        const s = p.score > q.score ? 1 : p.score === q.score ? 0.5 : 0; const s2 = q.left && !p.left ? 1 : p.left && !q.left ? 0 : s;
        S += s2; E += 1 / (1 + Math.pow(10, (R[q.uid].r - R[p.uid].r) / 400)); me_ += 1 / (1 + Math.pow(10, (R[q.uid].mr - R[p.uid].mr) / 400)); ms += s2;
      }
      const k = opp.length || 1; S /= k; E /= k; me_ /= k; ms /= k;
      const K = R[p.uid].n < 10 ? 48 : 24;
      const dR = counted ? Math.round(K * (S - E)) : 0;
      const win = p.rank === 1 && !p.left && opp.length && opp.every(q => p.score > q.score || q.left) ? 1 : 0;
      const draw = !win && opp.length && opp.every(q => q.score === p.score) && !p.left ? 1 : 0;
      const pl = this.player(p.uid);
      const streak = win ? pl.streak + 1 : draw ? pl.streak : 0;
      // XP: participation + correct answers + win + streak + beating stronger opponents, capped per day
      let xp = 0;
      if (counted && (p.answered >= Math.ceil(b.qn * 0.3))) {
        const avgOpp = opp.reduce((a, q) => a + R[q.uid].r, 0) / k;
        xp = 10 + 2 * p.correct + (win ? 20 : (P.length > 2 && p.rank <= 3 ? 10 : 0)) + (win ? Math.min(25, 5 * (streak - 1)) : 0) + (win && avgOpp >= R[p.uid].r + 100 ? 10 : 0);
        const todayXp = this.sql.exec('SELECT COALESCE(SUM(xp),0) s FROM bp WHERE uid=? AND ts>=?', p.uid, today.getTime()).one().s;
        xp = clamp(xp, 0, Math.max(0, 300 - todayXp));
      }
      const ra = Math.max(100, R[p.uid].r + dR);
      const sub = p.subj || {};
      this.sql.exec(`UPDATE players SET rating=?,n=n+?,wins=wins+?,losses=losses+?,draws=draws+?,streak=?,best=MAX(best,?),xp=xp+?,correct=correct+?,answered=answered+?,anat=anat+?,phys=phys+? WHERE uid=?`,
        ra, counted, counted ? win : 0, counted && !win && !draw ? 1 : 0, counted ? draw : 0, counted ? streak : pl.streak, streak, xp, p.correct, p.answered, sub.Anatomy || 0, sub.Physiology || 0, p.uid);
      if (counted && b.mod !== 'all') this.sql.exec(`INSERT INTO modr(uid,mod,rating,n,wins) VALUES(?,?,?,1,?) ON CONFLICT(uid,mod) DO UPDATE SET rating=MAX(100,rating+?),n=n+1,wins=wins+?`, p.uid, b.mod, Math.max(100, 1200 + Math.round(K * (ms - me_))), win, Math.round(K * (ms - me_)), win);
      this.sql.exec('INSERT INTO bp VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', b.id, p.uid, p.rank, p.score, p.correct, p.answered, b.qn, R[p.uid].r, ra, xp, win, t, b.mode, b.mod, JSON.stringify(opp.map(q => ({ uid: q.uid, name: q.name, score: q.score }))));
      // badges
      const np = this.player(p.uid), got = [];
      const give = (id, cond) => { if (cond && !this.sql.exec('SELECT 1 FROM badges WHERE uid=? AND badge=?', p.uid, id).toArray().length) { this.sql.exec('INSERT INTO badges VALUES(?,?,?)', p.uid, id, t); got.push(id); } };
      if (counted) {
        give('first_win', np.wins >= 1); give('streak5', np.streak >= 5); give('perfect', b.qn >= 10 && p.correct === b.qn);
        give('anatomy', np.anat >= 50); give('physiology', np.phys >= 50); give('champion', np.rating >= 1500 && np.n >= 20);
      }
      out[p.uid] = { rb: Math.round(R[p.uid].r), ra: Math.round(ra), dr: Math.round(ra) - Math.round(R[p.uid].r), xp, prov: np.n < 10, badges: got, counted, streak: np.streak };
    }
    return out;
  }
  // ---------- read models ----------
  stats(uid) {
    const p = this.player(uid);
    const hist = this.sql.exec('SELECT bid,rank,score,correct,qn,rb,ra,xp,win,ts,mode,mod,opp FROM bp WHERE uid=? ORDER BY ts DESC LIMIT 20', uid).toArray().map(h => ({ ...h, opp: JSON.parse(h.opp || '[]'), dr: Math.round(h.ra - h.rb) }));
    const badges = this.sql.exec('SELECT badge,ts FROM badges WHERE uid=?', uid).toArray();
    const all = this.cached('ratings', () => this.sql.exec('SELECT uid,rating FROM players WHERE n>0').toArray());
    const rank = p ? all.filter(x => x.uid !== uid && x.rating > p.rating).length + 1 : null;
    const past = this.sql.exec('SELECT season,rank,rating,n,wins,xp FROM arch WHERE uid=? ORDER BY season DESC LIMIT 6', uid).toArray().map(r => ({ ...r, rating: Math.round(r.rating) }));
    return { me: this.pub(p), season: this.season(), past, hist, badges, rank: p && p.n ? rank : null, online: this.online().size };
  }
  leaderboard(kind, mod, uid, yr) {
    const live = this.online(); const mark = r => ({ ...r, rating: Math.round(r.rating || 0), on: live.has(r.uid), prov: (r.n || 0) < 10, wr: r.n ? Math.round((r.wins || 0) / r.n * 100) : 0 });
    if (kind === 'weekly' || kind === 'monthly') {
      const since = Math.max(now() - (kind === 'weekly' ? 7 : 30) * 86400e3, (this.season() || { at: 0 }).at);
      return this.cached(kind, () => this.sql.exec(`SELECT p.uid,p.name,p.av,p.col,p.rating,p.streak,COUNT(*) n,SUM(b.win) wins,SUM(b.xp) pts FROM bp b JOIN players p ON p.uid=b.uid WHERE b.ts>? GROUP BY b.uid ORDER BY pts DESC,wins DESC LIMIT 50`, since).toArray()).map(mark);
    }
    if (kind === 'mod' && YRS[yr].mods.includes(mod)) return this.cached('mod' + mod, () => this.sql.exec(`SELECT p.uid,p.name,p.av,p.col,m.rating,m.n,m.wins,p.streak FROM modr m JOIN players p ON p.uid=m.uid WHERE m.mod=? ORDER BY m.rating DESC LIMIT 50`, mod).toArray()).map(mark);
    if (kind === 'friends') {
      const ids = new Set([uid]); for (const r of this.sql.exec('SELECT opp FROM bp WHERE uid=? ORDER BY ts DESC LIMIT 200', uid)) for (const o of JSON.parse(r.opp || '[]')) ids.add(o.uid);
      const arr = [...ids]; if (!arr.length) return [];
      return this.sql.exec(`SELECT uid,name,av,col,rating,n,wins,streak FROM players WHERE uid IN (${arr.map(() => '?').join(',')}) ORDER BY rating DESC LIMIT 100`, ...arr).toArray().map(mark);
    }
    return this.cached('global', () => this.sql.exec('SELECT uid,name,av,col,rating,n,wins,streak FROM players WHERE n>0 ORDER BY (n<10),rating DESC LIMIT 50').toArray()).map(mark);
  }
  search(q, uid) {
    q = q.replace(/[%_]/g, '').trim().slice(0, 30); const live = this.online();
    const rows = q ? this.sql.exec(`SELECT uid,name,av,col,rating,n FROM players WHERE uid!=? AND name LIKE ? ORDER BY seen DESC LIMIT 20`, uid, '%' + q + '%').toArray()
      : this.sql.exec(`SELECT uid,name,av,col,rating,n FROM players WHERE uid!=? ORDER BY seen DESC LIMIT 20`, uid).toArray();
    return rows.map(r => ({ ...r, rating: Math.round(r.rating), on: live.has(r.uid), prov: r.n < 10 }));
  }
}

// ================= ROOM =================
const REVEAL_MS = 2600, COUNT_MS = 3500, GRACE_MS = 400, LOBBY_TTL = 15 * 60e3;
export class Room extends DurableObject {
  // Sockets hibernate: a room that is waiting in its lobby or showing results costs nothing. A running battle stays awake through its timer.
  // Client pings are answered by the platform, so they do not wake the room.
  constructor(ctx, env) {
    super(ctx, env); this.S = null; this.timer = null;
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('{"t":"ping"}', '{"t":"pong"}'));
    this.ready = ctx.blockConcurrencyWhile(async () => { this.S = (await ctx.storage.get('S')) || null; });
  }
  get yr() { return yrOf(this.S && this.S.yr); }
  q(id) { return BANKS[this.yr].by.get(id); }
  live() { return !!this.S && ['countdown', 'q', 'reveal'].includes(this.S.phase); }
  save() { return this.ctx.storage.put('S', this.S); }
  async init(o) {
    await this.ready;
    if (this.S) return false; // code already used
    this.S = { code: o.code, yr: yrOf(o.yr), mode: o.mode, host: o.host, settings: o.settings, allowed: o.allowed, max: o.max || 10, ratings: o.ratings || {}, phase: 'lobby', players: {}, order: [], qs: [], qi: -1, created: now(), id: o.code + '-' + now().toString(36), rematch: {} };
    await this.save(); await this.ctx.storage.setAlarm(now() + LOBBY_TTL); return true;
  }
  async fetch(req) {
    await this.ready;
    const me = idFrom(req); const { client, server, hdr } = wsPair(req);
    const fail = (msg) => { this.ctx.acceptWebSocket(server, ['x']); server.send(JSON.stringify({ t: 'denied', msg })); server.close(4000, 'denied'); return new Response(null, { status: 101, webSocket: client, headers: hdr }); };
    const S = this.S;
    if (!S || S.phase === 'expired') return fail('This battle code does not exist or has expired');
    if (this.yr !== me.yr) return fail(`This is a ${YRS[this.yr].name} battle. Switch to ${YRS[this.yr].name} to join it`);
    try { await loadBank(this.env, this.yr); } catch (e) { return fail('Battle questions are loading. Try again in a moment'); }
    const p = S.players[me.uid];
    if (!p) {
      if (S.allowed && !S.allowed.includes(me.uid)) return fail('This is a private challenge between two other students');
      if (S.phase !== 'lobby') return fail('This battle has already started');
      if (S.order.length >= S.max) return fail('This battle is full');
      S.players[me.uid] = { uid: me.uid, name: me.name, av: me.av, col: me.col, score: 0, ans: {}, on: true, left: false, rematch: false, rating: S.ratings[me.uid] || null };
      S.order.push(me.uid);
      if (!S.host) S.host = me.uid;
    } else { p.on = true; p.left = false; Object.assign(p, { name: me.name, av: me.av, col: me.col }); }
    for (const w of this.ctx.getWebSockets(me.uid)) { try { w.close(4001, 'replaced'); } catch (e) { } }
    this.ctx.acceptWebSocket(server, [me.uid]); server.serializeAttachment({ uid: me.uid });
    await this.save();
    this.sendTo(me.uid, { t: 'welcome', you: me.uid, room: this.pubRoom(), q: this.curQ(me.uid), now: now(), startAt: S.startAt || null, done: S.phase === 'done' && S.result ? { id: S.id, ...S.result } : null });
    this.broadcast({ t: 'room', room: this.pubRoom() }, me.uid);
    // quick and friend battles start as soon as both students are in
    if (S.phase === 'lobby' && S.allowed && S.order.length === S.allowed.length) this.start();
    if (S.phase !== 'lobby' && S.phase !== 'done' && !this.timer) this.resume();
    return new Response(null, { status: 101, webSocket: client, headers: hdr });
  }
  pubRoom() {
    const S = this.S;
    return { code: S.code, mode: S.mode, host: S.host, settings: S.settings, phase: S.phase, qi: S.qi, qn: S.qs.length || S.settings.n, max: S.max, private: !!S.allowed,
      players: S.order.map(u => { const p = S.players[u]; return { uid: u, name: p.name, av: p.av, col: p.col, score: p.score, on: p.on, left: p.left, rating: p.rating, answered: S.qi >= 0 ? p.ans[S.qi] !== undefined : false, rematch: p.rematch }; }) };
  }
  socks(uid) { return this.ctx.getWebSockets(uid).filter(w => w.readyState === 1); }
  sendTo(uid, msg) { const t = JSON.stringify(msg); for (const w of this.socks(uid)) { try { w.send(t); } catch (e) { } } }
  broadcast(msg, except) { for (const u of this.S.order) if (u !== except) this.sendTo(u, msg); }
  curQ(uid) {
    const S = this.S; if (S.phase !== 'q' && S.phase !== 'reveal') return null;
    const r = this.q(S.qs[S.qi]); const ord = S.perm[S.qi];
    const base = { i: S.qi, n: S.qs.length, q: r[3], opts: ord.map(k => r[4][k]), mod: r[1], subj: r[2], openAt: S.openAt, closeAt: S.closeAt, mine: S.players[uid] && S.players[uid].ans[S.qi] ? S.players[uid].ans[S.qi].c : null };
    if (S.phase === 'reveal') Object.assign(base, this.revealData());
    return base;
  }
  async webSocketMessage(ws, raw) {
    const a = ws.deserializeAttachment(); if (!a || !this.S) return;
    await loadBank(this.env, this.yr);
    if (this.live() && !this.timer) this.resume(); // the room was restarted in the middle of a battle
    return this.onMsg(a.uid, ws, raw);
  }
  async webSocketClose(ws) { const a = ws.deserializeAttachment(); try { ws.close(); } catch (e) { } if (a && this.S) return this.onClose(a.uid, ws); }
  async webSocketError(ws) { return this.webSocketClose(ws); }
  async onMsg(uid, ws, raw) {
    if (typeof raw !== 'string' || raw.length > 2000) return;
    let m; try { m = JSON.parse(raw); } catch (e) { return; }
    const S = this.S, p = S.players[uid]; if (!p) return;
    if (m.t === 'ping') return this.sendTo(uid, { t: 'pong', now: now(), c: m.c });
    if (m.t === 'settings' && S.phase === 'lobby' && S.host === uid && !S.allowed) { S.settings = cleanSettings(m.settings, this.yr); await this.save(); return this.broadcast({ t: 'room', room: this.pubRoom() }); }
    if (m.t === 'start' && S.phase === 'lobby' && S.host === uid) { if (S.order.filter(u => S.players[u].on).length < 2) return this.sendTo(uid, { t: 'error', msg: 'Wait for at least one more student to join' }); return this.start(); }
    if (m.t === 'kick' && S.phase === 'lobby' && S.host === uid && m.uid !== uid && S.players[m.uid]) { this.sendTo(m.uid, { t: 'denied', msg: 'The host removed you from this battle' }); this.drop(m.uid); await this.save(); return this.broadcast({ t: 'room', room: this.pubRoom() }); }
    if (m.t === 'ans') return this.answer(uid, m);
    if (m.t === 'leave') { if (S.phase === 'lobby') { this.drop(uid); if (S.host === uid) S.host = S.order[0] || null; } else if (S.phase !== 'done') { p.left = true; p.on = false; this.afterAnswer(); } await this.save(); this.broadcast({ t: 'room', room: this.pubRoom() }); this.checkEmpty(); return; }
    if (m.t === 'rematch' && S.phase === 'done') return this.rematch(uid);
  }
  drop(uid) { const S = this.S; delete S.players[uid]; S.order = S.order.filter(u => u !== uid); for (const w of this.socks(uid)) { try { w.close(1000, 'left'); } catch (e) { } } }
  async onClose(uid, ws) {
    if (this.socks(uid).some(w => w !== ws)) return; // the student is still here on a newer connection
    const S = this.S, p = S.players[uid]; if (!p) return;
    p.on = false;
    if (S.phase === 'lobby' && !S.allowed) { this.drop(uid); if (S.host === uid) S.host = S.order[0] || null; }
    await this.save(); this.broadcast({ t: 'room', room: this.pubRoom() });
    if (S.phase === 'q') this.afterAnswer();
    this.checkEmpty();
  }
  checkEmpty() { const S = this.S; if (S.phase === 'done' || S.phase === 'expired') return; if (!S.order.some(u => S.players[u].on)) { this.ctx.storage.setAlarm(now() + (S.phase === 'lobby' ? 60e3 : 45e3)); } }
  async alarm() {
    await this.ready; const S = this.S; if (!S) return;
    if (this.live()) await loadBank(this.env, this.yr);
    if (S.phase === 'done') { S.phase = 'expired'; return this.save(); }
    const anyOn = S.order.some(u => S.players[u].on);
    if (S.phase === 'lobby' && (!anyOn || now() - S.created >= LOBBY_TTL - 1000)) { S.phase = 'expired'; this.broadcast({ t: 'denied', msg: 'This battle room expired' }); return this.save(); }
    if (S.phase !== 'lobby' && !anyOn) { await this.finish('abandoned'); return; }
    if (S.phase !== 'lobby' && S.phase !== 'expired') { await this.ctx.storage.setAlarm(now() + 5 * 60e3); if (!this.timer) this.resume(); }
  }
  // ---------- game flow (all timing on the server clock) ----------
  async start() {
    const S = this.S; if (S.phase !== 'lobby') return;
    const qs = await pickQuestions(S.settings, this.env, this.yr); if (S.phase !== 'lobby') return; S.qs = qs;
    S.perm = S.qs.map(id => shuffle([...Array(this.q(id)[4].length).keys()]));
    S.phase = 'countdown'; S.startAt = now() + COUNT_MS; S.qi = -1; S.started = now();
    for (const u of S.order) { S.players[u].score = 0; S.players[u].ans = {}; }
    await this.save(); await this.ctx.storage.setAlarm(now() + 10 * 60e3);
    this.broadcast({ t: 'countdown', startAt: S.startAt, now: now(), room: this.pubRoom() });
    this.at(S.startAt, () => this.openQ(0));
  }
  at(ts, fn) { clearTimeout(this.timer); this.timer = setTimeout(() => { this.timer = null; fn(); }, Math.max(0, ts - now())); }
  resume() {
    const S = this.S;
    if (S.phase === 'countdown') this.at(S.startAt, () => this.openQ(0));
    else if (S.phase === 'q') this.at(S.closeAt + GRACE_MS, () => this.reveal());
    else if (S.phase === 'reveal') this.at(S.revealAt + REVEAL_MS, () => this.next());
  }
  async openQ(i) {
    const S = this.S; S.phase = 'q'; S.qi = i; S.openAt = now() + 300; S.closeAt = S.openAt + S.settings.tpq * 1000;
    await this.save();
    for (const u of S.order) this.sendTo(u, { t: 'q', q: this.curQ(u), now: now(), room: this.pubRoom() });
    this.at(S.closeAt + GRACE_MS, () => this.reveal());
  }
  async answer(uid, m) {
    const S = this.S, p = S.players[uid], t = now();
    if (S.phase !== 'q' || m.i !== S.qi) return this.sendTo(uid, { t: 'ans_rej', i: m.i, msg: 'Too late for that question' });
    if (p.ans[S.qi] !== undefined) return this.sendTo(uid, { t: 'ans_rej', i: m.i, msg: 'You already answered' });
    if (t > S.closeAt + GRACE_MS) return this.sendTo(uid, { t: 'ans_rej', i: m.i, msg: "Time's up" });
    if (t < S.openAt - 50) return this.sendTo(uid, { t: 'ans_rej', i: m.i, msg: 'Wait for the question to appear' });
    const c = Number.isInteger(m.c) && m.c >= 0 && m.c < S.perm[S.qi].length ? m.c : -1; if (c < 0) return;
    const r = this.q(S.qs[S.qi]); const ok = S.perm[S.qi][c] === r[5];
    const el = clamp(t - S.openAt, 0, S.settings.tpq * 1000);
    const pts = ok ? 100 + Math.round(50 * (1 - el / (S.settings.tpq * 1000))) : 0;
    p.ans[S.qi] = { c, ok, el, pts }; p.score += pts;
    await this.save();
    this.sendTo(uid, { t: 'locked', i: S.qi, c });
    this.broadcast({ t: 'answered', i: S.qi, uid }, uid);
    this.afterAnswer();
  }
  afterAnswer() {
    const S = this.S; if (S.phase !== 'q') return;
    const act = S.order.filter(u => S.players[u].on && !S.players[u].left);
    if (S.mode !== 'group' && S.order.length === 2 && S.order.some(u => S.players[u].left)) { clearTimeout(this.timer); return this.finish('forfeit'); }
    if (act.length && act.every(u => S.players[u].ans[S.qi] !== undefined)) { clearTimeout(this.timer); this.at(now() + 400, () => this.reveal()); }
  }
  revealData() {
    const S = this.S, r = this.q(S.qs[S.qi]);
    return { correct: S.perm[S.qi].indexOf(r[5]), exp: r[6], results: S.order.map(u => { const a = S.players[u].ans[S.qi]; return { uid: u, c: a ? a.c : null, ok: !!(a && a.ok), pts: a ? a.pts : 0, el: a ? a.el : null, score: S.players[u].score }; }) };
  }
  async reveal() {
    const S = this.S; if (S.phase !== 'q') return;
    S.phase = 'reveal'; S.revealAt = now(); await this.save();
    this.broadcast({ t: 'reveal', i: S.qi, ...this.revealData(), room: this.pubRoom(), now: now() });
    this.at(S.revealAt + REVEAL_MS, () => this.next());
  }
  async next() {
    const S = this.S; if (S.phase !== 'reveal') return;
    const alive = S.order.filter(u => !S.players[u].left);
    if (S.qi + 1 >= S.qs.length || alive.length < 2) return this.finish(alive.length < 2 ? 'forfeit' : 'complete');
    this.openQ(S.qi + 1);
  }
  async finish(how) {
    const S = this.S; if (S.phase === 'done' || S.phase === 'expired') return; clearTimeout(this.timer);
    S.phase = 'done'; S.how = how;
    const qn = S.qs.length;
    const ranked = S.order.map(u => S.players[u]).sort((a, b) => (a.left - b.left) || (b.score - a.score));
    let rank = 0, last = null; ranked.forEach((p, i) => { if (last === null || p.score !== last.score || p.left !== last.left) rank = i + 1; p.rank = rank; last = p; });
    const summary = ranked.map(p => {
      const a = Object.values(p.ans), subj = {};
      Object.entries(p.ans).forEach(([i, x]) => { if (x.ok) { const s = this.q(S.qs[i])[2]; subj[s] = (subj[s] || 0) + 1; } });
      const answered = a.length, correct = a.filter(x => x.ok).length;
      return { uid: p.uid, name: p.name, av: p.av, col: p.col, score: p.score, rank: p.rank, left: p.left, correct, wrong: answered - correct, unanswered: qn - answered, answered, acc: answered ? Math.round(correct / qn * 100) : 0, avg: answered ? Math.round(a.reduce((s, x) => s + x.el, 0) / answered) : null, subj };
    });
    let rec = {};
    if (how !== 'abandoned' && S.qi >= 0) {
      try { rec = await hubOf(this.env, this.yr).record({ id: S.id, mode: S.mode, mod: S.settings.mod, qn: S.qi + 1, players: summary }); } catch (e) { rec = {}; }
    }
    summary.forEach(s => Object.assign(s, rec[s.uid] || {}));
    const review = S.qs.slice(0, S.qi + 1).map((id, i) => { const r = this.q(id), ord = S.perm[i]; return { id, q: r[3], opts: ord.map(k => r[4][k]), correct: ord.indexOf(r[5]), exp: r[6], subj: r[2], picks: Object.fromEntries(S.order.map(u => [u, S.players[u].ans[i] ? S.players[u].ans[i].c : null])) }; });
    S.result = { how, summary, review }; await this.save();
    await this.ctx.storage.setAlarm(now() + 20 * 60e3);
    this.broadcast({ t: 'done', id: S.id, how, summary, review, room: this.pubRoom() });
  }
  async rematch(uid) {
    const S = this.S; S.players[uid].rematch = true; await this.save();
    const here = S.order.filter(u => S.players[u].on && !S.players[u].left);
    this.broadcast({ t: 'room', room: this.pubRoom() });
    if (here.length >= 2 && here.every(u => S.players[u].rematch) && !S.next) {
      S.next = 'pending';
      const hub = hubOf(this.env, this.yr);
      const code = await hub.makeRoom({ yr: this.yr, mode: S.mode === 'quick' ? 'friend' : S.mode, host: S.host, settings: S.settings, allowed: here.length === S.order.length && S.allowed ? here : (S.mode === 'group' || !S.allowed ? null : here), max: S.max });
      S.next = code; await this.save();
      this.broadcast({ t: 'goto', code });
    }
  }
}
