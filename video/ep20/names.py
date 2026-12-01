#!/usr/bin/env python3
"""20편 3판 s4 준비 — Port Alva tour 의 멈출 곳마다 지명 글상자(이동이 끝난 뒤 나타난다)를 얹고, 키노트 영상 장을 공원과 박물관 사이(5번)로.
장 차례(s3 뒤): 1 도시 · 2 광장 · 3 등대 · 4 공원(원) · 5 박물관 · 6 영상 → 영상을 5번으로. 다시 돌려도 두 번 옮기거나 겹쳐 넣지 않는다."""
import json, os, re, sys, pathlib
V = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(V))
os.environ.setdefault("LC_BUILD", os.path.expanduser("~/projects/LayerCue-film-0915/build")); os.environ.setdefault("LC_SANDBOX", "sandbox-ep20")
import lc
PT = "Port Alva tour"
def txt(r): return "".join(c.get("text", "") for c in r["result"]["content"])
lc.call("run_commands", {"commands": [{"op": "usePt", "name": PT}]})
g = txt(lc.call("get_slides", {})); kinds = [s["kind"] for s in json.loads(g[g.index("{"):])["slides"]]
if len(kinds) >= 6 and kinds[5] == "video" and kinds[4] != "video":
    lc.call("run_commands", {"commands": [{"op": "usePt", "name": PT}, {"op": "moveSlide", "from": 6, "to": 5}]})
NAMES = {2: ("Old Town Square", "Fountain of the Four Winds"), 3: ("The Lighthouse", "Built 1871"),
         4: ("Lakeside Park", "Open-air concert 19:00"), 6: ("Maritime Museum", "Open until 21:00")}
for n, (a, b) in NAMES.items():
    h = txt(lc.call("get_slides_html", {"slides": [n]}))
    if a in h: continue
    sid = re.search(r'data-id="([0-9a-f]+)"', h).group(1)
    box = (f'<div style="left:110px;top:860px;width:1100px;height:auto;color:#fff;font-family:\'Archivo\';text-shadow:0 4px 24px rgba(0,0,0,.6)">'
           f'<span style="font-size:96px;font-weight:800;letter-spacing:-.03em">{a}</span><br>'
           f'<span style="font-size:40px;font-weight:600;letter-spacing:.12em;color:#FFC94D">{b.upper()}</span></div>')
    r = lc.call("set_slides_html", {"presentation": PT, "mode": "update", "html": f'<section data-id="{sid}" data-kind="image" data-title="port-alva">{box}</section>'})
    print(n, txt(r)[:80].replace("\n", " "))
print(kinds)
