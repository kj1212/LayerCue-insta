#!/bin/zsh
# 20편 4판 마무리 3 — finish2 가 끝나면 숏츠 23(훅을 빠른 이동으로) 다시 렌더 · 표지 · 포장
cd "${0:a:h}/.." || exit 1
L=ep20/qa/finish3.log; : > $L
until grep -q "ALL DONE" ep20/qa/finish2.log 2>/dev/null; do sleep 15; done
./shorts/render_all.sh shorts/s23-one-photo-moving-camera/ >> $L 2>&1
python3 shorts/make_covers.py >> $L 2>&1
~/Documents/AIvoice/.venv/bin/python shorts/package_shorts.py s22-crop-in-seconds s23-one-photo-moving-camera >> $L 2>&1
echo "ALL DONE $(date)" >> $L
