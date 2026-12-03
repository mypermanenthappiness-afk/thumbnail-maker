// Moody flat-2D sets in the 1920x1080 scene space. Each set draws its background and
// returns { floor, front?(ctx,t) } — `front` is drawn over the characters (table tops etc.).

function vgrad(ctx, y0, y1, stops) {
  const g = ctx.createLinearGradient(0, y0, 0, y1); stops.forEach(([o, c]) => g.addColorStop(o, c)); return g;
}
function fillRect(ctx, c, x, y, w, h) { ctx.fillStyle = c; ctx.fillRect(x, y, w, h); }
function outlined(ctx, fill, lw = 4) { ctx.fillStyle = fill; ctx.fill(); ctx.strokeStyle = PAL.line; ctx.lineWidth = lw; ctx.stroke(); }

function lampGlow(ctx, x, y, r = 360, a = 0.4) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, r, PAL.gold, a * 0.6); glow(ctx, x, y, r * 0.35, '#FFE7A8', a); ctx.restore();
}
function floorLamp(ctx, x, floorY, t) {
  ctx.strokeStyle = '#8C6B3A'; ctx.lineWidth = 7;
  ctx.beginPath(); ctx.moveTo(x, floorY - 330); ctx.lineTo(x - 40, floorY); ctx.moveTo(x, floorY - 330); ctx.lineTo(x + 40, floorY); ctx.moveTo(x, floorY - 330); ctx.lineTo(x, floorY); ctx.stroke();
  const fl = 1 + Math.sin(t * 3.1) * 0.015;
  ctx.beginPath(); ctx.moveTo(x - 70, floorY - 330); ctx.lineTo(x + 70, floorY - 330); ctx.lineTo(x + 52, floorY - 440); ctx.lineTo(x - 52, floorY - 440); ctx.closePath();
  outlined(ctx, '#FFE3A0');
  lampGlow(ctx, x, floorY - 390, 420 * fl, 0.45);
}
function plant(ctx, x, floorY, s = 1) {
  ctx.fillStyle = '#5B4636'; ctx.beginPath(); ctx.moveTo(x - 40 * s, floorY - 90 * s); ctx.lineTo(x + 40 * s, floorY - 90 * s); ctx.lineTo(x + 30 * s, floorY); ctx.lineTo(x - 30 * s, floorY); ctx.closePath(); outlined(ctx, '#4A3A30');
  const r = rng(Math.round(x));
  for (let k = 0; k < 11; k++) {
    const a = -Math.PI / 2 + (r() - 0.5) * 2.2, len = (90 + r() * 120) * s;
    const ex = x + Math.cos(a) * len, ey = floorY - 90 * s + Math.sin(a) * len;
    ctx.beginPath(); ctx.ellipse(ex, ey, 16 * s, 40 * s, a + Math.PI / 2, 0, 7); outlined(ctx, k % 2 ? '#2E5A4C' : '#3B6E5C', 3);
  }
}
function windowNight(ctx, x, y, w, h, t) {
  ctx.fillStyle = vgrad(ctx, y, y + h, [[0, '#24365A'], [1, '#121C30']]); ctx.fillRect(x, y, w, h);
  const r = rng(7); ctx.fillStyle = 'rgba(255,255,255,0.7)';
  for (let k = 0; k < 18; k++) { ctx.globalAlpha = 0.4 + 0.4 * Math.sin(t * 2 + k); ctx.fillRect(x + r() * w, y + r() * h * 0.7, 2.5, 2.5); }
  ctx.globalAlpha = 1;
  ctx.fillStyle = '#F3EBD2'; ctx.beginPath(); ctx.arc(x + w * 0.7, y + h * 0.28, 34, 0, 7); ctx.fill(); glow(ctx, x + w * 0.7, y + h * 0.28, 110, '#F3EBD2', 0.25);
  ctx.strokeStyle = '#0B0F18'; ctx.lineWidth = 14; ctx.strokeRect(x, y, w, h);
  ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(x + w / 2, y); ctx.lineTo(x + w / 2, y + h); ctx.moveTo(x, y + h / 2); ctx.lineTo(x + w, y + h / 2); ctx.stroke();
}

const SETS = {
  bedroom(ctx, t, o = {}) {
    const floor = 930;
    ctx.fillStyle = vgrad(ctx, 0, floor, [[0, '#17202C'], [1, '#202B39']]); ctx.fillRect(0, 0, VW, floor);
    ctx.fillStyle = vgrad(ctx, floor - 140, VH, [[0, '#1A232E'], [1, '#121820']]); ctx.fillRect(0, floor - 140, VW, VH);
    fillRect(ctx, '#0E141C', 0, floor - 142, VW, 6);
    windowNight(ctx, 230, 150, 330, 380, t);
    // bed
    const bx = o.bedX ?? 980;
    ctx.beginPath(); rrect(ctx, bx - 380, 470, 760, 330, 26); outlined(ctx, '#2A3442');            // headboard
    ctx.beginPath(); rrect(ctx, bx - 420, 720, 840, 120, 18); outlined(ctx, '#C9C3B5');            // mattress
    ctx.beginPath(); rrect(ctx, bx - 420, 760, 840, 90, 14); outlined(ctx, '#3D5566');             // blanket
    fillRect(ctx, '#232C38', bx - 400, 850, 30, 70); fillRect(ctx, '#232C38', bx + 370, 850, 30, 70);
    ctx.beginPath(); rrect(ctx, bx - 330, 650, 220, 90, 30); outlined(ctx, '#E5DFD2');             // pillows
    ctx.beginPath(); rrect(ctx, bx + 110, 650, 220, 90, 30); outlined(ctx, '#E5DFD2');
    // nightstand + small lamp
    const nx = bx - 560; ctx.beginPath(); rrect(ctx, nx - 80, 700, 160, 200, 10); outlined(ctx, '#2C3644');
    ctx.beginPath(); ctx.moveTo(nx - 40, 600); ctx.lineTo(nx + 40, 600); ctx.lineTo(nx + 30, 540); ctx.lineTo(nx - 30, 540); ctx.closePath(); outlined(ctx, '#FFE0A0');
    fillRect(ctx, '#8C6B3A', nx - 4, 600, 8, 100); lampGlow(ctx, nx, 570, 300, 0.4);
    if (o.lamp !== false) floorLamp(ctx, 1640, floor, t);
    plant(ctx, 1820, floor, 0.9);
    return { floor, seat: [bx, floor] };
  },
  cafe(ctx, t, o = {}) {
    const floor = 960;
    ctx.fillStyle = vgrad(ctx, 0, floor, [[0, '#1C2230'], [1, '#262E3E']]); ctx.fillRect(0, 0, VW, VH);
    // big window with city bokeh
    ctx.fillStyle = vgrad(ctx, 120, 640, [[0, '#121A2A'], [1, '#1E2A40']]); ctx.fillRect(240, 120, 1440, 520);
    const r = rng(11); ctx.save(); ctx.beginPath(); ctx.rect(240, 120, 1440, 520); ctx.clip();
    for (let k = 0; k < 40; k++) { const c = [PAL.gold, PAL.red, '#FFB36B', '#9FC7FF'][k % 4]; glow(ctx, 240 + r() * 1440, 260 + r() * 360, 20 + r() * 40, c, 0.35 + 0.15 * Math.sin(t * 1.5 + k)); }
    ctx.restore();
    ctx.strokeStyle = '#0B0F18'; ctx.lineWidth = 16; ctx.strokeRect(240, 120, 1440, 520);
    ctx.lineWidth = 10; [720, 1200].forEach(x => { ctx.beginPath(); ctx.moveTo(x, 120); ctx.lineTo(x, 640); ctx.stroke(); });
    fillRect(ctx, '#2E2620', 0, 640, VW, 24);
    ctx.fillStyle = vgrad(ctx, 664, VH, [[0, '#2A2420'], [1, '#1A1614']]); ctx.fillRect(0, 664, VW, VH);
    // pendant lamps
    [560, 960, 1360].forEach((x, k) => {
      ctx.strokeStyle = '#0B0F18'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 150); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(x - 50, 200); ctx.quadraticCurveTo(x, 120, x + 50, 200); ctx.closePath(); outlined(ctx, '#1F2630', 3);
      lampGlow(ctx, x, 210, 260, 0.35 + 0.03 * Math.sin(t * 2 + k));
    });
    plant(ctx, 120, floor, 1.1);
    const tx = o.tableX ?? 960;
    return {
      floor, seat: [tx, floor],
      front(ctx) {
        ctx.beginPath(); ctx.ellipse(tx, 770, 260, 56, 0, 0, 7); outlined(ctx, '#6B4E37');
        ctx.beginPath(); ctx.ellipse(tx, 764, 250, 46, 0, 0, 7); ctx.fillStyle = '#7C5A40'; ctx.fill();
        fillRect(ctx, '#3A2A1E', tx - 14, 820, 28, 140);
        [[-90, 0], [90, 1]].forEach(([dx, k]) => {
          ctx.beginPath(); rrect(ctx, tx + dx - 22, 712, 44, 50, 8); outlined(ctx, '#F2EDE4', 3);
          ctx.strokeStyle = hexA('#FFFFFF', 0.35); ctx.lineWidth = 3;
          for (let s = 0; s < 2; s++) { const ph = (t * 0.6 + s * 0.5 + k * 0.3) % 1; ctx.globalAlpha = 1 - ph; ctx.beginPath(); ctx.moveTo(tx + dx - 6 + s * 12, 700 - ph * 60); ctx.quadraticCurveTo(tx + dx + 8 + s * 12, 680 - ph * 60, tx + dx - 4 + s * 12, 660 - ph * 60); ctx.stroke(); }
          ctx.globalAlpha = 1;
        });
      },
    };
  },
  street(ctx, t) {
    const floor = 940;
    ctx.fillStyle = vgrad(ctx, 0, floor, [[0, '#0D1320'], [1, '#1E2A3C']]); ctx.fillRect(0, 0, VW, VH);
    const r = rng(23);
    for (let k = 0; k < 9; k++) {
      const x = k * 230 - 40 + r() * 40, h = 300 + r() * 380, w = 180 + r() * 60;
      ctx.fillStyle = '#121A28'; ctx.fillRect(x, floor - 120 - h, w, h + 120);
      for (let wy = floor - 90 - h; wy < floor - 160; wy += 54) for (let wx = x + 20; wx < x + w - 30; wx += 46) if (r() > 0.6) { ctx.fillStyle = hexA(PAL.gold, 0.25 + r() * 0.4); ctx.fillRect(wx, wy, 20, 28); }
    }
    ctx.fillStyle = vgrad(ctx, floor - 60, VH, [[0, '#262E3A'], [1, '#161B24']]); ctx.fillRect(0, floor - 60, VW, VH);
    [380, 1540].forEach(x => {
      fillRect(ctx, '#0B0F18', x - 6, floor - 520, 12, 520);
      ctx.beginPath(); ctx.moveTo(x - 40, floor - 520); ctx.lineTo(x + 40, floor - 520); ctx.lineTo(x + 26, floor - 548); ctx.lineTo(x - 26, floor - 548); ctx.closePath(); outlined(ctx, '#1A1F28', 3);
      ctx.save(); ctx.globalCompositeOperation = 'lighter';
      const g = ctx.createLinearGradient(0, floor - 520, 0, floor); g.addColorStop(0, hexA(PAL.gold, 0.28)); g.addColorStop(1, hexA(PAL.gold, 0.04));
      ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x - 30, floor - 520); ctx.lineTo(x + 30, floor - 520); ctx.lineTo(x + 220, floor); ctx.lineTo(x - 220, floor); ctx.closePath(); ctx.fill();
      glow(ctx, x, floor - 515, 140, PAL.gold, 0.5); ctx.restore();
    });
    return { floor };
  },
  doorway(ctx, t, o = {}) {
    const floor = 940, dx = o.doorX ?? 1380;
    ctx.fillStyle = vgrad(ctx, 0, floor, [[0, '#121822'], [1, '#1B2330']]); ctx.fillRect(0, 0, VW, VH);
    fillRect(ctx, '#141A23', 0, floor - 40, VW, VH);
    // light spill on the floor
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createLinearGradient(0, floor - 40, 0, VH); g.addColorStop(0, hexA(PAL.gold, 0.35)); g.addColorStop(1, hexA(PAL.gold, 0.02));
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(dx - 130, floor - 40); ctx.lineTo(dx + 130, floor - 40); ctx.lineTo(dx + 420, VH); ctx.lineTo(dx - 520, VH); ctx.closePath(); ctx.fill();
    ctx.restore();
    ctx.fillStyle = vgrad(ctx, 230, floor, [[0, '#FFE7A8'], [1, '#F6BB42']]); ctx.fillRect(dx - 130, 230, 260, floor - 270);
    lampGlow(ctx, dx, 560, 520, 0.4 + 0.03 * Math.sin(t * 2));
    ctx.strokeStyle = '#0B0F18'; ctx.lineWidth = 18; ctx.strokeRect(dx - 139, 221, 278, floor - 252);
    plant(ctx, 220, floor, 1);
    return { floor };
  },
  lounge(ctx, t) {
    const floor = 950;
    ctx.fillStyle = vgrad(ctx, 0, floor, [[0, '#141A26'], [1, '#1D2534']]); ctx.fillRect(0, 0, VW, VH);
    fillRect(ctx, '#151B24', 0, floor - 60, VW, VH);
    [520, 1400].forEach(x => { ctx.save(); ctx.globalCompositeOperation = 'lighter'; const g = ctx.createLinearGradient(0, 0, 0, floor); g.addColorStop(0, 'rgba(255,240,210,0.16)'); g.addColorStop(1, 'rgba(255,240,210,0.02)'); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x - 40, 0); ctx.lineTo(x + 40, 0); ctx.lineTo(x + 260, floor); ctx.lineTo(x - 260, floor); ctx.closePath(); ctx.fill(); ctx.restore(); });
    ctx.beginPath(); rrect(ctx, 80, 700, 360, 190, 30); outlined(ctx, '#E9E4DA');
    ctx.beginPath(); rrect(ctx, 1560, 640, 120, 260, 10); outlined(ctx, '#DCD6CB');
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 1620, 600, 160, PAL.gold, 0.3); ctx.restore();
    return { floor };
  },
  void(ctx, t, o = {}) {
    const g = ctx.createRadialGradient(VW / 2, VH * 0.55, 50, VW / 2, VH * 0.55, VW * 0.7);
    g.addColorStop(0, '#22303E'); g.addColorStop(1, '#0B0F15'); ctx.fillStyle = g; ctx.fillRect(0, 0, VW, VH);
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    glow(ctx, VW * 0.3 + Math.sin(t * 0.4) * 40, VH * 0.45, 520, o.mistA || '#7A2232', 0.28);
    glow(ctx, VW * 0.72 + Math.cos(t * 0.35) * 40, VH * 0.5, 520, o.mistB || '#24456E', 0.32);
    ctx.restore();
    ctx.fillStyle = 'rgba(0,0,0,0.35)'; ctx.beginPath(); ctx.ellipse(VW / 2, 930, 520, 50, 0, 0, 7); ctx.fill();
    ctx.strokeStyle = hexA(PAL.gold, 0.25); ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(VW / 2, 930, 420, 38, 0, 0, 7); ctx.stroke();
    return { floor: 930 };
  },
  dawn(ctx, t) {
    const hz = 560;
    ctx.fillStyle = vgrad(ctx, 0, hz, [[0, '#1B2340'], [0.55, '#9A5A63'], [1, '#FFB86B']]); ctx.fillRect(0, 0, VW, hz);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, VW / 2, hz, 700, '#FFC96B', 0.45); ctx.restore();
    ctx.fillStyle = '#FFE3A6'; ctx.beginPath(); ctx.arc(VW / 2, hz + 10, 80, Math.PI, 0); ctx.fill();
    ctx.fillStyle = '#3A3050'; ctx.beginPath(); ctx.moveTo(0, hz); for (let x = 0; x <= VW; x += 80) ctx.lineTo(x, hz - 40 - 30 * Math.sin(x / 210)); ctx.lineTo(VW, hz + 20); ctx.lineTo(0, hz + 20); ctx.fill();
    ctx.fillStyle = vgrad(ctx, hz, VH, [[0, '#2C2A40'], [1, '#141824']]); ctx.fillRect(0, hz, VW, VH);
    ctx.fillStyle = vgrad(ctx, hz, VH, [[0, '#FFE0A6'], [1, '#C9935F']]);
    ctx.beginPath(); ctx.moveTo(VW / 2 - 12, hz + 4); ctx.bezierCurveTo(VW / 2 + 200, hz + 150, VW / 2 - 320, hz + 300, VW / 2 - 260, VH);
    ctx.lineTo(VW / 2 + 260, VH); ctx.bezierCurveTo(VW / 2 + 80, hz + 300, VW / 2 + 260, hz + 150, VW / 2 + 12, hz + 4); ctx.closePath(); ctx.fill();
    return { floor: 1000 };
  },
};

// AI / hand-made background plate (any 16:9 image), drawn cover-fit.
function drawPlate(ctx, path) {
  const im = IMG[path]; if (!im) { ctx.fillStyle = PAL.bg1; ctx.fillRect(0, 0, VW, VH); return; }
  const s = Math.max(VW / im.width, VH / im.height);
  ctx.drawImage(im, (VW - im.width * s) / 2, (VH - im.height * s) / 2, im.width * s, im.height * s);
}

// floating red bokeh + dust, the channel's signature texture
function particles(ctx, t, seed, kind = 'embers', n = 26) {
  if (kind === 'none') return;
  const r = rng(seed);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let k = 0; k < n; k++) {
    const x0 = r() * VW, y0 = r() * VH, sp = 8 + r() * 22, rad = kind === 'gold' ? 3 + r() * 8 : 5 + r() * 14;
    const x = x0 + Math.sin(t * 0.5 + k) * 20, y = ((y0 - t * sp) % VH + VH) % VH;
    const c = kind === 'gold' ? PAL.gold : (k % 3 ? PAL.red : '#FF6B6B');
    glow(ctx, x, y, rad * 2.2, c, 0.22 + 0.12 * Math.sin(t * 2 + k));
  }
  for (let k = 0; k < 30; k++) { const x = r() * VW, y = ((r() * VH - t * 6) % VH + VH) % VH; ctx.fillStyle = 'rgba(255,255,255,0.18)'; ctx.fillRect(x, y, 2, 2); }
  ctx.restore();
}
