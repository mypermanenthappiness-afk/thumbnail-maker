// Flat 2D cut-out puppets (front / three-quarter view) in the psych-reel look:
// thin dark outlines, flat fills, one soft shade, simple faces that blink.
// Origin = between the feet on the ground. Scale 1 = 600 px tall in the 1920x1080 scene.

const LOOKS = {
  // Minesh: drawn from mp's photos (swept-back black hair with grey at the temples,
  // slim face, black camp-collar shirt, silver rings). For true likeness use sprites (see SKILL.md).
  minesh: {
    sex: 'm', height: 1.0, skin: '#C8916E', skinShade: '#A9744F',
    hair: '#121318', hairHi: '#2C2F37', grey: '#9AA0A8', hairStyle: 'swept',
    top: '#1B1D24', topHi: '#2B2E37', collar: 'camp', sleeve: 'short',
    pants: '#262932', shoes: '#18191D', sole: '#E8E6E0', rings: true,
  },
  // Meera: from the EP01 / EP02 Krishna-reel character sheet
  meera: {
    sex: 'f', height: 0.93, skin: '#C98B62', skinShade: '#A86C47',
    hair: '#151011', hairHi: '#2D2224', hairStyle: 'braid',
    top: '#E2A82F', topHi: '#F1C455', kurta: true, print: '#FFF3D0',
    jacket: '#5D7FB9', jacketShade: '#46659C', sleeve: 'jacket',
    pants: '#EDE3CF', shoes: '#F4F1EA', sole: '#D9D4C8', bindi: '#B3262E', jhumka: '#C9CDD3', blush: true,
  },
};

// ---------- poses ----------
// arm: [upper, fore] angles (0 = straight down, + = away from the body) or { hand:[x,y], elbow?:'in' } (2-bone IK)
// leg: [thigh, shin] angles.   sit: true moves the body down onto a seat 170 px high.
const POSES = {
  stand: t => ({ l: [0.12, 0.05], r: [0.12, 0.05], legs: [0.05, 0.05] }),
  pockets: t => ({ l: { hand: [-52, -300] }, r: { hand: [52, -300] }, legs: [0.06, 0.06] }),
  phone: t => ({ l: { hand: [-6, -392] }, r: { hand: [14, -386] }, legs: [0.05, 0.05], head: { down: 0.55, tilt: 0.06 }, phone: 'both' }),
  chest: t => ({ l: [0.1, 0.05], r: { hand: [-14, -400] }, legs: [0.05, 0.05], head: { down: 0.1 } }),
  think: t => ({ l: { hand: [24, -350] }, r: { hand: [12, -496] }, legs: [0.05, 0.05], head: { tilt: -0.08, down: 0.1 } }),
  wave: t => ({ l: [0.1, 0.05], r: { hand: [150 + 14 * Math.sin(t * 9), -610] }, legs: [0.05, 0.05], head: { tilt: 0.05 } }),
  point: t => ({ l: [0.1, 0.05], r: { hand: [240, -430] }, legs: [0.05, 0.05] }),
  shrug: t => ({ l: { hand: [-150, -420] }, r: { hand: [150, -420] }, legs: [0.05, 0.05], head: { tilt: 0.08 } }),
  hug: t => ({ l: { hand: [-20, -400] }, r: { hand: [20, -420] }, legs: [0.05, 0.05], head: { down: 0.2 } }),
  sit: t => ({ sit: true, l: { hand: [-56, -150] }, r: { hand: [56, -150] } }),
  'sit-phone': t => ({ sit: true, l: { hand: [-6, -272] }, r: { hand: [14, -266] }, head: { down: 0.6, tilt: 0.05 }, phone: 'both' }),
  'sit-sad': t => ({ sit: true, l: { hand: [-30, -150] }, r: { hand: [30, -150] }, head: { down: 0.75, tilt: -0.05 } }),
  'sit-head': t => ({ sit: true, l: { hand: [-30, -396] }, r: { hand: [30, -396] }, head: { down: 0.9 } }),
  'sit-think': t => ({ sit: true, l: { hand: [20, -232] }, r: { hand: [12, -376] }, head: { tilt: -0.08, down: 0.1 } }),
  'sit-cup': t => ({ sit: true, l: { hand: [-40, -150] }, r: { hand: [34, -300] }, cup: 'r', head: { down: 0.15 } }),
  walk: t => {
    const p = Math.sin(t * 5.2);
    return { l: [0.1 + 0.22 * p, 0.1], r: [0.1 - 0.22 * p, 0.1], legs: null, walk: p, bob: Math.abs(Math.cos(t * 5.2)) * 8 };
  },
};

const MOODS = {
  neutral: { brow: 0, mouth: 'flat' }, smile: { brow: 0.05, mouth: 'smile' }, happy: { brow: 0.1, mouth: 'grin' },
  sad: { brow: -0.35, mouth: 'sad' }, worried: { brow: -0.3, mouth: 'flat' }, think: { brow: 0.15, mouth: 'flat', browOne: true },
  surprised: { brow: 0.35, mouth: 'o' }, calm: { brow: 0, mouth: 'smile', soft: true }, shy: { brow: -0.1, mouth: 'smile', blush: 1 },
};

function limbDir(theta, side) { return [side * Math.sin(theta), Math.cos(theta)]; }
// 2-bone IK. The elbow goes outward-and-down from the body (natural), or the other way with elbow:'in'.
function ik(S, H, L1, L2, side, inward) {
  let dx = H[0] - S[0], dy = H[1] - S[1]; let d = Math.hypot(dx, dy) || 1;
  const dd = clamp(d, Math.abs(L1 - L2) + 1, L1 + L2 - 1);
  const ux = dx / d, uy = dy / d; const a = (L1 * L1 - L2 * L2 + dd * dd) / (2 * dd); const h = Math.sqrt(Math.max(0, L1 * L1 - a * a));
  const px = S[0] + ux * a, py = S[1] + uy * a;
  const E1 = [px - uy * h, py + ux * h], E2 = [px + uy * h, py - ux * h];
  const score = E => side * E[0] + 0.5 * E[1];
  let E = score(E1) >= score(E2) ? E1 : E2; if (inward) E = E === E1 ? E2 : E1;
  return { E, H: [S[0] + ux * dd, S[1] + uy * dd] };
}

function capsule(ctx, A, B, w, fill, outline = PAL.line, ow = 5) {
  ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0], B[1]);
  if (outline) { ctx.strokeStyle = outline; ctx.lineWidth = w + ow; ctx.stroke(); }
  ctx.strokeStyle = fill; ctx.lineWidth = w; ctx.stroke();
}
const mix2 = (A, B, f) => [lerp(A[0], B[0], f), lerp(A[1], B[1], f)];

// person: { who, x, y, s, flip, pose, mood, talk, glowFace }
function drawPerson(ctx, p, t, shotT) {
  const L = LOOKS[p.who] || LOOKS[p.look] || LOOKS.minesh;
  const seed = hashStr(p.who || 'x');
  const pose = (POSES[p.pose] || POSES.stand)(shotT + (seed % 100) / 37);
  const mood = MOODS[p.mood] || MOODS.neutral;
  const sc = (p.s || 1) * L.height;
  const breathe = Math.sin(shotT * 1.9 + seed) * 0.006;
  ctx.save();
  ctx.translate(p.x, p.y - (pose.bob || 0) * sc);
  ctx.scale(sc * (p.flip ? -1 : 1), sc);

  // ground shadow
  if (!p.noShadow) { ctx.fillStyle = 'rgba(0,0,0,0.35)'; ctx.beginPath(); ctx.ellipse(0, 4, pose.sit ? 70 : 62, 12, 0, 0, Math.PI * 2); ctx.fill(); }

  const male = L.sex === 'm';
  const sw = male ? 60 : 50, hw = male ? 40 : 42;
  const up = pose.sit ? 120 : 0;            // upper body moves down when sitting
  const shY = -466 + up, hipY = -292 + up;
  const neckY = -492 + up, headY = -548 + up;

  // ----- legs -----
  const legW = male ? 38 : (L.kurta ? 42 : 38);
  const hipL = [-20, hipY], hipR = [20, hipY];
  let kL, kR, fL, fR;
  if (pose.sit) {
    kL = [-34, -168]; kR = [34, -168]; fL = [-40, -6]; fR = [40, -6];
  } else if (pose.walk != null) {
    const w = pose.walk;
    kL = [-22 + 26 * w, -150]; kR = [22 - 26 * w, -150];
    fL = [-24 + 50 * w, -4 + Math.max(0, w) * -10]; fR = [24 - 50 * w, -4 + Math.max(0, -w) * -10];
  } else {
    const [a1, a2] = pose.legs || [0.05, 0.05];
    const dL = limbDir(a1, -1), dR = limbDir(a1, 1);
    kL = [hipL[0] + dL[0] * 142, hipL[1] + dL[1] * 142]; kR = [hipR[0] + dR[0] * 142, hipR[1] + dR[1] * 142];
    const eL = limbDir(a1 + a2, -1), eR = limbDir(a1 + a2, 1);
    fL = [kL[0] + eL[0] * 146, kL[1] + eL[1] * 146]; fR = [kR[0] + eR[0] * 146, kR[1] + eR[1] * 146];
  }
  for (const [H, K, F] of [[hipL, kL, fL], [hipR, kR, fR]]) {
    capsule(ctx, H, K, legW, L.pants); capsule(ctx, K, F, legW - 4, L.pants);
    // shoe
    ctx.fillStyle = L.shoes; ctx.strokeStyle = PAL.line; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.ellipse(F[0] + (F[0] < 0 ? -4 : 4), F[1] + 2, 25, 12, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = L.sole; ctx.fillRect(F[0] - 22 + (F[0] < 0 ? -4 : 4), F[1] + 6, 44, 5);
  }
  if (pose.sit) { // lap
    ctx.fillStyle = L.pants; ctx.strokeStyle = PAL.line; ctx.lineWidth = 5;
    rrect(ctx, -58, hipY - 18, 116, 54, 22); ctx.fill(); ctx.stroke();
  }

  // ----- torso -----
  ctx.save(); ctx.translate(0, 0);
  const bodyScaleY = 1 + breathe;
  ctx.translate(0, hipY); ctx.scale(1, bodyScaleY); ctx.translate(0, -hipY);
  const hemY = L.kurta ? (pose.sit ? hipY + 70 : -150) : hipY + 22;
  ctx.beginPath();
  ctx.moveTo(-sw + 6, shY);
  ctx.quadraticCurveTo(-sw - 4, shY + 6, -sw - 2, shY + 30);
  ctx.lineTo(-hw - 2, hipY - 10);
  ctx.lineTo(L.kurta ? -hw - 22 : -hw - 4, hemY);
  ctx.lineTo(L.kurta ? hw + 22 : hw + 4, hemY);
  ctx.lineTo(hw + 2, hipY - 10);
  ctx.lineTo(sw + 2, shY + 30);
  ctx.quadraticCurveTo(sw + 4, shY + 6, sw - 6, shY);
  ctx.quadraticCurveTo(0, shY - 22, -sw + 6, shY);
  ctx.closePath();
  ctx.fillStyle = L.top; ctx.fill(); ctx.strokeStyle = PAL.line; ctx.lineWidth = 5; ctx.stroke();
  // soft side shade
  ctx.save(); ctx.clip(); ctx.fillStyle = 'rgba(0,0,0,0.18)'; ctx.fillRect(sw - 30, shY - 30, 60, 600); ctx.restore();
  if (L.kurta) { // block print + hem border
    const r = rng(seed);
    ctx.fillStyle = hexA(L.print, 0.75);
    for (let k = 0; k < 26; k++) { const x = lerp(-hw, hw, r()), y = lerp(shY + 60, hemY - 20, r()); ctx.beginPath(); ctx.ellipse(x, y, 3, 6, 0.3, 0, 7); ctx.fill(); }
    ctx.strokeStyle = hexA(L.print, 0.8); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-hw - 18, hemY - 12); ctx.lineTo(hw + 18, hemY - 12); ctx.stroke();
  }
  // neckline
  if (!p.back) {
  ctx.fillStyle = L.skin; ctx.strokeStyle = PAL.line; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.moveTo(-16, shY - 12); ctx.lineTo(0, shY + (L.collar === 'camp' ? 52 : 34)); ctx.lineTo(16, shY - 12); ctx.closePath(); ctx.fill(); ctx.stroke();
  if (L.collar === 'camp') { // open camp collar + buttons
    ctx.fillStyle = L.topHi;
    ctx.beginPath(); ctx.moveTo(-18, shY - 12); ctx.lineTo(-40, shY + 2); ctx.lineTo(-6, shY + 46); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(18, shY - 12); ctx.lineTo(40, shY + 2); ctx.lineTo(6, shY + 46); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#3A3D46'; for (let k = 0; k < 3; k++) { ctx.beginPath(); ctx.arc(0, shY + 70 + k * 46, 3.5, 0, 7); ctx.fill(); }
  }
  }
  if (L.jacket) { // open denim jacket, cropped at the hip
    const jy = hipY + 8;
    for (const sd of [-1, 1]) {
      ctx.beginPath();
      ctx.moveTo(sd * 14, shY - 10); ctx.lineTo(sd * (sw - 4), shY - 2); ctx.quadraticCurveTo(sd * (sw + 6), shY + 8, sd * (sw + 2), shY + 34);
      ctx.lineTo(sd * (hw + 6), jy); ctx.lineTo(sd * 22, jy); ctx.lineTo(sd * 18, shY + 60); ctx.closePath();
      ctx.fillStyle = L.jacket; ctx.fill(); ctx.strokeStyle = PAL.line; ctx.lineWidth = 5; ctx.stroke();
      ctx.fillStyle = L.jacketShade; ctx.beginPath(); ctx.moveTo(sd * 14, shY - 10); ctx.lineTo(sd * 34, shY + 2); ctx.lineTo(sd * 20, shY + 44); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#C9CDD3'; ctx.beginPath(); ctx.arc(sd * 26, shY + 100, 3.5, 0, 7); ctx.arc(sd * 26, hipY - 30, 3.5, 0, 7); ctx.fill();
    }
  }
  ctx.restore();

  // ----- head -----
  const hd = pose.head || {};
  const nod = Math.sin(shotT * 1.3 + seed) * 0.02;
  const tilt = (hd.tilt || 0) + nod + (p.headTilt || 0);
  const down = hd.down || 0;
  const turn = p.turn != null ? p.turn : 0;
  // neck
  capsule(ctx, [0, shY + 4], [0, neckY - 6], 26, L.skin);
  ctx.save();
  ctx.translate(0, neckY); ctx.rotate(tilt); ctx.translate(0, -neckY);
  ctx.translate(turn * 4, down * 10);
  drawHead(ctx, L, headY, turn, down, mood, p, t, seed);
  ctx.restore();

  // braid over the right shoulder (drawn in front of the body)
  if (L.hairStyle === 'braid' && !p.back) {
    const bx0 = 40 + turn * 4, by0 = headY + 46 + down * 10;
    ctx.fillStyle = L.hair; ctx.strokeStyle = PAL.line; ctx.lineWidth = 3;
    for (let k = 0; k < 9; k++) {
      const f = k / 8; const bx = bx0 + 6 * Math.sin(f * 2.4) + (k % 2 ? 3 : -3), by = by0 + f * 170;
      ctx.beginPath(); ctx.ellipse(bx, by, 11 - f * 3, 14, (k % 2 ? 0.4 : -0.4), 0, 7); ctx.fill(); ctx.stroke();
    }
  }

  // ----- arms -----
  const shL = [-sw + 6, shY + 14], shR = [sw - 6, shY + 14];
  const L1 = 110, L2 = 104;
  const arm = (side, spec, S) => {
    let E, H;
    if (Array.isArray(spec)) {
      const d1 = limbDir(spec[0], side); E = [S[0] + d1[0] * L1, S[1] + d1[1] * L1];
      const d2 = limbDir(spec[0] + spec[1], side); H = [E[0] + d2[0] * L2, E[1] + d2[1] * L2];
    } else {
      const tgt = [spec.hand[0], spec.hand[1] + (pose.sit && spec.hand[1] < -200 && !String(p.pose).startsWith('sit') ? up : 0)];
      const r = ik(S, tgt, L1, L2, side, spec.elbow === 'in'); E = r.E; H = r.H;
    }
    const sleeveC = L.sleeve === 'jacket' ? L.jacket : L.top;
    if (L.sleeve === 'short') {
      capsule(ctx, S, mix2(S, E, 0.6), 34, sleeveC); capsule(ctx, mix2(S, E, 0.55), E, 24, L.skin); capsule(ctx, E, H, 22, L.skin);
      capsule(ctx, S, mix2(S, E, 0.6), 34, sleeveC, null);
    } else {
      capsule(ctx, S, E, 32, sleeveC); capsule(ctx, E, mix2(E, H, 0.72), 28, sleeveC);
      capsule(ctx, mix2(E, H, 0.6), mix2(E, H, 0.72), 32, shade(sleeveC, 0.12));
      capsule(ctx, mix2(E, H, 0.72), H, 20, L.skin);
    }
    // hand
    ctx.fillStyle = L.skin; ctx.strokeStyle = PAL.line; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.arc(H[0], H[1], 13, 0, 7); ctx.fill(); ctx.stroke();
    if (L.rings && side === 1) { ctx.fillStyle = '#D5D8DE'; ctx.beginPath(); ctx.arc(H[0] - 4, H[1] - 6, 3.5, 0, 7); ctx.fill(); }
    return H;
  };
  const hl = arm(-1, pose.l, shL), hr = arm(1, pose.r, shR);

  // props
  if (pose.phone) {
    const c = mix2(hl, hr, 0.5);
    ctx.save(); ctx.translate(c[0], c[1] - 14); ctx.rotate(-0.15);
    ctx.fillStyle = '#0F1116'; ctx.strokeStyle = PAL.line; ctx.lineWidth = 3; rrect(ctx, -15, -26, 30, 50, 6); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#9FD8FF'; rrect(ctx, -11, -22, 22, 40, 4); ctx.fill();
    ctx.restore();
    ctx.globalCompositeOperation = 'lighter';
    glow(ctx, c[0], c[1] - 60, 120, '#5FA8FF', 0.22);
    ctx.globalCompositeOperation = 'source-over';
    // hands in front of the phone
    ctx.fillStyle = L.skin; ctx.strokeStyle = PAL.line; ctx.lineWidth = 4;
    for (const H of [hl, hr]) { ctx.beginPath(); ctx.arc(H[0], H[1] + 6, 11, 0, 7); ctx.fill(); ctx.stroke(); }
  }
  if (pose.cup) {
    const H = pose.cup === 'r' ? hr : hl;
    ctx.fillStyle = '#F2EDE4'; ctx.strokeStyle = PAL.line; ctx.lineWidth = 3; rrect(ctx, H[0] - 14, H[1] - 30, 28, 32, 5); ctx.fill(); ctx.stroke();
    ctx.fillStyle = L.skin; ctx.beginPath(); ctx.arc(H[0], H[1], 11, 0, 7); ctx.fill(); ctx.stroke();
  }
  ctx.restore();
  // anchor points (scene coords) for threads / icons / bubbles
  const k = sc * (p.flip ? -1 : 1);
  const by = p.y - (pose.bob || 0) * sc;
  return {
    head: [p.x, by + (headY - 10) * sc], top: [p.x, by + (headY - 80) * sc], heart: [p.x + 14 * k, by + (shY + 60) * sc],
    chest: [p.x, by + (shY + 70) * sc], hand: [p.x + hr[0] * k, by + hr[1] * sc], feet: [p.x, p.y], scale: sc,
  };
}

function drawHead(ctx, L, hy, turn, down, mood, p, t, seed) {
  const ft = turn * 9;
  const fl = PAL.line;
  if (p.back) { // seen from behind: ears + back of the head, no face
    ctx.fillStyle = L.skin; ctx.strokeStyle = fl; ctx.lineWidth = 4;
    for (const sd of [-1, 1]) { ctx.beginPath(); ctx.ellipse(sd * 36, hy + 4, 8, 12, 0, 0, 7); ctx.fill(); ctx.stroke(); }
    ctx.beginPath(); ctx.ellipse(0, hy - 6, 39, 50, 0, 0, 7); ctx.fillStyle = L.hair; ctx.fill(); ctx.stroke();
    if (L.grey) { ctx.strokeStyle = L.grey; ctx.lineWidth = 3; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.moveTo(sd * 34, hy + 10); ctx.quadraticCurveTo(sd * 38, hy - 6, sd * 32, hy - 20); ctx.stroke(); } }
    ctx.fillStyle = L.skin; ctx.beginPath(); ctx.ellipse(0, hy + 40, 20, 10, 0, 0, Math.PI); ctx.fill();
    return;
  }
  // hair behind the head (long hair)
  if (L.hairStyle === 'braid') {
    ctx.fillStyle = L.hair; ctx.strokeStyle = fl; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.ellipse(0, hy + 2, 46, 52, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  }
  // ears
  ctx.fillStyle = L.skin; ctx.strokeStyle = fl; ctx.lineWidth = 4;
  for (const sd of [-1, 1]) { ctx.beginPath(); ctx.ellipse(sd * 36 + ft * 0.3, hy + 4, 8, 12, 0, 0, 7); ctx.fill(); ctx.stroke(); }
  // face
  ctx.beginPath();
  ctx.moveTo(-36, hy - 10);
  ctx.bezierCurveTo(-38, hy + 26, -20, hy + 46, 0 + ft * 0.4, hy + 50);
  ctx.bezierCurveTo(20, hy + 46, 38, hy + 26, 36, hy - 10);
  ctx.bezierCurveTo(36, hy - 52, -36, hy - 52, -36, hy - 10);
  ctx.closePath(); ctx.fillStyle = L.skin; ctx.fill(); ctx.stroke();
  // face shade on one side
  ctx.save(); ctx.clip(); ctx.fillStyle = hexA(L.skinShade, 0.45); ctx.beginPath(); ctx.ellipse(30 - ft, hy + 10, 16, 50, 0, 0, 7); ctx.fill(); ctx.restore();
  if (L.jhumka) for (const sd of [-1, 1]) { ctx.fillStyle = L.jhumka; ctx.strokeStyle = fl; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(sd * 37 + ft * 0.3, hy + 22, 5, 0, Math.PI); ctx.fill(); ctx.stroke(); }

  // eyes (blink every ~3 s, seeded per character)
  const per = 2.8 + (seed % 7) * 0.2, ph = ((t + (seed % 13) * 0.31) % per);
  const blink = ph < 0.12;
  const ey = hy + 4 + down * 3;
  for (const sd of [-1, 1]) {
    const ex = sd * 14 + ft;
    if (blink || (mood.soft && false)) { ctx.strokeStyle = '#1A1214'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(ex - 6, ey + 1); ctx.quadraticCurveTo(ex, ey + 4, ex + 6, ey + 1); ctx.stroke(); }
    else {
      ctx.fillStyle = '#1A1214'; ctx.beginPath(); ctx.ellipse(ex + turn * 1.5, ey + down * 2, 5, down > 0.4 ? 3.5 : 6, 0, 0, 7); ctx.fill();
      ctx.fillStyle = '#FFFFFF'; ctx.beginPath(); ctx.arc(ex + 1.5 + turn * 1.5, ey - 2 + down * 2, 1.6, 0, 7); ctx.fill();
      if (L.sex === 'f') { ctx.strokeStyle = '#1A1214'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(ex - 7, ey - 5 + down * 2); ctx.lineTo(ex + 7, ey - 6 + down * 2); ctx.stroke(); }
    }
    // brows
    const b = mood.brow * (mood.browOne && sd === -1 ? 2 : 1);
    ctx.strokeStyle = L.hair; ctx.lineWidth = L.sex === 'm' ? 5 : 3.5; ctx.lineCap = 'round';
    const inY = ey - 15 + Math.min(0, b) * 14 - Math.max(0, b) * 10, outY = ey - 15 - Math.max(0, b) * 8 + Math.min(0, b) * -3;
    ctx.beginPath(); ctx.moveTo(ex - sd * 8, inY); ctx.lineTo(ex + sd * 10, outY); ctx.stroke();
  }
  // nose
  ctx.strokeStyle = hexA('#5A3A2A', 0.8); ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(ft * 1.3 + 1, hy + 10); ctx.quadraticCurveTo(ft * 1.3 + 5, hy + 20, ft * 1.3 - 2, hy + 22); ctx.stroke();
  if (L.sex === 'm') { ctx.fillStyle = 'rgba(40,30,30,0.12)'; ctx.beginPath(); ctx.ellipse(ft * 0.4, hy + 38, 22, 12, 0, 0, 7); ctx.fill(); }
  if (L.blush || mood.blush) { ctx.fillStyle = hexA(PAL.rose, 0.35 + (mood.blush ? 0.2 : 0)); for (const sd of [-1, 1]) { ctx.beginPath(); ctx.ellipse(sd * 21 + ft, hy + 20, 7, 4, 0, 0, 7); ctx.fill(); } }
  if (L.bindi) { ctx.fillStyle = L.bindi; ctx.beginPath(); ctx.arc(ft, hy - 12, 2.6, 0, 7); ctx.fill(); }
  // mouth
  const mx = ft * 1.1, my = hy + 32;
  let m = mood.mouth;
  if (p.talk) m = Math.sin(t * 15) > 0.1 ? 'talk' : m;
  ctx.strokeStyle = '#4A2328'; ctx.lineWidth = 3; ctx.fillStyle = '#5A2630';
  ctx.beginPath();
  if (m === 'smile') { ctx.moveTo(mx - 9, my - 1); ctx.quadraticCurveTo(mx, my + 6, mx + 9, my - 1); ctx.stroke(); }
  else if (m === 'grin') { ctx.moveTo(mx - 10, my - 2); ctx.quadraticCurveTo(mx, my + 10, mx + 10, my - 2); ctx.closePath(); ctx.fill(); }
  else if (m === 'sad') { ctx.moveTo(mx - 8, my + 3); ctx.quadraticCurveTo(mx, my - 3, mx + 8, my + 3); ctx.stroke(); }
  else if (m === 'o' || m === 'talk') { ctx.ellipse(mx, my + 1, m === 'o' ? 5 : 6, m === 'o' ? 7 : 4, 0, 0, 7); ctx.fill(); }
  else { ctx.moveTo(mx - 7, my); ctx.lineTo(mx + 7, my); ctx.stroke(); }

  // hair (front)
  ctx.fillStyle = L.hair; ctx.strokeStyle = fl; ctx.lineWidth = 4;
  if (L.hairStyle === 'swept') {
    ctx.beginPath();
    ctx.moveTo(-38, hy - 2);
    ctx.bezierCurveTo(-46, hy - 40, -30, hy - 66, -2 + ft * 0.4, hy - 68);
    ctx.bezierCurveTo(22 + ft * 0.4, hy - 82, 50, hy - 62, 44, hy - 32);
    ctx.bezierCurveTo(42, hy - 18, 40, hy - 8, 38, hy - 2);
    ctx.bezierCurveTo(34, hy - 20, 30, hy - 28, 16 + ft * 0.4, hy - 34);
    ctx.bezierCurveTo(-4 + ft * 0.4, hy - 40, -24, hy - 32, -32, hy - 16);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    // swept-back strands + grey temples
    ctx.strokeStyle = L.hairHi; ctx.lineWidth = 3;
    for (const o of [-14, 0, 14]) { ctx.beginPath(); ctx.moveTo(o - 10 + ft * 0.4, hy - 40); ctx.quadraticCurveTo(o + 6 + ft * 0.4, hy - 64, o + 26, hy - 66); ctx.stroke(); }
    ctx.strokeStyle = L.grey; ctx.lineWidth = 3;
    for (const sd of [-1, 1]) { ctx.beginPath(); ctx.moveTo(sd * 37, hy - 4); ctx.quadraticCurveTo(sd * 39, hy - 18, sd * 34, hy - 28); ctx.stroke(); }
  } else if (L.hairStyle === 'braid') {
    ctx.beginPath();
    ctx.moveTo(-40, hy + 14);
    ctx.bezierCurveTo(-48, hy - 30, -34, hy - 60, ft * 0.5, hy - 58);
    ctx.bezierCurveTo(34, hy - 60, 48, hy - 30, 40, hy + 14);
    ctx.bezierCurveTo(36, hy - 6, 30, hy - 24, 4 + ft * 0.5, hy - 34);
    ctx.lineTo(-4 + ft * 0.5, hy - 34);
    ctx.bezierCurveTo(-30, hy - 24, -36, hy - 6, -40, hy + 14);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    // loose strands
    ctx.strokeStyle = L.hair; ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.moveTo(-36, hy - 6); ctx.quadraticCurveTo(-44, hy + 14, -38, hy + 30); ctx.stroke();
  }
}

// thought-bubble portrait: just the head, centred at (0,0), ~100 px tall
function drawPortrait(ctx, who, t, mood = 'smile') {
  const L = LOOKS[who] || LOOKS.minesh;
  ctx.save(); ctx.translate(0, 60);
  capsule(ctx, [0, -10], [0, -40], 24, L.skin);
  ctx.fillStyle = L.jacket || L.top; ctx.strokeStyle = PAL.line; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.ellipse(0, 10, 55, 28, 0, Math.PI, 0); ctx.fill(); ctx.stroke();
  drawHead(ctx, L, -92, 0, 0, MOODS[mood] || MOODS.smile, { talk: false }, t, hashStr(who));
  ctx.restore();
}
