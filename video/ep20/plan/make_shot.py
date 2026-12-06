#!/usr/bin/env python3
"""20편 3판 연출표(What's New 0.9.15) — shotlist2.json · regions.json.   python3 ep20/plan/make_shot.py
PART 1(모든 그림 · 영상 장): s1 크롭 창(따로 뜨는 창 · 비율 · 배경 흐림 · 경계 흐림) · s2 캔버스에서 틀 맞추기.
PART 2(프레이밍): s3 투어 만들기 · s4 송출(관객 화면 크게 · 지명이 도착 뒤에) · s5 마음대로 움직이기(처음으로 · 건너뛰기 · 끼운 영상) ·
s6 이동 시간 · 곡선 · 링크 · 원.
좌표: peek = Rec 4K 화면 전체(메뉴 막대 포함)를 1600 폭으로 줄인 것. 클릭 = peek × 2.4, 영역(창 px) = (x × 2.4, y × 2.4 − 60).
s4 는 관객 화면(Stage Monitor)만 녹화. s5 는 운영 화면과 관객 화면을 같이(stage2) — vinset.py 가 관객 화면을 큰 작은 창으로 굽는다.
"""
import json, pathlib
H = pathlib.Path(__file__).resolve().parent.parent
k = lambda x0, y0, x1, y1: [round(x0 * 2.4), round(y0 * 2.4 - 60), round((x1 - x0) * 2.4), round((y1 - y0) * 2.4)]
R = {
 "cropwin": k(1002, 26, 1600, 736), "result": k(1036, 540, 1460, 714), "ratio": k(1222, 126, 1318, 148), "blur": k(1140, 662, 1460, 714),
 "hint": k(700, 191, 1067, 213), "zoombar": k(1418, 645, 1582, 800),
 "fmenu": k(274, 552, 434, 577), "dots": k(262, 447, 456, 467), "list2": k(8, 180, 152, 262), "list345": k(8, 268, 152, 528),
 "dotline": k(780, 445, 1160, 468),
 "movesec": k(464, 836, 532, 857), "curve": k(530, 789, 730, 898), "link": k(555, 835, 578, 858),
 "shape": k(1384, 453, 1411, 478), "csize": k(1418, 453, 1452, 478), "frame": k(369, 217, 1398, 797),     # shape · csize = 원으로 바꾼 뒤의 자리(y 465)
}
P = lambda x, y: [round(x * 2.4), round(y * 2.4)]
C = lambda x, y: ["click", *P(x, y)]
def hl(line, at, r, a, b, dur, side="below", **kw): return {"line": line, "at": at, "hl": r, "lbl": [a, b], "lblSide": side, "dur": dur, "exact": True, **kw}
def beat(line, at, r, a, dur=3.0): return {"line": line, "at": at, "beat": r, "lbl": [a, ""], "dur": dur}     # 숏츠에만 쓰는 장면
CARD = lambda pre, at: {"pre": pre, "until": {"line": 1, "at": at}}
AWAY = {"mouse": ["jump", 3500, 1900]}
EDIT, SHOW = C(120, 883), C(45, 883)
STAGE = [240, 105, 3360, 1890]
S = {
 # ── PART 1 ── 「Old town」(세로 골목 사진 한 장, 처음엔 맞추기)
 "s1": {"card": CARD(0.8, 4.4), "setup": [{"mcp": [{"op": "clear", "layer": "all"}, {"op": "output", "on": False}, {"op": "usePt", "name": "Old town"}, {"op": "select", "n": 1}]},
                                          {"sleep": 0.6}, {"mouse": SHOW}, {"sleep": 0.8}, {"mouse": EDIT}, {"sleep": 1.2}, AWAY],     # 5판: 편집기가 다른 장을 연 채면 Edit 만으로는 안 바뀐다 — 보기로 한 번 나갔다 온다
  "events": [
   {"line": 2, "at": 2.6, "mouse": C(418, 846)},
   hl(2, 4.4, "cropwin", "Crop and fit", "its own window", 3.0, "left"),
   {"line": 3, "at": 0.6, "mouse": C(1418, 624)},
   {"line": 3, "at": 2.7, "mouse": C(1300, 137)},
   hl(3, 1.7, "ratio", "Free · 16:9 · 4:3", "", 1.7, "left", nosync=True),     # 4:3 을 누르면 비율 막대가 틀을 따라 내려간다 — 누르기 전에만
   # 6판: #12 고친 빌드(LayerCue-film-0915-fix12)로 — 흐림 슬라이더를 끄는 대로 캔버스가 흐려진다. 천천히(2 s) 끌어 바뀌는 게 보이게
   hl(4, 0.2, "blur", "Background blur", "", 2.6, "left"),
   {"line": 4, "at": 0.4, "mouse": ["drag", *P(1300, 675), *P(1410, 675), 2.0]},
   {"line": 4, "at": 3.2, "mouse": ["drag", *P(1225, 703), *P(1320, 703)]},
   hl(4, 3.3, "blur", "Edge softness", "", 2.4, "left"),
   {"line": 5, "at": 0.1, "mouse": C(1554, 85)},
   {"line": 5, "at": 0.8, **AWAY},
  ]},
 "s2": {"card": CARD(2.4, 0.0), "setup": [AWAY],
  "events": [
   {"line": 2, "at": 0.0, "mouse": ["dbl", *P(900, 520)]},
   hl(2, 0.8, "hint", "Frame on canvas", "", 2.4),
   {"line": 2, "at": 1.4, "mouse": ["wheel", *P(880, 450), 3]},
   {"line": 2, "at": 2.9, "mouse": ["drag", *P(820, 520), *P(880, 560)]},
   beat(2, 1.2, "frame", "Frame it"),
   hl(3, 0.3, "zoombar", "Zoom bar", "and map", 3.6, "left"),
   {"line": 4, "at": 0.3, "key": [53]},
   {"line": 4, "at": 0.7, **AWAY},
  ]},
 # ── PART 2 ── 「Port Alva tour」(도시 항공 사진 + 끼운 키노트 영상)
 "s3": {"card": CARD(1.2, 4.2), "setup": [{"mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "select", "n": 1}]}, {"sleep": 0.5},
                                          {"mouse": SHOW}, {"sleep": 1.2}, AWAY],
  "events": [
   {"line": 2, "at": 3.9, "mouse": ["rclick", *P(270, 414)]},
   {"line": 2, "at": 5.2, "mouse": ["move", *P(330, 564)]},
   hl(2, 5.7, "fmenu", "Framing", "", 1.6, "left", nosync=True),
   {"line": 2, "at": 6.3, "mouse": ["move", *P(440, 564)]},
   {"line": 2, "at": 7.0, "mouse": C(505, 564)},
   beat(2, 3.9, [446, 809, 1018, 991], "Add it"),
   {"line": 3, "at": 0.2, **AWAY},
   hl(3, 0.5, "dots", "Same photo", "one group", 3.8),
   {"line": 4, "at": -0.5, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "select", "n": 2}]},
   {"line": 4, "at": -0.2, "mouse": EDIT},
   {"line": 4, "at": 1.3, "mouse": ["dbl", *P(1000, 700)]},
   {"line": 4, "at": 2.2, "mouse": ["wheel", *P(612, 530), 4]},
   {"line": 4, "at": 3.3, "mouse": ["drag", *P(700, 500), *P(971, 477)]},
   {"line": 5, "at": 0.0, "key": [53]},
   {"line": 5, "at": 0.4, **AWAY},
   {"line": 5, "at": 1.9, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "zoomAdd", "n": 2, "cx": 0.84, "cy": 0.64, "zoom": 3.0}]},
   {"line": 5, "at": 2.6, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "zoomAdd", "n": 3, "cx": 0.501, "cy": 0.24, "zoom": 2.4, "shape": "circle", "circleSize": 90}]},
   {"line": 5, "at": 3.3, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "zoomAdd", "n": 4, "cx": 0.618, "cy": 0.55, "zoom": 2.6}]},
   hl(5, 4.2, "list345", "Added by your AI app", "", 2.6, "right"),
  ]},
 # 관객 화면만 — 지명 글상자 넣기 · 영상 장 옮기기(names.py)는 녹화 전에
 "s4": {"card": CARD(2.4, 0.0), "stage": True, "tail": 9.5,
  # 4판: 다시 녹화할 때 멈춤을 만든다(s3 뒤 상태 — 광장 · 등대 · 공원(원) · 박물관 + 지명 · 영상은 5번)
  "setup": [{"mcp": [{"op": "clear", "layer": "all"}, {"op": "usePt", "name": "Port Alva tour"},
                     {"op": "zoomAdd", "n": 1, "cx": 0.238, "cy": 0.54, "zoom": 2.2, "moveSec": 0.7},     # 5판: 이동 0.7 s(「느리다」)
                     {"op": "zoomAdd", "n": 2, "cx": 0.84, "cy": 0.64, "zoom": 3.0, "moveSec": 0.7},
                     {"op": "zoomAdd", "n": 3, "cx": 0.501, "cy": 0.24, "zoom": 2.4, "shape": "circle", "circleSize": 90, "moveSec": 0.7},
                     {"op": "zoomAdd", "n": 4, "cx": 0.618, "cy": 0.55, "zoom": 2.6, "moveSec": 0.7}]},
            {"sh": "python3 names.py"}, {"mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "setFrame", "slides": 1, "moveSec": 0.7}]},
            {"mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "output", "on": True}, {"op": "present", "n": 1}]}, {"sleep": 2.5}],
  "events": [
   {"line": 1, "at": 1.5, "mcp": [{"op": "next"}]},
   beat(2, 0.0, STAGE, "Glide"),
   {"line": 3, "at": 0.0, "mcp": [{"op": "next"}]},
   beat(3, 0.4, STAGE, "Pull back, move in"),
   # 사용자 12-01 「역동적으로 팍팍 여기저기」 · 12-05 「글씨가 나오기도 전에 바꾼다 · 끝이 급하다」 —
   # 공원 → 박물관 → 광장 → 도시 전체를 2.2 s 간격(이동 0.7 s · 이름이 뜬 뒤 ≈ 1 s 보임), 도시 전체에서 ≈ 1.6 s 머문 뒤 장이 바뀐다(줄 쉼 3.0)
   *[{"line": 4, "at": t, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "present", "n": n}]} for t, n in
     ((0.3, 4), (2.5, 6), (4.7, 2), (6.9, 1))],
   beat(4, 0.2, STAGE, "Keep going"),
   # 꼬리(본편 밖, 숏츠용): 같은 간격으로 이곳저곳
   *[{"line": 4, "at": t, "mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "present", "n": n}]} for t, n in
     ((9.6, 3), (11.8, 4), (14.0, 6), (16.2, 2))],
   beat(4, 9.4, STAGE, "Anywhere"),
  ]},
 "s5": {"card": CARD(2.4, 0.0), "stage2": True, "setup": [{"mcp": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "output", "on": True}, {"op": "present", "n": 3}]}, {"sleep": 1.5},
                                           {"mouse": SHOW}, {"sleep": 1.2}, AWAY],
  "events": [
   {"line": 1, "at": 1.8, "mouse": C(270, 414)},
   {"line": 2, "at": 0.6, "mouse": C(1145, 414)},     # 5판: 건너뛰기 둘(박물관 · 공원)
   {"line": 2, "at": 2.9, "mouse": C(795, 414)},
   {"line": 3, "at": 2.0, "mouse": C(970, 414)},
   {"line": 3, "at": 2.6, **AWAY},
  ]},
 "s6": {"card": CARD(2.4, 0.0), "setup": [{"mcp": [{"op": "clear", "layer": "all"}, {"op": "usePt", "name": "Port Alva tour"}, {"op": "select", "n": 3}]}, {"sleep": 0.5},
                                          {"mouse": EDIT}, {"sleep": 1.2}, {"mouse": C(80, 308)}, {"sleep": 0.8}, AWAY],     # 편집기는 마지막에 고친 장을 연다 — 목록에서 3번(등대)을 누른다
  "events": [
   hl(1, 2.2, "movesec", "Move time", "", 2.4, "above"),
   {"line": 2, "at": 0.0, "mouse": ["dbl", *P(495, 846)]},
   {"line": 2, "at": 1.0, "key": [0, True]},
   {"line": 2, "at": 1.2, "type": "1.6", "gap": 0.12},
   {"line": 2, "at": 1.8, "key": [36]},
   {"line": 2, "at": 2.3, "mouse": C(541, 846)},
   {"line": 2, "at": 3.2, "mouse": ["move", *P(630, 803)]},
   {"line": 2, "at": 3.7, "mouse": ["move", *P(617, 829)]},
   {"line": 2, "at": 4.2, "mouse": ["move", *P(636, 856)]},
   {"line": 2, "at": 4.7, "mouse": ["move", *P(638, 883)]},
   {"line": 2, "at": 5.4, "mouse": C(617, 829)},
   {"line": 3, "at": 0.2, "mouse": ["move", *P(566, 846)]},
   hl(3, 0.7, "link", "Link", "", 2.6, "above"),
   {"line": 4, "at": 1.3, "mouse": C(418, 846)},
   {"line": 4, "at": 2.6, "mouse": C(1426, 484)},
   # 6판: 클릭이 녹화에서 ~1 s 늦게 먹어 원으로 바뀌는 건 ~4.0 — 강조를 그 뒤로(전엔 사각 버튼 위에 먼저 떴다)
   hl(4, 4.15, "shape", "Circle", "", 1.3, "below"),
   {"line": 4, "at": 4.0, "mouse": ["dbl", *P(1435, 465)]},     # 원으로 바꾸면 모양 줄이 y 465 로 올라간다
   hl(4, 4.7, "csize", "Circle size", "", 2.0, "below"),
   {"line": 4, "at": 4.9, "key": [0, True]},
   {"line": 4, "at": 5.1, "type": "70", "gap": 0.12},
   {"line": 4, "at": 5.6, "key": [36]},
   beat(4, 5.8, "frame", "Spotlight"),
   {"line": 4, "at": 6.4, "mouse": C(1554, 86)},
   {"line": 4, "at": 6.9, **AWAY},
  ]},
}
SL = {"_note": "20편 3판 What's New 0.9.15 — PART 1 크롭 창 · 캔버스 틀 맞추기 / PART 2 프레이밍(가상의 항구 도시 Port Alva). Rec 4K 녹화, s4 는 Stage Monitor, s5 는 둘 다.",
      "title_sec": 6.0, "lead": 0.45, "gap": 0.42, "pre": 1.0, "rec_t0": 1.0, "segments": S}
json.dump(SL, open(H / "shotlist2.json", "w"), indent=1, ensure_ascii=False)
json.dump(R, open(H / "regions.json", "w"), indent=1)
print("ok")
