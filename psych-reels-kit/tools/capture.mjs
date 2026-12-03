#!/usr/bin/env node
// Render a Psych Story Reel with headless Chrome (Playwright) + ffmpeg.
//
//   node tools/capture.mjs <project-dir> check                    timeline + shot table, catches script errors
//   node tools/capture.mjs <project-dir> cues                     writes cues.json (sfx times) for mix.py
//   node tools/capture.mjs <project-dir> sheet out.jpg [step] [cols]   contact sheet of title+panel+captions
//   node tools/capture.mjs <project-dir> frames out-prefix "1.2,4.5"   full-size JPEG frames
//   node tools/capture.mjs <project-dir> video out.mp4 [--from s] [--to s] [--fps 30] [--audio file]
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch { ({ chromium } = require('playwright-core')); }
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ENGINE = path.resolve(HERE, '../engine/index.html');
const [projArg, cmd = 'check', ...rest] = process.argv.slice(2);
if (!projArg) { console.error('usage: capture.mjs <project-dir> <check|cues|sheet|frames|video> ...'); process.exit(1); }
const PROJ = path.resolve(projArg);
const opt = (k, d) => { const i = rest.indexOf('--' + k); return i >= 0 ? rest[i + 1] : d; };

const project = JSON.parse(fs.readFileSync(path.join(PROJ, 'project.json'), 'utf8'));
const wordsFile = path.join(PROJ, 'words.json');
if (!fs.existsSync(wordsFile)) { console.error('words.json missing: run  python3 tools/timing.py ' + projArg + '  first'); process.exit(1); }
const words = JSON.parse(fs.readFileSync(wordsFile, 'utf8'));

const launchOpts = { args: ['--allow-file-access-from-files', '--disable-web-security'] };
if (process.env.CHROME_PATH) launchOpts.executablePath = process.env.CHROME_PATH;
const browser = await chromium.launch(launchOpts);
const page = await browser.newPage({ viewport: { width: 600, height: 1000 } });
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', e => errors.push(String(e)));
await page.goto(pathToFileURL(ENGINE).href);
let info;
try {
  info = await page.evaluate(([p, w, b]) => window.__init(p, w, b), [project, words, pathToFileURL(PROJ).href + '/']);
} catch (e) { console.error('INIT FAILED: ' + e.message); await browser.close(); process.exit(1); }

const fmt = s => `${Math.floor(s / 60)}:${(s % 60).toFixed(2).padStart(5, '0')}`;
const fps = +opt('fps', project.fps || 30);

async function frameJpeg(t, q = 0.92) {
  const url = await page.evaluate(([t, q]) => window.__frame(t, q), [t, q]);
  return Buffer.from(url.split(',')[1], 'base64');
}

if (cmd === 'check') {
  console.log(`length ${fmt(info.end)}  shots ${info.shots.length}`);
  for (const s of info.shots) console.log(`  #${String(s.i).padStart(2)}  ${fmt(s.t0)}-${fmt(s.t1)}  ${(s.t1 - s.t0).toFixed(1)}s  line ${s.line}  ${s.set}  ${s.trans}${s.t1 - s.t0 > 4.5 ? '   <- long shot, split it' : ''}`);
  // render a frame from every shot to surface drawing errors
  for (const s of info.shots) for (const u of [0.05, 0.5, 0.95]) await page.evaluate(t => window.__render(t), s.t0 + (s.t1 - s.t0) * u);
  if (errors.length) { console.log('ERRORS:\n' + [...new Set(errors)].join('\n')); process.exitCode = 1; } else console.log('CHECK OK');
} else if (cmd === 'cues') {
  const cues = await page.evaluate(() => window.__cues());
  fs.writeFileSync(path.join(PROJ, 'cues.json'), JSON.stringify({ end: info.end, cues }, null, 1));
  console.log(`cues.json: ${cues.length} cues, end ${info.end.toFixed(2)} s`);
} else if (cmd === 'sheet') {
  const out = path.resolve(rest[0] || path.join(PROJ, 'review/sheet.jpg'));
  const step = +(rest[1] || 0.5), cols = +(rest[2] || 8);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const times = []; for (let t = 0.1; t < info.end; t += step) times.push(+t.toFixed(2));
  const cells = [];
  for (const t of times) cells.push({ t, url: 'data:image/jpeg;base64,' + (await frameJpeg(t, 0.8)).toString('base64') });
  const sheet = await page.evaluate(async ([cells, cols]) => {
    const cw = 360, chh = 370, rows = Math.ceil(cells.length / cols);
    const c = document.createElement('canvas'); c.width = cw * cols; c.height = chh * rows; const x = c.getContext('2d');
    x.fillStyle = '#111'; x.fillRect(0, 0, c.width, c.height);
    for (let i = 0; i < cells.length; i++) {
      const im = new Image(); im.src = cells[i].url; await im.decode();
      const cx = (i % cols) * cw, cy = Math.floor(i / cols) * chh;
      x.drawImage(im, 0, 450, 1080, 1110, cx, cy, cw, chh);
      x.fillStyle = 'rgba(0,0,0,.7)'; x.fillRect(cx, cy, 70, 26); x.fillStyle = '#0f0'; x.font = '18px monospace'; x.fillText(cells[i].t.toFixed(1), cx + 6, cy + 19);
    }
    return c.toDataURL('image/jpeg', 0.85);
  }, [cells, cols]);
  fs.writeFileSync(out, Buffer.from(sheet.split(',')[1], 'base64'));
  console.log(`sheet: ${out}  (${times.length} frames, every ${step}s)`);
} else if (cmd === 'frames') {
  const prefix = path.resolve(rest[0] || path.join(PROJ, 'review/f'));
  fs.mkdirSync(path.dirname(prefix), { recursive: true });
  for (const t of String(rest[1] || '1').split(',').map(Number)) {
    const f = `${prefix}-${t.toFixed(2)}.jpg`;
    fs.writeFileSync(f, await frameJpeg(t, 0.95));   // full 1080x1920 frame
    console.log(f);
  }
} else if (cmd === 'video') {
  const out = path.resolve(rest[0] && !rest[0].startsWith('--') ? rest[0] : path.join(PROJ, 'renders/video.mp4'));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const from = +opt('from', 0), to = +opt('to', info.end);
  let audio = opt('audio', null);
  if (!audio && fs.existsSync(path.join(PROJ, 'renders/audio.m4a'))) audio = path.join(PROJ, 'renders/audio.m4a');
  const n = Math.round((to - from) * fps);
  const args = ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-'];
  if (audio) args.push('-ss', String(from), '-t', String(to - from), '-i', audio);
  args.push('-map', '0:v'); if (audio) args.push('-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest');
  args.push('-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out);
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let k = 0; k < n; k++) {
    const buf = await frameJpeg(from + k / fps, 0.93);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (k % (fps * 5) === 0) process.stdout.write(`\r  frame ${k}/${n}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  console.log(`\nvideo: ${out}  (${n} frames, ${((Date.now() - t0) / 1000).toFixed(0)}s${audio ? ', with audio' : ', NO AUDIO (run mix.py)'})`);
  if (errors.length) console.log('page errors:\n' + [...new Set(errors)].join('\n'));
} else console.error('unknown command ' + cmd);
await browser.close();
