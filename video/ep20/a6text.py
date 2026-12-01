#!/usr/bin/env python3
"""20편 s6 준비 — Hall map 4번(호숫가 공원 프레이밍 장)에 이름표 글상자를 얹는다(이동이 끝난 뒤 나타나는 글). data-id 는 녹화마다 달라 그때 읽는다."""
import json, os, re, subprocess, sys, pathlib
V = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(V))
os.environ.setdefault("LC_BUILD", os.path.expanduser("~/projects/LayerCue-film-0915/build")); os.environ.setdefault("LC_SANDBOX", "sandbox-ep20")
import lc
lc.call("run_commands", {"commands": [{"op": "usePt", "name": "Port Alva tour"}]})
h = lc.call("get_slides_html", {"slides": [4]}); h = h if isinstance(h, str) else json.dumps(h)
sid = re.search(r'data-id=\\?"([0-9a-f]+)\\?"', h).group(1)
box = ("<div style=\"left:360px;top:900px;width:1200px;height:auto;padding:18px 40px;border-radius:44px;background:rgba(20,18,30,.78);"
       "color:#fff;font-size:52px;font-weight:800;text-align:center;font-family:'Archivo'\">Lakeside Park <span style=\"color:#FFC94D\">· Open-air concert 19:00</span></div>")
r = lc.call("set_slides_html", {"presentation": "Port Alva tour", "mode": "update",
            "html": f'<section data-id="{sid}" data-kind="image" data-title="port-alva">{box}</section>'})
print(str(r)[:200])

# 끼운 장: 영상(키노트 인트로)을 공원과 박물관 사이로 — 이미 거기 있으면 그대로(다시 녹화해도 두 번 옮기지 않게)
g = lc.call("get_slides", {}); txt = "".join(c.get("text", "") for c in g["result"]["content"])
kinds = [s["kind"] for s in json.loads(txt[txt.index("{"):])["slides"]]
if len(kinds) >= 6 and kinds[5] == "video" and kinds[4] != "video":
    lc.call("run_commands", {"commands": [{"op": "usePt", "name": "Port Alva tour"}, {"op": "moveSlide", "from": 6, "to": 5}]}); print("moved video to 5")
print(kinds)
