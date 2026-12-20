#!/usr/bin/env node
// 產生分享預覽圖（Open Graph／GitHub social preview）。需要 Playwright。
// 用法：
//   node share_card.js <輸出.png> --logo <標誌.png> --series "AI土建工程應用•操作手冊" --code XA-OM-2026-01 \
//        --title "X Agent<br>使用說明書" --sub "一句話說明" --url "owner.github.io/Repo" [--size og|github]
// og：1200×630（網頁分享，填入 og:image）；github：1280×640（repo 的 Settings → Social preview）。
// 標題太長會換行，可用 <br> 指定斷行位置。
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');

const a = process.argv.slice(2);
const out = a[0];
const opt = k => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : ''; };
if (!out || out.startsWith('--') || !opt('title')) {
  console.error('用法：node share_card.js <輸出.png> --title 標題 [--logo 標誌.png] [--series 系列] [--code 編號] [--sub 副標] [--url 網址] [--size og|github]');
  process.exit(1);
}
const [W, H] = opt('size') === 'github' ? [1280, 640] : [1200, 630];
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const title = esc(opt('title')).replace(/&lt;br&gt;/g, '<br>');
let logo = '';
if (opt('logo')) {
  const p = path.resolve(opt('logo'));
  if (!fs.existsSync(p)) { console.error('找不到標誌：' + p); process.exit(1); }
  const mime = p.endsWith('.webp') ? 'image/webp' : p.endsWith('.jpg') || p.endsWith('.jpeg') ? 'image/jpeg' : 'image/png';
  logo = `<img src="data:${mime};base64,${fs.readFileSync(p).toString('base64')}" style="width:340px;height:340px;object-fit:contain;flex:none">`;
}
const plain = opt('title').replace(/<br>/g, '');
const fs1 = plain.length > 16 ? 56 : 68;
const html = `<html><body style="margin:0;width:${W}px;height:${H}px;background:#f7f3ea;color:#1f1b16;
font-family:'Noto Sans TC','Microsoft JhengHei','PingFang TC','WenQuanYi Zen Hei',sans-serif;display:flex;align-items:center;
box-sizing:border-box;padding:0 72px;gap:56px;border-bottom:14px solid #2F6B3C">${logo}
<div style="flex:1;min-width:0">
<div style="font-size:28px;color:#7f7263;letter-spacing:2px">${esc(opt('series'))}<span style="margin-left:18px;font-size:22px">${esc(opt('code'))}</span></div>
<div style="height:3px;width:120px;background:#b8902f;margin:22px 0 26px"></div>
<div style="font-size:${fs1}px;font-weight:bold;line-height:1.2">${title}</div>
${opt('sub') ? `<div style="font-size:30px;color:#4a4137;margin-top:22px;line-height:1.5">${esc(opt('sub'))}</div>` : ''}
${opt('url') ? `<div style="font-size:22px;color:#7b2cbf;margin-top:30px">${esc(opt('url'))}</div>` : ''}
</div></body></html>`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  await p.setContent(html, { waitUntil: 'load' });
  const over = await p.evaluate(() => document.body.scrollHeight > innerHeight || document.body.scrollWidth > innerWidth);
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  await p.screenshot({ path: out });
  await b.close();
  console.log(`已輸出 ${out}（${W}×${H}）` + (over ? '　提醒：內容超出畫面，請縮短標題或副標' : ''));
})().catch(e => { console.error(e.message); process.exit(1); });
