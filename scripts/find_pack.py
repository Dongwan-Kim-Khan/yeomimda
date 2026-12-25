"""공개 사이트가 먼저 받는 작은 묶음 만들기 (12/25).

왜 있나: cards.js 에는 카드 글이 다 들어 있어서, 느린 폰에서는 받는 데 3~9초, 찾을 준비를 하는 데 6초가 걸렸다.
목록을 그리고 밈을 찾는 데는 그 1/3이면 된다. 나머지 글은 카드를 열 때 그 장만 받는다.

  site/find.js          목록에 보이는 칸 + 검색이 읽는 글(미리 다듬어 둔 것) + 말 사전
  site/find_en.js       영어 뜻·쓸 때. 영어 화면이거나 영어로 찾을 때만 받는다
  site/card/<id>.json   카드 한 장의 모든 글 (cards.js 의 한 줄과 같다)

site.py build --public 이 부른다. 푸는 쪽은 site/search.js 의 unpack·textsOf 이므로 모양이나 규칙을 바꾸면 둘을 같이 바꾼다
(scripts/check_find.cjs 가 둘이 같은지 카드마다 견준다. export_public.py 가 내보낼 때 돌린다).
find.js 가 없는 곳(내 컴퓨터에서 띄운 사이트)에서는 사이트가 알아서 cards.js 를 통째로 받는다.
"""
import hashlib, json, re, shutil, unicodedata, urllib.parse

MADE = ("find.js", "find_en.js", "card")                 # site/ 아래에 만드는 것 (레포에는 넣지 않는다)

KIND = {"scene": "s", "image": "i", "sound": "o", "line": "l", "format": "f"}
STATUS = {"now": "n", "steady": "s", "classic": "c", "stale": "x"}
REGION = {"kr": "k", "global": "g"}
LEVEL = {"low": "l", "mid": "m", "high": "h", None: "-"}
B64 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
TIMED, PAGE, NO_PHOTO, ISSUE, MAKER, PLAY = 1, 2, 4, 8, 16, 32
YT_THUMB = re.compile(r"^https://i\.ytimg\.com/vi/([\w-]{11})/hqdefault\.jpg$", re.A)


# ─── 글 다듬기: search.js 의 words · tagText · plainText 와 같은 규칙 ───
class _Letters(dict):
    """글자와 숫자(유니코드 L·N)만 남기고 나머지는 빈칸으로"""
    def __missing__(self, k):
        self[k] = v = k if unicodedata.category(chr(k))[0] in "LN" else " "
        return v


_letters = _Letters()
_SPACE = re.compile("[\t\n\x0b\x0c\r    -     　﻿]")      # 자바스크립트의 \s


def words(s):
    s = unicodedata.normalize("NFC", str(s if s is not None else "")).lower()
    s = s.replace("예요", "에요").replace("됬", "됐").replace("되요", "돼요")
    return [w for w in s.translate(_letters).split(" ") if w]


def plain(s):
    return " ".join(words(s))


def tag(s):
    ws = words(s)
    if _SPACE.search(str(s if s is not None else "")):
        return " ".join(ws) if len(ws) > 1 else (ws[0] if ws else "") + " "
    return "-".join(ws) or "-"


def texts(c):
    """카드 한 장에서 검색이 읽는 글 (search.js textsOf)"""
    L = c.get("labels") or {}
    tags = lambda xs: [tag(x) for x in xs or []]
    lines = lambda xs: [x for x in map(plain, xs) if x]
    return {
        "al": [tag(x) for x in c.get("aliases") or [] if x], "see": tags(L.get("see")), "from": tags(L.get("from")),
        "topic": [tag(y) for x in L.get("topic") or [] for y in str(x).split("·")],
        "emo": tags(c.get("emotion")), "sit": tags(L.get("situations")), "find": tags(L.get("find")),
        "who": lines([*(L.get("people") or []), *(L.get("works") or []), c.get("who")]),
        "use": lines(c.get("use_when") or []),
        "vari": lines(v.get("text") for v in c.get("variants") or [] if v and v.get("use") is not False),
        "look": plain(c.get("look")), "etc": " ".join(x for x in (plain(c.get("line")), plain(c.get("source"))) if x),
    }


# ─── 글자 카드 겉면에 보이는 말: index.html 의 realUse · textMeta · memeText 와 같은 규칙 ───
_len = lambda s: len(s.encode("utf-16-le")) // 2                      # 자바스크립트처럼 센다 (이모지 = 2)
_flat = lambda s: re.sub(r"[\s\"'“”‘’`.,!?…·~\-—–()\[\]]", "", str(s or "")).lower()
_DESC = re.compile(r"(버전|변형|따라하기|붙이기|형식|패러디|파생|하는 영상|밈)\)?\Z|^\(|버전 /|변형\)")


def real_use(c):
    ln = _flat(c.get("line"))
    vs = [v for v in c.get("variants") or [] if v and v.get("text") and v.get("src") and v.get("use") is not False and not (ln and _flat(v["text"]) == ln)]
    vs = [v for v in vs if v.get("best") and not v.get("cut")] + [v for v in vs if not v.get("best") and not v.get("cut")]
    vs = [v for v in vs if not _DESC.search(re.sub(r"[.\s]+\Z", "", str(v["text"]).strip()))]
    if not vs:
        return None
    best = next((v for v in vs if v.get("best") and _len(str(v["text"])) <= 60), None)
    if best:
        return best
    ok = [v for v in vs if 4 <= _len(str(v["text"])) <= 44]
    return min(ok or vs, key=lambda v: abs(_len(str(v["text"])) - 18))


def uses_line(c):
    """원문(line)이 겉면에 쓰이나 — 너무 길거나 설명이면 밈 이름을 쓴다"""
    t = str(c.get("line") or "").strip()
    q = re.match(r"^['\"“‘「『](.+?)['\"”’」』](?:\s|\Z|[.,(])", t, re.S) or re.match(r"^['\"“‘「『](.+)['\"”’」』]\Z", t, re.S)
    t = q[1] if q else t
    return bool(t) and _len(t) <= 48 and not re.search(r"약칭|줄임말|의 줄임|유래|뜻[은이]", t)


def caption(c):
    """[종류, 말, 덧붙임]: 0 실제로 쓰인 예(어디서) · 1 여밈다가 지은 예(상황) · 2 원문. 이름을 쓰면 None"""
    v = real_use(c)
    if v:
        host = re.sub(r"^www\.", "", urllib.parse.urlsplit(str(v["src"])).hostname or "")
        return [0, v["text"], host]
    ex = (c.get("edit") or {}).get("example") or {}
    if ex.get("text"):
        return [1, ex["text"], ex.get("situation") or ""]
    return [2, c["line"]] if uses_line(c) else None


def out_link(c):
    """사이트 안에서 못 트는 원본의 주소 (index.html 의 extLink · linkOf)"""
    med = [m for m in c.get("media") or [] if m.get("url")]
    m = next((m for m in med if m.get("start") is not None), None) or next((m for m in med if not m.get("example")), None) or (med[0] if med else None)
    if not m:
        return None
    u = m["url"]
    if m.get("start") is not None and re.search(r"(youtube\.com|youtu\.be)/", u) and not re.search(r"[?&]t=", u):
        u += ("&" if "?" in u else "?") + f"t={int(m['start'])}s"
    return u


# ─── 묶기 ───
def version(rows):
    """카드 차례의 지문. find_en.js 는 카드 번호로 맞춰 읽으므로, 열어 둔 사이에 사이트가 바뀌어 차례가 달라졌으면 사이트가 그걸 쓰지 않는다"""
    return hashlib.sha1(",".join(c["id"] for c in rows).encode()).hexdigest()[:8]


def pack(rows):
    """cards.js 의 줄들 → find.js 에 넣을 묶음. 칸마다 카드 순서대로 이어 둔다(같은 종류끼리 모여야 잘 눌린다)."""
    flag, thumbs, tags, ext, cap = [], [], {}, {}, {}
    cols = {k: [] for k in ("al", "see", "from", "topic", "emo", "sit", "find", "who", "use", "vari", "look", "etc")}
    for i, c in enumerate(rows):
        risk = c.get("risk") or {}
        play = any(m.get("yt") or m.get("giphy") for m in c["media"])
        flag.append(B64[TIMED * bool(c["timed"]) + PAGE * bool(c.get("page")) + NO_PHOTO * bool(c["no_photo"]) + ISSUE * bool(risk.get("person_issue"))
                        + MAKER * bool((c.get("template") or {}).get("maker")) + PLAY * play])
        t = c.get("thumb") or ""
        m = YT_THUMB.match(t)
        kind = None if not t else "cover" if m else "giphy" if t.startswith("https://media.giphy.com/") else "template"
        size = (16, 9) if kind in ("cover", "giphy") else (None, None)
        if (c["thumb_kind"], c["tw"], c["th"]) != (kind, *size) or " " in t:
            raise SystemExit(f"{c['id']}: 대표 그림 모양이 달라졌어요 ({c['thumb_kind']} {c['tw']}x{c['th']} {t}) — find_pack.py 와 search.js unpack 을 고치세요")
        thumbs.append(m[1] if m else t)
        if risk.get("tags"):
            tags[i] = risk["tags"]
        if not play and out_link(c):
            ext[i] = out_link(c)
        if not t or (c["kind"] == "line" and kind != "template"):       # 글자 카드 (index.html isText)
            x = caption(c)
            if x:
                cap[i] = x
        for k, v in texts(c).items():
            v = v if isinstance(v, str) else ",".join(v)
            cols[k].append(v)
    code = lambda name, table: "".join(table[c[name]] for c in rows)
    return {
        "v": version(rows), "id": ",".join(c["id"] for c in rows), "ko": [c["ko"] for c in rows], "en": [c.get("en") or "" for c in rows], "mean": [c.get("meaning") or "" for c in rows],
        "kind": code("kind", KIND), "status": code("status", STATUS), "region": code("region", REGION),
        "level": "".join(LEVEL[(c.get("risk") or {}).get("level")] for c in rows), "flag": "".join(flag), "thumb": " ".join(thumbs),
        "tags": tags, "ext": ext, "cap": cap, "text": {k: "|".join(v) for k, v in cols.items()},
    }


def pack_en(rows):
    return {"v": version(rows), "mean": [c.get("meaning_en") or "" for c in rows], "use": "|".join(",".join(plain(x) for x in c.get("use_when_en") or []) for c in rows)}


def clean(out):
    for n in MADE:
        p = out / n
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()


def build(rows, words_js, out):
    """rows = 공개판 카드 줄, words_js = 말 사전(cards.js 의 MEME_WORDS), out = site/"""
    clean(out)
    js = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    w = lambda p, s: p.write_text(s, encoding="utf-8", newline="\n")
    w(out / "find.js", f"window.MEME_WORDS = {js(words_js)};\nwindow.MEME_FIND = {js(pack(rows))};\n")
    w(out / "find_en.js", f"window.MEME_FIND_EN = {js(pack_en(rows))};\n")
    (out / "card").mkdir()
    for c in rows:
        w(out / "card" / f"{c['id']}.json", js(c))
    kb = lambda p: f"{p.stat().st_size / 1000:,.0f}KB"
    print(f"(공개) 먼저 받는 묶음 find.js {kb(out / 'find.js')} · find_en.js {kb(out / 'find_en.js')} · 카드 한 장씩 {len(rows)}개")
