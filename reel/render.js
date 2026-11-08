// Renders index.html frame by frame with headless Chromium.
//   node render.js preview 0.5 3.6 ...      -> prev/f_<t>.png (1080x1920) for checking
//   node render.js frames [workers]         -> frames/%05d.jpg at 2160x3840 (4K)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const dir = __dirname, FPS = 30;
async function open(browser, scale) {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: scale });
  page.on('pageerror', e => console.log('ERR', e.message));
  page.on('console', m => console.log('page:', m.text()));
  await page.goto('file://' + path.join(dir, 'index.html'));
  await page.evaluate(() => window.ready);
  return page;
}
(async () => {
  const mode = process.argv[2];
  const browser = await chromium.launch({ args: ['--font-render-hinting=none', '--force-color-profile=srgb'] });
  if (mode === 'preview') {
    const out = path.join(dir, process.env.PREV || 'prev'); fs.mkdirSync(out, { recursive: true });
    const page = await open(browser, Number(process.env.SCALE || 0.5));
    for (const t of process.argv.slice(3).map(Number)) {
      await page.evaluate(t => render(t), t);
      await page.screenshot({ path: path.join(out, `f_${t.toFixed(2)}.png`) });
    }
  } else {
    const workers = Number(process.argv[3] || 4);
    const out = path.join(dir, 'frames'); fs.mkdirSync(out, { recursive: true });
    const pages = await Promise.all(Array.from({ length: workers }, () => open(browser, 2)));
    const N = Math.round((await pages[0].evaluate(() => TL.total)) * FPS);
    let next = 0, done = 0; const t0 = Date.now();
    await Promise.all(pages.map(async page => {
      while (true) {
        const f = next++; if (f >= N) break;
        const file = path.join(out, String(f).padStart(5, '0') + '.jpg');
        if (fs.existsSync(file)) { done++; continue; }
        await page.evaluate(t => render(t), f / FPS);
        await page.screenshot({ path: file, type: 'jpeg', quality: 95 });
        if (++done % 60 === 0) console.log(`${done}/${N} frames, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
      }
    }));
    console.log('done', N, 'frames');
  }
  await browser.close();
})();
