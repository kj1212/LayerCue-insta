#!/usr/bin/env python3
"""publish.py 가 언제 끊겨도 같은 게시물을 두 번 올리지 않는지 본다.
가짜 그래프 API 로만 돌고, 인터넷에는 아무것도 보내지 않는다.

  python3 tools/test_publish.py
"""
import contextlib
import io
import itertools
import json
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import publish

ENV = {"IG_ACCESS_TOKEN": "t", "IG_USER_ID": "ig", "FB_PAGE_ID": "fb", "MEDIA_BASE_URL": "https://example.com"}
KINDS = {"REELS": ["reel.mp4"], "IMAGE": ["1.jpg"], "CAROUSEL": ["1.jpg", "2.jpg"]}
OLD = "지난번에 올린 다른 글"
RESET = ConnectionResetError(54, "Connection reset by peer")
BREAKS = ("한 번 연결 안 됨", "계속 연결 안 됨", "처리 전에 답이 끊김", "처리 뒤에 답이 끊김", "처리 뒤에 프로그램이 꺼짐")
PUBLISHING = {("POST", e) for e in ("media_publish", "videos", "photos", "feed")}


class FakeGraph:
    """그래프 API 흉내. at 번째 요청에서 how 방식으로 끊긴다. 새로 올린 글은 목록을 slow 번 읽은 뒤에야 보인다."""

    def __init__(self, how=None, at=0, slow=0):
        self.how, self.at, self.slow, self.count, self.reads = how, at, slow, 0, 0
        self.log = []                               # 요청 순서: (GET/POST, 어디로)
        self.containers = {}
        # 사람들에게 보이는 게시물: id → 글
        self.instagram, self.videos, self.posts = {"m0": OLD}, {"v0": OLD}, {"p0": OLD}

    def urlopen(self, req, timeout=None):
        self.count += 1
        self.log.append((req.get_method(), req.full_url.split("?")[0].rsplit("/", 1)[1]))
        now = self.count == self.at
        if (now and self.how == "한 번 연결 안 됨") or (self.count >= self.at and self.how == "계속 연결 안 됨"):
            raise urllib.error.URLError(RESET)
        if now and self.how == "처리 전에 답이 끊김":
            raise RESET
        answer = self.handle(req)
        if now and self.how == "처리 뒤에 답이 끊김":
            raise RESET
        if now and self.how == "처리 뒤에 프로그램이 꺼짐":
            raise KeyboardInterrupt
        return io.BytesIO(json.dumps(answer).encode())

    def handle(self, req):
        url = urllib.parse.urlparse(req.full_url)
        node, _, edge = url.path.split("/", 2)[2].partition("/")        # /v26.0/<node>/<edge>
        if req.get_method() == "GET":
            lists = {("ig", "media"): (self.instagram, "caption"), ("fb", "videos"): (self.videos, "description"),
                     ("fb", "posts"): (self.posts, "message")}
            if (node, edge) in lists:
                live, field = lists[node, edge]
                self.reads += 1
                return {"data": [{"id": i, field: text} for i, text in reversed(live.items())
                                 if text == OLD or self.reads > self.slow]}
            if node == "fb":
                return {"access_token": "page"}
            if node in self.containers:
                return {"status_code": "FINISHED"}
            return {"permalink": f"https://ig/{node}", "permalink_url": f"/reel/{node}/", "timestamp": "T", "created_time": "T"}
        if edge == "thumbnails":
            return {"success": True}
        form = dict(urllib.parse.parse_qsl(req.data.decode(), keep_blank_values=True))
        new = f"n{self.count}"
        self.reads = 0
        if edge == "media":
            self.containers[new] = form.get("caption", "")
        elif edge == "media_publish":
            self.instagram[new] = self.containers[form["creation_id"]]
        elif edge == "videos":
            self.videos[new] = form["description"]
        elif edge == "feed":
            self.posts[new] = form["message"]
        elif form.get("published") != "false":
            self.posts["post_" + new] = form["message"]
            return {"id": new, "post_id": "post_" + new}
        return {"id": new}


class NeverTwice(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def folder(self, kind):
        d = Path(tempfile.mkdtemp(dir=self.root))
        for name in [*KINDS[kind], "cover.jpg"]:
            (d / name).write_bytes(b"x")
        (d / "post.json").write_text(json.dumps({"media": KINDS[kind], "cover": "cover.jpg"}))
        (d / "caption.txt").write_text("새 기능 🎬\n\n한 번만 올라가야 한다.\n#LayerCue\n", encoding="utf-8")
        return d

    def post(self, graph, d):
        with mock.patch("urllib.request.urlopen", graph.urlopen), mock.patch("time.sleep"), \
                mock.patch.object(publish, "ROOT", self.root), contextlib.redirect_stdout(io.StringIO()):
            publish.post(ENV, d, False)

    def check(self, graph, d, kind):
        record = json.loads((d / "published.json").read_text(encoding="utf-8"))
        for place, key, live in (("instagram", "media_id", graph.instagram),
                                 ("facebook", "post_id", graph.videos if kind == "REELS" else graph.posts)):
            new = [i for i, text in live.items() if text != OLD]
            self.assertEqual(new, [record[place][key]], f"{place}: 하나만 올라가고, 그것이 기록돼야 한다")
            self.assertTrue(record[place]["permalink"] and record[place]["timestamp"], place)
            self.assertEqual(record[place]["kind"], kind)

    def test_break_at_every_request(self):
        for kind in KINDS:
            graph, d = FakeGraph(), self.folder(kind)
            self.post(graph, d)                     # 끊기지 않을 때
            self.check(graph, d, kind)
            for how, at, slow in itertools.product(BREAKS, range(1, graph.count + 1), (0, 3)):
                if slow and how == "처리 뒤에 프로그램이 꺼짐" and graph.log[at - 1] in PUBLISHING:
                    continue                        # 하필 이때 꺼지고 목록에 보이기도 전에 다시 실행하면 알 길이 없다
                with self.subTest(kind=kind, how=how, at=at, slow=slow):
                    broken, d = FakeGraph(how, at, slow), self.folder(kind)
                    try:
                        self.post(broken, d)
                    except (SystemExit, OSError, KeyboardInterrupt):
                        broken.how = None           # 인터넷이 돌아온 뒤 같은 명령을 다시 실행
                        self.post(broken, d)
                    self.check(broken, d, kind)

    def test_finished_post_is_left_alone(self):
        graph, d = FakeGraph(), self.folder("REELS")
        self.post(graph, d)
        with self.assertRaisesRegex(SystemExit, "이미 발행한"):
            self.post(graph, d)
        self.check(graph, d, "REELS")

    def test_empty_caption_matches_nothing(self):
        graph, d = FakeGraph(), self.folder("IMAGE")
        graph.instagram["m1"] = graph.posts["p1"] = ""
        (d / "caption.txt").write_text("")
        self.post(graph, d)
        self.assertEqual([len(graph.instagram), len(graph.posts)], [3, 3])


if __name__ == "__main__":
    unittest.main()
