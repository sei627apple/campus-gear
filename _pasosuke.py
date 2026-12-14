# パソ助（キャンパスギアのマスコット）
# ノートパソコンの男の子。画面が顔。手足が動き、しっぽは電源ケーブル。
# ブログ（_build.py）とショート動画（_video/make.py）の両方から使う。
#
#   svg(face='normal', pose='idle', mouth=None)  → <svg>…</svg>
#   face : normal happy surprise think smug wink panic sad sparkle freeze dead sleepy cry proud
#   pose : idle wave walk panic point cheer slump think shrug（動きは CSS 側。CSS は css() で取れる）
#
# 体の座標（viewBox 0 0 240 224）
#   頭（画面）: x35-205 y14-142 / 体（キーボード）: y140-170 / 肩 (30,154) (210,154) / 腰 (94,170) (146,170)

INK = '#161616'      # 線・ふち
SCREEN = '#2b2f37'   # 画面の色
YEL = '#f5c400'      # くつ・ランプ（ブランドカラー）
PINK = '#ff9fb2'     # ほっぺ

W = f'stroke="#fff" stroke-linecap="round" stroke-linejoin="round" fill="none"'

def _eye(cx, cy, rx=10, ry=13):
    # 白い目＋画面色のハイライト（光って見える）
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fff"/>'
            f'<circle cx="{cx + 3.4}" cy="{cy - 4.6}" r="3.4" fill="{SCREEN}"/><circle cx="{cx - 3}" cy="{cy + 5}" r="1.6" fill="{SCREEN}" opacity=".6"/>')

CHEEK = (f'<ellipse cx="78" cy="98" rx="9" ry="5" fill="{PINK}" opacity=".9"/>'
         f'<ellipse cx="162" cy="98" rx="9" ry="5" fill="{PINK}" opacity=".9"/>')
SWEAT = ('<path class="ps-sweat" d="M182 34 Q173 48 182 54 Q191 48 182 34 Z" fill="#8fd0ff"/>')

# 目まわり（口は別）
EYES = {
 'normal':  f'<g class="ps-blink">{_eye(98, 72)}{_eye(142, 72)}</g>{CHEEK}',
 'happy':   f'<path d="M89 76 Q99 62 109 76 M131 76 Q141 62 151 76" {W} stroke-width="6"/>{CHEEK}',
 'surprise':(f'<circle cx="99" cy="70" r="12" fill="#fff"/><circle cx="141" cy="70" r="12" fill="#fff"/>'
             f'<circle cx="99" cy="70" r="4" fill="{SCREEN}"/><circle cx="141" cy="70" r="4" fill="{SCREEN}"/>'
             f'<path d="M86 50 L106 46 M134 46 L154 50" {W} stroke-width="4.5"/>'),
 'think':   (f'<g class="ps-blink"><ellipse cx="104" cy="70" rx="7.5" ry="10" fill="#fff"/><ellipse cx="146" cy="70" rx="7.5" ry="10" fill="#fff"/>'
             f'<circle cx="107" cy="66" r="2.6" fill="{SCREEN}"/><circle cx="149" cy="66" r="2.6" fill="{SCREEN}"/></g>'
             f'<path d="M92 54 L110 50 M136 50 L154 56" {W} stroke-width="4.5"/>'),
 'smug':    (f'<path d="M89 72 Q99 64 109 72 M131 72 Q141 64 151 72" {W} stroke-width="6"/>'
             f'<path d="M89 72 L109 72 M131 72 L151 72" {W} stroke-width="4" opacity=".55"/>{CHEEK}'),
 'wink':    f'{_eye(98, 72)}<path d="M132 66 L148 73 L132 80" {W} stroke-width="6"/>{CHEEK}',
 'panic':   f'<path d="M90 63 L106 72 L90 81 M150 63 L134 72 L150 81" {W} stroke-width="6"/>{SWEAT}',
 'sad':     (f'<ellipse cx="99" cy="74" rx="7" ry="8.5" fill="#fff"/><ellipse cx="141" cy="74" rx="7" ry="8.5" fill="#fff"/>'
             f'<path d="M86 58 L106 54 M134 54 L154 58" {W} stroke-width="4.5" transform="rotate(0)"/>'
             f'<path d="M88 54 L106 60 M152 54 L134 60" {W} stroke-width="4.5"/>'),
 'cry':     (f'<path d="M89 74 Q99 66 109 74 M131 74 Q141 66 151 74" {W} stroke-width="6"/>'
             f'<path class="ps-tear" d="M92 82 Q88 96 94 104" stroke="#8fd0ff" stroke-width="6" stroke-linecap="round" fill="none"/>'
             f'<path class="ps-tear" d="M148 82 Q152 96 146 104" stroke="#8fd0ff" stroke-width="6" stroke-linecap="round" fill="none"/>'),
 'sparkle': (f'<path d="M99 58 L103 68 L113 72 L103 76 L99 86 L95 76 L85 72 L95 68 Z" fill="{YEL}"/>'
             f'<path d="M141 58 L145 68 L155 72 L145 76 L141 86 L137 76 L127 72 L137 68 Z" fill="{YEL}"/>{CHEEK}'),
 'dead':    f'<path d="M90 63 L108 81 M108 63 L90 81 M132 63 L150 81 M150 63 L132 81" {W} stroke-width="6"/>',
 'sleepy':  (f'<path d="M89 72 Q99 80 109 72 M131 72 Q141 80 151 72" {W} stroke-width="6"/>'
             f'<text x="164" y="52" fill="#fff" font-size="20" font-weight="800" font-family="sans-serif">z</text>'),
 'proud':   (f'<path d="M89 74 Q99 62 109 74 M131 74 Q141 62 151 74" {W} stroke-width="6"/>'
             f'<path d="M88 56 L108 52 M132 52 L152 56" {W} stroke-width="4.5"/>{CHEEK}'),
 # 固まった！ 画面にくるくる（読み込み中）
 'freeze':  ('<g class="ps-spin"><circle cx="120" cy="74" r="20" stroke="#fff" stroke-width="7" fill="none" '
             'stroke-dasharray="20 9" stroke-linecap="round" opacity=".95"/></g>'
             '<text x="120" y="118" fill="#fff" font-size="13" font-weight="700" text-anchor="middle" '
             'font-family="Noto Sans JP, sans-serif" opacity=".75">応答なし</text>'),
}

MOUTH = {
 'smile': f'<path d="M110 92 Q120 101 130 92" {W} stroke-width="5"/>',
 'grin':  '<path d="M106 89 Q120 108 134 89 Z" fill="#fff"/>',
 'open':  '<path d="M108 88 Q120 112 132 88 Q120 93 108 88 Z" fill="#fff"/>',
 'o':     '<ellipse cx="120" cy="97" rx="6.5" ry="8" fill="#fff"/>',
 'flat':  f'<path d="M111 96 L129 96" {W} stroke-width="5"/>',
 'wavy':  f'<path d="M106 97 Q110 92 114 97 Q118 102 122 97 Q126 92 130 97 Q134 102 136 97" {W} stroke-width="4.5"/>',
 'frown': f'<path d="M110 100 Q120 91 130 100" {W} stroke-width="5"/>',
 'cat':   f'<path d="M108 92 Q114 99 120 92 Q126 99 132 92" {W} stroke-width="5"/>',
 'none':  '',
}
FACE_MOUTH = {'normal': 'smile', 'happy': 'grin', 'surprise': 'o', 'think': 'flat', 'smug': 'cat', 'wink': 'grin',
              'panic': 'wavy', 'sad': 'frown', 'cry': 'wavy', 'sparkle': 'grin', 'dead': 'wavy', 'sleepy': 'o',
              'proud': 'cat', 'freeze': 'none'}

def face(name='normal', mouth=None):
    """画面の中身（目＋口）。口パク用に、口は閉じ口(.ps-mc)と開け口(.ps-mo)の2つを持つ"""
    m = mouth or FACE_MOUTH.get(name, 'smile')
    talk = MOUTH['open'] if m not in ('none',) else ''
    return (f'<g class="ps-face">{EYES[name]}'
            f'<g class="ps-mc">{MOUTH[m]}</g><g class="ps-mo">{talk}</g></g>')

def svg(face_name='normal', pose='idle', mouth=None, cls='', extra=''):
    """パソ助を1体まるごと（顔とポーズ付き）"""
    return f'''<svg class="ps pose-{pose} {cls}" viewBox="0 0 240 224" role="img" aria-label="パソ助">
<ellipse class="ps-shadow" cx="120" cy="214" rx="70" ry="7" fill="#000" opacity=".08"/>
<g class="ps-all">
<g class="ps-tail"><path d="M178 168 C186 190 204 186 200 200 C197 210 210 214 222 210" stroke="{INK}" stroke-width="5" stroke-linecap="round" fill="none"/>
<rect x="220" y="203" width="15" height="11" rx="3" fill="#cfcfca" stroke="{INK}" stroke-width="3"/><path d="M235 206 L240 206 M235 211 L240 211" stroke="{INK}" stroke-width="2.5" stroke-linecap="round"/></g>
<g class="ps-leg ps-leg-l"><path d="M95 166 L92 196" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>
<ellipse cx="87" cy="201" rx="15" ry="8.5" fill="{YEL}" stroke="{INK}" stroke-width="4"/></g>
<g class="ps-leg ps-leg-r"><path d="M145 166 L148 196" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>
<ellipse cx="153" cy="201" rx="15" ry="8.5" fill="{YEL}" stroke="{INK}" stroke-width="4"/></g>
<g class="ps-body">
<g class="ps-arm ps-arm-l"><path d="M34 152 Q14 160 9 186" stroke="{INK}" stroke-width="10" stroke-linecap="round" fill="none"/>
<circle cx="8" cy="193" r="13" fill="#fff" stroke="{INK}" stroke-width="4.5"/></g>
<g class="ps-arm ps-arm-r"><path d="M206 152 Q226 160 231 186" stroke="{INK}" stroke-width="10" stroke-linecap="round" fill="none"/>
<circle cx="232" cy="193" r="13" fill="#fff" stroke="{INK}" stroke-width="4.5"/></g>
<rect x="26" y="140" width="188" height="30" rx="15" fill="#f1f1ec" stroke="{INK}" stroke-width="4"/>
<rect x="98" y="150" width="44" height="9" rx="4.5" fill="#d6d6d0"/>
<g class="ps-head">
<rect x="35" y="14" width="170" height="128" rx="24" fill="{INK}"/>
<rect x="46" y="25" width="148" height="106" rx="15" fill="{SCREEN}"/>
<path d="M52 31 L92 31 L64 70 L52 70 Z" fill="#fff" opacity=".05"/>
<circle cx="120" cy="19.5" r="2.4" fill="#4a4a4a"/>
<g class="ps-sticker"><path transform="rotate(12 199 23)" d="M199 11 L202.6 19 L211 19.8 L204.6 25.4 L206.6 34 L199 29.4 L191.4 34 L193.4 25.4 L187 19.8 L195.4 19 Z" fill="{YEL}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/></g>
<circle class="ps-lamp" cx="120" cy="136.5" r="2.6" fill="{YEL}"/>
{face(face_name, mouth)}
</g>
</g>
</g>{extra}
</svg>'''

# 動き。transform-box:view-box なので、原点は viewBox の座標で書ける
def css(scope='.ps'):
    s = scope
    return f'''
{s}{{overflow:visible}}
{s} g{{transform-box:view-box}}
{s} .ps-all{{transform-origin:120px 214px}}
{s} .ps-body{{transform-origin:120px 170px;animation:ps-bob 2.4s ease-in-out infinite}}
{s} .ps-head{{transform-origin:120px 142px}}
{s} .ps-arm-l{{transform-origin:34px 152px}}
{s} .ps-arm-r{{transform-origin:206px 152px}}
{s} .ps-leg-l{{transform-origin:95px 168px}}
{s} .ps-leg-r{{transform-origin:145px 168px}}
{s} .ps-tail{{transform-origin:178px 168px;animation:ps-tail 3s ease-in-out infinite}}
{s} .ps-blink{{transform-origin:120px 72px;animation:ps-blink 3.6s linear infinite}}
{s} .ps-mo{{display:none}}
{s}.talk .ps-mc{{display:none}}{s}.talk .ps-mo{{display:inline}}
{s} .ps-spin{{transform-origin:120px 74px;animation:ps-spin 1s linear infinite}}
{s} .ps-sweat{{animation:ps-sweat 1.1s ease-in infinite}}
{s} .ps-arm-l{{animation:ps-swayl 2.4s ease-in-out infinite}}
{s} .ps-arm-r{{animation:ps-swayr 2.4s ease-in-out infinite}}
@keyframes ps-bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-4px)}}}}
@keyframes ps-tail{{0%,100%{{transform:rotate(0)}}50%{{transform:rotate(-5deg)}}}}
@keyframes ps-blink{{0%,92%,100%{{transform:scaleY(1)}}95%{{transform:scaleY(.08)}}}}
@keyframes ps-spin{{to{{transform:rotate(360deg)}}}}
@keyframes ps-sweat{{0%{{transform:translateY(-4px);opacity:0}}30%{{opacity:1}}100%{{transform:translateY(10px);opacity:0}}}}
@keyframes ps-swayl{{0%,100%{{transform:rotate(0)}}50%{{transform:rotate(6deg)}}}}
@keyframes ps-swayr{{0%,100%{{transform:rotate(0)}}50%{{transform:rotate(-6deg)}}}}
/* 手をふる */
{s}.pose-wave .ps-arm-r{{animation:ps-wave .9s ease-in-out infinite}}
@keyframes ps-wave{{0%,100%{{transform:rotate(-104deg)}}50%{{transform:rotate(-128deg)}}}}
/* 指さし（右を指す） */
{s}.pose-point .ps-arm-r{{animation:ps-point 1.6s ease-in-out infinite}}
@keyframes ps-point{{0%,100%{{transform:rotate(-66deg)}}50%{{transform:rotate(-58deg)}}}}
/* ばんざい */
{s}.pose-cheer .ps-arm-l{{animation:ps-cheerl .5s ease-in-out infinite alternate}}
{s}.pose-cheer .ps-arm-r{{animation:ps-cheerr .5s ease-in-out infinite alternate}}
{s}.pose-cheer .ps-all{{animation:ps-jump .5s cubic-bezier(.3,0,.5,1) infinite alternate}}
@keyframes ps-cheerl{{from{{transform:rotate(100deg)}}to{{transform:rotate(124deg)}}}}
@keyframes ps-cheerr{{from{{transform:rotate(-100deg)}}to{{transform:rotate(-124deg)}}}}
@keyframes ps-jump{{from{{transform:translateY(0)}}to{{transform:translateY(-16px)}}}}
/* あわてる */
{s}.pose-panic .ps-arm-l{{animation:ps-panl .16s linear infinite alternate}}
{s}.pose-panic .ps-arm-r{{animation:ps-panr .16s linear infinite alternate}}
{s}.pose-panic .ps-all{{animation:ps-shake .12s linear infinite alternate}}
{s}.pose-panic .ps-leg-l{{animation:ps-stepl .2s linear infinite alternate}}
{s}.pose-panic .ps-leg-r{{animation:ps-stepr .2s linear infinite alternate}}
@keyframes ps-panl{{from{{transform:rotate(88deg)}}to{{transform:rotate(128deg)}}}}
@keyframes ps-panr{{from{{transform:rotate(-128deg)}}to{{transform:rotate(-88deg)}}}}
@keyframes ps-shake{{from{{transform:translateX(-3px)}}to{{transform:translateX(3px)}}}}
@keyframes ps-stepl{{from{{transform:rotate(-12deg)}}to{{transform:rotate(8deg)}}}}
@keyframes ps-stepr{{from{{transform:rotate(-8deg)}}to{{transform:rotate(12deg)}}}}
/* 歩く */
{s}.pose-walk .ps-leg-l{{animation:ps-stepl .36s ease-in-out infinite alternate}}
{s}.pose-walk .ps-leg-r{{animation:ps-stepr .36s ease-in-out infinite alternate-reverse}}
{s}.pose-walk .ps-arm-l{{animation:ps-swingl .36s ease-in-out infinite alternate}}
{s}.pose-walk .ps-arm-r{{animation:ps-swingr .36s ease-in-out infinite alternate}}
{s}.pose-walk .ps-body{{animation:ps-bob .36s ease-in-out infinite}}
@keyframes ps-swingl{{from{{transform:rotate(-14deg)}}to{{transform:rotate(18deg)}}}}
@keyframes ps-swingr{{from{{transform:rotate(-18deg)}}to{{transform:rotate(14deg)}}}}
/* がっくり */
{s}.pose-slump .ps-head{{transform:rotate(-3deg) translateY(7px)}}
{s}.pose-slump .ps-body{{animation:none;transform:translateY(6px)}}
{s}.pose-slump .ps-arm-l{{animation:none;transform:rotate(-24deg)}}
{s}.pose-slump .ps-arm-r{{animation:none;transform:rotate(24deg)}}
/* 考える（右手をあごに） */
{s}.pose-think .ps-arm-r{{animation:ps-scratch .5s ease-in-out infinite alternate}}
@keyframes ps-scratch{{from{{transform:rotate(-118deg)}}to{{transform:rotate(-128deg)}}}}
{s}.pose-think .ps-head{{animation:ps-tilt 2.4s ease-in-out infinite}}
@keyframes ps-tilt{{0%,100%{{transform:rotate(-3deg)}}50%{{transform:rotate(-6deg)}}}}
/* 肩をすくめる */
{s}.pose-shrug .ps-arm-l{{animation:none;transform:rotate(78deg)}}
{s}.pose-shrug .ps-arm-r{{animation:none;transform:rotate(-78deg)}}
{s}.pose-shrug .ps-head{{transform:rotate(3deg)}}
@media (prefers-reduced-motion: reduce){{ {s} *{{animation:none!important}} }}
'''
