#!/usr/bin/env python3
"""20편: 관객 화면(Stage Monitor) 녹화를 운영 화면 녹화 안의 작은 창으로 굽는다 — 영상째(inset.py 는 정지 사진).
   카메라 이동은 움직여야 보이니까. 원본은 rec/v2/orig/ 에 그대로(patch_dev.py 가 이미 옮겨 두었으면 지금 파일을 쓴다).
    ../.venv/bin/python vinset.py          → rec/v2/s5.mp4 · s6.mp4 · s3.mp4(관객 화면 크게 + 칩)
   좌표: 화면 캡처 px(3840×2160). st = rec/v2/s3-stage.mp4(관객 화면 녹화를 3840×2160 으로)의 초.
"""
import json, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = pathlib.Path(__file__).resolve().parent; R = H / "rec" / "v2"
FONT = ImageFont.truetype("/Users/kj1212/projects/LayerCue/qml/assets/fonts/DMMono-Medium.ttf", 26)
W, Hh, RAD = 720, 405, 22
TA = json.load(open(H / "times2.json")); SEG = {s["id"]: s for s in TA}; PRE = json.load(open(H / "shotlist2.json"))["pre"]; R0 = 1.0


def chip(d, fr, x, y, font=FONT, text="AUDIENCE SCREEN"):
    tw = d.textlength(text, font=font); hh = int(font.size * 1.75)
    c = Image.new("RGBA", (int(tw) + int(font.size * 1.4), hh), 0); cg = Image.new("RGBA", c.size)
    for i in range(c.size[0]):
        f = i / max(1, c.size[0] - 1); ImageDraw.Draw(cg).line([(i, 0), (i, hh)], fill=(255, int(201 + (94 - 201) * f), int(77 + (138 - 77) * f), 255))
    m = Image.new("L", c.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, c.size[0] - 1, hh - 1], hh // 2, fill=255)
    fr.paste(cg, (x, y), m); d.text((x + int(font.size * 0.7), y + int(font.size * 0.33)), text, font=font, fill=(20, 20, 20, 255))


def plate(X, Y, out):
    """그림자 · 테두리 · 칩만 — 가운데는 비어 있다(영상이 그 밑에 깔린다)."""
    fr = Image.new("RGBA", (3840, 2160), (0, 0, 0, 0))
    sh = Image.new("RGBA", (3840, 2160), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([X - 4, Y + 10, X + W + 4, Y + Hh + 18], RAD, fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(18)); hole = Image.new("L", (3840, 2160), 255); ImageDraw.Draw(hole).rounded_rectangle([X, Y, X + W - 1, Y + Hh - 1], RAD, fill=0)
    sh.putalpha(Image.composite(sh.getchannel("A"), Image.new("L", (3840, 2160), 0), hole)); fr = Image.alpha_composite(fr, sh)
    d = ImageDraw.Draw(fr); d.rounded_rectangle([X, Y, X + W - 1, Y + Hh - 1], RAD, outline=(242, 238, 228, 230), width=3)
    chip(d, fr, X + 18, Y + 16); fr.save(out)
    m = Image.new("L", (W, Hh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W - 1, Hh - 1], RAD, fill=255); m.save(H / "rec" / "v2" / "inset-mask.png")


def bake(take, X, Y, parts, src_stage="s3-stage.mp4", w=None):
    global W, Hh
    if w: W, Hh = w, w * 9 // 16
    """parts = [(구간 시각 t0, t1, st 시각)] — 구간 시각은 그 구간 녹화 파일의 초."""
    cur = R / f"{take}.patched.mp4"          # 기기 이름 패치까지 된 것(patch_dev 결과) — 다시 돌려도 이것에서 굽는다
    if not cur.exists(): (R / f"{take}.mp4").replace(cur)
    p = R / f"inset-plate-{take}.png"; plate(X, Y, p)
    ins = ["-i", str(cur), "-loop", "1", "-i", str(R / "inset-mask.png"), "-loop", "1", "-i", str(p)]
    fl, last = [], "[0:v]"
    for i, (t0, t1, st) in enumerate(parts):
        ins += ["-ss", str(st), "-t", str(round(t1 - t0 + 0.2, 3)), "-i", str(R / src_stage)]
        k = 3 + i
        fl.append(f"[{k}:v]scale={W}:{Hh}:flags=lanczos,format=yuva420p,setpts=PTS-STARTPTS+{t0}/TB[v{i}]")
        fl.append(f"[1:v]scale={W}:{Hh},format=gray,setpts=PTS-STARTPTS+{t0}/TB[m{i}]")
        fl.append(f"[v{i}][m{i}]alphamerge[a{i}]")
        fl.append(f"{last}[a{i}]overlay={X}:{Y}:enable='between(t,{t0},{t1})':eof_action=pass[o{i}]"); last = f"[o{i}]"
    en = "+".join(f"between(t,{t0},{t1})" for t0, t1, _ in parts)
    fl.append(f"{last}[2:v]overlay=0:0:enable='{en}':shortest=1[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fl), "-map", "[out]", "-c:v", "h264_videotoolbox", "-b:v", "50M",
                    "-pix_fmt", "yuv420p", "-r", "30", str(R / f"{take}.mp4")], check=True)
    print("vinset", take, parts)


def ft(seg, line, at):
    """구간 seg 의 line 줄 + at 초 → 그 구간 녹화 파일의 초."""
    s = SEG[seg]; l = s["lines"][line - 1]; return round(l["t"] + at - s["start"] + PRE + R0, 3)


def big(take="s3"):
    """s3 구간 — 관객 화면을 크게(어두운 바탕 위 둥근 판 + 칩). 창 카드 자리(위 60 px 는 메뉴 막대 자리라 잘린다)에 맞춘 3840×2160."""
    BW, BH, BX, BY, BR = 3360, 1890, 240, 165, 40
    fr = Image.new("RGBA", (3840, 2160), (11, 10, 15, 255))
    sh = Image.new("RGBA", (3840, 2160), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([BX, BY + 24, BX + BW, BY + BH + 40], BR, fill=(0, 0, 0, 170))
    fr = Image.alpha_composite(fr, sh.filter(ImageFilter.GaussianBlur(40))); fr.save(R / "big-bg.png")
    top = Image.new("RGBA", (3840, 2160), (0, 0, 0, 0)); d = ImageDraw.Draw(top)
    d.rounded_rectangle([BX, BY, BX + BW - 1, BY + BH - 1], BR, outline=(242, 238, 228, 200), width=4)
    chip(d, top, BX + 40, BY + 36, ImageFont.truetype("/Users/kj1212/projects/LayerCue/qml/assets/fonts/DMMono-Medium.ttf", 44)); top.save(R / "big-top.png")
    m = Image.new("L", (BW, BH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, BW - 1, BH - 1], BR, fill=255); m.save(R / "big-mask.png")
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(R / f"{take}-stage.mp4")], capture_output=True, text=True).stdout.strip()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(R / "big-bg.png"), "-i", str(R / f"{take}-stage.mp4"), "-loop", "1", "-i", str(R / "big-mask.png"),
                    "-loop", "1", "-i", str(R / "big-top.png"), "-t", dur, "-filter_complex",
                    f"[1:v]scale={BW}:{BH}:flags=lanczos,format=yuva420p[v];[2:v]format=gray[m];[v][m]alphamerge[a];[0:v][a]overlay={BX}:{BY}:shortest=1[b];[b][3:v]overlay=0:0:shortest=1[out]",
                    "-map", "[out]", "-c:v", "h264_videotoolbox", "-b:v", "50M", "-pix_fmt", "yuv420p", "-r", "30", str(R / f"{take}.mp4")], check=True)
    print("big", take)




def pip(take="s5"):
    """5판(사용자 「움직이는 게 핵심」): 관객 화면을 크게(big) 깔고, 운영 화면(누르는 손)을 오른쪽 아래 작은 창으로."""
    big(take)
    op = R / f"{take}.patched.mp4"
    if not op.exists(): op = R / "orig" / f"{take}.mp4"
    PX, PY, PW = 2280, 1240, 1240; PH = PW * 9 // 16
    top = Image.new("RGBA", (3840, 2160), (0, 0, 0, 0)); d = ImageDraw.Draw(top)
    sh = Image.new("RGBA", (3840, 2160), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([PX - 6, PY + 14, PX + PW + 6, PY + PH + 26], 26, fill=(0, 0, 0, 170))
    top = Image.alpha_composite(top, sh.filter(ImageFilter.GaussianBlur(22))); d = ImageDraw.Draw(top)
    hole = Image.new("RGBA", (PW, PH), (0, 0, 0, 0)); top.paste(hole, (PX, PY))
    d.rounded_rectangle([PX, PY, PX + PW - 1, PY + PH - 1], 24, outline=(242, 238, 228, 230), width=4)
    chip(d, top, PX + 22, PY + 20, ImageFont.truetype("/Users/kj1212/projects/LayerCue/qml/assets/fonts/DMMono-Medium.ttf", 30), "OPERATOR")
    top.save(R / "pip-top.png")
    m = Image.new("L", (PW, PH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, PW - 1, PH - 1], 24, fill=255); m.save(R / "pip-mask.png")
    bigf = R / f"{take}.big.mp4"; (R / f"{take}.mp4").replace(bigf)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(bigf), "-i", str(op), "-loop", "1", "-i", str(R / "pip-mask.png"), "-loop", "1", "-i", str(R / "pip-top.png"),
                    "-filter_complex", f"[1:v]scale={PW}:{PH}:flags=lanczos,format=yuva420p[o];[2:v]format=gray[m];[o][m]alphamerge[a];[0:v][a]overlay={PX}:{PY}:shortest=1[b];[b][3:v]overlay=0:0:shortest=1[out]",
                    "-map", "[out]", "-c:v", "h264_videotoolbox", "-b:v", "50M", "-pix_fmt", "yuv420p", "-r", "30", str(R / f"{take}.mp4")], check=True)
    print("pip", take)


if __name__ == "__main__":
    # 3판: s4 = 관객 화면 크게(big) · s5 = 운영 화면에 관객 화면을 큰 작은 창으로(같은 시각에 함께 녹화한 s5-stage)
    import sys
    if "s4" in sys.argv[1:]: big("s4")
    if "s5pip" in sys.argv[1:]: pip("s5")
    if "s5" in sys.argv[1:]:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(R / "s5.patched.mp4" if (R / "s5.patched.mp4").exists() else R / "s5.mp4")], capture_output=True, text=True).stdout)
        bake("s5", 2440, 130, [(0.0, round(d - 0.1, 2), 0.0)], src_stage="s5-stage.mp4", w=1280)
