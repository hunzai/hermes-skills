// driver.mjs — the only place motion-studio talks to Remotion. Run from the engine folder (its cwd holds node_modules):
//   bundle <entry.tsx> <publicDir> <outDir>          webpack bundle of a scene (the @motion library is an alias)
//   stills <bundle> <props.json> <outDir> t1 t2 ...  PNGs at those seconds (at_<t>.png)
//   render <bundle> <props.json> <out.mp4> [jobs]    the silent scene video: h264, yuv420p, crf 20, no audio track
//   motion <bundle> <props.json> <from_s>            how long the picture stands still: renders every 0.5 s small, prints JSON
//                                                    (+ `offframe`: visible text crossing the frame edge in those frames)
import { createRequire } from 'node:module';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const APP = process.cwd();
if (!APP || !fs.existsSync(path.join(APP, 'node_modules', 'remotion'))) {
  console.error('the Remotion engine is not installed: run bash <plugin>/scripts/setup.sh'); process.exit(2);
}
const req = createRequire(path.join(APP, 'package.json'));
const { bundle } = req('@remotion/bundler');
const { selectComposition, renderStill, renderMedia, renderFrames, openBrowser } = req('@remotion/renderer');
const NM = path.join(APP, 'node_modules');
const TIMEOUT = Number(process.env.MOTION_RENDER_TIMEOUT_MS || 120000);   // first frame of a heavy 3D scene (textures, thousands of instances) can exceed Remotion's 30 s default under load

const [cmd, ...a] = process.argv.slice(2);
const props = (f) => ({ spec: JSON.parse(fs.readFileSync(f, 'utf8')) });
const chromium = { gl: 'swangle' };

async function comp(serveUrl, inputProps, browser) {
  return selectComposition({ serveUrl, id: 'scene', inputProps, puppeteerInstance: browser, chromiumOptions: chromium, logLevel: 'error', timeoutInMilliseconds: TIMEOUT });
}

async function main() {
  if (cmd === 'bundle') {
    const [entry, pub, out] = a;
    await bundle({
      entryPoint: path.resolve(entry), publicDir: path.resolve(pub), outDir: path.resolve(out), enableCaching: false,
      webpackOverride: (c) => ({
        ...c,
        resolve: { ...c.resolve, modules: [NM, 'node_modules'], alias: { ...(c.resolve?.alias || {}), '@motion': path.join(HERE, 'lib'), '@motion-components': path.join(HERE, 'components'), react: path.join(NM, 'react'), 'react-dom': path.join(NM, 'react-dom'), remotion: path.join(NM, 'remotion'), three: path.join(NM, 'three') } },
        resolveLoader: { ...(c.resolveLoader || {}), modules: [NM, 'node_modules'] },
        module: { ...(c.module || {}), rules: [...((c.module && c.module.rules) || []), { test: /\.glb$/, type: 'asset/inline' }] },
      }),
    });
    console.log(JSON.stringify({ bundle: path.resolve(out) }));
    return;
  }
  const [serveUrl, pf] = a, inputProps = props(pf);
  const browser = await openBrowser('chrome', { chromiumOptions: chromium, logLevel: 'error' });
  try {
    const c = await comp(serveUrl, inputProps, browser);
    if (cmd === 'stills') {
      const [, , outDir, ...times] = a; fs.mkdirSync(outDir, { recursive: true });
      for (const f of fs.readdirSync(outDir)) if (f.startsWith('at_')) fs.rmSync(path.join(outDir, f));
      for (const ts of times) {
        const frame = Math.min(c.durationInFrames - 1, Math.max(0, Math.round(Number(ts) * c.fps)));
        await renderStill({ composition: c, serveUrl, inputProps, frame, output: path.join(outDir, `at_${Number(ts).toFixed(2).padStart(6, '0')}.png`), puppeteerInstance: browser, chromiumOptions: chromium, logLevel: 'error', timeoutInMilliseconds: TIMEOUT });
      }
      console.log(JSON.stringify({ stills: times.length }));
    } else if (cmd === 'render') {
      const [, , out, jobs] = a;
      await renderMedia({ composition: c, serveUrl, inputProps, codec: 'h264', crf: 20, pixelFormat: 'yuv420p', muted: true, outputLocation: out, concurrency: Number(jobs || 2), puppeteerInstance: browser, chromiumOptions: chromium, logLevel: 'error', timeoutInMilliseconds: TIMEOUT });
      console.log(JSON.stringify({ video: out, frames: c.durationInFrames }));
    } else if (cmd === 'motion') {
      const from = Number(a[2] || 0), step = Math.max(1, Math.round(c.fps / 2)), first = Math.min(c.durationInFrames - 1, Math.round(from * c.fps));
      const hashes = new Map();
      const tmp = fs.mkdtempSync(path.join(path.dirname(pf), '.motion-'));
      const off = new Map();   // text -> { text, t0, t1, n, worst box }: visible text crossing the frame edge (logged by stage.tsx)
      const onBrowserLog = (log) => {
        const s = String(log && log.text || ''), i = s.indexOf('MOTION_OFFFRAME ');
        if (i < 0) return;
        let o; try { o = JSON.parse(s.slice(i + 16)); } catch { return; }
        const key = o.text.replace(/\d/g, '#');   // a counting number is one label, not one per value
        const over = Math.max(-o.x0, -o.y0, o.x1 - o.W, o.y1 - o.H), e = off.get(key);
        if (e && over > e.over) e.text = o.text;
        if (!e) off.set(key, { text: o.text, t0: o.t, t1: o.t, n: 1, over: Math.round(over), x0: o.x0, x1: o.x1, y0: o.y0, y1: o.y1 });
        else { e.t0 = Math.min(e.t0, o.t); e.t1 = Math.max(e.t1, o.t); e.n += 1; if (over > e.over) Object.assign(e, { over: Math.round(over), x0: o.x0, x1: o.x1, y0: o.y0, y1: o.y1 }); }
      };
      try {
        await renderFrames({ composition: c, serveUrl, inputProps, imageFormat: 'jpeg', jpegQuality: 60, scale: 0.125, everyNthFrame: step, frameRange: [first, c.durationInFrames - 1], outputDir: tmp, puppeteerInstance: browser, chromiumOptions: chromium, logLevel: 'error', timeoutInMilliseconds: TIMEOUT, concurrency: 2,
          onStart: () => {}, onFrameUpdate: () => {}, onBrowserLog });
        const files = fs.readdirSync(tmp).filter((f) => f.endsWith('.jpeg')).sort();
        let longest = 0, at = from, run = 0, runStart = from, prev = null;
        files.forEach((f, i) => {
          const h = crypto.createHash('sha1').update(fs.readFileSync(path.join(tmp, f))).digest('hex'), t = from + i * step / c.fps;
          if (h === prev) { run += step / c.fps; if (run > longest) { longest = run; at = runStart; } } else { prev = h; run = 0; runStart = t; }
          hashes.set(i, h);
        });
        const offframe = [...off.values()].sort((p, q) => p.t0 - q.t0);
        console.log(JSON.stringify({ static_s: Math.round(longest * 10) / 10, static_at: Math.round(at * 10) / 10, samples: files.length, offframe }));
      } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
    } else throw new Error('unknown command: ' + cmd);
  } finally { await browser.close({ silent: true }); }
}
main().catch((e) => { console.error(String(e && e.stack || e)); process.exit(1); });
