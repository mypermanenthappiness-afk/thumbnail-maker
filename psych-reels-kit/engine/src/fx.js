// Overlays: glowing threads, psychology icons, thought bubbles, phone mock-ups, rings, arrows, labels.
// Positions: [x,y] in the 1920x1080 scene, or "who.part" (part = head|top|heart|chest|hand|feet).

function anchor(A, spec, off = [0, 0]) {
  if (Array.isArray(spec)) return [spec[0] + off[0], spec[1] + off[1]];
  const [who, part = 'head'] = String(spec).split('.');
  const a = A[who]; if (!a) return [VW / 2, VH / 2];
  return [a[part][0] + off[0], a[part][1] + off[1]];
}

// ---------- icons ----------
function iconGlyph(ctx, name, r) {
  ctx.lineWidth = r * 0.12; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const s = r * 0.5;
  ctx.beginPath();
  switch (name) {
    case 'heart':
      ctx.moveTo(0, s * 0.9); ctx.bezierCurveTo(-s * 1.6, -s * 0.2, -s * 0.6, -s * 1.3, 0, -s * 0.45); ctx.bezierCurveTo(s * 0.6, -s * 1.3, s * 1.6, -s * 0.2, 0, s * 0.9);
      ctx.fill(); return;
    case 'eye':
      ctx.moveTo(-s * 1.2, 0); ctx.quadraticCurveTo(0, -s * 1.1, s * 1.2, 0); ctx.quadraticCurveTo(0, s * 1.1, -s * 1.2, 0); ctx.stroke();
      ctx.beginPath(); ctx.arc(0, 0, s * 0.35, 0, 7); ctx.fill(); return;
    case 'lock':
      rrect(ctx, -s * 0.8, -s * 0.1, s * 1.6, s * 1.1, s * 0.2); ctx.fill();
      ctx.beginPath(); ctx.arc(0, -s * 0.1, s * 0.55, Math.PI, 0); ctx.stroke(); return;
    case 'flame':
      ctx.moveTo(0, -s * 1.2); ctx.bezierCurveTo(s * 1.1, -s * 0.2, s * 0.8, s, 0, s); ctx.bezierCurveTo(-s * 0.8, s, -s * 1.1, -s * 0.1, -s * 0.2, -s * 0.5);
      ctx.quadraticCurveTo(-s * 0.1, 0, 0, -s * 1.2); ctx.fill(); return;
    case 'brain':
      for (const [x, y, rr] of [[-0.45, -0.3, 0.55], [0.45, -0.3, 0.55], [-0.5, 0.35, 0.5], [0.5, 0.35, 0.5]]) { ctx.moveTo(x * s + rr * s, y * s); ctx.arc(x * s, y * s, rr * s, 0, 7); }
      ctx.stroke(); ctx.beginPath(); ctx.moveTo(0, -s * 0.8); ctx.lineTo(0, s * 0.8); ctx.stroke(); return;
    case 'chat':
      rrect(ctx, -s * 1.1, -s * 0.8, s * 2.2, s * 1.4, s * 0.4); ctx.fill(); ctx.beginPath(); ctx.moveTo(-s * 0.5, s * 0.5); ctx.lineTo(-s * 0.8, s * 1.1); ctx.lineTo(0, s * 0.55); ctx.fill();
      ctx.fillStyle = PAL.bg1; for (const x of [-0.5, 0, 0.5]) { ctx.beginPath(); ctx.arc(x * s, -s * 0.1, s * 0.13, 0, 7); ctx.fill(); } return;
    case 'shield':
      ctx.moveTo(0, -s * 1.1); ctx.lineTo(s * 0.9, -s * 0.7); ctx.quadraticCurveTo(s * 0.9, s * 0.6, 0, s * 1.1); ctx.quadraticCurveTo(-s * 0.9, s * 0.6, -s * 0.9, -s * 0.7); ctx.closePath(); ctx.fill(); return;
    case 'bell':
      ctx.moveTo(-s * 0.9, s * 0.6); ctx.quadraticCurveTo(-s * 0.7, -s * 1.1, 0, -s * 1.0); ctx.quadraticCurveTo(s * 0.7, -s * 1.1, s * 0.9, s * 0.6); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.arc(0, s * 0.85, s * 0.22, 0, 7); ctx.fill(); return;
    case 'star':
      for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + k * Math.PI / 5, rr = k % 2 ? s * 0.45 : s * 1.1; ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); }
      ctx.closePath(); ctx.fill(); return;
    case 'loop':
      ctx.arc(0, 0, s * 0.8, 0.4, Math.PI * 2 - 0.2); ctx.stroke(); ctx.beginPath(); ctx.moveTo(s * 0.85, -s * 0.5); ctx.lineTo(s * 0.75, s * 0.1); ctx.lineTo(s * 0.25, -s * 0.2); ctx.fill(); return;
    case 'user':
      ctx.arc(0, -s * 0.4, s * 0.45, 0, 7); ctx.fill(); ctx.beginPath(); ctx.ellipse(0, s * 0.75, s * 0.9, s * 0.6, 0, Math.PI, 0); ctx.fill(); return;
    case 'door':
      ctx.rect(-s * 0.6, -s * 1.0, s * 1.2, s * 2.0); ctx.stroke(); ctx.beginPath(); ctx.arc(s * 0.3, 0, s * 0.12, 0, 7); ctx.fill(); return;
    case 'phone':
      rrect(ctx, -s * 0.6, -s * 1.0, s * 1.2, s * 2.0, s * 0.2); ctx.stroke(); ctx.beginPath(); ctx.arc(0, s * 0.75, s * 0.1, 0, 7); ctx.fill(); return;
    case 'mask':
      ctx.ellipse(0, 0, s, s * 0.7, 0, 0, 7); ctx.fill(); ctx.fillStyle = PAL.bg1; ctx.beginPath(); ctx.ellipse(-s * 0.4, -s * 0.1, s * 0.25, s * 0.15, 0, 0, 7); ctx.ellipse(s * 0.4, -s * 0.1, s * 0.25, s * 0.15, 0, 0, 7); ctx.fill(); return;
    case 'magnet':
      ctx.arc(0, -s * 0.1, s * 0.7, Math.PI, 0, true); ctx.lineWidth = r * 0.25; ctx.stroke(); return;
    case 'check':
      ctx.moveTo(-s * 0.8, 0); ctx.lineTo(-s * 0.2, s * 0.6); ctx.lineTo(s * 0.9, -s * 0.6); ctx.lineWidth = r * 0.18; ctx.stroke(); return;
    case 'x':
      ctx.moveTo(-s * 0.7, -s * 0.7); ctx.lineTo(s * 0.7, s * 0.7); ctx.moveTo(s * 0.7, -s * 0.7); ctx.lineTo(-s * 0.7, s * 0.7); ctx.lineWidth = r * 0.18; ctx.stroke(); return;
    default:
      ctx.font = `800 ${r}px Inter`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(name, 0, 2);
  }
}
function iconBadge(ctx, name, x, y, r, a, color = PAL.gold) {
  ctx.save(); ctx.translate(x, y); ctx.globalAlpha = a;
  ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, r * 2.2, color, 0.35); ctx.globalCompositeOperation = 'source-over';
  ctx.fillStyle = 'rgba(14,18,26,0.85)'; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill();
  ctx.strokeStyle = color; ctx.lineWidth = 4; ctx.stroke();
  ctx.fillStyle = color; ctx.strokeStyle = color; iconGlyph(ctx, name, r);
  ctx.restore();
}

// ---------- phone mock-up ----------
function phoneUI(ctx, f, t, lt) {
  const W2 = 470, H2 = W2 * 2.05, K = f.scale ?? 1.3;
  const cx = f.x ?? (f.side === 'left' ? 400 : f.side === 'right' ? 1520 : VW / 2);
  const inP = prog(t, f._t, 0.45, ease.back);
  const y0 = lerp(VH + 80, f.y ?? 60, inP);
  ctx.save(); ctx.translate(cx - W2 * K / 2, y0); ctx.rotate((f.tilt ?? -0.03) * inP); ctx.scale(K, K);
  ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 40;
  ctx.fillStyle = '#0C0E13'; rrect(ctx, 0, 0, W2, H2, 56); ctx.fill(); ctx.shadowBlur = 0;
  ctx.fillStyle = f.dark === false ? '#F4F5F7' : '#16181F'; rrect(ctx, 14, 14, W2 - 28, H2 - 28, 44); ctx.fill();
  ctx.save(); rrect(ctx, 14, 14, W2 - 28, H2 - 28, 44); ctx.clip();
  const fg = f.dark === false ? '#111' : '#F1F2F5', sub = f.dark === false ? '#666' : '#8A8F99';
  ctx.fillStyle = '#0C0E13'; rrect(ctx, W2 / 2 - 60, 26, 120, 30, 15); ctx.fill();
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  const head = (txt) => { ctx.fillStyle = fg; ctx.font = '700 34px Inter'; ctx.fillText(txt, 40, 110); };
  const rows = f.rows || [];
  const avatar = (x, y, r, who, hi) => {
    ctx.save(); ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = hi ? '#3B4252' : '#2A2F3A'; ctx.fill();
    if (hi) { ctx.strokeStyle = PAL.coral; ctx.lineWidth = 5; ctx.stroke(); }
    if (LOOKS[who]) { ctx.clip(); ctx.translate(x, y + r * 0.2); ctx.scale(r / 80, r / 80); drawPortrait(ctx, who, t); }
    else { ctx.fillStyle = '#4A5060'; ctx.beginPath(); ctx.arc(x, y - r * 0.2, r * 0.35, 0, 7); ctx.fill(); ctx.beginPath(); ctx.ellipse(x, y + r * 0.6, r * 0.6, r * 0.4, 0, Math.PI, 0); ctx.fill(); }
    ctx.restore();
  };
  if (f.ui === 'chats' || f.ui === 'viewers') {
    head(f.heading || (f.ui === 'chats' ? 'Chats' : 'Viewed by'));
    rows.forEach((rw, k) => {
      const a = prog(t, f._t + 0.35 + k * 0.12, 0.3); const y = 190 + k * 118;
      ctx.globalAlpha = a;
      if (rw.hi) { ctx.fillStyle = hexA(PAL.gold, 0.12 + 0.06 * Math.sin(t * 4)); ctx.fillRect(14, y - 54, W2 - 28, 108); }
      avatar(84, y, 42, rw.who, rw.hi);
      ctx.fillStyle = fg; ctx.font = '700 30px Inter'; ctx.fillText(rw.name || '', 146, y - 14);
      ctx.fillStyle = sub; ctx.font = '500 24px Inter'; ctx.fillText(rw.text || '', 146, y + 22);
      if (rw.badge) { ctx.fillStyle = PAL.coral; ctx.beginPath(); ctx.arc(W2 - 70, y, 16, 0, 7); ctx.fill(); }
      ctx.globalAlpha = 1;
    });
  } else if (f.ui === 'share') {
    head('Share'); ctx.fillStyle = sub; ctx.font = '500 24px Inter'; ctx.fillText('Send to', 40, 160);
    rows.forEach((rw, k) => {
      const a = prog(t, f._t + 0.35 + k * 0.1, 0.3); const x = 90 + (k % 3) * 140, y = 260 + Math.floor(k / 3) * 190;
      ctx.globalAlpha = a; avatar(x, y, 52, rw.who, rw.hi);
      ctx.fillStyle = fg; ctx.font = '600 22px Inter'; ctx.textAlign = 'center'; ctx.fillText(rw.name || '', x, y + 80); ctx.textAlign = 'left'; ctx.globalAlpha = 1;
    });
  } else if (f.ui === 'dm') {
    avatar(70, 100, 34, f.with, false); ctx.fillStyle = fg; ctx.font = '700 30px Inter'; ctx.fillText(f.name || '', 120, 100);
    let y = 200;
    (f.msgs || []).forEach((m, k) => {
      const ta = f._t + (m.at ?? 0.5 + k * 0.7); const a = prog(t, ta, 0.25, ease.back); if (a <= 0) return;
      ctx.font = '500 26px Inter'; const tw = Math.min(ctx.measureText(m.text).width, W2 - 150) + 40;
      const x = m.me ? W2 - 40 - tw : 40;
      ctx.save(); ctx.globalAlpha = clamp(a); ctx.translate(x + tw / 2, y + 30); ctx.scale(a, a); ctx.translate(-(x + tw / 2), -(y + 30));
      ctx.fillStyle = m.me ? '#3E7BFA' : '#2C313C'; rrect(ctx, x, y, tw, 60, 26); ctx.fill();
      ctx.fillStyle = '#FFF'; ctx.fillText(m.text, x + 20, y + 31); ctx.restore();
      y += 84;
    });
    if (f.typing) { const a = prog(t, f._t + f.typing, 0.2); if (a > 0) { ctx.globalAlpha = a; ctx.fillStyle = '#2C313C'; rrect(ctx, 40, y, 110, 56, 26); ctx.fill(); ctx.fillStyle = '#AAB'; for (let k = 0; k < 3; k++) { ctx.beginPath(); ctx.arc(70 + k * 26, y + 28 - 5 * Math.max(0, Math.sin(t * 8 - k)), 7, 0, 7); ctx.fill(); } ctx.globalAlpha = 1; } }
  }
  if (f.tap != null) { // finger tap ripple
    const tt = f._t + f.tap; const a = prog(t, tt, 0.5, ease.lin);
    if (t >= tt && a < 1) { const [tx, ty] = f.tapAt || [W2 / 2, 190]; ctx.strokeStyle = hexA('#FFFFFF', 0.8 * (1 - a)); ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(tx, ty, 20 + 50 * a, 0, 7); ctx.stroke(); ctx.fillStyle = hexA('#FFFFFF', 0.5 * (1 - a)); ctx.beginPath(); ctx.arc(tx, ty, 22, 0, 7); ctx.fill(); }
  }
  ctx.restore(); ctx.restore();
}

// ---------- thought bubble ----------
function bubble(ctx, A, f, t) {
  const a = prog(t, f._t, 0.4, ease.back); if (a <= 0) return;
  const [hx, hy] = anchor(A, (f.of || 'minesh') + '.head');
  const dir = f.dir ?? 1;
  const cx = hx + dir * (f.dx ?? 230), cy = hy - (f.dy ?? 200), R = f.r ?? 120;
  ctx.save();
  ctx.globalAlpha = clamp(a * 1.5);
  ctx.fillStyle = 'rgba(245,242,235,0.95)'; ctx.strokeStyle = PAL.line; ctx.lineWidth = 4;
  [[0.18, 12], [0.36, 20]].forEach(([k, r]) => { ctx.beginPath(); ctx.arc(lerp(hx + dir * 50, cx, k), lerp(hy - 40, cy, k + 0.1), r * a, 0, 7); ctx.fill(); ctx.stroke(); });
  ctx.translate(cx, cy); ctx.scale(a, a);
  ctx.beginPath();
  for (let k = 0; k < 9; k++) { const an = k / 9 * Math.PI * 2; ctx.moveTo(Math.cos(an) * R * 0.78 + 46, Math.sin(an) * R * 0.62); ctx.arc(Math.cos(an) * R * 0.78, Math.sin(an) * R * 0.62, 46, 0, 7); }
  ctx.fill(); ctx.stroke();
  ctx.beginPath(); ctx.ellipse(0, 0, R * 0.86, R * 0.7, 0, 0, 7); ctx.fill();
  ctx.save(); ctx.beginPath(); ctx.ellipse(0, 0, R * 0.86, R * 0.7, 0, 0, 7); ctx.clip();
  if (f.show && LOOKS[f.show]) { ctx.fillStyle = f.tint || '#F3D7C6'; ctx.fillRect(-R, -R, 2 * R, 2 * R); ctx.translate(0, R * 0.12); ctx.scale(R / 105, R / 105); drawPortrait(ctx, f.show, t, f.mood || 'smile'); }
  else if (f.icon) { ctx.fillStyle = PAL.coral; ctx.strokeStyle = PAL.coral; iconGlyph(ctx, f.icon, R * 0.9); }
  ctx.restore(); ctx.restore();
}

// ---------- glowing thread ----------
function thread(ctx, A, f, t) {
  const p = prog(t, f._t, f.dur ?? 0.9, ease.io); if (p <= 0) return;
  const P0 = anchor(A, f.from, f.fromOff), P3 = anchor(A, f.to, f.toOff);
  const sag = f.sag ?? 90, wob = Math.sin(t * 2) * 12;
  const P1 = [lerp(P0[0], P3[0], 0.33), lerp(P0[1], P3[1], 0.33) + sag + wob], P2 = [lerp(P0[0], P3[0], 0.66), lerp(P0[1], P3[1], 0.66) + sag - wob];
  const pt = u => { const v = 1 - u; return [v * v * v * P0[0] + 3 * v * v * u * P1[0] + 3 * v * u * u * P2[0] + u * u * u * P3[0], v * v * v * P0[1] + 3 * v * v * u * P1[1] + 3 * v * u * u * P2[1] + u * u * u * P3[1]]; };
  const col = f.color || PAL.thread;
  const fade = f.out != null ? 1 - prog(t, f._t + f.out, 0.5) : 1;
  ctx.save(); ctx.globalAlpha = fade; ctx.lineCap = 'round';
  for (const [w, a] of [[16, 0.15], [8, 0.35], [3.5, 1]]) {
    ctx.strokeStyle = hexA(col, a); ctx.lineWidth = w; ctx.beginPath();
    for (let k = 0; k <= 60; k++) { const q = pt(k / 60 * p); k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }
    ctx.stroke();
  }
  ctx.globalCompositeOperation = 'lighter';
  const sp = pt(p < 1 ? p : (t * 0.5 % 1)); glow(ctx, sp[0], sp[1], 40, col, 0.8);
  if (f.snap != null) { const sa = prog(t, f._t + f.snap, 0.4); if (sa > 0) { const m = pt(0.5); glow(ctx, m[0], m[1], 140 * sa, '#FFFFFF', 0.6 * (1 - sa)); } }
  ctx.restore();
}

// ---------- rings (the loop) ----------
function rings(ctx, A, f, t) {
  const a = prog(t, f._t, 0.6); if (a <= 0) return;
  const brk = f.break != null ? prog(t, f._t + f.break, 0.6) : 0;
  const [cx, cy] = anchor(A, f.around || 'minesh.chest', f.off);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let k = 0; k < (f.n || 2); k++) {
    const rx = (f.r || 190) + k * 40, ry = rx * 0.32, rot = (k ? -0.25 : 0.2) + Math.sin(t * 0.8 + k) * 0.05;
    ctx.save(); ctx.translate(cx, cy - k * 70); ctx.rotate(rot);
    ctx.strokeStyle = hexA(f.color || PAL.gold, 0.85 * a * (1 - brk)); ctx.lineWidth = 6; ctx.setLineDash([60 + 300 * (1 - brk), 30 + 200 * brk]); ctx.lineDashOffset = -t * 220 * (k ? -1 : 1);
    ctx.beginPath(); ctx.ellipse(0, 0, rx * (1 + brk * 0.6), ry * (1 + brk * 0.6), 0, 0, 7); ctx.stroke();
    ctx.setLineDash([]); ctx.restore();
  }
  glow(ctx, cx, cy, 260, f.color || PAL.gold, 0.15 * a * (1 - brk));
  if (brk > 0 && brk < 1) { const r = rng(5); for (let k = 0; k < 24; k++) { const an = r() * 7, d = 80 + brk * 420 * (0.5 + r()); glow(ctx, cx + Math.cos(an) * d, cy + Math.sin(an) * d * 0.5, 18, PAL.gold, 0.7 * (1 - brk)); } }
  ctx.restore();
}

function arrow(ctx, A, f, t) {
  const p = prog(t, f._t, f.dur ?? 0.6, ease.io); if (p <= 0) return;
  const P0 = anchor(A, f.from), P2 = anchor(A, f.to); const P1 = [lerp(P0[0], P2[0], 0.5), Math.min(P0[1], P2[1]) - (f.bend ?? 140)];
  const q = u => [(1 - u) * (1 - u) * P0[0] + 2 * (1 - u) * u * P1[0] + u * u * P2[0], (1 - u) * (1 - u) * P0[1] + 2 * (1 - u) * u * P1[1] + u * u * P2[1]];
  ctx.save(); ctx.strokeStyle = f.color || PAL.yellow; ctx.fillStyle = f.color || PAL.yellow; ctx.lineWidth = 10; ctx.lineCap = 'round'; ctx.setLineDash([26, 18]);
  ctx.beginPath(); for (let k = 0; k <= 40; k++) { const v = q(k / 40 * p); k ? ctx.lineTo(v[0], v[1]) : ctx.moveTo(v[0], v[1]); } ctx.stroke(); ctx.setLineDash([]);
  const e = q(p), b = q(Math.max(0, p - 0.05)); const an = Math.atan2(e[1] - b[1], e[0] - b[0]);
  ctx.translate(e[0], e[1]); ctx.rotate(an); ctx.beginPath(); ctx.moveTo(22, 0); ctx.lineTo(-18, -20); ctx.lineTo(-18, 20); ctx.closePath(); ctx.fill();
  ctx.restore();
}

function hearts(ctx, A, f, t) {
  const [x, y] = anchor(A, f.around || 'meera.top', f.off);
  for (let k = 0; k < (f.n || 3); k++) {
    const tt = f._t + k * 0.25, a = prog(t, tt, 0.4, ease.back); if (a <= 0) continue;
    const life = clamp((t - tt) / 2.4), yy = y - life * 160 - k * 10, xx = x + Math.sin(t * 2 + k) * 30 + (k - 1) * 50;
    ctx.save(); ctx.globalAlpha = 1 - life; ctx.translate(xx, yy); ctx.scale(a, a);
    ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, 60, PAL.rose, 0.4); ctx.globalCompositeOperation = 'source-over';
    ctx.fillStyle = PAL.rose; ctx.strokeStyle = PAL.rose; iconGlyph(ctx, 'heart', 46); ctx.restore();
  }
}

function aura(ctx, A, f, t) {
  const a = prog(t, f._t, 0.6); if (a <= 0) return;
  const [x, y] = anchor(A, f.around || 'minesh.chest');
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, (f.r || 300) * (1 + 0.04 * Math.sin(t * 3)), f.color || PAL.gold, (f.a ?? 0.35) * a); ctx.restore();
}

// screen-space label inside the panel (list points: "1. BODY LANGUAGE")
function label(ctx, f, t) {
  const a = prog(t, f._t, 0.35, ease.back); if (a <= 0) return;
  ctx.save(); ctx.font = '800 54px Inter'; const tw = ctx.measureText(f.text).width;
  const x = f.x ?? 60, y = f.y ?? 60;
  ctx.translate(x, y + 40); ctx.scale(a, a); ctx.translate(-x, -(y + 40));
  ctx.fillStyle = f.bg || PAL.gold; rrect(ctx, x, y, tw + 60, 84, 20); ctx.fill();
  ctx.fillStyle = '#121212'; ctx.textBaseline = 'middle'; ctx.fillText(f.text, x + 30, y + 44); ctx.restore();
}

function drawFx(ctx, A, list, t, screen) {
  for (const f of list || []) {
    if (t < f._t - 0.001) continue;
    if (f.until != null && t > f._t + f.until) continue;
    const isScreen = f.type === 'phone' || f.type === 'label';
    if (isScreen !== screen) continue;
    switch (f.type) {
      case 'thread': thread(ctx, A, f, t); break;
      case 'icons': {
        const items = f.items || []; const [cx, cy] = anchor(A, f.around || 'minesh.head', f.off);
        items.forEach((name, k) => {
          const tt = f._t + k * (f.step ?? 0.22); const a = prog(t, tt, 0.35, ease.back); if (a <= 0) return;
          let x, y; const n = items.length;
          if (f.layout === 'row') { x = cx + (k - (n - 1) / 2) * (f.gap || 170); y = cy; }
          else if (f.layout === 'ring') { const an = k / n * Math.PI * 2 + t * 0.3; x = cx + Math.cos(an) * (f.r || 260); y = cy + Math.sin(an) * (f.r || 260) * 0.45; }
          else { const an = Math.PI + (k + 0.5) / n * Math.PI; x = cx + Math.cos(an) * (f.r || 280); y = cy + 40 + Math.sin(an) * (f.r || 280) * 0.55; }
          y += Math.sin(t * 2.2 + k) * 8 - (1 - a) * 30;
          iconBadge(ctx, name, x, y, (f.size || 54) * Math.min(a, 1.15), clamp(a), f.color);
        });
        break;
      }
      case 'bubble': bubble(ctx, A, f, t); break;
      case 'rings': rings(ctx, A, f, t); break;
      case 'arrow': arrow(ctx, A, f, t); break;
      case 'hearts': hearts(ctx, A, f, t); break;
      case 'aura': aura(ctx, A, f, t); break;
      case 'phone': phoneUI(ctx, f, t); break;
      case 'label': label(ctx, f, t); break;
    }
  }
}
