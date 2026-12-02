#!/bin/zsh
# 20편 4판 마무리 — 화면 잠금이 풀리면 본편 렌더 · 검수 · 포장, 숏츠 22 · 23 렌더 · 표지 · 포장. caffeinate 로 그동안만 잠들지 않는다.
cd "${0:a:h}/.." || exit 1
L=ep20/qa/finish.log; : > $L
locked() { .venv/bin/python -c "import Quartz;print(int(bool(Quartz.CGSessionCopyCurrentDictionary().get('CGSSessionScreenIsLocked',0))))"; }
while [ "$(locked)" = 1 ]; do sleep 20; done
echo "unlocked $(date)" >> $L; sleep 20
E=ep20
RENDER_NOW=1 OUT_NAME=layercue-$E ./ae.sh $E/build_v2 >> $L 2>&1
osascript -e 'tell application "Adobe After Effects 2027" to quit'; sleep 5
mv render/layercue-$E.aep $E/ae/$E.aep && mv render/layercue-$E.mp4 $E/render/ae-out.mp4 && \
  (cd $E && ffmpeg -v error -y -i render/ae-out.mp4 -i qa/v2-mix.wav -map 0:v -map 1:a -c:v copy -af "loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 -c:a aac -b:a 256k -shortest -movflags +faststart render/final.mp4) && echo "main ok" >> $L
rm -rf $E/qa/hlcheck; python3 audit_hl.py $E >> $L 2>&1
python3 package.py 20 >> $L 2>&1
./shorts/render_all.sh shorts/s22-crop-in-seconds/ shorts/s23-one-photo-moving-camera/ >> $L 2>&1
python3 shorts/make_covers.py >> $L 2>&1
~/Documents/AIvoice/.venv/bin/python shorts/package_shorts.py s22-crop-in-seconds s23-one-photo-moving-camera >> $L 2>&1
echo "ALL DONE $(date)" >> $L
