# キャンパスギア サイト生成スクリプト
# 使い方: このフォルダで「python3 _build.py」を実行すると、
# _src/ の記事から posts/・index.html・about.html・sitemap.xml を作り直します。
import json, re, glob, math, html as H
from urllib.parse import quote, urlsplit, parse_qsl, urlencode
import _pasosuke as PS
BASE = "https://campus-gear.com/"
YOUTUBE = "https://www.youtube.com/@campus-gear"
SITE = "キャンパスギア"
GEAR = "M23.23 13.65 L25.96 13.81 L25.96 18.19 L23.23 18.35 L22.77 19.45 L24.59 21.50 L21.50 24.59 L19.45 22.77 L18.35 23.23 L18.19 25.96 L13.81 25.96 L13.65 23.23 L12.55 22.77 L10.50 24.59 L7.41 21.50 L9.23 19.45 L8.77 18.35 L6.04 18.19 L6.04 13.81 L8.77 13.65 L9.23 12.55 L7.41 10.50 L10.50 7.41 L12.55 9.23 L13.65 8.77 L13.81 6.04 L18.19 6.04 L18.35 8.77 L19.45 9.23 L21.50 7.41 L24.59 10.50 L22.77 12.55 Z M20.20 16 A4.2 4.2 0 1 0 11.80 16 A4.2 4.2 0 1 0 20.20 16 Z"
LOGO = f'<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#161616"/><path fill="#fff" fill-rule="evenodd" d="{GEAR}"/><circle cx="16" cy="16" r="2.2" fill="#f5c400"/></svg>'
CAT_ORDER = ["PC選び","Mac","PCトラブル","ガジェット","デザイン","大学生活"]

# ---- Google AdSense ----
# _ads.json に「ca-pub-」で始まるサイト運営者IDを入れると、全ページに広告のコードが入り、ads.txt も作られます。
ADS = json.load(open('_ads.json'))
ADSENSE_ID = (ADS.get('adsense_id') or '').strip()
if ADSENSE_ID and not re.fullmatch(r'ca-pub-\d{10,20}', ADSENSE_ID):
    raise SystemExit('_ads.json の adsense_id は「ca-pub-数字」の形で入れてください: ' + ADSENSE_ID)
ADSENSE_TAG = (f'<meta name="google-adsense-account" content="{ADSENSE_ID}">\n'
               f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_ID}" crossorigin="anonymous"></script>\n') if ADSENSE_ID else ''

def head(title, desc, url, ogtitle, ogtype, root, active=''):
    return f'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<link rel="icon" href="{root}favicon.ico" sizes="48x48">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{root}favicon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="{root}apple-touch-icon.png">
<meta name="theme-color" content="#ffffff">
<meta name="google-site-verification" content="px3PQoKTtbqM-c-VHl2T7kXuzPvQNFVLgsJrkCguZck">
<meta name="google-site-verification" content="N_dPGihrKOMEiszY5kCBB9Pzj89CIzlNzmTGXrkW3EQ">
<meta property="og:title" content="{ogtitle}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="{ogtype}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{SITE}">
<meta property="og:image" content="{BASE}ogp.png">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}style.css">
<link rel="stylesheet" href="{root}pasosuke.css">
{ADSENSE_TAG}</head>
<body>
<a class="skip" href="#main">本文へスキップ</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{root}" aria-label="{SITE} トップへ">{LOGO}<span class="brand-text"><span class="brand-ja">{SITE}</span><span class="brand-en">CAMPUS GEAR</span></span></a>
    <nav class="site-nav" aria-label="メインメニュー"><a class="nav-home" href="{root}"{' aria-current="page"' if active=='home' else ''}>記事一覧</a><a href="{root}about.html"{' aria-current="page"' if active=='about' else ''}>このブログについて</a></nav>
  </div>
</header>
'''
def foot(root, cats, extra_js=''):
    catlinks=''.join(f'<a href="{root}?cat={H.escape(c)}">{c}</a>' for c in cats)
    return f'''
<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <a class="brand" href="{root}">{LOGO}<span class="brand-text"><span class="brand-ja">{SITE}</span><span class="brand-en">CAMPUS GEAR</span></span></a>
      <nav class="footer-cats" aria-label="カテゴリ">{catlinks}<a href="{root}about.html">このブログについて</a><a href="{YOUTUBE}" target="_blank" rel="noopener">YouTube</a></nav>
    </div>
    <p>このサイトはアフィリエイト広告（Amazonアソシエイト含む）を掲載しています。記事内のリンクには広告が含まれることがあります。</p>
    <p>&copy; 2026 {SITE}</p>
  </div>
</footer>
{extra_js}<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "509838d286034b779195e779e03d69dd"}}'></script><!-- End Cloudflare Web Analytics -->
</body>
</html>
'''
# ---- アフィリエイト（商品カード） ----
# 記事の中に <!--ITEM {"name":"商品の種類","kw":"検索キーワード","note":"選ぶときのポイント"} --> と書くと、
# Amazon・楽天市場・Yahoo!ショッピングの検索ボタンが付いた「商品カード」になります。
# _affiliate.json にもしもアフィリエイトのリンクを入れると、ボタンが広告リンクに切り替わります。
AFF = json.load(open('_affiliate.json'))
STORES = [('amazon', 'Amazon', 'https://www.amazon.co.jp/s?k={}'),
          ('rakuten', '楽天市場', 'https://search.rakuten.co.jp/search/mall/{}/'),
          ('yahoo', 'Yahoo!ショッピング', 'https://shopping.yahoo.co.jp/search?p={}')]

def store_link(key, url):
    """広告リンクにできるときは (広告URL, True)、まだ設定がないときは (元のURL, False) を返す"""
    v = (AFF.get('moshimo', {}).get(key) or '').strip()
    if v.startswith('https://af.moshimo.com/'):
        # もしもの管理画面で作ったリンクの「url=」の部分だけを差し替える
        sp = urlsplit(v)
        q = [(k, x) for k, x in parse_qsl(sp.query) if k != 'url'] + [('url', url)]
        return f"{sp.scheme}://{sp.netloc}{sp.path}?{urlencode(q)}", True
    tag = (AFF.get('amazon_tag') or '').strip()
    if key == 'amazon' and tag:
        return url + '&tag=' + quote(tag), True
    return url, False

def item_card(m, where):
    try:
        it = json.loads(m.group(1))
    except ValueError as e:
        raise SystemExit(f"{where}: ITEM の書き方がまちがっています（{e}）\n  {m.group(0)[:120]}")
    if not it.get('name') or not it.get('kw'):
        raise SystemExit(f"{where}: ITEM には name と kw が必要です\n  {m.group(0)[:120]}")
    btns = ''
    for key, label, tpl in STORES:
        href, ad = store_link(key, tpl.format(quote(it['kw'])))
        rel = 'sponsored noopener' if ad else 'nofollow noopener'
        extra = ' referrerpolicy="no-referrer-when-downgrade"' if ad else ''  # もしもの公式コードと同じ指定
        btns += f'<a class="item-btn {key}" href="{H.escape(href)}" target="_blank" rel="{rel}"{extra}>{label}で探す</a>'
    name = H.escape(it['name'])
    note = f'\n      <p class="item-note">{H.escape(it["note"])}</p>' if it.get('note') else ''
    return (f'<aside class="item" aria-label="{name}をさがす">\n'
            f'    <div class="item-body">\n      <p class="item-label">さがすときは</p>\n'
            f'      <p class="item-name">{name}</p>{note}\n    </div>\n'
            f'    <div class="item-links">{btns}</div>\n  </aside>')

def render_items(body, where):
    body = re.sub(r'<!--PASO (\{.*?\}) -->', lambda m: paso_card(m, where), body)
    return re.sub(r'<!--ITEM (\{.*?\}) -->', lambda m: item_card(m, where), body)

# ---- マスコット「パソ助」 ----
# 記事の中に <!--PASO {"face":"happy","say":"ひとこと"} --> と書くと、パソ助のふきだしになります。
# face は _pasosuke.py の顔（normal happy surprise think smug wink panic sad cry sparkle proud など）。
def paso(face='normal', pose='idle', say='', cls=''):
    return (f'<aside class="paso {cls}" aria-label="パソ助のひとこと"><div class="paso-fig">{PS.svg(face, pose)}</div>'
            f'<div class="paso-say"><span class="paso-name">パソ助</span><p>{say}</p></div></aside>')

def paso_card(m, where):
    try:
        d = json.loads(m.group(1))
    except ValueError as e:
        raise SystemExit(f"{where}: PASO の書き方がまちがっています（{e}）\n  {m.group(0)[:120]}")
    if d.get('face', 'normal') not in PS.EYES or not d.get('say'):
        raise SystemExit(f"{where}: PASO には say と、正しい face が必要です\n  {m.group(0)[:120]}")
    return paso(d.get('face', 'normal'), d.get('pose', 'idle'), H.escape(d['say']))

def jdate(d): y,m,dd=d.split('-'); return f"{int(y)}年{int(m)}月{int(dd)}日"
def dot(d): return d.replace('-', '.')

posts=[]
for f in glob.glob('_src/*.html'):
    s=open(f).read()
    m=re.match(r'<!--META (\{.*?\}) -->\n', s, re.S)
    # 記事の情報（META）がちゃんと書けているかを確認する
    if not m: raise SystemExit(f"{f}: 1行目に <!--META {{...}} --> がありません")
    try: p=json.loads(m.group(1))
    except ValueError as e: raise SystemExit(f"{f}: META の書き方がまちがっています（{e}）")
    miss=[k for k in ('slug','title','description','excerpt','date','cat','order') if k not in p]
    if miss: raise SystemExit(f"{f}: META に {', '.join(miss)} がありません")
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', p['date']): raise SystemExit(f"{f}: date は 2026-10-01 の形で書いてください")
    if f != f"_src/{p['slug']}.html": raise SystemExit(f"{f}: ファイル名と slug をそろえてください")
    p['body']=render_items(s[m.end():], f); posts.append(p)
if len({p['slug'] for p in posts})!=len(posts): raise SystemExit('slug が重複しています')
posts.sort(key=lambda p:(p['date'], p['order']), reverse=True)
cats=[c for c in CAT_ORDER if any(p['cat']==c for p in posts)]+sorted({p['cat'] for p in posts}-set(CAT_ORDER))

TOTOP_JS='''<button class="to-top" type="button" aria-label="ページの上へ戻る"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button>
<script>
(function(){var b=document.querySelector('.to-top');if(!b)return;
function f(){b.classList.toggle('show',window.scrollY>600)}
window.addEventListener('scroll',f,{passive:true});f();
b.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'})});})();
</script>
'''

for i,p in enumerate(posts):
    url=BASE+f"posts/{p['slug']}.html"
    body=p['body']
    heads=[]
    def addid(m):
        heads.append(re.sub('<[^>]+>','',m.group(1)))
        return f'<h2 id="s{len(heads)}">{m.group(1)}</h2>'
    body=re.sub(r'<h2>(.*?)</h2>', addid, body)
    # 「よくある質問」の見出しがあれば、<h3>質問</h3><p>答え</p> の組を構造化データ（FAQPage）にする
    faq=[]
    fm=re.search(r'<h2 id="s\d+">よくある質問</h2>(.*?)(?=<h2|\Z)', body, re.S)
    if fm:
        for q,a in re.findall(r'<h3>(.*?)</h3>(.*?)(?=<h3>|\Z)', fm.group(1), re.S):
            ans=' '.join(re.sub(r'\s+',' ',re.sub('<[^>]+>','',x)).strip() for x in re.findall(r'<p[^>]*>(.*?)</p>', a, re.S))
            if ans: faq.append({"@type":"Question","name":re.sub('<[^>]+>','',q).strip(),"acceptedAnswer":{"@type":"Answer","text":ans}})
    text=re.sub('<[^>]+>','',body)
    mins=max(1, math.ceil(len(re.sub(r'\s','',text))/500))
    toc=''
    if len(heads)>=3:
        toc='  <details class="toc" open>\n    <summary>目次</summary>\n    <ol>\n'+''.join(f'      <li><a href="#s{k+1}">{h}</a></li>\n' for k,h in enumerate(heads))+'    </ol>\n  </details>\n'
    newer = posts[i-1] if i>0 else None
    older = posts[i+1] if i+1<len(posts) else None
    pager='<nav class="pager" aria-label="前後の記事">'
    if older: pager+=f'<a class="prev" href="{older["slug"]}.html"><span class="label">← 前の記事</span>{older["title"]}</a>'
    if newer: pager+=f'<a class="next" href="{newer["slug"]}.html"><span class="label">次の記事 →</span>{newer["title"]}</a>'
    pager+='</nav>\n'
    others=[q for q in posts if q is not p and q is not newer and q is not older]
    rel=sorted(others, key=lambda q:(q['cat']!=p['cat'], q['order']))[:4]
    related='<section class="related" aria-labelledby="rel">\n  <h2 id="rel">あわせて読みたい</h2>\n  '+paso('happy','point','最後まで読んでくれてありがとう！次はこれもおすすめだよ','paso-small')+'\n  <ul>\n'+''.join(f'    <li><a href="{q["slug"]}.html">{q["title"]}</a></li>\n' for q in rel)+'  </ul>\n</section>\n'
    upd=f'<span>更新：<time datetime="{p["updated"]}">{jdate(p["updated"])}</time></span>' if p.get('updated') else ''
    # Googleに記事の情報を伝える構造化データ（記事・パンくず）
    org={"@type":"Organization","name":SITE,"url":BASE}
    ld=[{"@context":"https://schema.org","@type":"BlogPosting","headline":p['title'],"description":p['description'],
         "datePublished":p['date'],"dateModified":p.get('updated',p['date']),"mainEntityOfPage":url,
         "image":BASE+"ogp.png","author":org,"publisher":org,"inLanguage":"ja"},
        {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
         {"@type":"ListItem","position":1,"name":"ホーム","item":BASE},
         {"@type":"ListItem","position":2,"name":p['cat'],"item":BASE+"?cat="+quote(p['cat'])},
         {"@type":"ListItem","position":3,"name":p['title']}]}]
    if len(faq)>=2: ld.append({"@context":"https://schema.org","@type":"FAQPage","mainEntity":faq})
    ldtag=''.join('<script type="application/ld+json">'+json.dumps(x,ensure_ascii=False)+'</script>\n' for x in ld)
    out=head(f"{p['title']} | {SITE}", p['description'], url, p['title'], 'article', '../')
    out=out.replace('</head>', ldtag+'</head>', 1)
    out+=f'''
<main id="main">
<div class="wrap">
<article>
  <nav class="crumbs" aria-label="現在地"><a href="../">ホーム</a><span>›</span><a href="../?cat={H.escape(p['cat'])}">{p['cat']}</a></nav>
  <p class="pr">※この記事にはプロモーションが含まれることがあります</p>
  <h1>{p['title']}</h1>
  <div class="article-meta"><span class="tag">{p['cat']}</span><time datetime="{p['date']}">{jdate(p['date'])}</time>{upd}<span>約{mins}分で読めます</span></div>
{toc}  <div class="body">
{body.rstrip()}
  </div>
</article>
{pager}{related}</div>
</main>
'''+foot('../', cats, TOTOP_JS)
    open(f"posts/{p['slug']}.html",'w').write(out)

counts={c:sum(1 for p in posts if p['cat']==c) for c in cats}
chips='<button class="chip" type="button" data-cat="" aria-pressed="true">すべて<span class="n">'+str(len(posts))+'</span></button>'+''.join(f'<button class="chip" type="button" data-cat="{c}" aria-pressed="false">{c}<span class="n">{counts[c]}</span></button>' for c in cats)
items=''.join(f'''    <li data-cat="{p['cat']}" data-text="{H.escape((p['title']+' '+p['excerpt']+' '+p['cat']).lower())}"><a href="posts/{p['slug']}.html">
      <div class="post-meta"><span class="tag">{p['cat']}</span><time datetime="{p['date']}">{dot(p['date'])}</time></div>
      <div class="title">{p['title']}</div>
      <p class="excerpt">{p['excerpt']}</p>
    </a></li>
''' for p in posts)
INDEX_JS='''<script>
(function(){
var list=document.querySelectorAll('.post-list li'),chips=document.querySelectorAll('.chip'),
    q=document.getElementById('q'),empty=document.querySelector('.empty'),count=document.querySelector('.result-count');
var cat=new URLSearchParams(location.search).get('cat')||'';
function apply(){
  var t=q.value.trim().toLowerCase(),n=0;
  list.forEach(function(li){var ok=(!cat||li.dataset.cat===cat)&&(!t||li.dataset.text.indexOf(t)>-1);li.hidden=!ok;if(ok)n++;});
  chips.forEach(function(c){c.setAttribute('aria-pressed',c.dataset.cat===cat?'true':'false')});
  empty.hidden=n>0; count.textContent=(cat||t)?n+'件の記事':'';
  var u=new URL(location.href); if(cat)u.searchParams.set('cat',cat); else u.searchParams.delete('cat'); history.replaceState(null,'',u);
}
chips.forEach(function(c){c.addEventListener('click',function(){cat=c.dataset.cat;apply();})});
q.addEventListener('input',apply); apply();
})();
</script>
'''
idx=head(f"{SITE}｜大学生のPC・ガジェット・デザインのメモ", "PCやガジェット、デザインが好きな大学生が、パソコン選びや便利な使い方、デザインのことを書いているブログです。", BASE, SITE, 'website', './', 'home')
# Googleの検索結果にサイト名を正しく出すための構造化データ（トップページのみ）
idx=idx.replace('</head>', '<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@type":"WebSite","name":SITE,"alternateName":"CAMPUS GEAR","url":BASE},ensure_ascii=False)+'</script>\n</head>',1)
idx+=f'''
<main id="main">
<div class="wrap">
  <div class="hero hero-paso">
    <div>
    <h1>大学生のPC・ガジェット・デザインのメモ</h1>
    <p>パソコンの選び方や便利な使い方、レポートや発表で使えるちょっとしたコツを書いています。</p>
    </div>
    <div class="hero-fig" aria-hidden="true"><p class="hero-bub">パソコンの「困った」、<br>いっしょに解決しよ！</p>{PS.svg('happy','wave')}</div>
  </div>
  <div class="tools">
    <label class="search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><input id="q" type="search" placeholder="記事をさがす（例：PDF、バックアップ）" aria-label="記事を検索"></label>
    <div class="chips" role="group" aria-label="カテゴリで絞り込み">{chips}</div>
  </div>
  <p class="result-count" aria-live="polite"></p>
  <ul class="post-list">
{items}  </ul>
  <p class="empty" hidden>条件に合う記事が見つかりませんでした。</p>
</div>
</main>
'''+foot('./', cats, INDEX_JS)
open('index.html','w').write(idx)

about=head(f"このブログについて | {SITE}", "キャンパスギアの運営者情報、広告、プライバシーポリシー、免責事項について。", BASE+"about.html", "このブログについて", 'website', './', 'about')
about+='''
<main id="main">
<div class="wrap">
<article>
  <nav class="crumbs" aria-label="現在地"><a href="./">ホーム</a><span>›</span>このブログについて</nav>
  <h1>このブログについて</h1>
  <div class="body">
  <p>キャンパスギアは、PCやガジェット、デザインが好きな大学生が書いているブログです。パソコンの選び方や便利な使い方、レポートや発表で使えるちょっとしたコツなど、大学生活で役に立ちそうなことを書いています。</p>
  <p>内容の間違いや、わかりにくいところがあれば直していきます。</p>
  <h2>マスコットのパソ助</h2>
  '''+paso('happy','wave','ぼく、パソ助！記事のところどころで、ひとこと話しかけるね','paso-big')+'''
  <table>
    <tr><th>名前</th><td>パソ助（パソすけ）</td></tr>
    <tr><th>正体</th><td>大学生といっしょに暮らすノートパソコン。しっぽは電源ケーブル</td></tr>
    <tr><th>好きなもの</th><td>充電100%、自動保存、きれいにそろった見出し</td></tr>
    <tr><th>苦手なもの</th><td>レポート提出前のフリーズ、キーボードにこぼれるコーヒー</td></tr>
    <tr><th>口ぐせ</th><td>「〜じゃん！」</td></tr>
  </table>
  <h2>YouTube</h2>
  <p>パソ助が出てくるショート動画を、YouTubeチャンネル「<a href="https://www.youtube.com/@campus-gear" target="_blank" rel="noopener">キャンパスギア（@campus-gear）</a>」で公開しています。</p>
  <h2>広告について</h2>
  <p>このブログでは、もしもアフィリエイトなどのアフィリエイトプログラムを利用して、Amazon、楽天市場、Yahoo!ショッピングなどの商品やサービスを紹介することがあります。紹介しているリンクから商品が購入されると、運営者に報酬が入ることがあります。</p>
  <p>このサイトはアフィリエイト広告（Amazonアソシエイト含む）を掲載しています。Amazonのアソシエイトとして、キャンパスギアは適格販売により収入を得ています。</p>
  <p>広告を含む記事には、その旨を記載しています。</p>
  <h2>プライバシーポリシー</h2>
  <p>このブログでは、アクセス状況を知るために、Cloudflare社のアクセス解析ツール「Cloudflare Web Analytics」を使っています。このツールはCookieを使わず、閲覧したページやおおまかな地域、使っているブラウザなどの情報を、個人を特定しない形で集めます。集めた情報は、ブログの改善のためだけに使います。詳しくは<a href="https://www.cloudflare.com/ja-jp/privacypolicy/" target="_blank" rel="noopener">Cloudflareのプライバシーポリシー</a>をご覧ください。</p>
'''+('''  <p>このブログでは、第三者配信の広告サービス「Google AdSense」を利用しています。Googleなどの広告配信事業者は、Cookieを使って、このブログやほかのサイトへの過去のアクセス情報にもとづいた広告を表示することがあります。</p>
  <p>Cookieを使った広告の表示（パーソナライズ広告）は、<a href="https://adssettings.google.com/" target="_blank" rel="noopener">Googleの広告設定</a>で無効にできます。また、<a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener">www.aboutads.info</a> から、第三者配信事業者のCookieを無効にすることもできます。詳しくは<a href="https://policies.google.com/technologies/ads?hl=ja" target="_blank" rel="noopener">Googleの広告に関するポリシー</a>をご覧ください。</p>
''' if ADSENSE_ID else '''  <p>今後、広告配信サービスなどを使う場合は、このページに追記します。</p>
''')+'''  <h2>免責事項</h2>
  <p>できるだけ正確な情報を書くようにしていますが、内容が正しいこと、最新であることを保証するものではありません。価格や仕様、キャンペーンなどは変わることがあるので、購入や申し込みの前には公式の情報を確認してください。このブログの情報を使ったことで生じた損害については、責任を負いかねます。</p>
  <h2>著作権</h2>
  <p>文章や画像の無断転載はご遠慮ください。</p>
  </div>
</article>
</div>
</main>
'''+foot('./', cats)
open('about.html','w').write(about)

open('pasosuke.css','w').write('/* パソ助の動き（_pasosuke.py から自動で作られます。直接編集しないでください） */'+PS.css('.ps'))
nf=head(f"ページが見つかりません | {SITE}", "お探しのページは見つかりませんでした。", BASE+"404.html", "ページが見つかりません", 'website', '/')
nf=nf.replace('<meta charset="utf-8">','<meta charset="utf-8">\n<meta name="robots" content="noindex">',1).replace(ADSENSE_TAG,'')  # 404ページには広告を出さない
nf+=f'''
<main id="main">
<div class="wrap">
<div class="nf">
  {PS.svg('freeze','idle')}
  <h1>ページが見つかりません</h1>
  <p>パソ助が固まってしまいました……。<br>ページが移動したか、URLがまちがっているかもしれません。</p>
  <p><a class="nf-btn" href="/">記事一覧へ戻る</a></p>
</div>
</div>
</main>
'''+foot('/', cats)
open('404.html','w').write(nf)

sm='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
sm+=f'  <url><loc>{BASE}</loc></url>\n  <url><loc>{BASE}about.html</loc></url>\n'
sm+=''.join(f"  <url><loc>{BASE}posts/{p['slug']}.html</loc><lastmod>{p.get('updated', p['date'])}</lastmod></url>\n" for p in posts)
sm+='</urlset>\n'
open('sitemap.xml','w').write(sm)

# ads.txt（AdSense を使うときだけ作る）
import os
if ADSENSE_ID:
    open('ads.txt','w').write(f"google.com, {ADSENSE_ID.replace('ca-','')}, DIRECT, f08c47fec0942fa0\n")
elif os.path.exists('ads.txt'):
    os.remove('ads.txt')
print(len(posts),'posts built;', cats)
