#!/usr/bin/env python3
"""建立技術報告或操作手冊（PWA）的原始檔骨架。

用法：
  python3 new_doc.py report <輸出資料夾> --title "X Agent 規劃設計" --code XA-TR-2026-01
  python3 new_doc.py manual <輸出資料夾> --title "X Agent 使用說明書" --code XA-OM-2026-01 --short "X Agent"

輸出：
  <輸出資料夾>/template.html   版面、樣式、目錄、搜尋、深色、放大圖都已內建，只要填內文
  <輸出資料夾>/build.py        把 {{img:名稱}} 換成 base64，輸出 ../<site>/index.html
  <輸出資料夾>/img/            放 .webp/.png 圖片（mark 為頁首小圖標）
  manual 另有 ../<site>/sw.js 與 manifest.webmanifest（圖標 PNG 要另外放進 ../<site>/）
只用標準函式庫。
"""
import argparse, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "..", "assets", "doc")

SERIES = {"report": "技術報告", "manual": "操作手冊"}
KIND = {"report": "技術報告", "manual": "操作手冊"}


def read(name):
    with open(os.path.join(ASSET, name), encoding="utf-8") as f:
        return f.read()


BODY = """<body>
<header class="hdr">
  <a class="series" href="#top" aria-label="回到封面"><span class="mk" aria-hidden="true"></span>{series_line}<span class="code">{code}</span></a>
  <div class="sp"></div>
  <div class="sbox" id="sbox">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>
    <input id="q" type="search" placeholder="搜尋本文（/）" autocomplete="off" aria-label="搜尋本文">
    <div class="results" id="results" role="listbox"></div>
  </div>
  <button class="ibtn" id="sToggle" aria-label="搜尋"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg></button>
  <button class="ibtn" id="themeBtn" aria-label="切換深淺色"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button>
  {install_btn}<button class="ibtn" id="printBtn" aria-label="列印"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9V3h12v6M6 18H4v-7h16v7h-2M8 14h8v7H8z"/></svg></button>
</header>

<div class="layout">
<aside class="side" aria-label="目錄"><div class="lbl">目錄</div><ul class="tocl" id="tocSide"></ul></aside>

<main id="main">

<section class="cover" id="top">
  <div class="no"><span>{code_label} {code}</span><span>版次 1.0</span><span>{date}</span><span>類別 {kind}</span></div>
  <h1>{title}</h1>
  <p class="subt">【副標：一句話說明這份文件講什麼】</p>
  <dl class="meta">
    <dt>專案</dt><dd>【repo 名稱與版本】</dd>
    <dt>原始碼</dt><dd><a href="【repo 網址】" target="_blank" rel="noopener">【repo 網址】</a></dd>
    <dt>{peer_name}</dt><dd><a href="【另一份文件網址】" target="_blank" rel="noopener">【另一份文件網址】</a></dd>
    <dt>授權</dt><dd>MIT</dd>
  </dl>
  <div class="actions">
    <a class="btn pri" href="#s1">開始閱讀</a>
    <a class="btn sec" href="【另一份文件網址】" target="_blank" rel="noopener">{peer_name}</a>{install_home}
  </div>
  <p class="related">【一句話：另一份文件的用途與編號】</p>
</section>

<div class="abstract">
  <h2>摘要</h2>
  【200–300 字。寫做了什麼、怎麼做、驗證結果的具體數字。不寫願景與口號。】
  <p style="margin:10px 0 0"><b>關鍵詞</b>　【4–8 個】</p>
</div>

<h2 id="s1"><span class="n">1</span>【第一章】</h2>
<h3 id="s1-1"><span class="n">1.1</span>【小節】</h3>
<p>內文寫法示範：專業名詞第一次出現用 <b class="t">統一專案模型</b>；重點或注意事項用 <b class="k">金額一律由腳本計算</b>；網址 <a href="https://example.com" target="_blank" rel="noopener">https://example.com</a>；程式碼 <code>check_project.py</code>。</p>
<figure><img src="{{{{img:f1}}}}" alt="【替代文字】" loading="lazy"><figcaption><b>圖 1</b>【圖名】</figcaption></figure>
<p class="tcap"><b>表 1</b>【表名】</p>
<div class="tblw"><table class="cards">
<thead><tr><th>項目</th><th>說明</th></tr></thead>
<tbody><tr><td>【】</td><td>【】</td></tr></tbody>
</table></div>
<div class="note"><b class="k">注意</b>　【限制或風險，一兩句】</div>

<h2 id="sR"><span class="n">R</span>參考資料</h2>
<ol class="refs">
<li>【作者或機構】。【標題】。<a href="【網址】" target="_blank" rel="noopener">【網址】</a></li>
</ol>

<footer><span>{series_line}　{code}</span><span>{title}　版次 1.0　<a href="【另一份文件網址】" target="_blank" rel="noopener">{peer_name}</a>　<a href="【LICENSE 網址】" target="_blank" rel="noopener">MIT 授權</a></span></footer>
</main>
</div>

<button class="fab" id="fab" aria-haspopup="dialog" aria-controls="sheet">
  <svg class="ring" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.5" stroke="var(--line)"/><circle id="ring" cx="12" cy="12" r="9.5" stroke-dasharray="59.7" stroke-dashoffset="59.7" transform="rotate(-90 12 12)"/></svg>
  目錄<span class="cur" id="fabCur"></span>
</button>
<div id="ov"><div class="scrim" id="scrim"></div>
<div class="sheet" id="sheet" role="dialog" aria-modal="true" aria-label="目錄">
  <header><span>目錄</span><button class="ibtn" id="closeSheet" aria-label="關閉">關閉</button></header>
  <div class="body"><ul class="tocl" id="tocSheet"></ul><p style="margin:10px 12px 0"><a href="#top">回到封面</a></p></div>
</div></div>
<div class="lb" id="lb" role="dialog" aria-label="放大圖片"><img alt=""></div>
"""

PWA_JS = """// PWA：可安裝、離線閱讀
let deferred;
addEventListener('beforeinstallprompt',e=>{e.preventDefault();deferred=e;$('#installBtn').hidden=false});
async function doInstall(){if(deferred){deferred.prompt();await deferred.userChoice;deferred=null;$('#installBtn').hidden=true}else{location.hash='#sR'}}
$('#installBtn').onclick=doInstall;const hi=$('#homeInstall');if(hi)hi.onclick=doInstall;
if('serviceWorker' in navigator&&location.protocol.startsWith('http'))navigator.serviceWorker.register('sw.js').catch(()=>{});"""

EXTRA_CSS = """<style>
#installBtn[hidden]{display:none}
main a{overflow-wrap:anywhere}
</style>"""

BUILD = '''#!/usr/bin/env python3
"""把 template.html 中的 {{img:名稱}} 換成 base64 data URI，輸出 ../%(site)s/index.html。"""
import base64, os, re
H = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(H, "template.html"), encoding="utf-8").read()
MIME = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml"}


def sub(m):
    name = m.group(1)
    for ext, mime in MIME.items():
        p = os.path.join(H, "img", name + ext)
        if os.path.exists(p):
            with open(p, "rb") as f:
                return f"data:{mime};base64," + base64.b64encode(f.read()).decode()
    raise SystemExit(f"找不到圖片：img/{name}.*")


left = re.findall(r"【[^】]*】", src)
if left:
    print(f"提醒：還有 {len(left)} 處【待填】，例如 {left[0]}")
out = re.sub(r"\\{\\{img:([\\w-]+)\\}\\}", sub, src)
dst = os.path.join(H, "..", "%(site)s", "index.html")
os.makedirs(os.path.dirname(dst), exist_ok=True)
with open(dst, "w", encoding="utf-8") as f:
    f.write(out)
print(f"已輸出 {os.path.normpath(dst)}（{len(out) // 1024} KB）")
'''

MANIFEST = """{
  "name": "%(title)s",
  "short_name": "%(short)s",
  "description": "%(series)s：%(title)s",
  "id": "./",
  "start_url": "./index.html",
  "scope": "./",
  "display": "standalone",
  "background_color": "#f7f3ea",
  "theme_color": "#f7f3ea",
  "lang": "zh-Hant-TW",
  "icons": [
    {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
    {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
    {"src": "icon-maskable-192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable"},
    {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
  ]
}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["report", "manual"])
    ap.add_argument("outdir", help="原始檔資料夾，例如 docs/report-src")
    ap.add_argument("--title", required=True)
    ap.add_argument("--code", required=True, help="文件編號，例如 XA-TR-2026-01")
    ap.add_argument("--series-prefix", default="AI土建工程應用", help="頁首左側前綴")
    ap.add_argument("--short", default="", help="manual 的 App 短名稱（12 字內）")
    ap.add_argument("--date", default="【年 月】")
    ap.add_argument("--site", default="", help="輸出網站資料夾名（預設 report 或 manual）")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if not re.fullmatch(r"[A-Z0-9]+(-[A-Z0-9]+)+", a.code):
        sys.exit("文件編號格式應為大寫英數加連字號，例如 XA-TR-2026-01")
    site = a.site or a.kind
    os.makedirs(os.path.join(a.outdir, "img"), exist_ok=True)
    tpl = os.path.join(a.outdir, "template.html")
    if os.path.exists(tpl) and not a.force:
        sys.exit(f"{tpl} 已存在；確定要覆蓋請加 --force")

    series_line = f"{a.series_prefix}•{SERIES[a.kind]}"
    manual = a.kind == "manual"
    head = f"""<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{a.title}｜{series_line}</title>
<meta name="description" content="【一句話描述】">
<meta name="theme-color" content="#f7f3ea" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#16130f" media="(prefers-color-scheme: dark)">
<link rel="icon" href="favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="favicon-64.png" sizes="64x64" type="image/png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="canonical" href="【本頁完整網址】">
<!-- 分享預覽：LINE、Facebook、Slack 等貼上網址時顯示的標題、說明與圖片；網址都要寫完整的 https:// -->
<meta property="og:type" content="{'website' if a.kind == 'manual' else 'article'}">
<meta property="og:site_name" content="{a.series_prefix}">
<meta property="og:locale" content="zh_TW">
<meta property="og:title" content="{a.title}｜{series_line}">
<meta property="og:description" content="【一句話描述】">
<meta property="og:url" content="【本頁完整網址】">
<meta property="og:image" content="【分享圖完整網址，1200×630 PNG】">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{a.title}">
<meta name="twitter:card" content="summary_large_image">
"""
    if manual:
        head += '<link rel="manifest" href="manifest.webmanifest">\n'
    store = re.sub(r"[^a-z0-9]+", "-", a.code.lower()).strip("-") + "-theme"
    body = BODY.format(
        series_line=series_line, code=a.code, title=a.title, date=a.date, kind=KIND[a.kind],
        code_label="手冊編號" if manual else "報告編號",
        peer_name="技術報告" if manual else "使用說明書",
        install_btn=('<button class="ibtn" id="installBtn" hidden aria-label="安裝 App"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3v12m0 0-4-4m4 4 4-4M5 21h14"/></svg></button>\n  ' if manual else ""),
        install_home=('\n    <button class="btn sec" id="homeInstall" type="button">安裝到裝置</button>' if manual else ""),
    )
    script = read("script.html").replace("{{STORE_KEY}}", store).replace("/*PWA*/", PWA_JS if manual else "")
    html = head + read("style.html") + EXTRA_CSS + "\n</head>\n" + body + "\n" + script + "</body>\n</html>\n"
    with open(tpl, "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(a.outdir, "build.py"), "w", encoding="utf-8") as f:
        f.write(BUILD % {"site": site})

    created = [tpl, os.path.join(a.outdir, "build.py")]
    if manual:
        sitedir = os.path.join(a.outdir, "..", site)
        os.makedirs(sitedir, exist_ok=True)
        cache = re.sub(r"[^a-z0-9]+", "-", a.code.lower()).strip("-")
        with open(os.path.join(sitedir, "sw.js"), "w", encoding="utf-8") as f:
            f.write(read("sw.js").replace("{{CACHE}}", cache))
        with open(os.path.join(sitedir, "manifest.webmanifest"), "w", encoding="utf-8") as f:
            f.write(MANIFEST % {"title": a.title, "short": a.short or a.title[:12], "series": series_line})
        created += [os.path.join(sitedir, "sw.js"), os.path.join(sitedir, "manifest.webmanifest")]
        print("PWA 圖標需另外產生：icon-192/512.png、icon-maskable-192/512.png（四周留 10% 邊）")
    print("頁首小圖標：mark.webp 放進 img/。分頁與分享圖標：favicon-32.png、favicon-64.png、apple-touch-icon.png 放進輸出網站資料夾")
    print("分享圖：node share_card.js 產生 1200×630 PNG，填入 og:image（完整網址）")
    for p in created:
        print("已建立", os.path.normpath(p))


if __name__ == "__main__":
    main()
