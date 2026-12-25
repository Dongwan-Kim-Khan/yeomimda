"""말 사전(search_words.json)과 카드 꼬리표로 이름·낱말 찾기: `meme.py search`와 MCP `search_memes`가 쓴다.

사이트의 site/search.js와 같은 사전을 읽는 짧은 판이다(이름·별명·꼬리표만 보고, 글 속 낱말은 안 본다).
  links(cards, "똥개") → ({카드 id: 0~1}, [])          강아지가 보이는 카드들
  links(cards, "무야오") → ({muyaho: 1}, [("무야오", "무야호")])   오타·초성(ㅇㅉㅌㅂ)은 고쳐 읽는다
장면 한 줄로 고르는 pick·auto는 이걸 쓰지 않는다(뜻 검색 + 재순위).
"""
import difflib, functools, json, re, unicodedata

import paths

SAME, KIND = 1.0, 0.85
# 꼬리표마다 무게: 보이는 것·나온 곳이 이름만큼 확실하고, 사람들이 칠 말·상황은 조금 느슨하다
TAGS = (("see", 1.0), ("from", 0.95), ("topic", 0.85), ("situations", 0.7), ("find", 0.65), ("people", 0.9), ("works", 0.9))
CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
# '졸리~' 뒤에 올 수 있는 말끝. '아파~'가 '아파트'에 걸리지 않게
END = re.compile(r"^(?:$|[ㄱ-ㅎㅏ-ㅣ]|다|고|서|요|도|네|니|는|은|을|지|게|면|기|며|냐|던|든|자|죠|음|어|아|여|었|았|였|했|해|하|한|함|할|야|중|때|될|됐|된|되|돼|당|받|라|나|이|가|를|에|만|거|구)")


def norm(t):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFC", str(t or ""))).lower()


def split(t):
    return [w for w in re.split(r"[\W_]+", unicodedata.normalize("NFC", str(t or "")).lower()) if w]


def chosung(w):
    return "".join(CHO[(ord(c) - 0xAC00) // 588] if "가" <= c <= "힣" else c for c in w)


@functools.lru_cache(maxsize=1)
def groups():
    """[{말: 가까움}, [(활용형 앞부분, 가까움)]] 묶음들과 '말 → 묶음 번호' 표."""
    f = paths.ROOT / "search_words.json"
    rows = json.loads(f.read_text(encoding="utf-8"))["groups"] if f.exists() else []
    out, index, stems = [], {}, []
    for n, g in enumerate(rows):
        full, pre = {norm(g["head"]): SAME}, []
        for key, tier in (("same", SAME), ("en", SAME), ("kind", KIND)):
            for w in str(g.get(key) or "").split(","):
                b = norm(w)
                if not b:
                    continue
                if w.strip().endswith("~"):
                    if len(b) > 1:
                        pre.append((b, tier)); stems.append((b, n, tier))
                else:
                    full[b] = max(full.get(b, 0), tier)
        for w, tier in full.items():
            index.setdefault(w, {})[n] = tier
        # 영어 낱말은 친 말을 읽을 때만 쓴다('what'이 카드의 what을 다 끌어오지 않게)
        en = {norm(w) for w in str(g.get("en") or "").split(",")} - {norm(g["head"])}
        out.append(({w: t for w, t in full.items() if w not in en or g.get("work")}, pre))
    return out, index, stems


def groups_of(w):
    """친 말 → {묶음 번호: 가까움}"""
    _, index, stems = groups()
    got = dict(index.get(w, {}))
    for b, n, tier in stems:
        if w.startswith(b) and END.match(w[len(b):]):
            got[n] = max(got.get(n, 0), tier)
    return got


def tags_of(c):
    """카드의 꼬리표 {말: 무게}. 두 낱말 넘는 꼬리표는 낱말마다도(작품 이름은 빼고: '놀라운 토요일'은 '놀라움'이 아니다)"""
    out = {}

    def put(w, v):
        if len(w) > 1 or v >= 0.8:
            out[w] = max(out.get(w, 0), v)
    L = c.get("labels") or {}
    names = [c["name"].get("ko"), c["name"].get("en"), *(c.get("aliases") or [])]
    for n, x in enumerate(x for x in names if x):
        v = 1.0 if n < 2 else 0.95
        put(norm(x), v)
        for w in split(x):
            put(w, v * (0.8 if len(w) > 1 else 0.5))
    for key, v in TAGS:
        for k, x in enumerate(L.get(key) or []):
            u = v * (1 if key != "see" or k < 2 else 0.9)
            put(norm(x), u)
            if key not in ("from", "works") and re.search(r"\s", str(x)):
                for w in split(x):
                    put(w, u * 0.85)
    for k, x in enumerate(c.get("emotion") or []):
        put(norm(x), 0.92 if k < 2 else 0.85)
    return out


def read(w, names, tagged):
    """모르는 말을 이름·꼬리표로 고쳐 읽기: 초성이면 초성이 같은 이름, 아니면 낱자 하나쯤 다른 말."""
    if re.fullmatch(r"[ㄱ-ㅎ]{2,}", w):
        return sorted((n for n in names if chosung(n) == w), key=len)[:3]
    if len(w) < 3 or not re.search(r"[가-힣]", w):
        return []
    d = lambda s: unicodedata.normalize("NFD", s)
    pool = {d(n): n for n in list(tagged) + list(names) if abs(len(n) - len(w)) <= 1 and n[:1] == w[:1]}
    return [pool[x] for x in difflib.get_close_matches(d(w), pool, n=1, cutoff=0.82)]


_table = (None, {}, {})


def index(cards):
    """꼬리표 → [(카드, 무게)], 이름 → 카드들. 같은 카드 목록이면 한 번만 만든다(MCP 서버는 오래 켜 둔다)."""
    global _table
    if _table[0] is not cards:
        table, names = {}, {}
        for c in cards:
            for w, v in tags_of(c).items():
                table.setdefault(w, []).append((c["id"], v))
            for x in [c["name"].get("ko"), *(c.get("aliases") or [])]:
                if x:
                    names.setdefault(norm(x), []).append(c["id"])
        _table = (cards, table, names)
    return _table[1:]


def links(cards, text, stem=lambda w: w, stop=()):
    """검색어 → ({카드 id: 0~1}, 고쳐 읽은 말 [(친 말, 읽은 말)]). 낱말이 여럿이면 맞은 몫의 평균."""
    table, names = index(cards)
    whole = norm(text)
    if whole in names:                                   # 이름을 통째로 댔다
        words = [whole]
    else:
        words = [w for w in split(re.sub(r"[ㅋㅎㅠㅜ]{2,}", " ", text) or text) if w not in stop] or split(text)
    full, _, _ = groups()
    score, notes = {}, []

    def match(w):
        got = {}
        up = lambda k, v: [got.__setitem__(i, max(got.get(i, 0), x * v)) for i, x in table.get(k, ())]
        for k, mul in {w: 1.0, stem(w): 0.97}.items():
            up(k, mul)
            for n, tier in groups_of(k).items():
                for x, t in full[n][0].items():
                    up(x, 0.94 * mul * min(tier, 1) * t)
                for b, t in full[n][1]:
                    for x in table:
                        if x.startswith(b) and END.match(x[len(b):]):
                            up(x, 0.94 * mul * tier * t)
        return got

    for w in words:
        got = match(w)
        if not got and not groups_of(w):
            fixed = read(w, names, table)
            if fixed:
                notes.append((w, "·".join(fixed)))
                for x in fixed:
                    for i, v in match(x).items():
                        got[i] = max(got.get(i, 0), v)
        for i, v in got.items():
            score[i] = score.get(i, 0) + v / len(words)
    return score, notes
