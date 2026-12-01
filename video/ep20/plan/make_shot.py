#!/usr/bin/env python3
"""20편 연출표(What's New 0.9.15 — 프레이밍) — shotlist2.json · regions.json.   python3 ep20/plan/make_shot.py
좌표: peek = Rec 4K 화면 전체(메뉴 막대 포함)를 1600 폭으로 줄인 것. 클릭은 화면 캡처 px = peek × 2.4,
영역은 창 px(메뉴 막대 60 px 빼고) = (x × 2.4, y × 2.4 − 60).
s3 은 관객 화면(Stage Monitor 2560×1440) 녹화 — record_all2.sh 가 s3 만 그 화면을 찍는다. 5 · 6 구간의 오른쪽 위(또는 왼쪽 아래) 작은 창은
s3 녹화의 뒷부분(A6 원 · 끼운 영상 · 등록)을 vinset.py 가 영상으로 굽는다.
"""
import json, pathlib
H = pathlib.Path(__file__).resolve().parent.parent
D = {k: v["seconds"] for k, v in json.load(open(H / "audio/vo-heart/lines.json")).items()}
k = lambda x0, y0, x1, y1: [round(x0 * 2.4), round(y0 * 2.4 - 60), round((x1 - x0) * 2.4), round((y1 - y0) * 2.4)]
R = {
 "inset": [3060, 36, 720, 405], "insetL": [900, 1230, 720, 405],
 "fmenu": [668, 1295, 384, 62],     # 녹화에서 잰 자리(메뉴가 연습 때보다 30 px 아래에 열렸다)
  "dots": k(262, 447, 456, 467), "card2": k(362, 367, 530, 462),
 "hint": k(700, 191, 1067, 213), "frame": k(369, 217, 1398, 797), "list2": k(8, 180, 152, 262), "list345": k(8, 268, 152, 528),
 "movesec": k(464, 836, 532, 857), "shape": [3324, 1028, 60, 60], "ratio": k(1185, 276, 1283, 298), "soft": k(1140, 662, 1460, 714), "csize": k(1411, 453, 1457, 478), "curve": k(530, 789, 730, 898), "link": k(555, 835, 578, 858),
 "a6text": k(560, 697, 1209, 750), "list456": k(8, 356, 152, 616),
}
P = lambda x, y: [round(x * 2.4), round(y * 2.4)]
C = lambda x, y: ["click", *P(x, y)]
def hl(line, at, r, a, b, dur, side="below", **kw): return {"line": line, "at": at, "hl": r, "lbl": [a, b], "lblSide": side, "dur": dur, "exact": True, **kw}
CARD = lambda pre, at: {"pre": pre, "until": {"line": 1, "at": at}}
AWAY = {"mouse": ["jump", 3500, 1900]}
S = {
 "s1": {"card": CARD(0.8, 4.3), "setup": [{"mcp": [{"op": "clear", "layer": "all"}, {"op": "usePt", "name": "Port Alva tour"}, {"op": "select", "n": 1}]}, {"sleep": 1.0}, AWAY],
  "events": [
   {"line": 2, "at": 4.9, "mouse": ["rclick", *P(270, 414)]},
   {"line": 2, "at": 6.0, "mouse": ["move", *P(330, 564)]},
   hl(2, 6.6, "fmenu", "Framing", "", 1.3, "left", nosync=True),
   {"line": 2, "at": 6.9, "mouse": ["move", *P(440, 564)]},
   {"line": 2, "at": 7.6, "mouse": C(512, 564)},
   {"line": 2, "at": 5.6, "beat": [446, 809, 1018, 991], "lbl": ["Framing", ""], "dur": 3.0},
   {"line": 3, "at": 0.2, **AWAY},
   hl(3, 0.5, "dots", "Same picture", "one group", 3.6),
  ]},
 "s2": {"card": CARD(2.4, 0.0), "setup": [AWAY],
  "events": [
   {"line": 1, "at": -0.9, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "select", "n": 2}]},     # Show 에서 카드를 누르면 송출된다 — 고르기만
   {"line": 1, "at": 0.2, "mouse": C(120, 883)},
   {"line": 1, "at": 1.6, "mouse": ["dbl", *P(1000, 700)]},
   hl(1, 3.0, "hint", "Frame on canvas", "", 2.2),
   {"line": 2, "at": 0.1, "mouse": ["wheel", *P(612, 530), 4]},
   {"line": 2, "at": 1.5, "mouse": ["drag", *P(700, 500), *P(971, 477)]},
   {"line": 3, "at": 0.2, "key": [53]},
   {"line": 3, "at": 0.6, **AWAY},
   hl(3, 1.4, "list2", "Its own frame", "", 2.2, "right"),
   {"line": 2, "at": 0.2, "beat": "frame", "lbl": ["Frame it", ""], "dur": 3.0},
   # AI 앱(MCP)이 프레이밍 장을 만든다 — 등대 · 호숫가 공원 · 해양 박물관
   {"line": 4, "at": 2.2, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "zoomAdd", "n": 2, "cx": 0.84, "cy": 0.64, "zoom": 3.0}]},
   {"line": 4, "at": 3.0, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "zoomAdd", "n": 3, "cx": 0.501, "cy": 0.24, "zoom": 2.4}]},
   {"line": 4, "at": 3.8, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "zoomAdd", "n": 4, "cx": 0.618, "cy": 0.55, "zoom": 2.6}]},
   hl(4, 4.6, "list345", "Added by your AI app", "", 2.6, "right"),
  ]},
 # 관객 화면 — 출력을 켜고 1번(도시 전체)을 띄운 채로 시작. 뒤쪽 셋(공원 원 · 영상 · 박물관)은 5 · 6 구간 작은 창에 쓴다
 "s3": {"card": CARD(2.2, 0.9), "stage": True, "tail": 30.0,
  "setup": [{"mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "output", "on": True}, {"op": "present", "n": 1}]}, {"sleep": 2.5}],
  "events": [
   {"line": 1, "at": 2.6, "mcp": [{"op": "next"}]},
   {"line": 2, "at": 0.1, "mcp": [{"op": "next"}]},
   {"line": 2, "at": 9.0, "mcp": [{"op": "next"}]},
   {"line": 2, "at": -0.3, "beat": [240, 105, 3360, 1890], "lbl": ["Audience screen", ""], "dur": 3.0},
   {"line": 1, "at": 2.3, "beat": [240, 105, 3360, 1890], "lbl": ["Audience screen", ""], "dur": 3.0},     # 호숫가 공원 — 원 · 이름표는 이동 뒤
   {"line": 2, "at": 16.0, "mcp": [{"op": "next"}]},    # 끼운 영상(키노트 인트로 8 s)
   {"line": 2, "at": 24.5, "mcp": [{"op": "next"}]},    # 해양 박물관(끼운 장 뒤는 보통 넘기기)
  ]},
 "s4": {"card": CARD(2.4, 0.0), "setup": [{"mcp": [{"op": "clear", "layer": "all"}]}, AWAY],
  "events": [
   {"line": 1, "at": -0.6, "mouse": C(80, 308)},
   hl(1, 2.0, "movesec", "Move time", "", 2.6, "above"),
   {"line": 1, "at": 2.2, "mouse": ["dbl", *P(495, 846)]},
   {"line": 1, "at": 3.3, "key": [0, True]},
   {"line": 1, "at": 3.5, "type": "1.6", "gap": 0.12},
   {"line": 1, "at": 4.1, "key": [36]},
   {"line": 2, "at": 0.0, "mouse": C(541, 846)},
   {"line": 2, "at": 1.1, "mouse": ["move", *P(630, 803)]},
   {"line": 2, "at": 1.8, "mouse": ["move", *P(617, 829)]},
   {"line": 2, "at": 2.5, "mouse": ["move", *P(636, 856)]},
   {"line": 2, "at": 3.2, "mouse": ["move", *P(638, 883)]},
   {"line": 2, "at": 4.0, "mouse": C(636, 856)},
   {"line": 3, "at": 0.2, "mouse": ["move", *P(566, 846)]},
   hl(3, 0.8, "link", "Link", "", 2.6, "above"),
  ]},
 "s5": {"card": CARD(2.4, 0.0), "setup": [AWAY],
  "events": [
   {"line": 1, "at": -0.6, "mouse": C(80, 396)},
   {"line": 1, "at": 1.2, "mouse": C(418, 846)},
   {"line": 1, "at": 2.8, "mouse": C(1426, 485)},
   hl(1, 3.6, "shape", "Circle", "", 1.8, "below"),
   {"line": 2, "at": 0.2, "mouse": ["slowdrag", *P(1225, 702), *P(1340, 702)]},
   hl(2, 2.4, "soft", "Background blur", "edge softness", 2.4, "above"),
   hl(3, 0.4, "csize", "Circle size", "", 2.6, "below"),
   {"line": 3, "at": 3.8, "mouse": C(1554, 87)},
  ]},
 "s6": {"card": CARD(2.4, 0.0), "setup": [{"sh": "python3 a6text.py"}, {"sleep": 1.0}, AWAY],
  "events": [
   {"line": 1, "at": -0.6, "mouse": C(80, 396)},
   hl(1, 0.6, "a6text", "Shows after the move", "", 2.6, "above"),
   {"line": 1, "at": -0.2, "beat": "frame", "lbl": ["Spotlight", ""], "dur": 3.0},
   {"line": 2, "at": 0.4, **AWAY},
   hl(2, 2.0, "list456", "Dotted line", "same group", 3.2, "right"),
  ]},
}
SL = {"_note": "20편 What's New 0.9.15 — 프레이밍(가상의 항구 도시 Port Alva 항공 사진 위에서 장마다 틀 · 넘기면 카메라 이동). Rec 4K 녹화, s3 은 Stage Monitor 녹화(관객 화면).",
      "title_sec": 6.0, "lead": 0.45, "gap": 0.42, "pre": 1.0, "rec_t0": 1.0, "segments": S}
json.dump(SL, open(H / "shotlist2.json", "w"), indent=1, ensure_ascii=False)
json.dump(R, open(H / "regions.json", "w"), indent=1)
print("ok")
