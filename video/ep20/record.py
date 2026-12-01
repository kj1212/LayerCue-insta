#!/Users/kj1212/projects/LayerCue-insta/video/.venv/bin/python
"""구간 하나를 녹화한다 — LG 화면(3840×2160) 을 screencapture 로 찍는 동안 정해진 시각에 마우스·MCP 동작을 보낸다.

    LC_SANDBOX=sandbox-ep01 ep01/record.py ep01/take/s03.json

take 파일:
  { "name": "s03", "sec": 42,
    "setup": [ {"mcp": [ {...commands...} ]}, {"mouse": ["click", x, y]} ],      # 녹화 전에 맞춰 둘 상태
    "actions": [ {"t": 2.0, "mouse": ["click", x, y]}, {"t": 5.5, "mcp": [ {...} ]}, {"t": 7, "mouse": ["hover", x, y]},
                 {"t": 9, "mouse": ["move", x, y]}, {"t": 11, "mouse": ["drag", x1, y1, x2, y2]}, {"t": 12, "key": [53]} ] }
좌표는 LG 화면 캡처 픽셀(3840×2160, 메뉴 막대 포함). 창 캡처 픽셀이면 y 에 60 을 더한다.
결과: ep01/rec/<name>.mov 와 ep01/rec/<name>.mouse.json (t=0 이 녹화 시작).
"""
import json, os, subprocess, sys, time, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lc
from mouse import M

PRE = 1.2   # screencapture 가 실제로 찍기 시작하기까지의 여유 — 이 뒤를 t=0 으로 잡는다


def do(m, a):
    if "mouse" in a:
        op, *xy = a["mouse"]
        if op == "click": m.click(*xy)
        elif op == "dbl": m.double_click(*xy)
        elif op == "rclick": m.right_click(*xy)
        elif op == "hover": m.hover(*xy, stay=0)
        elif op == "move": m.move(*xy)
        elif op == "drag": m.drag(*xy)
        elif op == "jump": m.jump(*xy)
        elif op == "cmdclick": m.cmd_click(*xy)
        elif op == "shiftclick": m.shift_click(*xy)
        elif op == "slowdrag": m.slow_drag(*xy)
        elif op == "hold": m.hold(*xy)
        elif op == "lg": m.lg_move(xy[0], xy[1], click=False)          # 3편: LG(송출) 위로
        elif op == "lgclick": m.lg_move(xy[0], xy[1], click=True)
        elif op == "wheel": m.wheel(*xy)                                   # 20편: 한 줄씩(x, y, 줄 수[, 간격])
        elif op == "scroll": m.scroll(*xy)                                 # 11편: 설정 창을 아래로(x, y, 줄 수)
    if "mcp" in a:
        lc.call("run_commands", {"commands": a["mcp"]})
    if "type" in a:
        m.type_text(a["type"], a.get("gap", 0.06))      # 15편: 긴 프롬프트는 빠르게
    if "front" in a:                    # LayerCue(촬영용) 창을 맨 앞으로 — 다른 앱이 맥북 화면을 덮고 있을 수 있다
        subprocess.run(["osascript", "-e", 'tell application "System Events" to set frontmost of (first process whose unix id is %s) to true' %
                        subprocess.run(["pgrep", "-f", os.environ.get("LC_BUILD", os.path.expanduser("~/projects/LayerCue-film-0912/build")) + "/LayerCue.app/Contents/MacOS/LayerCue( |$)"], capture_output=True, text=True).stdout.split()[0]])
    if "clip_img" in a:                 # 9편: 사진을 클립보드에(Paste background 용)
        kind = "«class PNGf»" if a["clip_img"].lower().endswith(".png") else "JPEG picture"     # 10편: 투명 PNG 로고는 PNG 그대로
        subprocess.run(["osascript", "-e", 'set the clipboard to (read (POSIX file "%s") as %s)' % (str(HERE / a["clip_img"]), kind)])
    if "clip" in a:                     # 5편: 붙여넣을 글을 클립보드에
        subprocess.run(["pbcopy"], input=a["clip"].encode(), env=dict(os.environ, LANG="en_US.UTF-8"))     # 15편: LANG 없이는 · 같은 글자가 깨졌다
    if "sh" in a:                       # 15편: 셸 명령(Finder 창 정리 등)
        subprocess.run(a["sh"], shell=True, cwd=str(HERE))
    if "fclear" in a:                   # Finder 선택을 비운다 — 남은 선택이 있으면 여러 파일이 함께 끌려갔다
        subprocess.run(["osascript", "-e", 'tell application "Finder" to set selection to {}'])
    if "finder" in a:                   # 5편: Finder(데모 폴더 창)를 앞으로 — 끌어 넣기 전에
        subprocess.run(["osascript", "-e", 'tell application "Finder" to activate'])
    if "optkey" in a:
        m.opt_key(a["optkey"])
    if "key" in a:
        m.key(*a["key"])
    if "sleep" in a:
        time.sleep(a["sleep"])


def main(path):
    take = json.load(open(path))
    out = HERE / "rec"; out.mkdir(exist_ok=True)
    sub = out / os.environ.get("REC_SUB", "v2"); sub.mkdir(exist_ok=True)
    mov = sub / f"{take['name']}.mp4"; mov.unlink(missing_ok=True)
    m = M()
    for a in take.get("setup", []):
        do(m, a)
    time.sleep(0.8)
    # 11편: LayerCue 소리만 따로 녹음(ScreenCaptureKit, tools/appaudio) — 첫 줄 "start <epoch>" 가 wav 의 0 초
    aud = None
    if os.environ.get("REC_AUDIO"):
        pid = subprocess.run(["pgrep", "-f", os.environ.get("LC_BUILD", os.path.expanduser("~/projects/LayerCue-film-0912/build")) + "/LayerCue.app/Contents/MacOS/LayerCue( |$)"], capture_output=True, text=True).stdout.split()[0]
        wav = sub / f"{take['name']}.wav"; wav.unlink(missing_ok=True)
        aud = subprocess.Popen([str(HERE.parent / "tools" / "appaudio"), pid, str(wav), str(take["sec"] + PRE + 2)], stdout=subprocess.PIPE, text=True)
        a_start = float(aud.stdout.readline().split()[1])
    # ffmpeg 로 LG 화면(Capture screen 1)을 처음부터 30 fps 고정으로 — screencapture 는 가변 프레임률이라 AE 가 시각을 잘못 읽었다
    sck = None
    if os.environ.get("REC_SCK"):     # 20편: ScreenCaptureKit(tools/screenrec) — avfoundation 이 창 없이 바탕만 찍게 되었다
        raw = sub / f"{take['name']}.raw.mov"; raw2 = sub / f"{take['name']}.raw2.mov"
        two = "," in os.environ["REC_SCK"] or take.get("stage2")          # 20편: 관객 화면도 같이 — <name>-stage.mp4
        scr = os.environ["REC_SCK"] + ("" if "," in os.environ["REC_SCK"] or not two else ",Stage Monitor")
        sck = subprocess.Popen([str(HERE.parent / "tools" / "screenrec"), scr, str(raw) + ("," + str(raw2) if two else ""), str(take["sec"] + PRE + 1.5),
                                os.environ.get("REC_CURSOR", "1") + (",0" if two else "")], stdout=subprocess.PIPE, text=True)
        s_start = float(sck.stdout.readline().split()[1])
        rec = subprocess.Popen(["true"])
    else:
     rec = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "avfoundation", "-capture_cursor", os.environ.get("REC_CURSOR", "1"),
                            "-capture_mouse_clicks", "0", "-framerate", "30", "-pixel_format", "nv12", "-i", os.environ.get("REC_DEV", "Capture screen 1:none"),
                            "-t", str(take["sec"]), "-c:v", "h264_videotoolbox", "-b:v", "50M", "-pix_fmt", "yuv420p", "-r", "30", str(mov)],
                           stdin=subprocess.DEVNULL)
    # 3편: 프로젝터(LG) 도 같이 찍는다 — REC_DEV2 (예 "3:none") → <name>-proj.mp4
    rec2 = None
    if os.environ.get("REC_DEV2"):
        prj = sub / f"{take['name']}-proj.mp4"; prj.unlink(missing_ok=True)
        rec2 = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "avfoundation", "-capture_cursor", "1",
                                 "-capture_mouse_clicks", "0", "-framerate", "30", "-pixel_format", "nv12", "-i", os.environ["REC_DEV2"],
                                 "-t", str(take["sec"]), "-c:v", "h264_videotoolbox", "-b:v", "30M", "-pix_fmt", "yuv420p", "-r", "30", str(prj)],
                                stdin=subprocess.DEVNULL)
    time.sleep(PRE)
    t0 = time.time(); m.t0 = t0; m.mark("rec")
    for a in sorted(take.get("actions", []), key=lambda a: a["t"]):
        time.sleep(max(0, a["t"] - (time.time() - t0)))
        do(m, a)
    rec.wait()
    if sck:
        sck.wait()
        off = round((t0 - PRE) - s_start, 3)      # 녹화 파일의 0 초 = 캡처 시작 — 다른 녹화처럼 「t0 − PRE」가 0 초가 되게 자르거나 채운다
        vin = (["-ss", str(off)] if off > 0 else []) + ["-i", str(raw)]
        vf = ("" if off > 0 else f"tpad=start_mode=clone:start_duration={-off},") + "fps=30,scale='min(iw,3840)':-2,tpad=stop_mode=clone:stop_duration=30"     # 화면이 멈춰 있으면 프레임이 없다 — 끝을 늘려 채운다 · Stage Monitor 는 5120 이라 3840 으로(하드웨어 인코더 한도)
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *vin, "-vf", vf, "-t", str(take["sec"]), "-c:v", "h264_videotoolbox", "-b:v", "50M",
                        "-pix_fmt", "yuv420p", "-r", "30", str(mov)], check=True)
        if two:
            vin2 = (["-ss", str(off)] if off > 0 else []) + ["-i", str(raw2)]
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *vin2, "-vf", vf, "-t", str(take["sec"]), "-c:v", "h264_videotoolbox", "-b:v", "50M",
                            "-pix_fmt", "yuv420p", "-r", "30", str(sub / f"{take['name']}-stage.mp4")], check=True)
        print("sck offset", off)
    if rec2: rec2.wait()
    if aud:
        aud.wait()
        json.dump({"start_epoch": a_start, "t0_epoch": t0, "offset": round(a_start - t0, 4)}, open(sub / f"{take['name']}.audio.json", "w"))
    # 3편: 맥북 화면 녹화(3600×2338)를 창만 잘라 LG 녹화와 같은 꼴(3840×2100 + 위 60)로 — REC_CROP="w:h:x:y"(창 px)
    if os.environ.get("REC_CROP"):
        raw = sub / f"{take['name']}.raw.mp4"; mov.replace(raw)
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw), "-vf", f"crop={os.environ['REC_CROP']},scale=3840:2100:flags=lanczos,pad=3840:2160:0:60",
                        "-c:v", "h264_videotoolbox", "-b:v", "50M", "-pix_fmt", "yuv420p", "-r", "30", str(mov)], check=True)
    m.save(sub / f"{take['name']}.mouse.json")
    print("rec", mov.name, round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main(sys.argv[1])
