# Mac で実行：コント動画の台本（videos/動画名.json）から、セリフの声を AivisSpeech で作る
# 使い方: python3 voice_skit.py videos/動画名.json
#   → audio/動画名/s01.m4a, s02.m4a …（すでにあるものは作り直さない。--force で全部作り直す）
# AivisSpeech のアプリを起動しておくこと（http://127.0.0.1:10101）
import json, os, sys, subprocess, urllib.request, urllib.parse

BASE = 'http://127.0.0.1:10101'
ROOT = os.path.dirname(os.path.abspath(__file__))
VOICE = {'narr': 1310138977,   # 阿井田 茂 Calm（ナレーター）
         'paso': 888753761}    # まお ふつー（パソ助）
PASO_SAD = 888753765           # まお せつなめ（パソ助が泣く・落ちこむとき）
TUNE = {'narr': {}, 'paso': {'speedScale': 1.08, 'intonationScale': 1.25}}

def post(path, params, body):
    req = urllib.request.Request(BASE + path + '?' + urllib.parse.urlencode(params), data=body, method='POST',
                                 headers={'Content-Type': 'application/json'})
    return urllib.request.urlopen(req, timeout=180).read()

def main(spec_path, force=False):
    spec = json.load(open(spec_path))
    name = os.path.splitext(os.path.basename(spec_path))[0]
    out = os.path.join(ROOT, 'audio', name); os.makedirs(out, exist_ok=True)
    for i, b in enumerate(spec['beats']):
        m4a = os.path.join(out, f's{i+1:02d}.m4a')
        if os.path.exists(m4a) and not force: continue
        if os.path.exists(os.path.join(ROOT, 'voice', name, f's{i+1:02d}.m4a')) and not force: continue
        who = b['speaker']
        sid = PASO_SAD if who == 'paso' and b.get('face') in ('cry', 'sad') else VOICE[who]
        text = b.get('say', b['line']).replace('\n', '').replace('**', '')
        q = json.loads(post('/audio_query', {'text': text, 'speaker': sid}, b''))
        q.update(prePhonemeLength=0.05, postPhonemeLength=0.1, **TUNE[who])
        wav = m4a[:-4] + '.wav'
        open(wav, 'wb').write(post('/synthesis', {'speaker': sid}, json.dumps(q).encode()))
        subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '96000', wav, m4a], check=True)
        os.remove(wav)
        print(f'  s{i+1:02d} {who}: {text}')

if __name__ == '__main__':
    main(sys.argv[1], '--force' in sys.argv)
