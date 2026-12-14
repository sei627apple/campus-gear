# キャンパスギア コント動画メーカー（パソ助が主役のショート動画）
# 使い方: python3 skit.py videos/動画名.json   → out/動画名/video.mp4
#
# JSON の "beats" は、セリフ1つ分ずつの並び。
#   speaker : "narr"（ナレーター＝下の黒い字幕）か "paso"（パソ助＝ふきだし＋口パク）
#   line    : セリフ（**強調** で黄色マーカー、\n で改行）
#   say     : 読み上げ用の文（読み方を変えたいときだけ。なければ line）
#   face / pose : パソ助の顔とポーズ（_pasosuke.py 参照）
#   stage   : 上の画面を切りかえるとき（clock / title / card / end）
#   fx      : shake（画面がゆれる） / freeze（パソ助が固まる） / enter（歩いて登場）
#   sfx     : pop / fail / glitch / sparkle（効果音）
#   hold    : セリフのあとの「間」（秒）
#   dur     : 音声がないときの長さ（秒）
# 音声: voice/動画名/s01.m4a, s02.m4a …（beat の順番）。全部そろっていれば声に合わせる。
import json, os, re, sys, subprocess, html as H, shutil, array

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, '..'))
import _pasosuke as P
from make import LOGO, md, audio_len, FPS

# ---------- 上の画面（ステージ） ----------
def stage_html(st):
    t = st['type']
    if t == 'clock':
        hh, mm = st['time'].split(':')
        return (f'<p class="a kicker" style="--d:0s">{md(st["label"])}</p>'
                f'<p class="a clock" style="--d:.1s">{hh}<span class="colon">:</span>{mm}</p>'
                + (f'<p class="a due" style="--d:.25s">{md(st["sub"])}</p>' if st.get('sub') else ''))
    if t == 'title':
        return ((f'<p class="a kicker" style="--d:0s">{md(st["kicker"])}</p>' if st.get('kicker') else '')
                + f'<h1 class="a title{" big" if st.get("big") else ""}" style="--d:.08s">{md(st["title"])}</h1>'
                + (f'<p class="a note" style="--d:.3s">{md(st["note"])}</p>' if st.get('note') else ''))
    if t == 'card':
        ui = ''
        if st.get('ui') == 'autosave':
            ui = ('<div class="win a" style="--d:.15s"><div class="tb">'
                  '<span class="tg"><span class="tgl">自動保存</span><span class="sw"><i></i></span>'
                  '<span class="st"><span class="off">オフ</span><span class="on">オン</span></span><span class="ring"></span></span>'
                  '<span class="fn">レポート.docx<small>・保存済み</small></span></div>'
                  '<div class="doc"><b></b><b></b><b></b><b></b><b class="s"></b></div></div>')
        elif st.get('ui') == 'history':
            rows = ''.join(f'<div class="hr a{" now" if i == 0 else ""}" style="--d:{.25 + i * .14:.2f}s"><span>{H.escape(r)}</span><em>開く</em></div>'
                           for i, r in enumerate(st.get('rows', [])))
            ui = f'<div class="hist a" style="--d:.12s"><p class="hh">バージョン履歴</p>{rows}</div>'
        elif st.get('ui') == 'list':
            ui = ''.join(f'<div class="li a" style="--d:{.3 + i * .35:.2f}s"><span class="n">{i+1}</span><span>{md(x)}</span></div>'
                         for i, x in enumerate(st.get('items', [])))
        return ((f'<p class="a pill" style="--d:0s">{md(st["tag"])}</p>' if st.get('tag') else '')
                + f'<h2 class="a head" style="--d:.06s">{md(st["title"])}</h2>' + ui
                + (f'<p class="a note small" style="--d:.5s">{md(st["note"])}</p>' if st.get('note') else ''))
    if t == 'end':
        return (f'<div class="a endlogo" style="--d:0s">{LOGO}</div>'
                f'<h2 class="a head" style="--d:.1s">{md(st["title"])}</h2>'
                f'<p class="a brand" style="--d:.25s">キャンパスギア</p>'
                + (f'<p class="a note small" style="--d:.4s">{md(st["note"])}</p>' if st.get('note') else ''))
    raise ValueError(t)

# ---------- 効果音（ffmpeg で合成。著作権の心配なし） ----------
SFX = {
 'pop':     "0.55*sin(2*PI*(520*t+2600*t*t))*exp(-22*t)",
 'sparkle': "0.35*(sin(2*PI*1047*t)*between(t,0,0.09)+sin(2*PI*1319*t)*between(t,0.08,0.17)+sin(2*PI*1568*t)*between(t,0.16,0.4))*exp(-6*t)",
 'fail':    "0.32*(sin(2*PI*311*t)+0.4*sin(2*PI*622*t))*between(t,0,0.16)+0.32*(sin(2*PI*233*t)+0.4*sin(2*PI*466*t))*between(t,0.2,0.62)*exp(-2.5*(t-0.2))",
 'glitch':  "0.22*sgn(sin(2*PI*880*t))*(0.6+0.4*sgn(sin(2*PI*23*t)))*exp(-3*t)",
}
SFX_LEN = {'pop': .25, 'sparkle': .45, 'fail': .7, 'glitch': .55}

def make_sfx(out):
    d = os.path.join(out, 'sfx'); os.makedirs(d, exist_ok=True)
    for k, e in SFX.items():
        p = os.path.join(d, f'{k}.wav')
        if not os.path.exists(p):
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i',
                            f"aevalsrc='{e}':s=48000:d={SFX_LEN[k]}", p], check=True)
    return d

def level(path, target=-17.0):
    """セリフごとの音量をそろえるための倍率（平均音量を target dB に）"""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.search(r'mean_volume: (-?[\d.]+) dB', r)
    return round(10 ** ((target - float(m.group(1))) / 20), 3) if m else 1.0

def envelope(path, fps):
    """口パク用：1コマごとの声の大きさ（0〜1）"""
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    a = array.array('h'); a.frombytes(raw)
    step = int(16000 / fps); vals = []
    for i in range(0, len(a), step):
        seg = a[i:i + step]
        vals.append((sum(x * x for x in seg) / max(len(seg), 1)) ** .5)
    m = max(vals) or 1
    return [v / m for v in vals]

CSS = '''
*{margin:0;box-sizing:border-box}
html,body{width:1080px;height:1920px}
body{background:#fff;color:#1c1c1c;font-family:"Noto Sans JP",sans-serif;overflow:hidden;position:relative;font-feature-settings:"palt";-webkit-font-smoothing:antialiased}
.world{position:absolute;inset:0}
.bar{position:absolute;left:0;top:0;height:10px;width:100%;background:#f5c400;transform-origin:left;animation:prog var(--total) linear both}
@keyframes prog{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.header{position:absolute;left:90px;top:200px;display:flex;align-items:center;gap:14px;font-size:30px;font-weight:700;color:#9a9a9a;letter-spacing:.08em}
.header svg{width:44px;height:44px}
.floor{position:absolute;left:0;right:0;top:1372px;height:3px;background:#efefeb}
/* ステージ */
.stage{position:absolute;left:90px;right:90px;top:290px;height:600px;display:flex;flex-direction:column;justify-content:center;
  opacity:0;animation:win var(--len) linear forwards;animation-delay:var(--at)}
.stage.last{animation-name:winlast}
@keyframes win{0%,99.4%{opacity:1}100%{opacity:0}}
@keyframes winlast{0%,100%{opacity:1}}
.a{animation:rise .46s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--at) + var(--d))}
@keyframes rise{from{opacity:0;transform:translateY(28px)}to{opacity:1;transform:none}}
.mk{background:linear-gradient(#fff0a6,#fff0a6) no-repeat 0 88%/0% 40%;animation:mark .4s ease-out both;animation-delay:calc(var(--at) + var(--d, 0s) + .45s);padding:0 2px}
@keyframes mark{to{background-size:100% 40%}}
.kicker{font-size:40px;font-weight:700;color:#6b6b6b;letter-spacing:.06em;margin-bottom:18px}
.title{font-size:92px;font-weight:800;line-height:1.3}
.title.big{font-size:190px;line-height:1.1;letter-spacing:-.02em}
.head{font-size:64px;font-weight:800;line-height:1.35;margin-bottom:34px}
.pill{align-self:flex-start;font-size:30px;font-weight:700;background:#161616;color:#fff;padding:10px 26px;border-radius:999px;letter-spacing:.08em;margin-bottom:34px}
.note{font-size:42px;font-weight:500;line-height:1.6;color:#555;margin-top:30px}
.note.small{font-size:32px;color:#8a8a8a;margin-top:28px}
.clock{font-size:250px;font-weight:800;line-height:1;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.clock .colon{animation:blinkc 1s steps(1) infinite;display:inline-block;transform:translateY(-14px)}
@keyframes blinkc{50%{opacity:.15}}
.due{align-self:flex-start;margin-top:30px;font-size:36px;font-weight:700;color:#fff;background:#e5484d;padding:8px 24px;border-radius:12px}
.endlogo svg{width:120px;height:120px;margin-bottom:40px}
.brand{font-size:38px;font-weight:700;color:#9a9a9a;letter-spacing:.14em}
/* 自動保存の画面（イメージ） */
.win{position:relative;border:4px solid #161616;border-radius:22px;overflow:visible;background:#fff}
.tb{display:flex;align-items:center;gap:40px;background:#2f5596;color:#fff;padding:26px 34px;border-radius:17px 17px 0 0}
.tg{position:relative;display:flex;align-items:center;gap:14px;font-size:32px;font-weight:700}
.sw{position:relative;width:78px;height:40px;border-radius:20px;background:#6d84b5;border:3px solid #fff;
  animation:swon .25s ease-out both;animation-delay:calc(var(--at) + 1.1s)}
.sw i{position:absolute;left:4px;top:3px;width:28px;height:28px;border-radius:50%;background:#fff;
  animation:knob .25s ease-out both;animation-delay:calc(var(--at) + 1.1s)}
@keyframes swon{to{background:#f5c400}}
@keyframes knob{to{transform:translateX(36px)}}
.tg .st{position:relative;display:inline-block;width:64px;height:40px;white-space:nowrap}
.tg .off,.tg .on{position:absolute;left:0;top:0;font-size:28px}
.tg .off{animation:hide 0s both;animation-delay:calc(var(--at) + 1.1s)}
.tg .on{opacity:0;color:#ffe066;animation:show 0s both;animation-delay:calc(var(--at) + 1.1s)}
@keyframes hide{to{opacity:0}}
@keyframes show{to{opacity:1}}
.fn{font-size:28px;font-weight:500;opacity:.92}.fn small{font-size:24px;opacity:.8}
.doc{padding:30px 30px 34px;display:flex;flex-direction:column;gap:20px}
.doc b{display:block;height:16px;border-radius:8px;background:#ececE8}.doc b.s{width:60%}
.ring{position:absolute;left:-18px;top:-14px;right:-18px;bottom:-14px;border:6px solid #e5484d;border-radius:44px;opacity:0;
  animation:ring .5s cubic-bezier(.3,1.6,.5,1) both;animation-delay:calc(var(--at) + .6s)}
@keyframes ring{from{opacity:0;transform:scale(1.25)}to{opacity:1;transform:scale(1)}}
.li{display:flex;align-items:flex-start;gap:24px;font-size:48px;font-weight:700;line-height:1.45;margin-bottom:30px}
.li .n{flex:none;width:60px;height:60px;border-radius:50%;background:#f5c400;font-size:32px;display:flex;align-items:center;justify-content:center;margin-top:6px}
.hist{border:4px solid #161616;border-radius:22px;padding:16px 0 6px;background:#fff}
.hh{font-size:30px;font-weight:700;color:#6b6b6b;padding:0 28px 10px}
.hr{display:flex;justify-content:space-between;align-items:center;padding:16px 28px;border-top:2px solid #ececE8;font-size:38px;font-weight:700}
.hr em{font-style:normal;font-size:28px;color:#2f5596;border:3px solid #2f5596;border-radius:999px;padding:4px 18px}
.hr.now{background:#fff6cc}
/* パソ助 */
.actor{position:absolute;left:46px;top:962px;width:440px;height:411px}
.pose{position:absolute;inset:0;opacity:0;animation:win var(--len) linear forwards;animation-delay:var(--at)}
.pose.last{animation-name:winlast}
.pose .ps{width:100%;height:100%;animation:boing .38s cubic-bezier(.3,1.6,.5,1) both;animation-delay:var(--at);transform-origin:50% 95%}
@keyframes boing{from{transform:scale(.94,1.06)}to{transform:none}}
.pose.frozen .ps, .pose.frozen .ps *{animation:none!important}
.pose.frozen .ps{filter:grayscale(.3)}
.actor.enter{animation:enter var(--len) linear both;animation-delay:var(--at)}
@keyframes enter{0%{transform:translateX(-640px)}70%,100%{transform:none}}
.bub{position:absolute;left:506px;right:104px;top:972px;opacity:0;animation:win var(--len) linear forwards;animation-delay:var(--at)}
.bub p{position:relative;display:inline-block;background:#fff;border:4px solid #161616;border-radius:30px;padding:18px 30px;
  font-size:41px;font-weight:800;line-height:1.42;animation:pop .32s cubic-bezier(.3,1.6,.5,1) both;animation-delay:var(--at);transform-origin:0 60%}
.bub p::before{content:"";position:absolute;left:-15px;top:40px;width:24px;height:24px;background:#fff;
  border-left:4px solid #161616;border-bottom:4px solid #161616;transform:rotate(45deg)}
@keyframes pop{from{transform:scale(.6);opacity:0}to{transform:scale(1);opacity:1}}
/* 効果文字 */
.ono{position:absolute;left:300px;top:900px;opacity:0;animation:win var(--len) linear forwards;animation-delay:var(--at)}
.ono span{display:inline-block;font-size:96px;font-weight:800;color:var(--c,#f5c400);-webkit-text-stroke:14px #161616;paint-order:stroke fill;
  letter-spacing:.04em;transform:rotate(-10deg);animation:onopop .4s cubic-bezier(.3,1.8,.5,1) both;animation-delay:var(--at)}
@keyframes onopop{from{transform:rotate(-10deg) scale(.3);opacity:0}to{transform:rotate(-10deg) scale(1);opacity:1}}
/* ナレーション字幕 */
.cap{position:absolute;left:90px;right:150px;top:1430px;opacity:0;animation:win var(--len) linear forwards;animation-delay:var(--at)}
.cap p{font-size:44px;font-weight:700;line-height:1.55;color:#fff;background:#161616;padding:14px 28px;border-radius:14px;
  -webkit-box-decoration-break:clone;box-decoration-break:clone;display:inline}
/* 画面効果 */
.dim{position:absolute;inset:0;background:#161616;opacity:0;pointer-events:none;animation:dim var(--len) linear both;animation-delay:var(--at)}
@keyframes dim{0%{opacity:0}6%,92%{opacity:.08}100%{opacity:0}}
'''

POSES = ('idle', 'wave', 'walk', 'panic', 'point', 'cheer', 'slump', 'think', 'shrug')
def check(spec, where):
    """台本のまちがいを、動画を作る前に見つける"""
    err = []
    beats = spec.get('beats') or []
    if not beats: err.append('beats がありません')
    if beats and not beats[0].get('stage'): err.append('最初の beat に stage が必要です')
    for i, b in enumerate(beats):
        k = f'beat {i+1}'
        if b.get('speaker') not in ('narr', 'paso'): err.append(f'{k}: speaker は narr か paso')
        if not b.get('line'): err.append(f'{k}: line がありません')
        if b.get('face') and b['face'] not in P.EYES: err.append(f'{k}: face "{b["face"]}" はありません（{" ".join(P.EYES)}）')
        if b.get('pose') and b['pose'] not in POSES: err.append(f'{k}: pose "{b["pose"]}" はありません（{" ".join(POSES)}）')
        for x in (b.get('sfx') or '').split():
            if x not in SFX: err.append(f'{k}: sfx "{x}" はありません（{" ".join(SFX)}）')
        st = b.get('stage')
        if st and st.get('type') not in ('clock', 'title', 'card', 'end'): err.append(f'{k}: stage の type は clock / title / card / end')
        if b.get('speaker') == 'paso' and max(len(x) for x in b.get('line', '').split('\n')) > 11:
            err.append(f'{k}: パソ助のふきだしは1行11字まで（\\n で改行）')
    if err: raise SystemExit(f'{where}:\n  ' + '\n  '.join(err))

def main(spec_path):
    spec = json.load(open(spec_path))
    name = os.path.splitext(os.path.basename(spec_path))[0]
    out = os.path.join(ROOT, 'out', name); os.makedirs(out, exist_ok=True)
    beats = spec['beats']
    check(spec, spec_path)
    def apath(i):
        for d in ('voice', 'audio'):  # voice/ はリポジトリに保存した声、audio/ は Mac で毎回作る声
            for ext in ('m4a', 'wav'):
                p = os.path.join(ROOT, d, name, f's{i+1:02d}.{ext}')
                if os.path.exists(p): return p
    aud = [apath(i) for i in range(len(beats))]
    has_audio = all(aud)
    gap = spec.get('gap', 0.22)
    t = 0.4  # 最初に少しだけ間
    for i, b in enumerate(beats):
        if aud[i]:
            b['_alen'] = audio_len(aud[i])
            ln = b['_alen'] + gap
        else:
            ln = b.get('dur') or max(1.2, len(re.sub(r'[\s*]', '', b['line'])) * 0.15 + 0.4)
            b['_alen'] = ln - gap
        ln += b.get('hold', 0)
        b['_at'], b['_len'] = t, ln
        t += ln
    total = round(t + spec.get('tail', 0.8), 2)
    beats[-1]['_len'] += total - t

    # ステージ（切りかえまで表示し続ける）
    stages = [(i, b['stage']) for i, b in enumerate(beats) if b.get('stage')]
    body = '<div class="bar"></div><div class="header">' + LOGO + '<span>キャンパスギア</span></div><div class="floor"></div>'
    for k, (i, st) in enumerate(stages):
        at = 0 if k == 0 else beats[i]['_at']
        end = beats[stages[k + 1][0]]['_at'] if k + 1 < len(stages) else total
        last = ' last' if k + 1 == len(stages) else ''
        body += f'<section class="stage{last}" style="--at:{at:.3f}s;--len:{end - at:.3f}s">{stage_html(st)}</section>'
    # パソ助：beat ごとに顔とポーズを切りかえ（指定がなければ前のまま）
    face, pose = 'normal', 'idle'
    actor = ''
    enter_at = None
    for i, b in enumerate(beats):
        face, pose = b.get('face', face), b.get('pose', pose)
        fx = b.get('fx', '')
        if 'enter' in fx: enter_at = (b['_at'], b['_len'])
        cls = ' frozen' if 'freeze' in fx else ''
        last = ' last' if i == len(beats) - 1 else ''
        at = 0 if i == 0 else b['_at']
        ln = b['_len'] + (b['_at'] - at)
        actor += f'<div class="pose{cls}{last}" style="--at:{at:.3f}s;--len:{ln:.3f}s">{P.svg(face, pose)}</div>'
    ent = f' enter" style="--at:{enter_at[0]:.3f}s;--len:{enter_at[1]:.3f}s' if enter_at else ''
    body += f'<div class="actor{ent}">{actor}</div>'
    # セリフ
    for i, b in enumerate(beats):
        win = f'--at:{b["_at"]:.3f}s;--len:{b["_len"]:.3f}s'
        if b['speaker'] == 'paso':
            body += f'<div class="bub" style="{win}"><p>{md(b["line"])}</p></div>'
        else:
            body += f'<div class="cap" style="{win}"><p>{md(b["line"])}</p></div>'
        if b.get('ono'):
            o = b['ono']; txt, col = (o, '') if isinstance(o, str) else (o['text'], f'--c:{o["color"]}')
            pos = '' if isinstance(o, str) else ';'.join(f'{k}:{v}px' for k, v in o.items() if k in ('left', 'top'))
            body += f'<div class="ono" style="{win};{pos}"><span style="{col}">{H.escape(txt)}</span></div>'
        if 'freeze' in b.get('fx', ''):
            body += f'<div class="dim" style="{win}"></div>'
    # 画面のゆれ
    shakes = [b['_at'] for b in beats if 'shake' in b.get('fx', '')]
    # 口パク：パソ助のセリフ中だけ、声の大きさで口を開け閉め
    nf = int(total * FPS) + 2
    talk = [0] * nf
    for i, b in enumerate(beats):
        if b['speaker'] != 'paso': continue
        f0 = int((b['_at'] + 0.12) * FPS)
        if aud[i]:
            env = envelope(aud[i], FPS)
            for j, v in enumerate(env):
                if f0 + j < nf: talk[f0 + j] = 1 if v > 0.22 else 0
        else:
            for j in range(int(b['_alen'] * FPS)):
                if f0 + j < nf: talk[f0 + j] = 1 if (j // 3) % 2 == 0 else 0
    # 1コマだけの開閉はならす
    for j in range(1, nf - 1):
        if talk[j - 1] == talk[j + 1] != talk[j]: talk[j] = talk[j - 1]
    script = ('<script>const TALK="' + ''.join(map(str, talk)) + f'";const SH={json.dumps(shakes)};'
              'window.__tick=t=>{const f=Math.round(t*' + str(FPS) + '/1000);const on=TALK[f]==="1";'
              'document.querySelectorAll(".actor .ps").forEach(e=>e.classList.toggle("talk",on));'
              'const w=document.querySelector(".world");let s="";for(const a of SH){const d=t/1000-a;if(d>=0&&d<.45){'
              'const k=[[0,0],[-14,6],[12,-8],[-9,4],[7,-3],[-3,2]][Math.floor(d/.075)]||[0,0];s=`translate(${k[0]}px,${k[1]}px)`}}w.style.transform=s};</script>')
    fonts = ''.join(f'<link rel="stylesheet" href="{ROOT}/node_modules/@fontsource/noto-sans-jp/{w}.css">' for w in (500, 700, 800))
    open(os.path.join(out, 'index.html'), 'w').write(
        f'<!doctype html><html lang="ja"><head><meta charset="utf-8">{fonts}<style>{CSS}{P.css()}</style></head>'
        f'<body style="--total:{total}s"><div class="world">{body}</div>{script}</body></html>')
    if spec.get('youtube'):
        y = spec['youtube']
        txt = [y['title'], '', y.get('description', '')]
        if spec.get('article'): txt += ['', '▼くわしくはブログで', spec['article']]
        tags = ['#' + t.lstrip('#') for t in y.get('tags', [])]
        tags += [t for t in ['#大学生', '#キャンパスギア'] if t not in tags]
        txt += ['', '音声：AivisSpeech（阿井田 茂／まお）', ' '.join(tags[:5])]
        open(os.path.join(out, 'youtube.txt'), 'w').write('\n'.join(txt) + '\n')
    if '--html' in sys.argv or '--check' in sys.argv:
        print(os.path.join(out, 'index.html'), total); return
    frames = os.path.join(out, 'frames'); shutil.rmtree(frames, ignore_errors=True)
    subprocess.run(['node', os.path.join(ROOT, 'render.js'), out, str(FPS), str(total)], check=True)
    silent = os.path.join(out, 'silent.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(frames, '%05d.jpg'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', silent], check=True)
    # 音：セリフ＋効果音
    sd = make_sfx(out)
    ins, flt, n = [], [], 0
    for i, b in enumerate(beats):
        clips = []
        if aud[i]: clips.append((aud[i], b['_at'] + 0.12, level(aud[i])))
        for s in (b.get('sfx') or '').split():
            clips.append((os.path.join(sd, f'{s}.wav'), b['_at'] + (0.02 if s != 'sparkle' else 0.2), 0.5))
        for p, at, vol in clips:
            ins += ['-i', p]; ms = int(at * 1000); n += 1
            flt.append(f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{n}]')
    final = os.path.join(out, 'video.mp4')
    if n:
        flt.append(''.join(f'[a{k}]' for k in range(1, n + 1)) + f'amix=inputs={n}:normalize=0,apad,atrim=0:{total},loudnorm=I=-16:TP=-1.5[aout]')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent] + ins +
                       ['-filter_complex', ';'.join(flt), '-map', '0:v', '-map', '[aout]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                        '-shortest', '-movflags', '+faststart', final], check=True)
    else:
        shutil.copy(silent, final)
    shutil.rmtree(frames, ignore_errors=True)
    print(f'{final}  ({total}秒, セリフ音声 {sum(1 for x in aud if x)}/{len(aud)})')

if __name__ == '__main__':
    main(sys.argv[1])
