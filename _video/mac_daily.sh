#!/bin/zsh
# Mac で毎日自動で動く（launchd から呼ばれる）
# 新しいコント動画の台本（_video/videos/*.json）があれば、AivisSpeech で声を作って動画にし、
# 「ムービー/キャンパスギア動画」に保存して通知する。
# 動画用の専用コピー（~/campus-gear-video）で動くので、ふだん使っているフォルダには触らない。
set -u
cd "${0:A:h}/.." || exit 1
OUT="$HOME/Movies/キャンパスギア動画"
mkdir -p "$OUT"
echo "=== $(date '+%Y-%m-%d %H:%M') 開始"

git pull -q --ff-only origin main || { echo "git pull に失敗しました"; exit 1; }
cd _video
if [ ! -d node_modules/@fontsource ] || [ ! -d node_modules/playwright ]; then
  npm install -q && npm install -q --no-save playwright && npx -y playwright install chromium
fi

# まだ動画になっていない台本を探す（beats があるコント形式だけ）
todo=()
for j in videos/*.json; do
  n="${j:t:r}"
  grep -q '"beats"' "$j" || continue
  [ -f "$OUT/$n.mp4" ] && continue
  todo+=("$j")
done
if [ ${#todo} -eq 0 ]; then echo "新しい台本はありません"; exit 0; fi

# AivisSpeech が起動していなければ起動して、準備ができるまで待つ
if ! curl -s -m 2 http://127.0.0.1:10101/version >/dev/null; then
  open -g -a AivisSpeech
  for i in {1..90}; do sleep 2; curl -s -m 2 http://127.0.0.1:10101/version >/dev/null && break; done
fi

made=0
for j in "${todo[@]}"; do
  n="${j:t:r}"
  echo "--- $n"
  if python3 voice_skit.py "$j" && python3 skit.py "$j"; then
    cp "out/$n/video.mp4" "$OUT/$n.mp4"
    [ -f "out/$n/youtube.txt" ] && cp "out/$n/youtube.txt" "$OUT/$n.txt"
    made=$((made + 1))
  else
    echo "$n の動画づくりに失敗しました"
  fi
done
if [ $made -gt 0 ]; then
  osascript -e "display notification \"新しい動画が${made}本できました（ムービー › キャンパスギア動画）\" with title \"キャンパスギア\" sound name \"Glass\""
fi
echo "=== 終了（${made}本）"
