// Draws the 1080x1350 Instagram job cards listed in social/ig/cards.json (written by instagram_feed.py)
// in the site's look (dark grid, orange accent, hazard stripe) and saves each as social/ig/<id>.jpg.
// Instagram only takes JPEG images. Run: node scripts/instagram_cards.js
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const dir = path.join(__dirname, '..', 'social', 'ig');
const cards = JSON.parse(fs.readFileSync(path.join(dir, 'cards.json'), 'utf8'));
const esc = s => String(s || '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const head = `<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;800;900&family=IBM+Plex+Mono:wght@500&display=block" rel="stylesheet">
<style>
*{margin:0;box-sizing:border-box}
body{width:1080px;height:1350px;background:#121412;color:#eef0ea;font-family:Archivo,sans-serif;overflow:hidden;position:relative}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:40px 40px}
.stripe{position:absolute;left:0;right:0;bottom:0;height:16px;background:repeating-linear-gradient(-45deg,#ef8a5f 0 18px,#121412 18px 36px)}
.wrap{position:absolute;inset:0;padding:90px 90px 110px;display:flex;flex-direction:column;justify-content:space-between}
.mono{font-family:"IBM Plex Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:#a0a69f}
.word{font-weight:900;text-transform:uppercase;letter-spacing:-.01em;line-height:.95}
.acc{color:#ef8a5f}
.row{display:flex;gap:16px;align-items:baseline;font-size:38px;font-weight:600;color:#c9cdc5;margin-top:16px}
.row b{font-family:"IBM Plex Mono",monospace;font-weight:500;font-size:22px;letter-spacing:.08em;color:#ef8a5f;min-width:150px;text-transform:uppercase}
</style>`;
const mark = `<svg width="64" height="64" viewBox="0 0 26 26"><circle cx="13" cy="13" r="11" fill="none" stroke="#eef0ea" stroke-width="2.5"/><circle cx="13" cy="13" r="4" fill="#ef8a5f"/></svg>`;
const body = c => `<div class="grid"></div><div class="wrap">
 <div style="display:flex;align-items:center;gap:18px">${mark}<div class="word" style="font-size:30px">Hostile Environment Jobs</div></div>
 <div>
  <div class="mono" style="font-size:26px;color:#ef8a5f;margin-bottom:28px">${esc(c.kicker)}</div>
  <div class="word" id="t" style="font-size:104px">${esc(c.title)}</div>
  <div style="margin-top:44px">
   <div class="row"><b>Employer</b><span>${esc(c.employer)}</span></div>
   <div class="row"><b>Where</b><span>${esc(c.location)}</span></div>
   <div class="row"><b>Closing</b><span>${esc(c.closing)}</span></div>
  </div>
 </div>
 <div><div class="mono" style="font-size:22px">Checked before it went up</div>
 <div style="font-weight:800;font-size:40px;margin-top:18px">Apply via the <span class="acc">link in bio</span></div></div>
</div><div class="stripe"></div>`;

(async () => {
  if (!cards.length) return console.log('No cards to draw');
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  for (const c of cards) {
    await p.setContent(`<!doctype html><html><head><meta charset="utf-8">${head}</head><body>${body(c)}</body></html>`, { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    // Shrink the title until the whole card fits.
    await p.evaluate(() => {
      const t = document.getElementById('t'), [top, mid, foot] = document.querySelector('.wrap').children;
      const tight = () => mid.getBoundingClientRect().top - top.getBoundingClientRect().bottom < 90
        || foot.getBoundingClientRect().top - mid.getBoundingClientRect().bottom < 70 || t.scrollWidth > t.clientWidth;
      let s = 104;
      while (s > 48 && tight()) { s -= 4; t.style.fontSize = s + 'px'; }
    });
    await p.screenshot({ path: path.join(dir, `${c.id}.jpg`), type: 'jpeg', quality: 90 });
    console.log('Drew', c.id);
  }
  await b.close();
})();
