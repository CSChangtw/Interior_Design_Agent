#!/usr/bin/env node
// 檢查技術報告／操作手冊的版面與體例。需要 Playwright（require('playwright')）。
// 用法：node check_doc.js <index.html 路徑或 http 網址> [--shots <截圖資料夾>]
// 檢查：分頁圖標與分享預覽、各裝置寬度不溢出、目錄形式（桌機左側／手機浮標）、圖片載入、主控台錯誤、
//       圖表編號連續、四種文字配色有用到、頁首字樣、表情符號與 AI 腔用語。
// 結束碼：0 全部通過；1 有錯誤。
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

const args = process.argv.slice(2);
if (!args.length) { console.error('用法：node check_doc.js <index.html|網址> [--shots 資料夾]'); process.exit(1); }
let target = args[0];
const si = args.indexOf('--shots');
const shots = si >= 0 ? args[si + 1] : null;
if (!/^https?:|^file:/.test(target)) {
  const p = path.resolve(target);
  if (!fs.existsSync(p)) { console.error('找不到檔案：' + p); process.exit(1); }
  target = 'file://' + p;
}
if (shots) fs.mkdirSync(shots, { recursive: true });

const VIEWS = [
  { name: '桌機 1440', width: 1440, height: 900, toc: 'side' },
  { name: '筆電 1280', width: 1280, height: 800, toc: 'side' },
  { name: '平板 820', width: 820, height: 1180, toc: 'fab' },
  { name: '手機 390', width: 390, height: 844, toc: 'fab', mobile: true },
  { name: '手機 375', width: 375, height: 667, toc: 'fab', mobile: true },
];
// 去 AI 味：這些字眼出現時提醒人工檢查（不一定錯）
const AI_PHRASES = ['賦能', '一站式', '全方位', '無縫', '革命性', '顛覆', '打造極致', '助力', '深度賦能', '不僅如此', '總而言之', '值得一提的是', '讓我們', '在當今', '隨著科技的發展', '開啟新篇章', '保駕護航'];
const EMOJI = /[\u{1F000}-\u{1FAFF}\u{2705}\u{2714}\u{274C}\u{2728}\u{2B50}\u{26A0}\u{26A1}\u{2753}\u{2757}]/u;

const errs = [], warns = [];
(async () => {
  const b = await chromium.launch();
  let first = true;
  for (const v of VIEWS) {
    const ctx = await b.newContext({ viewport: { width: v.width, height: v.height }, deviceScaleFactor: 1, isMobile: !!v.mobile, hasTouch: !!v.mobile });
    const p = await ctx.newPage();
    const cons = [];
    p.on('pageerror', e => cons.push(e.message));
    p.on('console', m => { if (m.type() === 'error') cons.push(m.text()); });
    await p.goto(target, { waitUntil: 'load' });
    await p.waitForTimeout(300);
    const r = await p.evaluate(() => {
      const de = document.documentElement;
      const vis = el => { if (!el) return false; const s = getComputedStyle(el), rc = el.getBoundingClientRect(); return s.display !== 'none' && s.visibility !== 'hidden' && rc.width > 0 && rc.right <= innerWidth + 1 && rc.left >= -1; };
      const wide = [...document.querySelectorAll('main *')].filter(e => e.getBoundingClientRect().right > de.clientWidth + 1 && !e.closest('.tblw') && !e.closest('pre')).slice(0, 3).map(e => e.tagName.toLowerCase() + (e.className ? '.' + e.className : '') + '：' + e.textContent.trim().slice(0, 40));
      return {
        overflow: de.scrollWidth - de.clientWidth, wide,
        side: vis(document.querySelector('.side')), fab: vis(document.querySelector('#fab')),
        badImg: [...document.images].filter(i => i.src && !(i.complete && i.naturalWidth > 0) && i.closest('main')).length,
      };
    });
    if (r.overflow > 0) errs.push(`${v.name}：頁面比螢幕寬 ${r.overflow}px（${r.wide.join('；') || '找不到元素'}）`);
    if (v.toc === 'side' && !r.side) errs.push(`${v.name}：左側目錄沒有顯示`);
    if (v.toc === 'fab' && !r.fab) errs.push(`${v.name}：浮標目錄按鈕不在螢幕內`);
    if (v.toc === 'fab' && r.fab) {
      try { await p.click('#fab', { timeout: 3000 }); }
      catch { errs.push(`${v.name}：浮標目錄按鈕被其他元素蓋住，點不到`); await p.evaluate(() => document.querySelector('#fab').click()); }
      await p.waitForTimeout(250);
      const open = await p.evaluate(() => document.querySelector('#ov').classList.contains('open') && document.querySelectorAll('#tocSheet a').length);
      if (!open) errs.push(`${v.name}：浮標目錄打不開或沒有項目`);
      await p.keyboard.press('Escape');
    }
    if (cons.length) errs.push(`${v.name}：主控台錯誤 ${cons.slice(0, 2).join(' | ')}`);
    if (shots) await p.screenshot({ path: path.join(shots, v.name.replace(/\s/g, '-') + '.png') });

    if (first) {
      first = false;
      const d = await p.evaluate(() => {
        const txt = document.querySelector('main').innerText;
        const nums = sel => [...document.querySelectorAll(sel)].map(b => b.textContent.trim());
        const css = (sel, prop) => { const e = document.querySelector(sel); return e ? getComputedStyle(e)[prop] : null; };
        return {
          series: (document.querySelector('.hdr .series') || {}).textContent || '',
          figs: nums('figcaption b'), tabs: nums('.tcap b'),
          imgs: [...document.images].map(i => i.getAttribute('src') || ''),
          t: document.querySelectorAll('main b.t').length, k: document.querySelectorAll('main b.k').length,
          a: document.querySelectorAll('main a[href^="http"]').length, code: document.querySelectorAll('main code').length,
          tw: css('main b.t', 'fontWeight'), kw: css('main b.k', 'fontWeight'),
          txt, title: document.title,
          ogImg: (document.querySelector('meta[property="og:image"]') || {}).content || '',
          ogTitle: (document.querySelector('meta[property="og:title"]') || {}).content || '',
          icon: (document.querySelector('link[rel="icon"]') || {}).href || '',
        };
      });
      if (!/AI土建工程應用•(技術報告|操作手冊)/.test(d.series)) errs.push(`頁首左側應為「AI土建工程應用•技術報告」或「…•操作手冊」，現為「${d.series.trim()}」`);
      const seq = (list, label) => {
        const main = list.filter(x => /^[圖表]\s*\d+$/.test(x)).map(x => +x.replace(/\D/g, ''));
        main.forEach((n, i) => { if (n !== i + 1) errs.push(`${label}編號不連續：第 ${i + 1} 個是「${label} ${n}」`); });
        return main.length;
      };
      const nf = seq(d.figs, '圖'), nt = seq(d.tabs, '表');
      const ext = d.imgs.filter(s => s && !s.startsWith('data:'));
      if (ext.length) errs.push(`有 ${ext.length} 張圖不是 base64 內嵌：${ext.slice(0, 3).join(', ')}`);
      if (!d.t) warns.push('沒有用到專業名詞樣式 <b class="t">');
      if (!d.k) warns.push('沒有用到重點／注意樣式 <b class="k">');
      if (!d.code) warns.push('沒有用到程式碼樣式 <code>');
      if (EMOJI.test(d.txt)) errs.push('內文含表情符號（去 AI 味）');
      const hit = AI_PHRASES.filter(w => d.txt.includes(w));
      if (hit.length) warns.push('AI 腔用語，請改寫：' + hit.join('、'));
      if (!d.icon) errs.push('沒有分頁圖標 <link rel="icon">');
      else if (d.icon.startsWith('data:')) warns.push('分頁圖標是 base64：瀏覽器可以用，但分享預覽抓不到，請改成 PNG 檔');
      if (!d.ogTitle || !d.ogImg) warns.push('缺分享預覽 og:title／og:image：貼網址到 LINE、Facebook 時不會出現圖片與標題');
      else if (!/^https:\/\//.test(d.ogImg)) errs.push('og:image 必須是 https:// 開頭的完整網址：' + d.ogImg);
      const todo = (d.txt.match(/【[^】]*】/g) || []);
      if (todo.length) warns.push(`還有 ${todo.length} 處【待填】，例如 ${todo[0]}`);
      console.log(`標題：${d.title}`);
      console.log(`圖 ${nf} 張、表 ${nt} 張；專業名詞 ${d.t}、重點 ${d.k}、外部連結 ${d.a}、程式碼 ${d.code}`);
    }
    await ctx.close();
  }
  await b.close();
  for (const w of warns) console.log('提醒　' + w);
  for (const e of errs) console.log('錯誤　' + e);
  console.log(errs.length ? `結果：${errs.length} 個錯誤` : '結果：通過');
  process.exit(errs.length ? 1 : 0);
})().catch(e => { console.error(e.message); process.exit(1); });
