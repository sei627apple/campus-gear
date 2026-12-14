# ナレーションの音声を作る（AivisSpeech / VOICEVOX のアプリを開いた状態で、そのパソコンで実行する）
# 使い方:
#   声の一覧を見る:   python3 tts.py --list [--engine aivis|voicevox]
#   音声を作る:       python3 tts.py videos/laptop-guide-narration.txt voice/laptop-guide --speaker 番号 [--engine aivis] [--speed 1.05]
# 台本は1行＝1場面。s01.m4a, s02.m4a ... を作る（Macでは afconvert で小さいファイルにする）
import argparse, json, os, shutil, subprocess, sys, urllib.request, urllib.parse

PORTS = {'aivis': 10101, 'voicevox': 50021}

def call(base, path, params=None, body=None):
    url = base + path + ('?' + urllib.parse.urlencode(params) if params else '')
    req = urllib.request.Request(url, data=body, method='POST' if body is not None else 'GET',
                                 headers={'Content-Type': 'application/json'} if body is not None else {})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('script', nargs='?'); ap.add_argument('outdir', nargs='?')
    ap.add_argument('--engine', default='aivis', choices=PORTS)
    ap.add_argument('--speaker', type=int); ap.add_argument('--list', action='store_true')
    ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--pitch', type=float, default=0.0)
    ap.add_argument('--intonation', type=float, default=1.0)
    a = ap.parse_args()
    base = f'http://127.0.0.1:{PORTS[a.engine]}'
    try:
        speakers = json.loads(call(base, '/speakers'))
    except Exception as e:
        sys.exit(f'{a.engine} のアプリにつながりません。アプリを開いてから、もう一度実行してください。（{e}）')
    if a.list or a.speaker is None:
        for sp in speakers:
            for st in sp['styles']:
                print(f"{st['id']:>12}  {sp['name']}（{st['name']}）")
        return
    os.makedirs(a.outdir, exist_ok=True)
    lines = [l.strip() for l in open(a.script, encoding='utf-8') if l.strip()]
    for i, text in enumerate(lines, 1):
        q = json.loads(call(base, '/audio_query', {'text': text, 'speaker': a.speaker}, b''))
        q['speedScale'] = a.speed; q['pitchScale'] = a.pitch; q['intonationScale'] = a.intonation
        q['prePhonemeLength'] = 0.05; q['postPhonemeLength'] = 0.1
        wav = call(base, '/synthesis', {'speaker': a.speaker}, json.dumps(q).encode())
        w = os.path.join(a.outdir, f's{i:02d}.wav')
        open(w, 'wb').write(wav)
        if shutil.which('afconvert'):  # Mac: 送りやすい小さいファイル（AAC）にする
            subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '96000', w, w[:-4] + '.m4a'], check=True)
            os.remove(w)
        print(f's{i:02d}: {text}')
    print('できました →', a.outdir)

if __name__ == '__main__':
    main()
