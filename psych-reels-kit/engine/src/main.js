// Frame composer: black 9:16 frame, white title pill, 16:9 scene panel, word-synced captions.

const cv = document.getElementById('c'); cv.width = FRAME.w; cv.height = FRAME.h;
const ctx = cv.getContext('2d');
const scn = document.createElement('canvas'); scn.width = PANEL.w; scn.height = PANEL.h;
const sctx = scn.getContext('2d');
const tmp = document.createElement('canvas'); tmp.width = PANEL.w; tmp.height = PANEL.h;
const tctx = tmp.getContext('2d');
const tintC = document.createElement('canvas'); tintC.width = PANEL.w; tintC.height = PANEL.h;
const tint = tintC.getContext('2d');

let P, TL, CHUNKS, BASE;

// ---------- one scene (one shot) at time t, into sctx ----------
function drawSprite(c, cm, t, lt) {
  const im = IMG[cm.sprite]; const h = cm.h || 600;
  const br = 1 + Math.sin(lt * 1.9 + hashStr(cm.who || '')) * 0.006;
  if (im) {
    const w = im.width / im.height * h;
    c.save(); c.translate(cm.x, cm.y); c.scale(cm.flip ? -1 : 1, br); c.drawImage(im, -w / 2, -h, w, h); c.restore();
  }
  return { head: [cm.x, cm.y - h * 0.86], top: [cm.x, cm.y - h * 1.02], heart: [cm.x, cm.y - h * 0.66], chest: [cm.x, cm.y - h * 0.6], hand: [cm.x + h * 0.15, cm.y - h * 0.5], feet: [cm.x, cm.y], scale: h / 600 };
}

function castState(cm, sh, t) {
  const lt = t - sh.t0;
  const p = { ...cm };
  if (cm.poseAt && t >= cm._poseAt) p.pose = cm.poseAt[1];
  if (cm.moodAt && t >= TL.wordTime(cm.moodAt[0], sh.line, sh.t0 - 0.3)) p.mood = cm.moodAt[1];
  // enter: slide | fade | pop
  let alpha = 1;
  if (cm.enter) {
    const te = cm._enter ?? sh.t0 + 0.05, k = prog(t, te, cm.enterDur ?? 0.6, ease.out);
    if (cm.enter === 'fade') alpha = k;
    else if (cm.enter === 'pop') { alpha = clamp(k * 2); p.s = (p.s || 1) * (0.85 + 0.15 * ease.back(k)); }
    else { const dx = cm.enter === 'left' ? -500 : cm.enter === 'right' ? 500 : 0; p.x = cm.x + dx * (1 - k); alpha = clamp(k * 3); }
  }
  if (cm.exit) { const tx = (typeof cm.exitAt === 'number' ? sh.t0 + cm.exitAt : TL.wordTime(String(cm.exitAt), sh.line, sh.t0 - 0.3)); const k = prog(t, tx, 0.8, ease.in); const dx = cm.exit === 'left' ? -700 : 700; p.x += dx * k; if (cm.exit === 'fade') { p.x -= dx * k; alpha *= 1 - k; } }
  if (cm.move) { const [x2, d = sh.dur] = cm.move; p.x = lerp(p.x, x2, clamp(lt / d)); }
  if (cm.moveY) { const [y2, d = sh.dur] = cm.moveY; p.y = lerp(p.y, y2, clamp(lt / d)); p.s = (p.s || 1) * lerp(1, cm.shrink ?? 1, clamp(lt / d)); }
  return { p, alpha };
}

function drawSceneContent(c, sh, t, setName, setOpts, castList) {
  const lt = t - sh.t0;
  let set;
  if (sh.plate) { drawPlate(c, sh.plate); set = {}; } else set = (SETS[setName] || SETS.void)(c, t, setOpts || {});
  particles(c, t, hashStr('p' + sh.i), sh.particles || 'embers', sh.particleCount || 22);
  const A = {};
  [...(castList || [])].sort((a, b) => (a.z ?? a.y) - (b.z ?? b.y)).forEach(cm => {
    const { p, alpha } = castState(cm, sh, t);
    c.save(); c.globalAlpha = alpha;
    if (cm.silhouette) c.filter = 'brightness(0.15) saturate(0)';
    if (cm.ghost) c.globalAlpha = alpha * cm.ghost;
    A[cm.who] = cm.sprite ? drawSprite(c, p, t, lt) : drawPerson(c, p, t, lt);
    c.restore();
  });
  if (set.front) set.front(c, t);
  return A;
}

function renderShot(sh, t, c) {
  const lt = t - sh.t0, u = clamp(lt / Math.max(0.1, sh.dur));
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = PAL.bg0; c.fillRect(0, 0, PANEL.w, PANEL.h);
  c.scale(PS, PS);
  const cam = sh.cam || {};
  const z = lerp(cam.from ?? 1.0, cam.to ?? 1.07, ease.io(u));
  const [fx, fy] = cam.focus || [VW / 2, VH / 2];
  const px = lerp(0, cam.pan ?? 0, ease.io(u));
  const shake = cam.shake ? Math.sin(t * 40) * cam.shake * (1 - u) : 0;
  c.translate(fx + px + shake, fy); c.scale(z, z); c.translate(-fx, -fy);
  let A = {};
  if (sh.split) {
    sh.split.forEach((half, k) => {
      c.save(); c.beginPath(); c.rect(k * VW / 2, 0, VW / 2, VH); c.clip();
      c.translate(k ? VW / 4 : -VW / 4, 0);
      const HA = drawSceneContent(c, sh, t, half.set, half.setOpts, half.cast), dx = k ? VW / 4 : -VW / 4;
      for (const who in HA) for (const part in HA[who]) if (Array.isArray(HA[who][part])) HA[who][part] = [HA[who][part][0] + dx, HA[who][part][1]];
      Object.assign(A, HA);
      c.restore();
    });
    // divider
    c.fillStyle = '#0B0D12'; c.fillRect(VW / 2 - 6, 0, 12, VH);
  } else {
    A = drawSceneContent(c, sh, t, sh.set, sh.setOpts, sh.cast);
  }
  drawFx(c, A, sh.fx, t, false);
  c.restore();
  // screen-space overlays (not moved by the camera)
  c.save(); c.scale(PS, PS); drawFx(c, A, sh.fx, t, true); c.restore();
  // vignette
  const g = c.createRadialGradient(PANEL.w / 2, PANEL.h / 2, PANEL.h * 0.35, PANEL.w / 2, PANEL.h / 2, PANEL.w * 0.62);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.45)'); c.fillStyle = g; c.fillRect(0, 0, PANEL.w, PANEL.h);
  c.restore();
}

// warp transition post-process: zoom-blur + RGB split, k in 0..1
function warpPost(k) {
  if (k <= 0) return;
  tctx.clearRect(0, 0, PANEL.w, PANEL.h); tctx.drawImage(scn, 0, 0);
  sctx.save(); sctx.fillStyle = '#000'; sctx.fillRect(0, 0, PANEL.w, PANEL.h);
  const z = 1 + 0.35 * k;
  for (let i = 0; i < 6; i++) {
    const s = z * (1 + i * 0.035 * k); sctx.globalAlpha = i ? 0.22 : 1;
    sctx.drawImage(tmp, PANEL.w / 2 - PANEL.w * s / 2, PANEL.h / 2 - PANEL.h * s / 2, PANEL.w * s, PANEL.h * s);
  }
  sctx.globalAlpha = 1;
  // RGB split: tinted copies of the blurred frame, offset left/right
  tctx.globalCompositeOperation = 'source-over'; tctx.drawImage(scn, 0, 0);
  const off = 28 * k;
  for (const [dx, col] of [[-off, '#FF1030'], [off, '#00C8FF']]) {
    tint.globalCompositeOperation = 'source-over'; tint.clearRect(0, 0, PANEL.w, PANEL.h); tint.drawImage(tmp, 0, 0);
    tint.globalCompositeOperation = 'multiply'; tint.fillStyle = col; tint.fillRect(0, 0, PANEL.w, PANEL.h);
    sctx.globalCompositeOperation = 'lighter'; sctx.globalAlpha = 0.55 * k; sctx.drawImage(tintC, dx, 0);
  }
  sctx.globalCompositeOperation = 'source-over'; sctx.globalAlpha = 1;
  sctx.fillStyle = `rgba(255,255,255,${0.12 * k})`; sctx.fillRect(0, 0, PANEL.w, PANEL.h);
  sctx.restore();
}

const WARP = 0.16, FADE = 0.3;
function composePanel(t) {
  const S = TL.shots; let i = S.findIndex(s => t >= s.t0 && t < s.t1); if (i < 0) i = S.length - 1;
  const sh = S[i], nx = S[i + 1];
  // outgoing half of a warp into the next shot
  if (nx && (nx.trans || 'cut') === 'warp' && t > nx.t0 - WARP) { renderShot(sh, t, sctx); warpPost((t - (nx.t0 - WARP)) / WARP); return; }
  renderShot(sh, t, sctx);
  if (i > 0 && (sh.trans || 'cut') === 'warp' && t < sh.t0 + WARP) warpPost(1 - (t - sh.t0) / WARP);
  if (i > 0 && sh.trans === 'fade' && t < sh.t0 + FADE) {
    tctx.drawImage(scn, 0, 0); renderShot(S[i - 1], t, sctx);
    sctx.globalAlpha = (t - sh.t0) / FADE; sctx.drawImage(tmp, 0, 0); sctx.globalAlpha = 1;
  }
  if (i > 0 && sh.trans === 'flash' && t < sh.t0 + 0.25) { sctx.fillStyle = `rgba(255,255,255,${0.8 * (1 - (t - sh.t0) / 0.25)})`; sctx.fillRect(0, 0, PANEL.w, PANEL.h); }
}

// ---------- title pill ----------
function wrapLines(c, text, maxW) {
  const words = text.split(' '); const lines = []; let cur = '';
  for (const w of words) { const tryL = cur ? cur + ' ' + w : w; if (c.measureText(tryL).width > maxW && cur) { lines.push(cur); cur = w; } else cur = tryL; }
  if (cur) lines.push(cur); return lines;
}
function drawTitle() {
  if (!P.title) return;
  ctx.save(); ctx.font = `600 ${P.titleSize || 50}px Inter`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const lines = wrapLines(ctx, P.title, 880); const lh = (P.titleSize || 50) * 1.36;
  const bottom = PANEL.y - 40; const top = bottom - lines.length * lh;
  lines.forEach((ln, k) => {
    const w = ctx.measureText(ln).width + 48, y = top + k * lh;
    ctx.fillStyle = '#FFFFFF'; rrect(ctx, FRAME.w / 2 - w / 2, y - 4, w, lh + 8, 16); ctx.fill();
  });
  ctx.fillStyle = '#0A0A0A'; lines.forEach((ln, k) => ctx.fillText(ln, FRAME.w / 2, top + k * lh + lh / 2 + 2));
  ctx.restore();
}

// ---------- captions: ALL CAPS, white, the spoken word yellow ----------
function buildChunks(words, maxWords = 3) {
  const out = []; let cur = [];
  words.forEach((w, k) => {
    cur.push(w); const nx = words[k + 1];
    const brk = /[.,!?;:…]$/.test(w.w) || !nx || nx.line !== w.line || (nx.s - w.e) > 0.35 || cur.length >= maxWords;
    if (brk) { out.push(cur); cur = []; }
  });
  return out.map((ws, k) => ({ ws, s: ws[0].s - 0.04, e: out[k + 1] ? out[k + 1][0].s - 0.04 : ws[ws.length - 1].e + 0.5 }));
}
function drawCaptions(t) {
  if (P.captions === false) return;
  const ch = CHUNKS.find(c => t >= c.s && t < c.e); if (!ch) return;
  const size0 = P.captionSize || 78;
  ctx.save(); ctx.textBaseline = 'middle';
  let size = size0; const txt = ch.ws.map(w => w.w.toUpperCase());
  ctx.font = `900 ${size}px Inter`;
  let total = ctx.measureText(txt.join(' ')).width; if (total > 980) { size = size0 * 980 / total; ctx.font = `900 ${size}px Inter`; total = ctx.measureText(txt.join(' ')).width; }
  const pop = 0.9 + 0.1 * ease.back(clamp((t - ch.s) / 0.12));
  const cy = P.captionY || 1420;
  ctx.translate(FRAME.w / 2, cy); ctx.scale(pop, pop); ctx.translate(-FRAME.w / 2, -cy);
  let x = FRAME.w / 2 - total / 2; const sp = ctx.measureText(' ').width;
  txt.forEach((w, k) => {
    // exactly one yellow word: the latest word that has started
    let cur = 0; ch.ws.forEach((w2, j) => { if (t >= w2.s - 0.03) cur = j; });
    const active = k === cur;
    ctx.lineJoin = 'round'; ctx.lineWidth = size * 0.16; ctx.strokeStyle = '#000'; ctx.strokeText(w, x, cy);
    ctx.fillStyle = active ? PAL.yellow : '#FFFFFF'; ctx.fillText(w, x, cy);
    x += ctx.measureText(w).width + sp;
  });
  ctx.restore();
}

function render(t) {
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, FRAME.w, FRAME.h);
  composePanel(t);
  ctx.drawImage(scn, PANEL.x, PANEL.y);
  drawTitle();
  drawCaptions(t);
  if (P.handle) { ctx.save(); ctx.font = '600 30px Inter'; ctx.fillStyle = 'rgba(255,255,255,0.45)'; ctx.textAlign = 'center'; ctx.fillText(P.handle, FRAME.w / 2, PANEL.y + PANEL.h + 50); ctx.restore(); }
  const fo = P.fadeOut ?? 0.6; if (t > TL.END - fo) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - (TL.END - fo)) / fo)})`; ctx.fillRect(0, 0, FRAME.w, FRAME.h); }
}

// ---------- API used by tools/capture.mjs ----------
window.__init = async (project, words, base) => {
  P = project; BASE = base;
  const imgs = [];
  (P.shots || []).forEach(s => { if (s.plate) imgs.push(s.plate); (s.cast || []).concat(...(s.split || []).map(h => h.cast || [])).forEach(c => c.sprite && imgs.push(c.sprite)); });
  await loadImages(imgs, base);
  for (const w of [500, 600, 700, 800, 900]) await document.fonts.load(`${w} 40px Inter`);
  TL = buildTimeline(P, words);
  CHUNKS = buildChunks(TL.words);
  return { end: TL.END, shots: TL.shots.map(s => ({ i: s.i, line: s.line, t0: +s.t0.toFixed(2), t1: +s.t1.toFixed(2), set: s.set || (s.plate ? 'plate' : s.split ? 'split' : ''), trans: s.trans || 'cut' })) };
};
window.__cues = () => buildCues(TL);
window.__frame = (t, q = 0.92) => { render(t); return cv.toDataURL('image/jpeg', q); };
window.__render = t => render(t);
