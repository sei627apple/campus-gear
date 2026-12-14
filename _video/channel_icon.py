# YouTube チャンネルのアイコン（800x800 の PNG）を、サイトのロゴ（favicon.svg）から作る。
#   python3 _video/channel_icon.py  → _video/channel/youtube-icon.png
# YouTube では丸く切り取られるので、角丸をやめて背景を全面にする（歯車は円の中に収まる）。
import os, re, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '_video', 'channel')

def main():
    os.makedirs(OUT, exist_ok=True)
    logo = open(os.path.join(ROOT, 'favicon.svg')).read()
    logo = re.sub(r'<rect ([^>]*?) rx="8"', r'<rect \1', logo)
    h = os.path.join(OUT, '.icon.html')
    o = os.path.join(OUT, 'youtube-icon.png')
    open(h, 'w').write('<!doctype html><style>html,body{margin:0}svg{width:800px;height:800px;display:block}</style>' + logo)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
          "const p=await b.newPage({viewport:{width:800,height:800}});"
          f"await p.goto('file://{h}');await p.screenshot({{path:'{o}'}});await b.close();}})();")
    subprocess.run(['node', '-e', js], check=True)
    os.remove(h)
    print(o)

if __name__ == '__main__':
    main()
