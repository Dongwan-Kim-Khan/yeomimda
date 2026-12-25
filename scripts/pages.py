"""검색 엔진과 링크 공유용 페이지 만들기: 밈마다 한 장(/meme/<id>), 모음(/topic/<slug>), 전체 목록(/meme/), sitemap.xml·robots.txt·404.html.

왜 있나: 첫 화면은 스크립트가 카드 1,100여 장을 그려서 구글·네이버가 읽을 글도, 밈마다의 주소도 없었다(12/22 확인: 색인 0건).
여기서 만든 페이지는 스크립트 없이도 글이 다 보이고, 카톡에 보내면 밈 이름과 그림이 뜬다.

  site.py build --public   이 파일을 불러 site/meme · site/topic · sitemap.xml · robots.txt · 404.html 을 새로 만든다 (레포에는 넣지 않음)
  pages.py topics [slug]   모음마다 몇 장 들어가는지, slug를 주면 어떤 카드인지

모음 규칙은 site_topics.json. 주소는 SITE_URL 환경 변수로 바꾼다(다른 곳에 올릴 때).
첫 화면(site/index.html)의 검색 설명·링크 미리보기·맨 아래 바로가기도 여기 있다(fill_home) — 공개판을 내보낼 때 채워 넣는다.
페이지를 만들지 않는 카드(has_page): 위험 태그(정치·실제 사건·성적), 출처를 못 찾은 카드, 실존 일반인이 찍힌 카드, NO_PAGE.
실존 일반인 카드 가운데 TEXT_ONLY 는 사진·이름 없이 글만 있는 페이지로 만든다.
"""
import collections, datetime, html, json, math, os, pathlib, re, shutil, sys, urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paths
import words

ROOT = paths.ROOT
SITE_URL = os.environ.get("SITE_URL", "https://yeomimda.pages.dev").rstrip("/")
# 네이버·빙에 바뀐 주소를 바로 알리는 IndexNow 열쇠. 비밀이 아니다: 같은 글자가 든 파일을 사이트 맨 위에 올려 주인임을 보인다 (알리는 쪽은 publish_public.py)
INDEXNOW_KEY = "147c01ecf4cb9b7c4f516728027909c2"
MADE = ("meme", "topic", "sitemap.xml", "robots.txt", "404.html", f"{INDEXNOW_KEY}.txt")          # 여기서 만드는 것 (site/ 아래)

# 실존 일반인 카드 중 이름·사진 없이 글로 다 설명되는 것 (어른이거나 연출 사진 모델이고, 사람을 놀리는 밈이 아닌 것)
TEXT_ONLY = {"muyaho", "distracted-boyfriend", "hide-the-pain-harold", "clown-applying-makeup", "i-bet-hes-thinking-about-other-women",
             "ureora-jiok-chammado", "inganui-yoksimeun"}
# 실존 인물을 놀리는 쪽으로 읽히거나 확인 안 된 의혹이 걸린 밈: 앱에서는 찾을 수 있지만 검색에 걸리는 페이지는 만들지 않는다
NO_PAGE = {"bakwi-state", "nitmol-cash", "mcmong-jukeul-mankeum"}

STATUS = {"now": "요즘 유행", "steady": "꾸준히 쓰는 밈", "classic": "옛날부터 유명한 밈", "stale": "유행이 지난 밈"}
VERIFIED = {"local": "원본 확인", "checked": "원본 확인", "web": "문서로 확인", "memory": "아직 확인 못 함"}
RISK = {"low": "편하게 써도 돼요", "mid": "출처를 확인하고 쓰세요", "high": "원본 영상과 그림에는 저작권이 있어요. 문구나 틀만 따라 만드는 쪽이 안전해요"}
FONT = "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"

E = lambda s: html.escape(str(s if s is not None else ""), quote=True)


# ─── 어떤 카드가 페이지를 갖나 ───
def private_person(c):
    r = c.get("risk") or {}
    return r.get("level") == "high" and str(r.get("note") or "").startswith("실존 일반인")


def has_page(c):
    """c = 카드(yaml) 또는 cards.js 한 줄. 둘 다 id·risk 이름이 같고 출처만 자리가 다르다."""
    if (c.get("risk") or {}).get("tags") or c["id"] in NO_PAGE:
        return False
    if private_person(c):
        return c["id"] in TEXT_ONLY
    src = c.get("src") if "ko" in c else (c.get("origin") or {}).get("src")
    ver = c.get("verified") if "ko" in c else (c.get("origin") or {}).get("verified")
    return bool(src) or ver not in ("memory", None)


# ─── 글 다듬기 ───
PAIR = {"(": ")", "[": "]", "「": "」", "『": "』", "〈": "〉", "《": "》", "“": "”", "‘": "’"}


def open_at(t):
    """닫히지 않은 괄호·따옴표가 시작된 자리. 다 닫혔으면 -1"""
    stack, quote = [], {}
    for i, ch in enumerate(t):
        a, b = t[i - 1:i] if i else "", t[i + 1:i + 2]
        if ch in PAIR:
            stack.append((ch, i))
        elif stack and ch == PAIR[stack[-1][0]]:
            stack.pop()
        elif ch in "'\"":
            if ch in quote:
                if not (a.isascii() and a.isalpha() and b.isascii() and b.isalpha()):      # It's 의 ' 는 닫는 따옴표가 아니다
                    quote.pop(ch)
            elif not a.isalnum():
                quote[ch] = i
    left = [i for _, i in stack] + list(quote.values())
    return min(left) if left else -1


def cut(s, n):
    """n자 안에서 문장이나 낱말 끝까지만. 길면 괄호 속 덧붙임부터 빼고, 괄호나 따옴표가 열린 채로 끝나지 않게 한다."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(s) <= n:
        return s
    s = re.sub(r"\s*\([^()]*\)", "", s).strip() or s
    if len(s) <= n:
        return s
    t = s[:n]
    ends = [k for k in (t.rfind(". "), t.rfind("다."), t.rfind("요.")) if k >= n * 0.5]
    if ends:
        k = max(ends)
        whole = t[:k + 1] if t[k] == "." else t[:k + 2]
        if open_at(whole) < 0:
            return whole
    k = max(t.rfind(" "), t.rfind(","), t.rfind("·"))
    t = t[:k if k > n * 0.5 else n]
    i = open_at(t)
    if i >= n * 0.4:
        t = t[:i]
    elif i >= 0:
        t = t[:i] + t[i + 1:]
    return t.rstrip(" ,·(") + "…"


def short(ko):
    """이름에서 뒤 괄호 풀이를 뺀 짧은 이름: '봉크 (시바견 방망이)' → '봉크'"""
    t = re.sub(r"\s*\([^()]*\)\s*$", "", ko).strip()
    return t or ko


def batchim(w, yes, no):
    """받침에 맞는 조사. 한글이 아니면 받침이 없다고 본다(‘ChatGPT를’)."""
    k = ord(w[-1]) - 0xAC00 if w else -1
    return yes if 0 <= k < 11172 and k % 28 else no


def host(u):
    return re.sub(r"^www\.", "", urllib.parse.urlparse(str(u)).netloc)


def show_url(u):
    return urllib.parse.unquote(re.sub(r"^https?://(www\.)?", "", str(u)))[:60]


def mmss(t):
    m, s = divmod(float(t), 60)
    return f"{int(m)}:{int(s):02d}"


def when(since):
    """'2026-05' → '2026년 5월'"""
    m = re.match(r"^(\d{4})(?:-(\d{1,2}))?", str(since))
    return f"{m[1]}년" + (f" {int(m[2])}월" if m[2] else "") if m else str(since)


def norm(x):
    return re.sub(r"[\s\"'“”‘’`.,!?…·~\-—–()\[\]]", "", str(x or "")).lower()


# ─── 카드에서 꺼내 쓰는 것 (사이트 index.html 의 같은 이름 함수와 규칙이 같다) ───
def is_cut(v):
    return bool(v.get("cut"))            # 원문이 중간에 잘린 예 (카드에 cut: true)


def real_uses(c):
    """실제로 쓰인 예: 출처 있고, 검수에서 빠지지 않고, 원문과 똑같지 않은 것. 검수가 고른 것 먼저, 잘린 문장은 뒤."""
    ln = norm(c.get("line"))
    vs = [v for v in c.get("variants") or [] if v and v.get("text") and v.get("src") and v.get("use") is not False and not (ln and norm(v["text"]) == ln)]
    return [v for v in vs if v.get("best") and not is_cut(v)] + [v for v in vs if not v.get("best") and not is_cut(v)] + [v for v in vs if is_cut(v)]


def big_text(c):
    """그림이 없는 밈의 글자 칸에 넣을 말: 원문이 짧으면 원문, 아니면 이름"""
    t = str(c.get("line") or "").strip()
    q = re.match(r"^['\"“‘「『](.+?)['\"”’」』](?:\s|$|[.,(])", t, re.S)
    t = q.group(1) if q else re.sub(r"\s*\((?:자막|원문|뜻|영어|일본어)[^()]*\)\s*$", "", t)
    if not t or len(t) > 48 or re.search(r"약칭|줄임말|의 줄임|유래|뜻[은이]", t):
        t = c["ko"]
    return re.sub(r"\s+/\s+", "\n", t).strip()


def playable(m):
    return bool(m and (m.get("yt") or m.get("giphy")))


def main_clip(c):
    """바로 틀 원본: 시각이 적힌 것 → 원본 → 아무거나"""
    med = [m for m in c.get("media") or [] if playable(m)]
    return next((m for m in med if m.get("start") is not None), None) or next((m for m in med if not m.get("example")), None) or (med[0] if med else None)


# 원본이 아니라 해설·뉴스·모음·재업로드·따라 한 영상이라고 적어 둔 것
NOT_ORIGINAL = re.compile(r"해설|설명 영상|유래와 뜻|뜻풀이|뉴스|보도|모음|재업|패러디|파생|따라 만든|참고|예시|사용례|확인용|원본[^.]{0,40}(?:없|못|아님|아니)")


ROUGH = re.compile(r"씨발|시발|병신|존나|좆|개씹")            # 별명 줄에는 욕이 든 별명을 안 보인다 (검색은 됨)


def is_original(c, m):
    return c.get("verified") in ("checked", "local") and not m.get("example") and not NOT_ORIGINAL.search(str(m.get("note") or ""))


def clip_link(m):
    u = m.get("url") or f"https://www.youtube.com/watch?v={m['yt']}"
    if m.get("start") is not None and re.search(r"(youtube\.com|youtu\.be)/", u) and not re.search(r"[?&]t=", u):
        u += ("&" if "?" in u else "?") + f"t={int(m['start'])}s"
    return u


def small(u):
    """목록에 쓰는 작은 그림 (사이트 thumbSmall 과 같은 규칙)"""
    u = str(u or "")
    m = re.match(r"^https://i\.ytimg\.com/vi/([\w-]+)/", u)
    if m:
        return f"https://i.ytimg.com/vi/{m[1]}/mqdefault.jpg"
    m = re.match(r"^https://i\.imgflip\.com/([a-z0-9]+)\.(?:jpe?g|png)$", u, re.I)
    if m:
        return f"https://i.imgflip.com/4/{m[1]}.jpg"
    if u.startswith("https://i.kym-cdn.com/photos/images/original/"):
        return u.replace("/original/", "/newsfeed/")
    if u.startswith("https://i.kym-cdn.com/entries/icons/original/"):
        return u.replace("/original/", "/mobile/")
    if re.match(r"^https://pbs\.twimg\.com/media/.+[?&]name=orig", u):
        return u.replace("name=orig", "name=small")
    m = re.match(r"^(https://upload\.wikimedia\.org/wikipedia/commons)/(\w/\w\w/([^/]+\.jpe?g))$", u, re.I)
    if m:
        return f"{m[1]}/thumb/{m[2]}/500px-{m[3]}"
    return u


def pastel(cid):
    h = 0
    for ch in cid:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % 8


def og_image(c):
    """링크 미리보기 그림: 틀 사이트 그림·유튜브 표지만. 나머지는 여밈다 그림(다른 데서 못 띄울 수 있어서)"""
    u = str(c.get("thumb") or "")
    return u if re.match(r"^https://(i\.ytimg\.com|i\.imgflip\.com|i\.kym-cdn\.com|upload\.wikimedia\.org)/", u) else None


# ─── 비슷한 밈: 꼬리표가 많이, 그리고 드문 꼬리표일수록 많이 겹치는 카드 ───
def similar(cards, k=6):
    W = {"from": 1.5, "see": 1.2, "situations": 1.0, "topic": 0.8, "people": 0.7, "find": 0.5}
    feats = []
    for c in cards:
        f = {}
        for key, w in W.items():
            for x in (c.get("labels") or {}).get(key) or []:
                f[norm(x)] = max(f.get(norm(x), 0), w)
        for x in c.get("emotion") or []:
            f[norm(x)] = max(f.get(norm(x), 0), 1.0)
        feats.append(f)
    df = collections.Counter(t for f in feats for t in f)
    n = len(cards)
    table = collections.defaultdict(list)
    for i, f in enumerate(feats):
        for t in f:
            f[t] *= math.log(n / df[t])
        size = math.sqrt(sum(v * v for v in f.values())) or 1
        for t in f:
            f[t] /= size
            if df[t] > 1:
                table[t].append((i, f[t]))
    out = {}
    for i, c in enumerate(cards):
        score = collections.Counter()
        for t, v in feats[i].items():
            for j, u in table.get(t, ()):
                if j != i:
                    score[j] += u * v
        for j in list(score):                      # 같은 나라·같은 종류를 조금 앞으로, 유행 지난 밈은 조금 뒤로
            d = cards[j]
            score[j] *= 1 + 0.08 * (d["region"] == c["region"]) + 0.06 * (d["kind"] == c["kind"]) + 0.06 * bool(d.get("thumb")) - 0.15 * (d["status"] == "stale")
        out[c["id"]] = [cards[j] for j, _ in sorted(score.items(), key=lambda x: (-x[1], cards[x[0]]["id"]))[:k]]
    return out


# ─── 모음 ───
def topics_cfg():
    p = ROOT / "site_topics.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"groups": [], "topics": []}


def topic_match(cards, t):
    r = t["rule"]
    got = set(r.get("ids") or ()) & {c["id"] for c in cards}      # 손으로 고른 카드
    if r.get("words"):
        raw = [{"id": c["id"], "name": {"ko": c["ko"], "en": c["en"]}, "aliases": c["aliases"], "labels": c["labels"], "emotion": c["emotion"]} for c in cards]
        for w in r["words"]:
            got |= {i for i, v in words.links(raw, w)[0].items() if v >= 0.8}
    for c in cards:
        L = c.get("labels") or {}
        if any(set(r.get(k) or ()) & set(L.get(k) or ()) for k in ("topic", "see", "from", "situations", "people")):
            got.add(c["id"])
        if set(r.get("emotion") or ()) & set(c.get("emotion") or ()):
            got.add(c["id"])
        if any(w in str(c.get("who") or "") for w in r.get("who") or ()):
            got.add(c["id"])
        if r.get("since") and str(c.get("since") or "").startswith(r["since"]):
            got.add(c["id"])
        if r.get("status") and c["status"] == r["status"]:
            got.add(c["id"])
        if r.get("maker") and ((c.get("template") or {}).get("maker")):
            got.add(c["id"])
        if r.get("clip") and c["kind"] == "scene" and c.get("timed"):      # 영상 사이에 끼워 넣는 장면, 원본 시각까지 있는 것
            got.add(c["id"])
    return got - set(t.get("skip") or ())


def month(c):
    """유행 시작 달 (정렬용): '2026-05-12' → 5, 모르면 0"""
    m = re.match(r"^\d{4}-(\d{1,2})", str(c.get("since") or ""))
    return int(m[1]) if m else 0


def topic_order(cards, t):
    top = {i: n for n, i in enumerate(t.get("top") or [])}
    st = {"now": 0.6, "steady": 0.5, "classic": 0.3, "stale": -0.5}
    good = lambda c: st.get(c["status"], 0) + 0.12 * min(len(real_uses(c)), 6) + 0.3 * bool(c.get("thumb")) + 0.2 * (c["region"] == "kr")
    return sorted(cards, key=lambda c: (top.get(c["id"], 999), -good(c), c["ko"]))


def topics(cards):
    """[(모음 설정, 카드들)] — 카드가 6장도 안 되는 모음은 만들지 않는다"""
    by = {c["id"]: c for c in cards}
    out = []
    for t in topics_cfg()["topics"]:
        ids = topic_match(cards, t)
        if len(ids) >= 6:
            out.append((t, topic_order([by[i] for i in ids], t)))
    return out


# ─── 페이지 틀 ───
def repo():
    """레포 주소. 공개 묶음은 export_public.py 가 index.html 의 REPO_OWNER 를 채운다. 자리표시자 그대로면 None"""
    p = ROOT / "site" / "index.html"
    m = re.search(r'const REPO_OWNER = "([^"<>]+)"', p.read_text(encoding="utf-8")) if p.exists() else None
    return f"https://github.com/{m[1]}/yeomimda" if m else None


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", **obj}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + "</script>"


def crumbs(items):
    return ld({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": n, "name": name, "item": url} for n, (name, url) in enumerate(items, 1)]})


def page(title, desc, path, body, image=None, base="../", wide=False, extra="", index=True, q=""):
    """base = 이 페이지에서 site/ 로 가는 길. 404 는 어디서든 뜨므로 '/' 를 쓴다."""
    url = f"{SITE_URL}/{path}"
    img = image or f"{SITE_URL}/brand/og.png"
    size = '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' if not image else ""
    meta = f"""<link rel="canonical" href="{E(url)}">
<meta name="robots" content="max-image-preview:large">
<meta property="og:type" content="{'article' if path.startswith('meme/') and path != 'meme/' else 'website'}">
<meta property="og:site_name" content="여밈다">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{E(re.sub(r' [|] 여밈다$', '', title))}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{E(url)}">
<meta property="og:image" content="{E(img)}">
{size}<meta name="twitter:card" content="summary_large_image">""" if index else '<meta name="robots" content="noindex">'
    git = repo()
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{meta}
<link rel="icon" type="image/svg+xml" href="{base}brand/mark.svg">
<link rel="icon" type="image/png" sizes="32x32" href="{base}brand/favicon-32.png">
<link rel="apple-touch-icon" href="{base}brand/icon-180.png">
<meta name="theme-color" content="#FF5A36">
<link rel="stylesheet" href="{base}pages.css">
<link rel="stylesheet" href="{FONT}" media="print" onload="this.media='all'">
{extra}
</head>
<body{'' if wide else ' class="slim"'}>
<header class="top">
<a class="logo" href="{base}" aria-label="여밈다 첫 화면"><img src="{base}brand/logo.svg" alt="여밈다" width="85" height="32"></a>
<form class="find" action="{base}" role="search"><input type="search" name="q" value="{E(q)}" placeholder="밈 찾기 (예: 킹받네, 강아지)" aria-label="밈 찾기" autocomplete="off"></form>
</header>
<main{' class="wide"' if wide else ''}>
{body}
</main>
<footer>
<p><a href="{base}">밈 찾기</a><a href="{base}meme/">전체 밈</a>{f'<a href="{git}" target="_blank" rel="noopener">GitHub</a>' if git else ''}</p>
<p class="fine">원본 영상과 그림의 권리는 각 저작권자에게 있어요. 카드 글은 CC BY-NC-SA 4.0이에요.</p>
</footer>
<script src="{base}pages.js" defer></script>
</body>
</html>
"""


def pic(c):
    """작은 칸 그림. 그림이 없으면 파스텔 바탕에 밈 글자. 작은 그림이 안 열리면 pages.js 가 큰 그림(data-full)으로 바꾼다"""
    if c.get("thumb"):
        s = small(c["thumb"])
        full = f' data-full="{E(c["thumb"])}"' if s != c["thumb"] else ""
        return f'<span class="pic"><img src="{E(s)}"{full} alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer"></span>'
    t = big_text(c)
    n = len(re.sub(r"\s", "", t))
    return f'<span class="pic tx p{pastel(c["id"])} {"s1" if n <= 8 else "s2" if n <= 18 else "s3"}"><span>{E(t)}</span></span>'


def tiles(cards, base="../", to="meme/"):
    return '<ul class="tiles">' + "".join(
        f'<li><a href="{base}{to}{c["id"]}">{pic(c)}<b>{E(c["ko"])}</b><span class="mn">{E(c.get("meaning"))}</span></a></li>' for c in cards) + "</ul>"


# ─── 밈 한 장 ───
def meme_title(c):
    name = c["ko"] if len(c["ko"]) <= 26 else cut(short(c["ko"]), 32)
    kind = "" if re.search(r"밈|챌린지|짤$|효과음", name) else " 밈"
    m = main_clip(c)
    tail = "뜻·유래" if len(name) > 18 else "뜻·유래·원본 영상" if m and is_original(c, m) else "뜻·유래·쓰는 법"
    return f"{name}{kind} {tail} | 여밈다"


def meme_desc(c):
    if c.get("explain"):                           # 풀어 쓴 뜻에는 나온 곳과 쓰는 때가 이미 들어 있다
        return f"{short(c['ko'])} 뜻: {cut(c['explain'], 150)}"
    parts = [f"{short(c['ko'])} 뜻: {cut(c['meaning'], 70)}"]
    if c.get("source"):
        parts.append(f"유래: {cut(c['source'], 40)}")
    if c.get("use_when"):                          # '직장 콩트' 같은 짧은 말보다 '~할 때' 문장이 읽기 좋다
        parts.append(f"이럴 때 써요: {cut(next((x for x in c['use_when'] if x.endswith('때') and len(x) >= 12), c['use_when'][0]), 34)}")
    return re.sub(r"([.…!?])\.", r"\1", ". ".join(parts)) + ("" if parts[-1][-1] in ".…!?" else ".")


def stage(c, acts):
    """원본 자리: 누르면 그 자리에서 재생(스크립트 없으면 유튜브로), 짤이면 그림, 없으면 글자 칸. acts = 그 아래 단추들"""
    m = None if c.get("no_photo") else main_clip(c)
    cover = c.get("thumb") if c.get("thumb_kind") != "template" else None
    out = []
    if c.get("thumb_kind") == "template" and c.get("thumb"):
        t = c.get("template") or {}
        src = f'<a href="{E(t["page"])}" target="_blank" rel="noopener">{E(t.get("host"))} ↗</a>' if t.get("page") else E(t.get("host"))
        out.append(f'<figure class="shot"><img src="{E(c["thumb"])}" alt="{E(c["ko"])} 짤" referrerpolicy="no-referrer"><figcaption>그림: {src}</figcaption></figure>')
    elif not m or not (cover or m.get("yt")):
        t = big_text(c)
        n = len(re.sub(r"\s", "", t))
        out.append(f'<div class="shot tx p{pastel(c["id"])} {"s1" if n <= 8 else "s2" if n <= 18 else "s3"}"><span>{E(t)}</span></div>')
    if m:
        at = f' <span class="tm">{mmss(m["start"])}{"–" + mmss(m["end"]) if m.get("end") is not None else ""}</span>' if m.get("start") is not None else ""
        data = f'data-yt="{E(m["yt"])}"' if m.get("yt") else f'data-gif="{E(m["giphy"])}"'
        if m.get("start") is not None:
            data += f' data-s="{int(m["start"])}"'
        if m.get("end") is not None:
            data += f' data-e="{math.ceil(m["end"])}"'
        label = "쓰인 예 보기" if m.get("example") else "원본 보기" if is_original(c, m) else "영상 보기"
        img = f'<img src="https://i.ytimg.com/vi/{E(m["yt"])}/hqdefault.jpg" alt="{E(c["ko"])} 원본 영상 표지" referrerpolicy="no-referrer">' if m.get("yt") else ""
        if out or not img:
            acts = [f'<a class="btn main" href="{E(clip_link(m))}" target="_blank" rel="noopener" {data} data-into="1">▶ {label}{at}</a>', *acts]
        else:
            out.append(f'<a class="shot play" href="{E(clip_link(m))}" target="_blank" rel="noopener" {data}>{img}<span class="pl">▶ {label}{at}</span></a>')
    else:
        x = next((m for m in c.get("media") or [] if m.get("url") and m.get("start") is not None), None) or next((m for m in c.get("media") or [] if m.get("url") and not m.get("example")), None)
        if x:
            acts = [f'<a class="btn main" href="{E(clip_link(x))}" target="_blank" rel="noopener">원본 보기 ↗</a>', *acts]
    return "\n".join(out) + f'<p class="act">{"".join(acts)}</p>'


def use_item(v):
    note = f'{E(v["note"])} · ' if v.get("note") else ""
    src = f'<a href="{E(v["src"])}" target="_blank" rel="nofollow noopener">{E(host(v["src"]))} ↗</a>' if v.get("src") else ""
    return f'<li><q>{E(v["text"])}</q><span class="dim">{note}{src}</span></li>'


def uses_html(c):
    vs = real_uses(c)
    ex = (c.get("edit") or {}).get("example") or {}
    out = []
    if vs:
        out.append('<ul class="uses">' + "".join(map(use_item, vs[:5])) + "</ul>")
        if len(vs) > 5:
            out.append(f'<details><summary>더 보기 ({len(vs) - 5})</summary><ul class="uses">' + "".join(map(use_item, vs[5:])) + "</ul></details>")
    if ex.get("text"):
        txt = re.sub(r"\s+/\s+", " / ", str(ex["text"]))
        sit = f'{E(ex["situation"])} → ' if ex.get("situation") else ""
        out.append(f'<p class="ex"><span class="dim">여밈다가 지어 본 예</span>{sit}<b>{E(txt)}</b></p>')
    rest = [v for v in c.get("variants") or [] if v and v.get("text") and (not v.get("src") or v.get("use") is False)]
    if rest:
        out.append(f'<details><summary>다른 형태 ({len(rest)})</summary><ul class="uses">' + "".join(map(use_item, rest)) + "</ul></details>")
    return f'<section><h2>이렇게 써요</h2>{"".join(out)}</section>' if out else ""


def origin_html(c, text_only):
    src, y = str(c.get("source") or "—"), c.get("year")
    y = None if y and str(y) in src else y
    dated = re.search(r"(?<!\d)(?:19|20)\d\d(?!\d)", src)      # 글에 다른 해가 이미 있으면 (2026)을 덧붙이지 않고 '유행' 줄에 적는다
    rows = [("어디서", E(f"{src} ({y})" if y and not dated else src))]
    if c.get("who") and not text_only:
        rows.append(("누가", E(c["who"])))
    if c.get("line") and norm(c["line"]) != norm(c["ko"]):
        rows.append(("원래 대사", E(c["line"])))
    if c.get("look"):
        rows.append(("생김새", E(c["look"])))
    if c.get("since"):
        rows.append(("유행", E(when(c["since"]) + "부터")))
    elif y and dated:
        rows.append(("유행", E(f"{y}년부터")))
    links = [u for u in (c.get("src"), c.get("src2")) if u and re.match(r"^https?:", str(u))]
    if links:
        rows.append(("참고 문서", "<br>".join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(show_url(u))}</a>' for u in links)))
    if c.get("doubt"):
        rows.append(("확인 못 한 점", E(c["doubt"])))
    return '<section><h2>유래</h2><dl>' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows) + "</dl></section>"


def care_html(c, text_only):
    risk = c.get("risk") or {}
    out = [f"<p>{E(RISK.get(risk.get('level'), RISK['mid']))}.</p>"]
    if text_only:
        out = ["<p>실존 인물이 찍힌 밈이라 사진과 이름은 싣지 않았어요. 얼굴 대신 문구나 틀만 쓰는 쪽이 안전해요.</p>"]
    elif risk.get("person_issue"):
        out.append("<p>원본에 나온 사람에게 논란이 있었던 밈이에요. 얼굴이 나온 장면보다 문구나 소리만 쓰는 쪽이 안전해요.</p>")
    elif risk.get("note"):
        out.append(f'<p>{E(risk["note"])}</p>')
    if c.get("avoid"):
        out.append('<h3>이럴 땐 피해요</h3><ul class="no">' + "".join(f"<li>{E(x)}</li>" for x in c["avoid"]) + "</ul>")
    return f'<section><h2>쓸 때 주의</h2>{"".join(out)}</section>'


def meme_page(c, near, mine, git):
    text_only = private_person(c)
    name = short(c["ko"])
    aka, seen = [], {"", norm(c["ko"])}
    for x in [c.get("en"), *(c.get("aliases") or [])]:                  # 띄어쓰기·대소문자만 다른 이름은 앞엣것 하나만
        if norm(x) not in seen and not ROUGH.search(x):
            seen.add(norm(x))
            aka.append(x)
    body = [f'<nav class="crumb"><a href="../">여밈다</a><a href="../meme/">전체 밈</a></nav>',
            f'<h1>{E(c["ko"])}</h1>']
    if aka:
        body.append(f'<p class="aka">{E(" · ".join(aka[:6]))}</p>')
    body.append(f'<p class="kinds"><span>{"한국 밈" if c["region"] == "kr" else "해외 밈"}</span><span>{E(STATUS.get(c["status"], ""))}</span></p>')
    body.append(f'<section class="first"><h2>{E(name) + " " if len(name) <= 16 else ""}뜻</h2><p class="mean">{E(c.get("explain") or c["meaning"])}</p></section>')
    acts = [f'<button class="btn" type="button" data-share="{E(SITE_URL)}/meme/{c["id"]}" data-title="{E(name)}">링크 보내기</button>']
    if ((c.get("template") or {}).get("maker")):
        acts.insert(0, f'<a class="btn" href="../#{c["id"]}">이 틀로 짤 만들기</a>')
    body.append(stage(c, acts))
    body.append(uses_html(c))
    if c.get("use_when"):
        body.append('<section><h2>이럴 때 써요</h2><ul class="yes">' + "".join(f"<li>{E(x)}</li>" for x in c["use_when"]) + "</ul></section>")
    body.append(origin_html(c, text_only))
    body.append(care_html(c, text_only))
    if c.get("meaning_en"):
        en = f'<b>{E(c["en"])}</b>: ' if c.get("en") else ""
        more = "<h3>Use it when</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in c["use_when_en"]) + "</ul>" if c.get("use_when_en") else ""
        body.append(f'<section lang="en"><h2>In English</h2><p>{en}{E(c["meaning_en"])}</p>{more}</section>')
    if mine:
        body.append('<section><h2>이런 모음에 있어요</h2><p class="chips">' + "".join(f'<a href="../topic/{t["slug"]}">{E(t["name"])}</a>' for t in mine[:8]) + "</p></section>")
    if near:
        body.append(f'<section><h2>비슷한 밈</h2>{tiles(near)}</section>')
    if git:
        fix = f"{git}/issues/new?template=fix-card.yml&title=" + urllib.parse.quote(f"[카드 고치기] {c['id']}")
        body.append(f'<p class="fix">틀린 곳이 있나요? <a href="{E(fix)}" target="_blank" rel="nofollow noopener">알려 주기 ↗</a></p>')
    url = f"{SITE_URL}/meme/{c['id']}"
    extra = crumbs([("여밈다", f"{SITE_URL}/"), ("전체 밈", f"{SITE_URL}/meme/"), (c["ko"], url)])
    return page(meme_title(c), meme_desc(c), f"meme/{c['id']}", "\n".join(x for x in body if x), image=og_image(c), extra=extra)


# ─── 모음·전체 목록·404 ───
def names3(cards):
    return ", ".join(f"‘{short(c['ko'])}’" for c in cards[:3])


def topic_page(t, cards, all_topics, asof=""):
    """asof = '2026-12' (카드를 마지막으로 고친 달). '요즘' 모음에 언제 기준인지 적는다"""
    n = len(cards)
    noun = t.get("noun", "밈")
    title = t.get("title", "{name} 모음 {n}개").format(name=t["name"], n=n)
    lead = f"{names3(cards)}처럼 {t['lead']} {noun} {n}개를 모았어요. " + t.get("then", "누르면 뜻과 유래, 원본, 쓰는 법이 나와요.")
    if t["rule"].get("status") == "now" and asof:
        title += f" ({when(asof)})"
        lead = f"{when(asof)} 기준이에요. " + lead
    body = [f'<nav class="crumb"><a href="../">여밈다</a><a href="../meme/">전체 밈</a></nav>', f'<h1>{E(t["name"])} 모음</h1>', f'<p class="lead">{E(lead)}</p>']
    if t["rule"].get("since"):
        by = collections.OrderedDict()
        for c in sorted(cards, key=lambda c: -month(c)):
            by.setdefault(month(c), []).append(c)
        for m, cs in by.items():
            body.append(f'<section><h2>{f"{m}월" if m else "달을 모르는 밈"} <span class="dim">{len(cs)}</span></h2>{tiles(cs)}</section>')
    else:
        body.append(tiles(cards, to="#" if t["rule"].get("maker") else "meme/"))
    others = [x for x, _ in all_topics if x["group"] == t["group"] and x["slug"] != t["slug"]]
    if others:
        body.append(f'<section><h2>다른 모음</h2><p class="chips">' + "".join(f'<a href="{x["slug"]}">{E(x["name"])}</a>' for x in others) + "</p></section>")
    extra = crumbs([("여밈다", f"{SITE_URL}/"), ("전체 밈", f"{SITE_URL}/meme/"), (f"{t['name']} 모음", f"{SITE_URL}/topic/{t['slug']}")])
    return page(f"{title} | 여밈다", lead, f"topic/{t['slug']}", "\n".join(body), image=next((og_image(c) for c in cards if og_image(c)), None), wide=True, extra=extra)


CHO = "ㄱㄱㄴㄷㄷㄹㅁㅂㅂㅅㅅㅇㅈㅈㅊㅋㅌㅍㅎ"


def initial(ko):
    ch = re.sub(r"^[^\w가-힣]+", "", ko)[:1]
    if "가" <= ch <= "힣":
        return CHO[(ord(ch) - 0xAC00) // 588]
    return "A–Z" if ch.isascii() and ch.isalpha() else "숫자·기타"


def topic_nav(all_topics, base="../"):
    out = []
    for g in topics_cfg()["groups"]:
        ts = [(t, cs) for t, cs in all_topics if t["group"] == g]
        if ts:
            out.append(f'<h3>{E(g)}</h3><p class="chips">' + "".join(f'<a href="{base}topic/{t["slug"]}">{E(t["name"])} <span class="dim">{len(cs)}</span></a>' for t, cs in ts) + "</p>")
    return "".join(out)


def list_page(cards, all_topics):
    by = collections.defaultdict(list)
    for c in sorted(cards, key=lambda c: re.sub(r"^[^\w가-힣]+", "", c["ko"]).lower()):
        by[initial(c["ko"])].append(c)
    order = [k for k in [*dict.fromkeys(CHO), "A–Z", "숫자·기타"] if k in by]
    n = f"{len(cards):,}"
    lead = f"한국 밈과 한국에서 쓰는 해외 밈 {n}개예요. 누르면 뜻과 유래, 원본, 쓰는 법이 나와요."
    body = [f'<nav class="crumb"><a href="../">여밈다</a></nav><h1>전체 밈</h1><p class="lead">{lead}</p>',
            f'<section class="nav"><h2>모음으로 찾기</h2>{topic_nav(all_topics)}</section>',
            '<h2 id="abc">가나다로 찾기</h2><p class="chips abc">' + "".join(f'<a href="#{E(k)}">{E(k)}</a>' for k in order) + "</p>"]
    for k in order:
        body.append(f'<section class="abcs" id="{E(k)}"><h3>{E(k)}</h3><ul class="rows">' + "".join(
            f'<li><a href="{c["id"]}">{E(c["ko"])}</a> <span class="dim">{E(cut(c["meaning"], 46))}</span></li>' for c in by[k]) + "</ul></section>")
    extra = crumbs([("여밈다", f"{SITE_URL}/"), ("전체 밈", f"{SITE_URL}/meme/")])
    return page(f"전체 밈 {n}개 목록 — 뜻·유래·원본 | 여밈다", lead, "meme/", "\n".join(body), wide=True, extra=extra)


def lost_page(cards):
    pick = [c for i in STARTER for c in cards if c["id"] == i][:10]
    body = f'<h1>없는 페이지예요</h1><p class="lead">주소가 바뀌었거나 잘못 적힌 것 같아요. 위에서 밈을 찾아보거나 <a href="/meme/">전체 밈</a>을 보세요.</p>{tiles(pick, "/")}'
    return page("없는 페이지예요 | 여밈다", "찾는 페이지가 없어요.", "404", body, base="/", wide=True, index=False)


# ─── 첫 화면(index.html)에 넣을 것: export_public.py 가 부른다 ───
STARTER = ("king-batne", "eoiga-eobne", "jungkkeokma", "this-is-fine", "drake-hotline-bling", "yeonjina", "dormammu-georaereul-hareowatda", "gatsaeng",
           "aljaldak-kkalsen", "mudo-sangsa", "stonks", "neo-T-ya", "muyaho", "two-buttons", "nukalhyeop", "jeongsanghwa", "ohiryeo-joa", "gajua", "rickroll", "shibe-doge")


# 검색 등록할 때 받은 확인 값 (사이트 주인 확인용. 첫 화면 머리말에만 들어간다)
VERIFY = {"google-site-verification": "kHGnVissFBwA2CLyXNKETNcv0333Ug7O5DDLvs8WXic", "naver-site-verification": "714a46ba65227a77fd2f54398165c28551e7f835"}


def home_desc(n):
    """첫 화면 설명. 네이버는 80자 이내를 권하고, 자주 바꾸면 검색에 불리할 수 있다고 안내한다"""
    return f"유행어나 짤 이름을 치면 뜻과 유래, 원본, 쓰는 법이 나와요. 한국 밈과 한국에서 쓰는 해외 밈 {n // 100 * 100:,}여 개를 모은 밈 사전이에요."


def home_head(n):
    d, u = E(home_desc(n)), f"{SITE_URL}/"
    t = "여밈다 — 여기 밈 다 있어요"
    seen = "\n".join(f'<meta name="{k}" content="{E(v)}">' for k, v in VERIFY.items() if v)
    return f"""<meta name="description" content="{d}">
<link rel="canonical" href="{u}">
<meta name="robots" content="max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="여밈다">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{u}">
<meta property="og:image" content="{SITE_URL}/brand/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{ld({"@type": "WebSite", "name": "여밈다", "alternateName": ["yeomimda", "여기 밈 다 있어요"], "url": u, "inLanguage": "ko"})}""" + ("\n" + seen if seen else "")


NOTE = "검색창에 친 말은 빠진 밈을 찾는 데 쓰려고 날짜와 함께 모아 둬요. 누가 쳤는지는 남기지 않아요."      # 무엇이 남는지는 functions/schema.sql


def home_foot(cards, total):
    """첫 화면 맨 아래: 스크립트가 없어도(검색 로봇) 보이는 소개 글과 바로가기. cards = 페이지가 있는 카드, total = 공개 카드 모두. data-t 는 영어 화면에서 바뀌는 말"""
    by = {c["id"]: c for c in cards}
    pop = "".join(f'<a href="meme/{i}">{E(short(by[i]["ko"]))}</a>' for i in STARTER if i in by)
    col = "".join(f'<a href="topic/{t["slug"]}">{E(t["name"])}</a>' for t, _ in topics(cards))
    n = total // 100 * 100
    return f"""
<p>{E(home_desc(total))}</p>
<p lang="en">A dictionary of {n:,}+ Korean memes: what each one means, where it came from and how people use it.</p>
<h2 data-t>유명한 밈</h2>
<p class="ft-l">{pop}</p>
<h2 data-t>모음</h2>
<p class="ft-l">{col}</p>
<p class="ft-all"><a href="meme/" data-t>전체 밈 목록 보기</a></p>
<p class="ft-note" data-t>{E(NOTE)}</p>
"""


def fill_home(text, cards):
    """site/index.html 원본의 두 자리(<!--home:head-->, <!--home:foot-->)를 채운다 — export_public.py 가 공개판을 만들 때 부른다"""
    total = len(cards)                                       # 소개 글의 개수는 README·프로필 페이지와 같게 공개 카드 모두로 센다(페이지가 없는 카드도 찾아 볼 수 있다)
    cards = [c for c in cards if has_page(c)]
    for k, v in (("head", home_head(total)), ("foot", home_foot(cards, total))):
        mark = f"<!--home:{k}-->"
        if text.count(mark) != 1:
            raise SystemExit(f"site/index.html 에 {mark} 자리가 하나 있어야 해요")
        text = text.replace(mark, v)
    return text


# ─── 만들기 ───
def clean(out):
    for n in MADE:
        p = out / n
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()


def sitemap(rows):
    items = "".join(f"<url><loc>{E(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in rows)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}</urlset>\n'


def build(rows, updated, out):
    """rows = cards.js 에 들어간 카드들(공개판), updated = {id: 고친 날}, out = site/"""
    clean(out)
    cards = [c for c in rows if has_page(c)]
    ts = topics(cards)
    mine = collections.defaultdict(list)
    for t, cs in ts:
        for c in cs:
            mine[c["id"]].append(t)
    near, git = similar(cards), repo()
    (out / "meme").mkdir(parents=True)
    (out / "topic").mkdir()
    w = lambda p, s: p.write_text(s, encoding="utf-8", newline="\n")
    for c in cards:
        w(out / "meme" / f"{c['id']}.html", meme_page(c, near.get(c["id"]) or [], mine[c["id"]], git))
    day = lambda c: str(updated.get(c["id"]) or "")[:10] or datetime.date.today().isoformat()
    last = max(map(day, cards))
    for t, cs in ts:
        w(out / "topic" / f"{t['slug']}.html", topic_page(t, cs, ts, last[:7]))
    w(out / "meme" / "index.html", list_page(cards, ts))
    w(out / "404.html", lost_page(cards))
    w(out / "sitemap.xml", sitemap([(f"{SITE_URL}/", last), (f"{SITE_URL}/meme/", last)]
                                   + [(f"{SITE_URL}/topic/{t['slug']}", max(map(day, cs))) for t, cs in ts]
                                   + [(f"{SITE_URL}/meme/{c['id']}", day(c)) for c in cards]))
    w(out / f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY)
    w(out / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(f"(공개) 밈 페이지 {len(cards)}장 · 모음 {len(ts)}개 · 전체 목록 · 사이트맵 (페이지를 안 만든 카드 {len(rows) - len(cards)}장)")
    return cards, ts


def public_rows():
    """공개판 카드 줄(cards.js 와 같은 모양)을 메모리로만 — 모음 살펴보기·첫 화면 바로가기용"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("meme_site", pathlib.Path(__file__).with_name("site.py"))   # 'site' 는 파이썬 기본 모듈 이름이라 따로 부른다
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.rows(public=True)


def main():
    a = sys.argv[1:]
    if not a or a[0] != "topics":
        sys.exit(__doc__)
    cards = [c for c in public_rows()[0] if has_page(c)]
    for t, cs in topics(cards):
        if len(a) > 1 and t["slug"] not in a[1:]:
            continue
        print(f"{t['group']} | {t['slug']} | {t['name']} | {len(cs)}")
        if len(a) > 1:
            for c in cs:
                print(f"   {c['id']} | {c['ko']} | {cut(c['meaning'], 50)}")


if __name__ == "__main__":
    main()
