# キャンパスギア ショート動画メーカー
# 使い方: python3 make.py videos/動画名.json
#   → out/動画名/video.mp4 ができる
#   voice/動画名/ か audio/動画名/ に s01.m4a（または .wav）, s02 ... があれば、ナレーションと字幕を付けて、声の長さに合わせて場面の長さを決める
import json, os, re, sys, subprocess, html as H, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
FPS = 30
SLOW = 1.5  # 文字が順番に出てくる間隔（大きいほどゆっくり）
GEAR = re.search(r'GEAR = "([^"]+)"', open(os.path.join(ROOT, '..', '_build.py')).read()).group(1)
LOGO = f'<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#161616"/><path fill="#fff" fill-rule="evenodd" d="{GEAR}"/><circle cx="16" cy="16" r="2.2" fill="#f5c400"/></svg>'

def md(s):
    """**強調** を黄色いマーカーに、改行を <br> にする"""
    s = H.escape(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<span class="mk">\1</span>', s)
    return s.replace('\n', '<br>')

def audio_len(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True).stdout.strip()
    return float(out)

# ---------- キャラクター「パソ助」（ノートパソコンの姿。画面に表情が出る） ----------
CHARA_BODY = """<svg viewBox="0 0 230 196">
<ellipse cx="115" cy="188" rx="74" ry="7" fill="#000" opacity=".07"/>
<path d="M36 92 Q14 102 18 122" stroke="#161616" stroke-width="7" stroke-linecap="round" fill="none"/>
<path d="M194 92 Q216 102 212 122" stroke="#161616" stroke-width="7" stroke-linecap="round" fill="none"/>
<path d="M82 154 L78 176 M148 154 L152 176" stroke="#161616" stroke-width="7" stroke-linecap="round"/>
<ellipse cx="73" cy="178" rx="12" ry="6.5" fill="#161616"/><ellipse cx="157" cy="178" rx="12" ry="6.5" fill="#161616"/>
<rect x="35" y="8" width="160" height="118" rx="18" fill="#161616"/>
<rect x="47" y="20" width="136" height="94" rx="10" fill="#2b2b2b"/>
<rect x="14" y="128" width="202" height="26" rx="12" fill="#ecece8" stroke="#161616" stroke-width="4"/>
<rect x="95" y="137" width="40" height="8" rx="4" fill="#cfcfca"/>
<circle cx="115" cy="120" r="2.6" fill="#f5c400"/>
</svg>"""
W = 'stroke="#fff" stroke-linecap="round" stroke-linejoin="round" fill="none"'
CHEEK = '<circle cx="78" cy="84" r="6" fill="#f5c400" opacity=".9"/><circle cx="152" cy="84" r="6" fill="#f5c400" opacity=".9"/>'
FACES = {
 'normal':  f'<g class="eye"><circle cx="95" cy="62" r="7" fill="#fff"/><circle cx="135" cy="62" r="7" fill="#fff"/></g><path d="M104 82 Q115 91 126 82" {W} stroke-width="5"/>{CHEEK}',
 'happy':   f'<path d="M86 66 Q95 54 104 66 M126 66 Q135 54 144 66" {W} stroke-width="6"/><path d="M102 78 Q115 97 128 78 Z" fill="#fff"/>{CHEEK}',
 'surprise':f'<circle cx="95" cy="60" r="9.5" fill="#fff"/><circle cx="135" cy="60" r="9.5" fill="#fff"/><ellipse cx="115" cy="89" rx="7" ry="9" fill="#fff"/>',
 'think':   f'<circle cx="100" cy="57" r="6.5" fill="#fff"/><circle cx="140" cy="57" r="6.5" fill="#fff"/><path d="M106 87 L124 84" {W} stroke-width="5"/><path d="M168 30 Q161 42 168 47 Q175 42 168 30 Z" fill="#7cc4ff"/>',
 'smug':    f'<path d="M86 62 L104 62 M126 62 L144 62" {W} stroke-width="6"/><path d="M102 83 Q117 91 129 78" {W} stroke-width="5"/>{CHEEK}',
 'wink':    f'<circle cx="95" cy="62" r="7" fill="#fff"/><path d="M128 55 L142 62 L128 69" {W} stroke-width="6"/><path d="M102 78 Q115 97 128 78 Z" fill="#fff"/>{CHEEK}',
}

def chara_html(scenes):
    out = f'<div class="chara">{CHARA_BODY}'
    bubbles = ''
    for i, sc in enumerate(scenes):
        c = sc.get('chara', {})
        last = ' last' if i == len(scenes) - 1 else ''
        win = f'--at:{sc["_at"]:.3f}s;--len:{sc["_len"]:.3f}s'
        out += f'<div class="face{last}" style="{win}"><svg viewBox="0 0 230 196">{FACES[c.get("face", "normal")]}</svg></div>'
        if c.get('say'):
            bat = sc['_at'] + c.get('delay', .6)
            bubbles += (f'<div class="bub{last}" style="--at:{bat:.3f}s;--len:{sc["_at"] + sc["_len"] - bat:.3f}s">'
                        f'<p>{md(c["say"])}</p></div>')
    return out + '</div>' + bubbles

# ---------- 場面ごとのHTML ----------
def scene_html(sc):
    t = sc['type']
    a = []  # (html, 追加の遅れ秒)
    if t == 'hook':
        a.append((f'<p class="kicker">{md(sc["kicker"])}</p>', 0))
        a.append((f'<h1 class="title">{md(sc["title"])}</h1>', .1))
        if sc.get('note'): a.append((f'<p class="note">{md(sc["note"])}</p>', .28))
    elif t == 'point':
        a.append((f'<p class="pill">{md(sc["tag"])}</p>', 0))
        a.append((f'<p class="label">{md(sc["label"])}</p>', .08))
        unit = f'<span class="unit">{md(sc["unit"])}</span>' if sc.get('unit') else ''
        a.append((f'<p class="value">{md(sc["value"])}{unit}</p>', .16))
        if sc.get('note'): a.append((f'<p class="note">{md(sc["note"])}</p>', .32))
    elif t == 'list':
        a.append((f'<h2 class="head">{md(sc["title"])}</h2>', 0))
        for i, it in enumerate(sc['items']):
            a.append((f'<div class="li"><span class="n">{i+1}</span><span>{md(it)}</span></div>', .22 + i * .2))
    elif t == 'summary':
        a.append((f'<h2 class="head">{md(sc["title"])}</h2>', 0))
        rows = ''.join(f'<div class="row a" style="--d:{(.18 + i*.12)*SLOW:.2f}s"><span class="k">{md(k)}</span><span class="v">{md(v)}</span></div>'
                       for i, (k, v) in enumerate(sc['rows']))
        a.append((f'<div class="table">{rows}</div>', None))
        if sc.get('note'): a.append((f'<p class="note small">{md(sc["note"])}</p>', .2 + len(sc['rows']) * .12))
    elif t == 'end':
        a.append((f'<div class="endlogo">{LOGO}</div>', 0))
        a.append((f'<h2 class="head">{md(sc["title"])}</h2>', .1))
        a.append((f'<p class="brand">キャンパスギア</p>', .22))
    out = ''
    for h, d in a:
        if d is None: out += h; continue
        d *= SLOW
        out += re.sub(r'^<(\w+)( class="([^"]*)")?', lambda m: f'<{m.group(1)} class="a {m.group(3) or ""}" style="--d:{d:.2f}s"', h, count=1)
    return out

CSS = '''
*{margin:0;box-sizing:border-box}
html,body{width:1080px;height:1920px}
body{background:#fff;color:#1c1c1c;font-family:"Noto Sans JP",sans-serif;overflow:hidden;position:relative;
  font-feature-settings:"palt";-webkit-font-smoothing:antialiased}
.bar{position:absolute;left:0;top:0;height:10px;width:100%;background:#f5c400;transform-origin:left;animation:prog var(--total) linear both}
@keyframes prog{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.header{position:absolute;left:96px;top:232px;display:flex;align-items:center;gap:14px;font-size:30px;font-weight:700;color:#9a9a9a;letter-spacing:.08em}
.header svg{width:44px;height:44px}
.scene{position:absolute;left:96px;right:168px;top:318px;height:760px;display:flex;flex-direction:column;justify-content:center;
  opacity:0;animation:scene var(--len) linear forwards;animation-delay:var(--at)}
@keyframes scene{0%{opacity:1}96%{opacity:1}100%{opacity:0}}
.scene.last{animation-name:scenelast}
@keyframes scenelast{0%,100%{opacity:1}}
.a{animation:rise .46s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--at) + var(--d))}
@keyframes rise{from{opacity:0;transform:translateY(28px)}to{opacity:1;transform:none}}
.mk{background:linear-gradient(#fff0a6,#fff0a6) no-repeat 0 88%/0% 40%;animation:mark .4s ease-out both;animation-delay:calc(var(--at) + var(--d, 0s) + .45s);padding:0 2px}
@keyframes mark{to{background-size:100% 40%}}
.kicker{font-size:38px;font-weight:700;color:#6b6b6b;letter-spacing:.06em;margin-bottom:28px}
.title{font-size:96px;font-weight:800;line-height:1.32;letter-spacing:.01em}
.head{font-size:68px;font-weight:800;line-height:1.36;margin-bottom:40px}
.pill{align-self:flex-start;font-size:30px;font-weight:700;background:#161616;color:#fff;padding:10px 26px;border-radius:999px;letter-spacing:.08em;margin-bottom:56px}
.label{font-size:52px;font-weight:700;color:#3a3a3a}
.value{font-size:168px;font-weight:800;line-height:1.12;letter-spacing:-.01em;margin-top:8px}
.value .unit{font-size:64px;font-weight:700;margin-left:12px;letter-spacing:0}
.note{font-size:44px;font-weight:500;line-height:1.62;color:#555;margin-top:44px}
.note.small{font-size:34px;color:#9a9a9a;margin-top:26px}
.scene .table{margin-top:-8px}
.li{display:flex;align-items:flex-start;gap:28px;font-size:52px;font-weight:700;line-height:1.45;margin-bottom:38px}
.li .n{flex:none;width:64px;height:64px;border-radius:50%;background:#f5c400;font-size:34px;display:flex;align-items:center;justify-content:center;margin-top:5px}
.table{border-top:3px solid #161616}
.row{display:flex;justify-content:space-between;align-items:baseline;padding:17px 4px;border-bottom:2px solid #e8e8e6}
.row .k{font-size:38px;font-weight:700;color:#6b6b6b}
.row .v{font-size:52px;font-weight:800}
.endlogo svg{width:136px;height:136px;margin-bottom:56px}
.brand{font-size:40px;font-weight:700;color:#9a9a9a;letter-spacing:.14em;margin-top:24px}
.chara{position:absolute;left:72px;top:1078px;width:250px;height:214px;animation:bob 2.6s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-9px)}}
.chara svg{position:absolute;inset:0;width:100%;height:100%}
.face{position:absolute;inset:0;opacity:0;animation:win var(--len) linear forwards;animation-delay:var(--at)}
.face svg{animation:pop .3s cubic-bezier(.3,1.5,.5,1) both;animation-delay:var(--at);transform-origin:115px 67px}
.face .eye{animation:blink 3.4s linear infinite;transform-box:fill-box;transform-origin:center}
@keyframes blink{0%,93%,100%{transform:scaleY(1)}96%{transform:scaleY(.1)}}
@keyframes win{0%,99.6%{opacity:1}100%{opacity:0}}
.face.last,.bub.last{animation-name:winlast}
@keyframes winlast{0%,100%{opacity:1}}
@keyframes pop{from{transform:scale(.82)}to{transform:scale(1)}}
.bub{position:absolute;left:340px;right:150px;top:1104px;opacity:0;animation:win var(--len) linear forwards;animation-delay:var(--at)}
.bub p{position:relative;display:inline-block;background:#fff;border:3.5px solid #161616;border-radius:28px;padding:16px 30px;
  font-size:38px;font-weight:700;line-height:1.45;animation:pop .32s cubic-bezier(.3,1.6,.5,1) both;animation-delay:var(--at);transform-origin:0 50%}
.bub p::before{content:"";position:absolute;left:-13px;top:30px;width:20px;height:20px;background:#fff;
  border-left:3.5px solid #161616;border-bottom:3.5px solid #161616;transform:rotate(45deg)}
.cap{position:absolute;left:96px;right:168px;top:1316px;min-height:150px;display:flex;align-items:flex-start;opacity:0;
  animation:scene var(--len) linear forwards;animation-delay:var(--at)}
.cap p{font-size:40px;font-weight:700;line-height:1.55;color:#fff;background:#161616;padding:14px 26px;border-radius:14px;
  -webkit-box-decoration-break:clone;box-decoration-break:clone;display:inline}
'''

def main(spec_path):
    spec = json.load(open(spec_path))
    name = os.path.splitext(os.path.basename(spec_path))[0]
    out = os.path.join(ROOT, 'out', name); os.makedirs(out, exist_ok=True)
    scenes = spec['scenes']
    # ナレーション音声：voice/動画名/（Macで作ってGitHubで届いたもの）か audio/動画名/ の s01.m4a / s01.wav ...
    def find_audio(i):
        for d in ('voice', 'audio'):
            for ext in ('m4a', 'wav'):
                p = os.path.join(ROOT, d, name, f's{i+1:02d}.{ext}')
                if os.path.exists(p): return p
        return None
    # 場面の長さを決める（ナレーションがあれば、その長さ＋少しの間）
    has_audio = all(find_audio(i) for i in range(len(scenes)))
    t = 0.0
    for i, sc in enumerate(scenes):
        base = sc.get('dur', 2.6)
        if has_audio:
            sc['_alen'] = audio_len(find_audio(i))
            base = max(sc['_alen'] + spec.get('gap', 0.28), 1.6)
        sc['_at'], sc['_len'] = t, base
        t += base
    total = round(t, 2)
    body = f'<div class="bar"></div><div class="header">{LOGO}<span>キャンパスギア</span></div>'
    for i, sc in enumerate(scenes):
        last = ' last' if i == len(scenes) - 1 else ''
        body += f'<section class="scene{last}" style="--at:{sc["_at"]:.3f}s;--len:{sc["_len"]:.3f}s">{scene_html(sc)}</section>'
        if has_audio and spec.get('captions', True) and sc.get('narration'):
            body += f'<div class="cap" style="--at:{sc["_at"]:.3f}s;--len:{sc["_len"]:.3f}s"><p>{H.escape(sc.get("caption", sc["narration"]))}</p></div>'
    if spec.get('chara', True): body += chara_html(scenes)
    fonts = ''.join(f'<link rel="stylesheet" href="{ROOT}/node_modules/@fontsource/noto-sans-jp/{w}.css">' for w in (500, 700, 800))
    open(os.path.join(out, 'index.html'), 'w').write(
        f'<!doctype html><html lang="ja"><head><meta charset="utf-8">{fonts}<style>{CSS}</style></head>'
        f'<body style="--total:{total}s">{body}</body></html>')
    # コマ送りで画像にする → 動画にする
    frames = os.path.join(out, 'frames'); shutil.rmtree(frames, ignore_errors=True)
    subprocess.run(['node', os.path.join(ROOT, 'render.js'), out, str(FPS), str(total)], check=True)
    silent = os.path.join(out, 'silent.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(frames, '%05d.jpg'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', silent], check=True)
    final = os.path.join(out, 'video.mp4')
    if has_audio:
        # 場面の開始時刻に合わせてナレーションを並べる
        ins, flt = [], []
        for i, sc in enumerate(scenes):
            ins += ['-i', find_audio(i)]
            ms = int((sc['_at'] + 0.12) * 1000)
            flt.append(f'[{i+1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{i}]')
        flt.append(''.join(f'[a{i}]' for i in range(len(scenes))) + f'amix=inputs={len(scenes)}:normalize=0,apad,atrim=0:{total},loudnorm=I=-16:TP=-1.5[aout]')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent] + ins +
                       ['-filter_complex', ';'.join(flt), '-map', '0:v', '-map', '[aout]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                        '-shortest', '-movflags', '+faststart', final], check=True)
    else:
        shutil.copy(silent, final)
    shutil.rmtree(frames, ignore_errors=True)
    print(f'{final}  ({total}秒, ナレーション{"あり" if has_audio else "なし"})')

if __name__ == '__main__':
    main(sys.argv[1])
