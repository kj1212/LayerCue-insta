#!/Users/kj1212/projects/LayerCue-insta/video/.venv/bin/python
"""20편 둘러보기 — Rec 4K 화면에서 누르고 찍는다. 좌표는 peek(1600×900, 메뉴 막대 포함) = 화면 캡처 px ÷ 2.4.
    ui.py shot [name]                → scratchpad/e20/<name>.png (1600 폭)
    ui.py click x y | rclick x y | dbl x y | move x y | drag x1 y1 x2 y2 | scroll x y n | key CODE [cmd] | type TEXT
"""
import os, sys, subprocess, time
os.environ.setdefault("REC_SCREEN", "Rec 4K")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mouse import M
import Quartz, AppKit
Q = "/private/tmp/claude-501/-Users-kj1212-projects-LayerCue-insta/949d2ea0-79bb-4103-a168-0f8598aa55e1/scratchpad/e20"
S = 2.4
def shot(name="peek"):
    for d in range(1, 6):
        f = f"{Q}/_d.png"
        if subprocess.run(["screencapture", "-x", "-D", str(d), f], capture_output=True).returncode: break
        w = int(subprocess.run(["sips", "-g", "pixelWidth", f], capture_output=True, text=True).stdout.split()[-1])
        if w == 3840:
            subprocess.run(["sips", "-Z", "1600", f, "--out", f"{Q}/{name}.png"], capture_output=True); print(f"{Q}/{name}.png"); return
    print("no 3840 display")
a = sys.argv[1:]; m = M()
P = lambda i: (float(a[i]) * S, float(a[i + 1]) * S)
if a[0] == "shot": shot(a[1] if len(a) > 1 else "peek")
elif a[0] == "click": m.click(*P(1))
elif a[0] == "rclick": m.right_click(*P(1))
elif a[0] == "dbl": m.double_click(*P(1))
elif a[0] == "move": m.move(*P(1), 0.4)
elif a[0] == "drag": m.drag(*P(1), *P(3))
elif a[0] == "scroll": m.scroll(*P(1), int(a[3]))
elif a[0] == "wheel": m.wheel(*P(1), int(a[3]))
elif a[0] == "key":
    code = int(a[1]); flags = Quartz.kCGEventFlagMaskCommand if "cmd" in a[2:] else 0
    for down in (True, False):
        e = Quartz.CGEventCreateKeyboardEvent(None, code, down); Quartz.CGEventSetFlags(e, flags); Quartz.CGEventPost(Quartz.kCGHIDEventTap, e); time.sleep(0.05)
elif a[0] == "type": m.type_text(a[1])
time.sleep(0.6)
if a[0] != "shot" and "--noshot" not in a: shot()
