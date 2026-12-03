// Psych Story Reels engine: core helpers, layout and timeline.
// Plain globals (no modules) so index.html works from file:// in headless Chrome.

const FRAME = { w: 1080, h: 1920 };
// The scene is a letterboxed 16:9 panel in the middle of a black 9:16 frame.
// Every set, character and effect is drawn in a virtual 1920x1080 space, then scaled into the panel.
const PANEL = { x: 0, y: 650, w: 1080, h: 608 };
const VW = 1920, VH = 1080;
const PS = PANEL.w / VW; // 0.5625

const PAL = {
  bg0: '#0D1117', bg1: '#161B22', bg2: '#212C36', bg3: '#2B3A48',
  ink: '#14161C', line: '#0B0D12',
  gold: '#FFCE54', amber: '#F6A93B', thread: '#F4D35E',
  coral: '#E07A5F', rose: '#FF8FA3', red: '#E63946',
  cream: '#EDE3CF', white: '#FFFFFF', yellow: '#FFE600',
  teal: '#3F6E78', cyan: '#7FD6E8',
};

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = {
  lin: t => t,
  out: t => 1 - Math.pow(1 - t, 3),
  in: t => t * t * t,
  io: t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  back: t => { const c = 1.70158; const x = t - 1; return 1 + (c + 1) * x * x * x + c * x * x; },
};
// progress of t inside [a, a+d]
const prog = (t, a, d, e = ease.out) => e(clamp((t - a) / d));

function rng(seed) { // mulberry32
  let s = seed >>> 0;
  return () => { s += 0x6D2B79F5; let r = Math.imul(s ^ (s >>> 15), 1 | s); r ^= r + Math.imul(r ^ (r >>> 7), 61 | r); return ((r ^ (r >>> 14)) >>> 0) / 4294967296; };
}
function hashStr(s) { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }

function hexA(hex, a) { // '#rrggbb' + alpha -> rgba()
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}
function shade(hex, f) { // f<0 darker, f>0 lighter
  const n = parseInt(hex.slice(1), 16);
  let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  const t = f < 0 ? 0 : 255, p = Math.abs(f);
  r = Math.round((t - r) * p + r); g = Math.round((t - g) * p + g); b = Math.round((t - b) * p + b);
  return '#' + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
}

function rrect(ctx, x, y, w, h, r) {
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
function glow(ctx, x, y, r, color, a = 0.5) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, hexA(color, a)); g.addColorStop(1, hexA(color, 0));
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
}

// ---------- images ----------
const IMG = {};
function loadImages(paths, base) {
  return Promise.all([...new Set(paths)].map(p => new Promise(res => {
    const im = new Image(); im.onload = () => { IMG[p] = im; res(); };
    im.onerror = () => { console.error('image failed: ' + p); res(); };
    im.src = /^(file:|https?:|data:|\/)/.test(p) ? p : base + p;
  })));
}

// ---------- timeline ----------
// words.json: { words: [{ w, s, e, line }] }  (s/e seconds, line = index into project.lines)
const clean = s => String(s).toLowerCase().replace(/[^a-z0-9']/g, '');

function buildTimeline(P, W) {
  const words = W.words;
  const lineStart = i => { const w = words.find(x => x.line === i); if (!w) throw new Error('no words for line ' + i); return w.s; };
  const lineEnd = i => { const ws = words.filter(x => x.line === i); return ws[ws.length - 1].e; };
  const END = words[words.length - 1].e + (P.tail ?? 1.4);
  const LEAD = 0.06;
  const wordTime = (word, line, from = 0) => {
    const cw = String(word).split(/\s+/).map(clean).filter(Boolean);
    for (let i = 0; i < words.length; i++) {
      if (line != null && words[i].line !== line) continue;
      if (words[i].s < from) continue;
      if (cw.every((c, k) => words[i + k] && clean(words[i + k].w) === c)) return words[i].s;
    }
    throw new Error(`word "${word}" not found in line ${line}`);
  };
  const shots = P.shots.map((sh, i) => {
    let t0 = sh.word ? wordTime(sh.word, sh.line) : lineStart(sh.line);
    if (i === 0) t0 = 0; else t0 = Math.max(0, t0 - LEAD);
    return { ...sh, i, t0 };
  });
  shots.forEach((sh, i) => { sh.t1 = i + 1 < shots.length ? shots[i + 1].t0 : END; sh.dur = sh.t1 - sh.t0; });
  // resolve fx times: number = seconds into the shot; "word" (in shot's line) or "word@line"
  const at = (sh, v, dflt = 0.15) => {
    if (v == null) return sh.t0 + dflt;
    if (typeof v === 'number') return sh.t0 + v;
    const [wd, ln] = String(v).split('@');
    return wordTime(wd, ln != null ? +ln : sh.line, ln != null ? 0 : sh.t0 - 0.3);
  };
  shots.forEach(sh => (sh.fx || []).forEach(f => { f._t = at(sh, f.at); }));
  shots.forEach(sh => (sh.cast || []).forEach(c => { if (c.enterAt != null) c._enter = at(sh, c.enterAt); if (c.poseAt) c._poseAt = at(sh, c.poseAt[0]); }));
  return { words, shots, END, lineStart, lineEnd, wordTime };
}

// cue list for the sound mix: whooshes on warp cuts, pops on icons/bubbles/phones
function buildCues(TL) {
  const cues = [];
  TL.shots.forEach((sh, i) => {
    if (i > 0 && (sh.trans || 'cut') === 'warp') cues.push({ t: sh.t0 - 0.12, type: 'whoosh' });
    if (i > 0 && sh.trans === 'cut' && sh.sfx !== false) cues.push({ t: sh.t0, type: 'tick' });
    (sh.fx || []).forEach(f => {
      if (['icons', 'bubble', 'phone', 'heart', 'badge', 'label'].includes(f.type)) {
        const n = f.type === 'icons' ? (f.items || []).length : 1;
        for (let k = 0; k < n; k++) cues.push({ t: f._t + k * (f.step ?? 0.22), type: 'pop' });
      }
      if (f.type === 'thread' || f.type === 'rings') cues.push({ t: f._t, type: 'shimmer' });
    });
  });
  return cues.filter(c => c.t >= 0).sort((a, b) => a.t - b.t);
}
