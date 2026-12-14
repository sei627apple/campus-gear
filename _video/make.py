# キャンパスギア ショート動画メーカー
# 使い方: python3 make.py videos/動画名.json
#   → out/動画名/video.mp4 ができる
#   audio/動画名/s01.wav, s02.wav ... があれば、ナレーションと字幕を付けて、声の長さに合わせて場面の長さを決める
import json, os, re, sys, subprocess, html as H, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
FPS = 30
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
        rows = ''.join(f'<div class="row a" style="--d:{.18 + i*.12:.2f}s"><span class="k">{md(k)}</span><span class="v">{md(v)}</span></div>'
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
.scene{position:absolute;left:96px;right:168px;top:330px;height:960px;display:flex;flex-direction:column;justify-content:center;
  opacity:0;animation:scene var(--len) linear forwards;animation-delay:var(--at)}
@keyframes scene{0%{opacity:1}96%{opacity:1}100%{opacity:0}}
.scene.last{animation-name:scenelast}
@keyframes scenelast{0%,100%{opacity:1}}
.a{animation:rise .34s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--at) + var(--d))}
@keyframes rise{from{opacity:0;transform:translateY(28px)}to{opacity:1;transform:none}}
.mk{background:linear-gradient(#fff0a6,#fff0a6) no-repeat 0 88%/0% 40%;animation:mark .4s ease-out both;animation-delay:calc(var(--at) + var(--d, 0s) + .32s);padding:0 2px}
@keyframes mark{to{background-size:100% 40%}}
.kicker{font-size:38px;font-weight:700;color:#6b6b6b;letter-spacing:.06em;margin-bottom:28px}
.title{font-size:96px;font-weight:800;line-height:1.32;letter-spacing:.01em}
.head{font-size:72px;font-weight:800;line-height:1.36;margin-bottom:44px}
.pill{align-self:flex-start;font-size:30px;font-weight:700;background:#161616;color:#fff;padding:10px 26px;border-radius:999px;letter-spacing:.08em;margin-bottom:56px}
.label{font-size:52px;font-weight:700;color:#3a3a3a}
.value{font-size:168px;font-weight:800;line-height:1.12;letter-spacing:-.01em;margin-top:8px}
.value .unit{font-size:64px;font-weight:700;margin-left:12px;letter-spacing:0}
.note{font-size:44px;font-weight:500;line-height:1.62;color:#555;margin-top:44px}
.note.small{font-size:36px;color:#9a9a9a;margin-top:40px}
.li{display:flex;align-items:flex-start;gap:28px;font-size:52px;font-weight:700;line-height:1.45;margin-bottom:38px}
.li .n{flex:none;width:64px;height:64px;border-radius:50%;background:#f5c400;font-size:34px;display:flex;align-items:center;justify-content:center;margin-top:5px}
.table{border-top:3px solid #161616}
.row{display:flex;justify-content:space-between;align-items:baseline;padding:30px 4px;border-bottom:2px solid #e8e8e6}
.row .k{font-size:42px;font-weight:700;color:#6b6b6b}
.row .v{font-size:58px;font-weight:800}
.endlogo svg{width:136px;height:136px;margin-bottom:56px}
.brand{font-size:40px;font-weight:700;color:#9a9a9a;letter-spacing:.14em;margin-top:24px}
.cap{position:absolute;left:96px;right:168px;top:1316px;min-height:150px;display:flex;align-items:flex-start;opacity:0;
  animation:scene var(--len) linear forwards;animation-delay:var(--at)}
.cap p{font-size:40px;font-weight:700;line-height:1.55;color:#fff;background:#161616;padding:14px 26px;border-radius:14px;
  -webkit-box-decoration-break:clone;box-decoration-break:clone;display:inline}
'''

def main(spec_path):
    spec = json.load(open(spec_path))
    name = os.path.splitext(os.path.basename(spec_path))[0]
    out = os.path.join(ROOT, 'out', name); os.makedirs(out, exist_ok=True)
    adir = os.path.join(ROOT, 'audio', name)
    scenes = spec['scenes']
    # 場面の長さを決める（ナレーションがあれば、その長さ＋少しの間）
    has_audio = all(os.path.exists(os.path.join(adir, f's{i+1:02d}.wav')) for i in range(len(scenes)))
    t = 0.0
    for i, sc in enumerate(scenes):
        base = sc.get('dur', 2.6)
        if has_audio:
            sc['_alen'] = audio_len(os.path.join(adir, f's{i+1:02d}.wav'))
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
            ins += ['-i', os.path.join(adir, f's{i+1:02d}.wav')]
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
