// out/動画名/index.html をコマ送りで画像にする（make.py から呼ばれる）
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [dir, fps, total] = [process.argv[2], +process.argv[3], +process.argv[4]];
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.goto('file://' + dir + '/index.html');
  // フォントを全部読み込んでから撮る
  await p.evaluate(async () => { document.body.offsetHeight; await document.fonts.ready; });
  await p.waitForTimeout(800);
  await p.evaluate(() => document.getAnimations().forEach(a => a.pause()));
  fs.mkdirSync(dir + '/frames', { recursive: true });
  const n = Math.ceil(fps * total);
  for (let f = 0; f < n; f++) {
    await p.evaluate(t => { document.getAnimations().forEach(a => (a.currentTime = t)); if (window.__tick) window.__tick(t); }, (f * 1000) / fps);
    await p.screenshot({ path: `${dir}/frames/${String(f).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 92 });
  }
  await b.close();
})();
