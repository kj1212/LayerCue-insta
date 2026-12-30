#!/usr/bin/env python3
"""LayerCue 인스타그램 자동 발행 (Instagram API with Facebook Login).

@layercue 는 페이스북 'LayerCue' 페이지에 연결돼 있고, 그 페이지를 관리하는
페이스북 사용자 토큰으로 graph.facebook.com 을 부른다. FB_PAGE_ID 가 있으면
같은 게시물을 페이스북 페이지에도 올린다.

사용법:
  python3 publish.py whoami                 # 토큰 확인, 연결된 인스타 계정 찾아 IG_USER_ID 기록
  python3 publish.py post posts/<폴더>      # 게시물 발행
  python3 publish.py post posts/<폴더> --dry-run   # 보내지 않고 보낼 내용만 출력
  python3 publish.py refresh                # 단기 토큰을 장기 토큰(60일)으로 바꿔 .env 에 다시 씀
  python3 publish.py fb-cover posts/<폴더>  # 이미 올린 페이지 릴스 표지를 post.json 의 cover 로 다시 지정
  python3 publish.py page-cover brand/fb-cover.png [--account castpad.app] [--dry-run]   # 페이스북 페이지 커버 사진 바꾸기(pages_manage_metadata 필요)

게시물 폴더:
  post.json   {"media": ["1.jpg", "2.jpg"], "share_to_feed": true, "cover": "cover.jpg"}
              account 는 올릴 인스타 계정 이름. 없으면 .env 의 계정(@layercue)과 FB_PAGE_ID 페이지.
              다른 제품은 계정을 따로 쓴다 — 예: "account": "castpad.app" 이면 @castpad.app 과
              거기 연결된 페이스북 CastPad 페이지에 올린다. 같은 토큰이 두 페이지를 다 관리해야 한다.
              cover 는 릴스 표지. 인스타는 cover_url 로, 페이지 릴스는 올린 뒤 썸네일로 따로 보낸다. 없으면 thumb_offset(밀리초, 기본 2500)의 장면이 표지가 된다 —
              첫 프레임은 검은 화면이기 쉽다(2026-10-30 첫 릴스가 그랬다).
  caption.txt 캡션(해시태그 포함)
  media 가 http 로 시작하면 그대로, 아니면 MEDIA_BASE_URL + 이 저장소 기준 경로로 씀.
  .jpg 1장 = 사진, 여러 장 = 캐러셀, .mp4 1개 = 릴스.
올라간 순간 published.json 에 곳마다 기록하고, 이미 올린 곳에는 다시 올리지 않는다.
중간에 끊기면 같은 명령을 다시 실행한다. 최근 게시물에 같은 글이 있으면 올리지 않고 기록만 채운다.

표준 라이브러리만 쓴다.
"""
import http.client
import json
import sys
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / ".env"
IMAGE_EXT = {".jpg", ".jpeg"}
VIDEO_EXT = {".mp4", ".mov"}


def load_env():
    env = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def save_env_value(key, value):
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    for i, line in enumerate(lines):
        if line.split("=", 1)[0].strip() == key:
            lines[i] = f"{key}={value}"
            break
    else:
        lines.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


class Api:
    def __init__(self, env, token=None):
        self.token = token or env.get("IG_ACCESS_TOKEN", "")
        if not self.token:
            sys.exit(".env 에 IG_ACCESS_TOKEN 이 없습니다. README 의 설정 순서를 보세요.")
        self.base = f"https://graph.facebook.com/{env.get('IG_API_VERSION', 'v26.0')}"

    def call(self, method, path, params=None):
        url = f"{self.base}/{path}"
        data = None
        if method == "GET" and params:
            url += "?" + urllib.parse.urlencode(params)
        elif params:
            data = urllib.parse.urlencode(params).encode()
        return self.send(urllib.request.Request(url, data=data, method=method), f"{method} {path}")

    def upload(self, path, params, file_field, file_path):
        """파일을 multipart 로 직접 보낸다. 페이스북 동영상 썸네일은 URL 을 받지 않는다."""
        boundary = uuid.uuid4().hex
        body = b""
        for k, v in params.items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; "
                 f"filename=\"{Path(file_path).name}\"\r\nContent-Type: image/jpeg\r\n\r\n").encode()
        body += Path(file_path).read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        req = urllib.request.Request(f"{self.base}/{path}", data=body, method="POST")
        req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
        return self.send(req, f"POST {path}")

    def send(self, req, what):
        """보내고 답을 읽는다. 연결이 끊기면 기다렸다 다시 보내고, 끝내 안 되면 ConnectionError 를 낸다.
        보낸 뒤 답만 못 받은 쓰기 요청은 이미 처리됐을 수 있으므로 다시 보내지 않는다."""
        req.add_header("Authorization", f"Bearer {self.token}")
        for wait in (2, 5, 10, 20, None):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                body = e.read().decode(errors="replace")
                sys.exit(f"API 오류 {e.code} ({what}): {body}")
            except (OSError, http.client.HTTPException) as e:
                # URLError 는 연결하거나 보내는 도중에 끊긴 것이라 서버가 처리하지 않았다
                safe = isinstance(e, urllib.error.URLError) or req.get_method() == "GET"
                if wait is None or not safe:
                    raise ConnectionError(f"{what}: {e}") from e
                print(f"연결이 끊겨 {wait}초 뒤 다시 합니다 ({what})")
                time.sleep(wait)


def whoami(env):
    api = Api(env)
    me = api.call("GET", "me", {"fields": "id,name"})
    print(f"페이스북 사용자: {me.get('name')} ({me.get('id')})")
    pages = api.call("GET", "me/accounts", {
        "fields": "id,name,instagram_business_account{id,username}"}).get("data", [])
    want = env.get("IG_USERNAME", "layercue")
    found = None
    for p in pages:
        ig = p.get("instagram_business_account")
        print(f"  페이지 {p['name']}: 인스타 {('@' + ig['username']) if ig else '연결 안 됨'}")
        if ig and ig.get("username") == want:
            found = ig
            page_id = p["id"]
    if not found:
        sys.exit(f"@{want} 가 연결된 페이지를 찾지 못했습니다. 페이지-인스타 연결과 토큰 권한(pages_show_list)을 확인하세요.")
    for key, value in (("IG_USER_ID", found["id"]), ("FB_PAGE_ID", page_id)):
        if env.get(key) != value:
            save_env_value(key, value)
            print(f"{key}={value} 를 .env 에 적었습니다.")


def refresh(env):
    # 그래프 API 탐색기에서 받은 단기 토큰(1~2시간)을 장기 토큰(60일)으로 바꾼다.
    # 만료 전에 다시 실행하면 새 60일짜리로 바뀐다.
    for k in ("FB_APP_ID", "FB_APP_SECRET"):
        if not env.get(k):
            sys.exit(f".env 에 {k} 가 없습니다. 앱 대시보드 > 앱 설정 > 기본 설정에서 확인하세요.")
    data = urllib.parse.urlencode({
        "grant_type": "fb_exchange_token", "client_id": env["FB_APP_ID"],
        "client_secret": env["FB_APP_SECRET"],
        "fb_exchange_token": env.get("IG_ACCESS_TOKEN", "")}).encode()
    url = f"https://graph.facebook.com/{env.get('IG_API_VERSION', 'v26.0')}/oauth/access_token"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=60) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"토큰 교환 실패 {e.code}: {e.read().decode(errors='replace')}")
    save_env_value("IG_ACCESS_TOKEN", res["access_token"])
    days = int(res.get("expires_in", 0)) // 86400
    print(f"장기 토큰으로 바꿨습니다. 남은 기간 약 {days}일." if days else "장기 토큰으로 바꿨습니다.")


def account_env(env, account):
    """account(인스타 사용자 이름)가 기본 계정과 다르면, 그 계정과 연결된 페이지로 IG_USER_ID·FB_PAGE_ID 를 바꾼 env 를 돌려준다."""
    account = (account or "").lstrip("@")
    if not account or account == env.get("IG_USERNAME", "layercue"):
        return env
    pages = Api(env).call("GET", "me/accounts", {
        "fields": "id,name,instagram_business_account{id,username}"}).get("data", [])
    for p in pages:
        ig = p.get("instagram_business_account")
        if ig and ig.get("username") == account:
            return {**env, "IG_USERNAME": account, "IG_USER_ID": ig["id"], "FB_PAGE_ID": p["id"],
                    "FB_PAGE_NAME": p["name"]}
    sys.exit(f"@{account} 가 연결된 페이스북 페이지를 토큰에서 찾지 못했습니다. 페이지-인스타 연결과 토큰의 페이지 권한을 확인하세요.")


def media_url(env, post_dir, item):
    if item.startswith(("http://", "https://")):
        return item
    local = post_dir / item
    if not local.exists():
        sys.exit(f"파일이 없습니다: {local}")
    base = env.get("MEDIA_BASE_URL", "").rstrip("/")
    if not base:
        sys.exit(".env 에 MEDIA_BASE_URL 이 없습니다. 인스타 서버가 받아갈 공개 주소가 필요합니다.")
    rel = local.resolve().relative_to(ROOT).as_posix()
    return f"{base}/{urllib.parse.quote(rel)}"


def plan_post(env, post_dir):
    meta = json.loads((post_dir / "post.json").read_text(encoding="utf-8"))
    caption = (post_dir / "caption.txt").read_text(encoding="utf-8").strip()
    if len(caption) > 2200:
        sys.exit(f"캡션이 너무 깁니다({len(caption)}자, 최대 2200자).")
    items = meta["media"]
    exts = [Path(urllib.parse.urlparse(i).path).suffix.lower() for i in items]
    for ext in exts:
        if ext not in IMAGE_EXT | VIDEO_EXT:
            sys.exit(f"지원하지 않는 형식 {ext}: 사진은 JPEG, 영상은 MP4/MOV 만 됩니다.")
    urls = [media_url(env, post_dir, i) for i in items]
    if len(items) == 1:
        kind = "REELS" if exts[0] in VIDEO_EXT else "IMAGE"
    elif 2 <= len(items) <= 10:
        kind = "CAROUSEL"
    else:
        sys.exit("캐러셀은 2~10장입니다.")
    cover = media_url(env, post_dir, meta["cover"]) if meta.get("cover") else None
    return {"kind": kind, "caption": caption, "urls": urls, "exts": exts,
            "share_to_feed": meta.get("share_to_feed", True),
            "cover": cover, "cover_file": post_dir / meta["cover"] if meta.get("cover") else None,
            "thumb_offset": int(meta.get("thumb_offset", 2500))}


def wait_ready(api, container_id):
    for _ in range(60):
        st = api.call("GET", container_id, {"fields": "status_code,status"})
        code = st.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            sys.exit(f"미디어 처리 실패: {st}")
        time.sleep(5)
    sys.exit("미디어 처리가 5분 안에 끝나지 않았습니다.")


def post(env, post_dir, dry_run):
    post_dir = Path(post_dir).resolve()
    done_path = post_dir / "published.json"
    done = json.loads(done_path.read_text(encoding="utf-8")) if done_path.exists() else {}
    meta = json.loads((post_dir / "post.json").read_text(encoding="utf-8"))
    env = account_env(env, meta.get("account"))
    targets = ["instagram"] + (["facebook"] if env.get("FB_PAGE_ID") else [])
    # 주소(permalink)까지 적혀야 끝난 것이다. id 만 있으면 올라간 뒤에 끊긴 것이라 나머지만 채운다.
    todo = [t for t in targets if not done.get(t, {}).get("permalink")]
    if not todo:
        sys.exit("이미 발행한 게시물입니다: " + ", ".join(done[t]["permalink"] for t in targets))
    p = plan_post(env, post_dir)
    if dry_run:
        page = env.get("FB_PAGE_NAME") or "LayerCue"
        print(f"[dry-run] 계정: @{env.get('IG_USERNAME', 'layercue')} / 페이스북 {page} 페이지 ({env.get('FB_PAGE_ID')})")
        print(f"[dry-run] 올릴 곳: {', '.join(t + '(이미 올라감, 나머지만)' if t in done else t for t in todo)}")
        print(f"[dry-run] 종류: {p['kind']}")
        for u in p["urls"]:
            print(f"[dry-run] 미디어: {u}")
        if p["kind"] == "REELS":
            print(f"[dry-run] 표지: {p['cover'] or str(p['thumb_offset']) + ' ms 장면'}")
        print(f"[dry-run] 캡션 ({len(p['caption'])}자):\n{p['caption']}")
        return

    # 한쪽이 실패해도 성공한 쪽은 기록해 두고, 다시 실행하면 남은 쪽만 올린다.
    def save(target, record):
        done[target] = record
        done_path.write_text(json.dumps(done, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for target in todo:
        record = (post_instagram if target == "instagram" else post_facebook)(env, p, done.get(target, {}), save)
        print(f"{target} 에 발행했습니다: {record['permalink']}")


def find_posted(api, path, field, caption):
    """최근 게시물 중 글이 같은 것의 id. 올라갔는데 기록하기 전에 끊긴 것을 다시 올리지 않으려고 본다."""
    words = caption.split()
    posts = api.call("GET", path, {"fields": f"id,{field}", "limit": "25"}).get("data", [])
    return next((x["id"] for x in posts if words and (x.get(field) or "").split() == words), None)


def publish_once(api, path, params, find):
    """게시물을 띄우는 요청. 답을 못 받으면 다시 보내지 않고, 올라갔는지 2분까지 찾아본다."""
    try:
        return api.call("POST", path, params)
    except ConnectionError as e:
        print(f"답을 받지 못해 올라갔는지 찾아봅니다 — {e}")
    for _ in range(12):
        time.sleep(10)
        post_id = find()
        if post_id:
            return {"id": post_id}
    sys.exit("올라간 게시물이 보이지 않습니다. 같은 명령을 다시 실행하면 한 번 더 찾아보고, 없으면 올립니다.")


def page_api(env):
    user_api = Api(env)
    page_token = user_api.call("GET", env["FB_PAGE_ID"], {"fields": "access_token"})["access_token"]
    return Api(env, token=page_token)


def set_fb_reel_cover(api, video_id, cover_file):
    """페이지 릴스 썸네일을 cover 로 바꾼다. 영상 처리 중이면 잠깐 거절될 수 있어 몇 번 다시 한다."""
    for _ in range(5):
        try:
            return api.upload(f"{video_id}/thumbnails", {"is_preferred": "true"}, "source", cover_file)
        except (SystemExit, ConnectionError) as e:
            last = e
            time.sleep(15)
    print(f"페이스북 릴스 표지를 바꾸지 못했습니다(게시물은 올라갔습니다): {last}")


def post_facebook(env, p, record, save):
    page_id = env["FB_PAGE_ID"]
    api = page_api(env)
    reel = p["kind"] == "REELS"
    where = (f"{page_id}/videos", "description") if reel else (f"{page_id}/posts", "message")

    def find():
        return find_posted(api, *where, p["caption"])

    post_id = record.get("post_id") or find()
    if post_id:
        print("facebook 에는 이미 올라가 있어 나머지만 채웁니다.")
    elif reel:
        post_id = publish_once(api, f"{page_id}/videos", {
            "file_url": p["urls"][0], "description": p["caption"]}, find)["id"]
    elif p["kind"] == "IMAGE":
        res = publish_once(api, f"{page_id}/photos", {"url": p["urls"][0], "message": p["caption"]}, find)
        post_id = res.get("post_id", res["id"])
    else:
        # 여러 장은 사진을 비공개로 올려 두고 피드 글 하나에 묶는다. 페이스북 피드는 영상 섞기를 안 받아 사진만 쓴다.
        params = {"message": p["caption"]}
        photos = [u for u, e in zip(p["urls"], p["exts"]) if e in IMAGE_EXT]
        for i, url in enumerate(photos):
            ph = api.call("POST", f"{page_id}/photos", {"url": url, "published": "false"})
            params[f"attached_media[{i}]"] = json.dumps({"media_fbid": ph["id"]})
        post_id = publish_once(api, f"{page_id}/feed", params, find)["id"]
    record = {"post_id": post_id, "permalink": None, "timestamp": None, "kind": p["kind"]}
    save("facebook", record)            # 올라간 순간 기록한다 — 아래에서 끊겨도 다시 올리지 않게
    # 페이지 동영상은 표지 URL 을 받지 않는다 — 올린 뒤 썸네일로 따로 보낸다
    if reel and p["cover_file"]:
        set_fb_reel_cover(api, post_id, p["cover_file"])
    info = api.call("GET", post_id, {"fields": "permalink_url,created_time"})
    link = info.get("permalink_url") or ""
    if link.startswith("/"):            # 동영상(릴스)은 「/reel/…」처럼 앞부분 없이 온다
        link = "https://www.facebook.com" + link
    record.update(permalink=link, timestamp=info.get("created_time"))
    save("facebook", record)
    return record


def ig_container(api, uid, p):
    """올릴 내용을 인스타에 맡긴다. 아직 보이지 않으며, media_publish 를 불러야 올라간다."""
    if p["kind"] == "IMAGE":
        c = api.call("POST", f"{uid}/media", {"image_url": p["urls"][0], "caption": p["caption"]})
    elif p["kind"] == "REELS":
        params = {"media_type": "REELS", "video_url": p["urls"][0], "caption": p["caption"],
                  "share_to_feed": str(p["share_to_feed"]).lower()}
        if p["cover"]:
            params["cover_url"] = p["cover"]
        else:
            params["thumb_offset"] = str(p["thumb_offset"])
        c = api.call("POST", f"{uid}/media", params)
    else:
        children = []
        for url, ext in zip(p["urls"], p["exts"]):
            params = {"is_carousel_item": "true"}
            if ext in VIDEO_EXT:
                params.update(media_type="VIDEO", video_url=url)
            else:
                params["image_url"] = url
            child = api.call("POST", f"{uid}/media", params)
            wait_ready(api, child["id"])
            children.append(child["id"])
        c = api.call("POST", f"{uid}/media", {
            "media_type": "CAROUSEL", "children": ",".join(children), "caption": p["caption"]})

    wait_ready(api, c["id"])
    return c["id"]


def post_instagram(env, p, record, save):
    api = Api(env)
    uid = env.get("IG_USER_ID") or sys.exit("IG_USER_ID 가 없습니다. 먼저 whoami 를 실행하세요.")

    def find():
        return find_posted(api, f"{uid}/media", "caption", p["caption"])

    media_id = record.get("media_id") or find()
    if media_id:
        print("instagram 에는 이미 올라가 있어 나머지만 채웁니다.")
    else:
        creation = {"creation_id": ig_container(api, uid, p)}
        media_id = publish_once(api, f"{uid}/media_publish", creation, find)["id"]
    record = {"media_id": media_id, "permalink": None, "timestamp": None, "kind": p["kind"]}
    save("instagram", record)           # 올라간 순간 기록한다 — 아래에서 끊겨도 다시 올리지 않게
    info = api.call("GET", media_id, {"fields": "permalink,timestamp"})
    record.update(permalink=info.get("permalink"), timestamp=info.get("timestamp"))
    save("instagram", record)
    return record


def page_cover(env, image, dry_run, account=None):
    """페이지 커버 사진을 바꾼다. 사진을 비공개로 올린 뒤 그 사진을 커버로 지정한다.
    커버를 바꾸는 쪽(페이지 필드 수정)은 pages_manage_metadata 권한이 있어야 한다."""
    env = account_env(env, account)
    path = Path(image).resolve()
    url = media_url(env, path.parent, path.name)
    print(f"페이지 {env.get('FB_PAGE_NAME') or 'LayerCue'} ({env['FB_PAGE_ID']}) 커버 사진: {url}")
    if dry_run:
        print("[dry-run] 보내지 않았습니다.")
        return
    user_api = Api(env)
    page_id = env["FB_PAGE_ID"]
    page_token = user_api.call("GET", page_id, {"fields": "access_token"})["access_token"]
    api = Api(env, token=page_token)
    photo_id = api.call("POST", f"{page_id}/photos", {"url": url, "published": "false"})["id"]
    # 커버를 바꿨다는 글을 피드에 따로 띄우지 않는다
    api.call("POST", page_id, {"cover": photo_id, "no_feed_story": "true"})
    cover = api.call("GET", page_id, {"fields": "cover"}).get("cover", {})
    print(f"페이지 커버를 바꿨습니다: photo {photo_id} → {cover.get('source', '(주소 없음)')}")


def fb_reel_cover(env, post_dir):
    """이미 올린 페이지 릴스의 표지를 post.json 의 cover 로 다시 지정한다(표지를 새로 만들었을 때)."""
    post_dir = Path(post_dir).resolve()
    meta = json.loads((post_dir / "post.json").read_text(encoding="utf-8"))
    done_path = post_dir / "published.json"
    fb = json.loads(done_path.read_text(encoding="utf-8")).get("facebook") if done_path.exists() else None
    if not fb or fb.get("kind") != "REELS":
        sys.exit("페이스북에 올린 릴스 기록이 없습니다.")
    if not meta.get("cover"):
        sys.exit("post.json 에 cover 가 없습니다.")
    env = account_env(env, meta.get("account"))
    if set_fb_reel_cover(page_api(env), fb["post_id"], post_dir / meta["cover"]):
        print(f"페이스북 릴스 표지를 바꿨습니다: {fb['permalink']}")


def main():
    args = sys.argv[1:]
    env = load_env()
    if args[:1] == ["whoami"]:
        whoami(env)
    elif args[:1] == ["refresh"]:
        refresh(env)
    elif args[:1] == ["post"] and len(args) >= 2:
        post(env, args[1], "--dry-run" in args)
    elif args[:1] == ["fb-cover"] and len(args) >= 2:
        fb_reel_cover(env, args[1])
    elif args[:1] == ["page-cover"] and len(args) >= 2:
        account = args[args.index("--account") + 1] if "--account" in args else None
        page_cover(env, args[1], "--dry-run" in args, account)
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except ConnectionError as e:
        sys.exit(f"인터넷 연결이 끊겨 멈췄습니다 — {e}\n같은 명령을 다시 실행하세요. 이미 올라간 곳에는 다시 올리지 않습니다.")
