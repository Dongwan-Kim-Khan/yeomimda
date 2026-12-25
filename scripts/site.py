"""밈 카드 고르기 사이트 (내 컴퓨터에서만 띄우는 로컬 서버).

  site.py build [--public]   카드 → site/cards.js  (--public: 공개 사이트(Cloudflare Pages)용 — 우리 장면 그림·로컬 경로·쓴 기록 없이, 레포의 site/ 로.
                             먼저 받는 작은 묶음 find.js·find_en.js·card/<id>.json(find_pack.py)과 밈마다의 페이지(pages.py)도 같이)
  site.py serve [--port 8792]   만들고 http://127.0.0.1:8792/site/ 로 띄움 (유튜브 미리보기는 http에서만 재생됨)
  POST /api/sem {"lines": [...]}  줄마다 뜻이 가까운 카드 80장 {id: z} (embed.py 모델이 있을 때만, '대본 줄마다' 탭이 씀)

카드 파일만 읽는다. 영상·짤 파일은 사이트에 넣지 않고 유튜브·GIPHY 링크로 보여 준다(저작권).
공개 사이트(정적, API 없음)에서는 /api/sem 이 없어서 사이트가 낱말 + 은어 사전 검색으로 조용히 넘어간다.
"""
import argparse, datetime, functools, http.server, json, pathlib, posixpath, re, sys, threading, urllib.parse, webbrowser
import yaml
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import find_pack
import pages
import prefs
import uses

import paths                                  # 경로는 paths.py 한 곳에서 (MEME_CARDS_HOME 지원)

ROOT = paths.ROOT
HOME = paths.HOME
CARDS = ROOT / "cards"
SITE = paths.SITE_OUT                          # 만든 cards.js 위치 (index.html 은 ROOT/site, HOME == ROOT 이면 같은 폴더)
THUMBS = paths.CACHE / "_thumbs"
_build_lock = threading.Lock()


def img_size(path):
    """로컬 그림 크기(w, h). 다른 프로세스가 쓰는 중이거나 깨졌으면 (None, None)."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            return int(im.width), int(im.height)
    except Exception:
        return None, None


def recent_info(c, days=45):
    """45일 안 our_uses 중 가장 최근 기록 {date, mmdd, reel, days}."""
    today = datetime.date.today()
    hits = []
    for u in c.get("our_uses") or []:
        try:
            d = datetime.date.fromisoformat(str(u.get("date"))[:10])
        except ValueError:
            continue
        delta = (today - d).days
        if delta <= days:
            hits.append((d, u.get("reel") or "", delta))
    if not hits:
        return None
    hits.sort(key=lambda x: x[0], reverse=True)
    d, reel, delta = hits[0]
    return {"date": d.isoformat(), "mmdd": d.strftime("%m/%d"), "reel": reel, "days": delta}


def secs(t):
    if t in (None, ""):
        return None
    s = 0.0
    for part in str(t).split(":"):
        try:
            s = s * 60 + float(part)
        except ValueError:
            return None
    return s


def yt_id(url):
    m = re.search(r"(?:youtu\.be/|v=|shorts/|embed/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def media(c):
    """카드 → 미리보기 목록: 유튜브(시각 있으면 그 구간)·GIPHY·기타 링크."""
    out = []
    for u in c["fetch"].get("urls") or []:
        url = u.get("url") or ""
        item = {"url": url, "start": secs(u.get("start")), "end": secs(u.get("end")), "note": u.get("note")}
        if yt_id(url):
            item["yt"] = yt_id(url)
        elif "giphy.com/media/" in url:
            item["giphy"] = url
        out.append(item)
    for x in (c.get("examples") or []) + (c.get("videos") or []):
        if isinstance(x, dict) and x.get("url") and not any(m["url"] == x["url"] for m in out):
            out.append({"url": x["url"], "yt": yt_id(x["url"]), "note": " · ".join(filter(None, [x.get("where"), x.get("note")])), "example": True})
    return out


def thumb(c, med):
    """대표 그림 순서: _thumbs/<id>.jpg(scene) → template.file(template) → _thumbs/<id>_cover.jpg(cover) → GIPHY 정지(giphy) → 유튜브 표지(cover)."""
    cid = c["id"]
    p = THUMBS / f"{cid}.jpg"
    if p.exists() and p.stat().st_size > 0:
        w, h = img_size(p)
        return f"../cache/_thumbs/{cid}.jpg", "scene", w, h
    t = c.get("template") if isinstance(c.get("template"), dict) else None
    tf = t.get("file") if t else None
    if tf:
        tp = paths.resolve_rel(tf)
        if tp is not None and tp.stat().st_size > 0:
            w, h = img_size(tp)
            if not w and isinstance(t.get("size"), (list, tuple)) and len(t["size"]) == 2:
                w, h = int(t["size"][0]), int(t["size"][1])
            return "../" + str(tf).replace("\\", "/"), "template", w, h
    cp = THUMBS / f"{cid}_cover.jpg"
    if cp.exists() and cp.stat().st_size > 0:
        w, h = img_size(cp)
        return f"../cache/_thumbs/{cid}_cover.jpg", "cover", w, h
    for m in med:
        if m.get("giphy"):
            return re.sub(r"/giphy\.mp4$", "/giphy_s.gif", m["giphy"]), "giphy", 16, 9
    for m in med:
        if m.get("yt") and not m.get("example"):
            return f"https://i.ytimg.com/vi/{m['yt']}/mqdefault.jpg", "cover", 16, 9
    for m in med:
        if m.get("yt"):
            return f"https://i.ytimg.com/vi/{m['yt']}/mqdefault.jpg", "cover", 16, 9
    return None, None, None, None


TEMPLATE_HOSTS = ("i.imgflip.com", "i.kym-cdn.com", "upload.wikimedia.org")   # 공개 짤 틀 사이트(누구나 받아 쓰는 틀·자유 라이선스) — 공개 사이트에서 이 주소만 그대로 보여 준다
MAKER_HOSTS = ("i.imgflip.com", "upload.wikimedia.org")   # 브라우저 짤 만들기: 그림에 Access-Control-Allow-Origin: * 이 붙는 곳만 (KYM은 없음, 12/21 확인)


# 그 밖에 짤이 원래 올라가 있는 곳(나무위키 그림·이모티콘·블로그·SNS). 우리가 올리지 않고 그 주소를 그대로 띄운다 — 출처를 붙이고,
# 그 사이트가 다른 곳에서 띄우는 걸 막은 그림(template.hotlink: false)은 빼고. 기사 사진(언론사 저작권)은 넣지 않는다 (12/21 추천안으로 진행 — 사용자에게 알림, 싫다면 이 목록을 비우면 됨).
LINKED_HOSTS = ("i.namu.wiki", "item.kakaocdn.net", "blog.kakaocdn.net", "lh3.googleusercontent.com", "yt3.googleusercontent.com",
                "pbs.twimg.com", "i.pinimg.com", "storage.ghost.io", "crystalpng.com", "janzz.technology", "ohfun.net")


def template_public_url(c):
    """짤 카드의 공개 그림 주소: 틀 사이트(imgflip·KYM·커먼스) 또는 짤이 원래 있는 곳(LINKED_HOSTS), 아니면 None. 우리 컴퓨터 파일·기사 사진은 쓰지 않는다."""
    t = c.get("template")
    u = (t or {}).get("url") if isinstance(t, dict) else None
    if not u:
        return None
    host = urllib.parse.urlparse(u).netloc
    if host in TEMPLATE_HOSTS or (host in LINKED_HOSTS and t.get("hotlink") is not False):
        return u
    return None


def thumb_public(med):
    """공개 사이트 대표 그림: 우리 프레임·로컬 파일 없이 — 유튜브 표지(시각 있는 링크 먼저) → GIPHY 정지 → (없으면 None = 파스텔 글자 카드).
    hqdefault 는 위아래 검은 띠가 있는 4:3 이라 사이트에서 16:9 로 가운데를 잘라 쓴다(object-fit: cover)."""
    yts = [m for m in med if m.get("yt") and not m.get("example")]
    yts.sort(key=lambda m: m.get("start") is None)          # 시각이 적힌 링크가 앞으로 (sort 는 안정 정렬)
    if yts:
        return f"https://i.ytimg.com/vi/{yts[0]['yt']}/hqdefault.jpg", "cover", 16, 9
    for m in med:
        if m.get("giphy"):
            return re.sub(r"/giphy\.mp4$", "/giphy_s.gif", m["giphy"]), "giphy", 16, 9
    for m in med:
        if m.get("yt"):
            return f"https://i.ytimg.com/vi/{m['yt']}/hqdefault.jpg", "cover", 16, 9
    return None, None, None, None


def private_person(c):
    """실존 일반인(특히 아이) 사진 짤인가 — 카드 risk.note 가 '실존 일반인'으로 시작하고 level high.
    공개 사이트에선 이런 카드에 사진·영상 미리보기를 싣지 않고 글자 카드 + 원본 링크만 보여 준다."""
    r = c.get("risk") or {}
    return r.get("level") == "high" and str(r.get("note") or "").startswith("실존 일반인")


def template_info(c, public=False):
    t = c.get("template")
    if not isinstance(t, dict):
        return None
    boxes = [b for b in (t.get("boxes") or []) if isinstance(b, dict)]
    f = None if public else (str(t["file"]).replace("\\", "/") if t.get("file") else None)
    # 브라우저 짤 만들기(사이트)용 그림 주소: 공개 = 누구나 쓰는 틀 사이트 주소(imgflip만 — 다른 사이트에서 그림을 그려 저장해도 되게 CORS를 열어 둠),
    # 로컬 = 우리 컴퓨터의 빈 틀 파일 (12/21)
    if public:
        u = template_public_url(c)
        maker_src = u if u and urllib.parse.urlparse(u).netloc in MAKER_HOSTS else None
    else:
        maker_src = ("../" + f) if f else None
    if t.get("animated") or (maker_src or "").lower().split("?")[0].endswith((".gif", ".mp4", ".webm")):
        maker_src = None
    return {
        "file": f,
        "boxes": [b.get("name") or "" for b in boxes],
        "blank": bool(t.get("blank")),
        "caption": t.get("caption"),
        "animated": bool(t.get("animated")),
        "page": t.get("page"),
        "host": urllib.parse.urlparse(t.get("url") or "").netloc or None,
        "maker": {"src": maker_src, "boxes": [{k: b.get(k) for k in ("name", "x", "y", "w", "h", "style", "align", "valign")} for b in boxes]}
        if maker_src else None,
    }


def word_dict():
    """말 사전(search_words.json) → site/search.js 가 읽는 줄: [대표말, 같은 말, 종류, 가까운 말, 영어, 작품 묶음인가]"""
    p = ROOT / "search_words.json"
    if not p.exists():
        return []
    tidy = lambda s: ",".join(x.strip() for x in str(s or "").split(",") if x.strip())
    return [[g["head"], *(tidy(g.get(k)) for k in ("same", "kind", "near", "en")), 1 if g.get("work") else 0]
            for g in json.loads(p.read_text(encoding="utf-8"))["groups"]]


def rows(public=False):
    """카드 → cards.js 한 줄씩(사전 목록)과 {id: 고친 날}."""
    regulars = set() if public else set(prefs.load()["regulars"])
    out, updated = [], {}
    for p in sorted(CARDS.glob("*.yaml")):
        c = yaml.load(p.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
        if public:
            c.pop("our_uses", None)
        else:
            c = uses.merge(c)
        updated[c["id"]] = c.get("updated")
        med = media(c)
        o = c["origin"]
        no_photo = public and private_person(c)
        if no_photo:
            # 사진·영상 미리보기 없이 링크만: 유튜브·GIPHY 표시를 지워 사이트가 새 창 링크로만 보여 주게
            med = [{k: v for k, v in m.items() if k not in ("yt", "giphy")} for m in med]
            t_url, t_kind, tw, th = None, None, None, None
        elif public:
            tu = template_public_url(c) if c["kind"] == "image" else None
            t_url, t_kind, tw, th = (tu, "template", None, None) if tu else thumb_public(med)
        else:
            t_url, t_kind, tw, th = thumb(c, med)
        out.append({
            "id": c["id"], "ko": c["name"].get("ko"), "en": c["name"].get("en"), "aliases": c.get("aliases") or [],
            "kind": c["kind"], "status": c["era"]["status"], "ages": c["era"].get("ages") or [], "since": c["era"].get("popular_since"),
            "region": o.get("region") or "kr",
            "verified": o.get("verified"), "doubt": o.get("doubt"), "source": o.get("source"), "year": o.get("year"),
            "who": o.get("who"), "line": o.get("line"), "look": o.get("look"), "src": o.get("src"), "src2": o.get("src2"),
            "meaning": c.get("meaning"), **({"explain": c["explain"]} if c.get("explain") else {}), "emotion": c.get("emotion") or [], "use_when": c.get("use_when") or [], "meaning_en": c.get("meaning_en"), "use_when_en": c.get("use_when_en") or [],
            "avoid": c.get("avoid") or [], "avoid_en": c.get("avoid_en") or [], "keep": (c.get("swap") or {}).get("keep") or [], "change": (c.get("swap") or {}).get("change") or [],
            "edit": c.get("edit") or {}, "tts": c.get("tts") or {}, "risk": c.get("risk") or {},
            "our_uses": c.get("our_uses") or [], "recent": None if public else recent_info(c), **({"regular": True} if not public and c["id"] in regulars else {}),
            **({"page": 1} if public and pages.has_page(c) else {}),      # 밈 한 장 페이지(/meme/<id>)가 있나 — 팝업의 '링크 보내기'가 이 주소를 쓴다
            "template": template_info(c, public),
            "media": med, "no_photo": no_photo, "thumb": t_url, "thumb_kind": t_kind, "tw": tw, "th": th,
            "variants": c.get("variants") or [], "labels": c.get("labels") or {},
            "timed": any(m.get("start") is not None for m in med),
        })
    return out, updated


def first_js(out, public):
    """첫 화면에 먼저 보일 카드(site/index.html 의 STARTER) → first.js. 나머지는 뒤에서 받는다(공개 사이트는 find.js, 내 컴퓨터에서는 전부 든 cards.js).
    n = 필터 없이 보이는 장수, all = 전체 장수 — 다 받기 전에도 화면에 같은 숫자를 적으려고."""
    html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    ids = set(re.findall(r'"([\w-]+)"', re.search(r"const STARTER = \{(.*?)\n\};", html, re.S)[1]))
    first = {"local": not public, "uses": any(x["recent"] or x["our_uses"] for x in out), "all": len(out),
             "n": sum(x["status"] != "stale" and not (x["risk"].get("tags") or []) for x in out), "cards": [x for x in out if x["id"] in ids]}
    return "window.MEME_FIRST = " + json.dumps(first, ensure_ascii=False, separators=(",", ":")) + ";\n"


def build(public=False):
    """public=True: 공개 사이트용 — cache/_thumbs·template.file(우리 컴퓨터 파일)·쓴 기록(our_uses)을 안 넣고, 레포의 site/ 에 쓴다.
    밈마다 페이지·모음·사이트맵(pages.py)과 먼저 받는 작은 묶음(find_pack.py)도 이때 같이 만든다."""
    if public and paths.PROJECT is not None and SITE == ROOT / "site":
        # 원작자 프로젝트 안에선 ROOT/site/cards.js 가 로컬 사이트 파일이라 덮어쓰면 우리 장면 그림이 사라진다(12/20 한 번 겪음)
        sys.exit("공개 빌드(--public)는 export_public.py로 만든 공개 폴더에서 돌린다 (여기서 돌리면 로컬 cards.js를 덮어씀)")
    site_out = ROOT / "site" if public else SITE
    with _build_lock:
        out, updated = rows(public)
        site_out.mkdir(parents=True, exist_ok=True)
        syn = ROOT / "synonyms.json"
        words = {"stop": (json.loads(syn.read_text(encoding="utf-8")) if syn.exists() else {}).get("stop", []), "dict": word_dict()}
        js = ("window.MEME_CARDS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n"
              + "window.MEME_WORDS = " + json.dumps(words, ensure_ascii=False, separators=(",", ":")) + ";\n")
        for name, txt in (("first.js", first_js(out, public)), ("cards.js", js)):
            tmp = site_out / f"{name}.tmp"
            tmp.write_text(txt, encoding="utf-8")
            tmp.replace(site_out / name)
        kinds = {}
        for x in out:
            k = x["thumb_kind"] or "none"
            kinds[k] = kinds.get(k, 0) + 1
        print(f"{'(공개) ' if public else ''}site/cards.js — 카드 {len(out)}장, 시각 있음 {sum(c['timed'] for c in out)} · 그림 {kinds}")
        if public:
            pages.build(out, updated, site_out)
            find_pack.build(out, words, site_out)


_lock = threading.Lock()
_cards = [None, []]          # [가장 늦게 고친 시각, 카드 목록]


def sem_top(lines, k=80, rerank=False, rr_k=25):
    """대본 줄마다 뜻 점수 상위 k장 {id: z}. 모델이 없으면 None.
    rerank면 상위 rr_k장을 재순위 모델로 다시 매겨 10 + z(재순위)로 돌려준다('대본 줄마다' 탭, 줄당 약 5초 — 12/20 채점에서 1등 적중 8→14/30)."""
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    import embed
    if not embed.available():
        return None
    with _lock:                # 모델 한 번만 올리고, 카드 바뀌면 다시 읽음
        newest = max([p.stat().st_mtime for p in CARDS.glob("*.yaml")] + [uses.mtime()], default=0)
        if _cards[0] != newest:
            _cards[:] = [newest, [uses.merge(yaml.load(p.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))) for p in sorted(CARDS.glob("*.yaml"))]]
        cards = _cards[1]
        Z = embed.zscores(cards, lines)
        out = []
        for line, z in zip(lines, Z):
            top = z.argsort()[::-1][:k]
            d = {cards[i]["id"]: round(float(z[i]), 3) for i in top}
            if rerank and embed.rr_available():
                cand = [cards[i] for i in top[:rr_k]]
                fs, _lg = embed.final_scores(line, cand, [z[i] for i in top[:rr_k]])
                if fs is not None:
                    for c, v in zip(cand, fs):
                        d[c["id"]] = round(10 + float(v), 3)
            out.append(d)
    return out


class Handler(http.server.SimpleHTTPRequestHandler):
    """cards.js를 달라고 할 때 카드가 바뀌었으면 다시 만든다(에이전트가 카드를 고쳐도 새로고침만 하면 됨).
    HOME이 ROOT와 다르면(플러그인으로 설치·MEME_CARDS_HOME) 만든 cards.js와 cache/ 는 HOME 쪽에서 내준다."""

    def translate_path(self, path):
        if HOME != ROOT:
            clean = urllib.parse.unquote(path.split("?", 1)[0].split("#", 1)[0])
            if clean in ("/site/cards.js", "/site/first.js"):
                return str(SITE / clean.rsplit("/", 1)[1])
            if clean.startswith("/cache/"):
                rel = posixpath.normpath(clean[len("/cache/"):])
                if rel and not rel.startswith("..") and not posixpath.isabs(rel):
                    return str(paths.CACHE.joinpath(*rel.split("/")))
        return super().translate_path(path)

    def do_GET(self):
        if self.path.split("?")[0].endswith("/site/find.js"):          # 공개판 묶음이 폴더에 남아 있어도 여기서는 늘 지금 카드(cards.js)로 띄운다
            return self.send_error(404)
        if self.path.split("?")[0].endswith(("/site/cards.js", "/site/first.js")):
            js = SITE / "cards.js"
            times = [p.stat().st_mtime for p in CARDS.glob("*.yaml")] + [uses.mtime(), prefs.mtime()]
            times += [f.stat().st_mtime for f in (ROOT / "synonyms.json", ROOT / "search_words.json") if f.exists()]
            if THUMBS.exists():
                times.append(THUMBS.stat().st_mtime)
            newest = max(times, default=0)
            if not js.exists() or not (SITE / "first.js").exists() or js.stat().st_mtime < newest:
                build()
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/sem":
            return self.send_error(404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            lines = [str(x)[:300] for x in body.get("lines", [])][:100]
            top = sem_top(lines, rerank=bool(body.get("rerank"))) if lines else []
            res = {"ok": top is not None, "top": top or [], "why": None if top is not None else "모델 없음 (embed.py get)"}
        except Exception as e:
            res = {"ok": False, "top": [], "why": str(e)}
        data = json.dumps(res, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def end_headers(self):
        if self.path.split("?")[0].endswith((".js", ".html", "/")):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


def serve(port, open_browser=True):
    build()
    handler = functools.partial(Handler, directory=str(ROOT))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    url = f"http://127.0.0.1:{port}/site/"
    print("열기:", url, "(끄기: Ctrl+C)")
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    srv.serve_forever()


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build"); b.add_argument("--public", action="store_true", help="공개 사이트(Cloudflare Pages)용: 우리 장면 그림·로컬 경로·쓴 기록 없이 레포의 site/cards.js 로")
    s = sp.add_parser("serve"); s.add_argument("--port", type=int, default=8792); s.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    build(a.public) if a.cmd == "build" else serve(a.port, not a.no_open)


if __name__ == "__main__":
    main()
