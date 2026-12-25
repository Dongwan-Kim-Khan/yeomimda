"""밈 카드 도구.

  meme.py search <낱말...> [--kind K] [--fresh]   상황·감정·이름으로 후보 찾기 (점수순 5개)
  meme.py show <id>                               카드 한 장 전체
  meme.py list [--kind K] [--status S]            목록
  meme.py index [--fresh]                        한 줄씩 전체 목록 (에이전트가 읽고 직접 고를 때)
  meme.py check                                   카드 형식 검사 (새 카드 넣은 뒤 꼭)
  meme.py fetch <id> [--out DIR]                  재료 가져오기: local 파일 복사 / urls 구간을 yt-dlp로 받기
  meme.py pick <장면 한 줄> [--n 3] [--no-sheet]  장면 밈·소리 밈·문구 밈에서 하나씩 골라 시트까지 (고르는 순서 2번을 한 번에)
  meme.py sheet <id...> [--out F]                 후보 비교 시트(장면 한 장 + 이름·뜻·원문) → 사용자에게 보여 주고 고르게
  meme.py lint <대본.txt>                         대본에 위험 태그 밈 이름·원문이 섞였나
  meme.py make <id> [--text 칸1 칸2 ...] [--caption 띠글자] [--out F] [--width 1080]
                                                  틀 재현: 빈 틀 + 글자 칸에 글자를 얹어 짤 PNG(움직이는 짤은 mp4). 글자 없이 부르면 칸 목록

카드는 ../cards/*.yaml. 실행: python scripts/meme.py ...
"""
import json, re, sys, shutil, subprocess, pathlib, argparse, urllib.request
import yaml
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import prefs                                 # 고르기 설정(local/prefs.json): 최근 쓴 밈·논란 인물·단골
import uses                                  # 쓴 기록은 사용자 쪽 파일(local/uses.json)

import note_names                            # 영상 설명에 올린 사람 이름이 남았나
import paths                                 # 경로 한 곳(scripts/paths.py): 원작자 프로젝트 안에선 지금 그대로, 밖에선 ~/.meme-cards
ROOT = paths.ROOT
CARDS = ROOT / "cards"
PROJECT = paths.PROJECT            # 원작자 작업 프로젝트 안일 때만 값, 아니면 None
CACHE = paths.CACHE                # 받은 재료 (git에 안 올림)

KINDS = {"scene", "image", "sound", "line", "format"}
STATUS = {"now", "steady", "classic", "stale"}
LAYOUTS = {"full", "hero", "band", "sticker", "audio_only"}
AUDIO = {"original", "none", "tts_ok"}
VERIFIED = {"local", "checked", "web", "memory"}
RISK = {"low", "mid", "high"}
TSTYLE = {"outline", "dark", "light"}     # template.boxes[].style
# 위험 태그: 빼지 않고 표시만 한다(사용자 12/14 "필터로 쓰고 싶은 사람은 쓰게").
# 검색·목록에서는 기본으로 숨기고 --allow politics,sexual 처럼 켠다. hate는 켜지 않는다(대본 검사 경고용).
TAGS = {"politics": "정치", "real-incident": "실제 사건", "sexual": "성적", "hate": "혐오"}


def tags_of(c):
    return set(c["risk"].get("tags") or [])


def visible(cs, allow, text=None):
    """위험 태그 카드는 기본 숨김. 단 이름·별명을 그대로 댄 카드는 ⚠ 표시와 함께 보인다(hate는 예외, 12/20)."""
    ok = set(filter(None, (allow or "").split(",")))
    return [c for c in cs if tags_of(c) <= ok or (text and "hate" not in tags_of(c) and name_bonus(c, text) >= 3)]
REQUIRED = ["id", "name", "kind", "origin", "fetch", "meaning", "emotion", "use_when",
            "swap", "edit", "tts", "era", "risk", "updated"]
STATUS_KO = {"now": "요즘", "steady": "스테디", "classic": "클래식", "stale": "낡음⚠"}


def load():
    out = []
    for p in sorted(CARDS.glob("*.yaml")):
        d = yaml.load(p.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
        d["_path"] = p
        out.append(uses.merge(d))
    return out


def text_of(c):
    parts = [c["id"], c["name"].get("ko", ""), c["name"].get("en", ""), c["meaning"],
             c["origin"].get("source") or "", c["origin"].get("line") or ""]
    parts += c.get("aliases", []) + c["emotion"] + c["use_when"]
    return " ".join(map(str, parts)).lower()


import re as _re


def _grams(t):
    t = _re.sub(r"[\s\W_]+", "", str(t)).lower()
    return {t[i:i + 2] for i in range(len(t) - 1)} or ({t} if t else set())


_SYN = None


def _words_cfg():
    """synonyms.json: 묶음(groups)·낱말 끝(endings)·건너뛸 말(stop)."""
    global _SYN
    if _SYN is None:
        import json
        f = ROOT / "synonyms.json"
        d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        syn = {}
        for g in d.get("groups", []):
            for w in g:
                syn.setdefault(_re.sub(r"\s+", "", w).lower(), set()).update(x for x in g if x != w)
        _SYN = (syn, sorted(d.get("endings", []), key=len, reverse=True), set(d.get("stop", [])), set(d.get("single_ok", [])))
    return _SYN


def synonyms(word):
    """synonyms.json 묶음에서 같은 묶음 낱말 (자기 자신 빼고)."""
    return _words_cfg()[0].get(_re.sub(r"\s+", "", word).lower(), set())


def stem(word):
    """낱말 끝(했다·해요·은·는…)을 한 번 뗀 말. 남는 게 두 글자 미만이면 그대로."""
    for e in _words_cfg()[1]:
        if word.endswith(e) and len(word) - len(e) >= 2:
            return word[: -len(e)]
    return word


def keywords(words):
    """대본 줄 낱말에서 건너뛸 말(진짜·너무…) 빼기."""
    _, _, stop, single = _words_cfg()
    keep = []
    for w in words:
        n = _re.sub(r"[\s\W_]+", "", w)
        if n in stop or (len(n) == 1 and n not in single):   # 한 글자(내·다·좀)는 거의 모든 카드에 들어 있다
            continue
        keep.append(w)
    return keep or [w for w in words if len(_re.sub(r"[\s\W_]+", "", w)) > 1] or list(words)


def score(c, words):
    """낱말마다 두 글자 조각이 칸에 얼마나 겹치나 (감정·쓸 때 3, 이름·뜻 2, 나머지 1)."""
    lab = c.get("labels") or {}
    fields = [(3, " ".join(c["emotion"] + c["use_when"] + (lab.get("situations") or []))),
              (2, " ".join([c["name"].get("ko") or "", c["name"].get("en") or ""] + (c.get("aliases") or []) + [c["meaning"] or ""]
                           + (lab.get("people") or []) + (lab.get("works") or []) + [v.get("text") or "" for v in c.get("variants") or []])),
              (1, " ".join(str(x or "") for x in [c["origin"].get("source"), c["origin"].get("line"), c["swap"]])) ]
    fg = [(w, _grams(t), t.lower()) for w, t in fields]
    def one(word):
        g = _grams(word)
        if len(word) == 1:      # 한 글자 낱말(돈·술)은 그대로 들어 있나만 본다
            return max((w for w, G, t in fg if word in t), default=0)
        return max(w * len(g & G) / len(g) for w, G, t in fg) if g else 0
    s = 0.0
    for word in keywords(words):   # 낱말 그대로, 끝 뗀 말 0.8배, 비슷한 말(synonyms.json) 절반
        st = stem(word)
        cand = [one(word)] + [0.5 * one(x) for x in synonyms(word)]
        if st != word:
            cand += [0.8 * one(st)] + [0.4 * one(x) for x in synonyms(st)]
        s += max(cand)
    s += {"now": 0.3, "steady": 0.2, "classic": 0.1, "stale": -1}[c["era"]["status"]]
    return s


def line(c, text=None):
    """카드 한 줄. text(장면)를 주면 '언제'에 그 장면과 가까운 3개만 보인다."""
    e = c["era"]["status"]
    v = c["origin"]["verified"]
    uw = (sys.modules["embed"].near_use(c, text, 3) if text and "embed" in sys.modules else None) or c["use_when"][:3]
    warn = {"memory": "  (기억뿐 — 원본 확인 필요)", "web": "  (문서 확인, 원본 장면 미확인)"}.get(v, "")
    if c["origin"].get("doubt"):
        warn += "  ⚠확인 못 한 점: " + c["origin"]["doubt"][:60]
    tg = "".join(f" ⚠{TAGS[t]}" for t in sorted(tags_of(c)) if t in TAGS)
    ru = recent_uses(c)
    if ru:
        warn += f"  ⏱최근 씀: {ru[0][0].strftime('%m/%d')} {ru[0][1]}"
    if c["id"] in prefs.load()["regulars"]:
        warn += "  ★단골"
    return (f"{c['id']:<22} {c['name']['ko']}  [{c['kind']}/{STATUS_KO[e]}/위험 {c['risk']['level']}{tg}]"
            f"\n    {c['meaning']}  — 언제: {' · '.join(uw)}{warn}")


def _norm(t):
    return _re.sub(r"[\s\W_]+", "", t or "").lower()


def name_bonus(c, text):
    """이름·별명을 그대로 댔으면 +3 (검색어 전체가 이름·별명 안에), 낱말 하나가 별명과 똑같으면 +2.
    12/14 사용자: '맛자욱'을 쳤는데 맛보기 한 느낌이 1위가 아님 → 사이트처럼 이름이 먼저."""
    names = [c["name"].get("ko") or "", c["name"].get("en") or ""] + [str(x) for x in c.get("aliases") or []]
    joined = _norm(" ".join(names))
    nq = _norm(text)
    if len(nq) >= 2 and nq in joined:
        return 3.0
    each = {_norm(x) for x in names}
    if any(len(_norm(w)) >= 2 and _norm(w) in each for w in text.split()):
        return 2.0
    return 0.0


LINK = 3.0      # 말 사전·꼬리표로 딱 이어진 카드의 가산 (이름을 그대로 댄 것과 같은 크기)


def search_cards(allc, words, kind=None, fresh=False, allow=None, limit=5, semantic=False):
    """검색 로직(출력 없음) → {"results": [{"card", "score"}], "semantic": bool, "read_as": [(친 말, 고쳐 읽은 말)], "matched": 이름·꼬리표로 맞은 게 있나}.
    낱말은 사이트와 같은 말 사전·꼬리표로도 찾는다(12/22: '똥개'에 "똥 먹는데 카레"가 나왔음). 장면 한 줄은 pick이 낫다."""
    if isinstance(words, str):
        words = words.split()
    text = " ".join(words)
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    import words as _w
    link, read_as = _w.links(allc, text, stem, _words_cfg()[2])
    if read_as:                              # 오타·초성은 고쳐 읽은 말로 처음부터 다시 찾는다 (뜻 검색도 'ㅇㅉㅌㅂ'이 아니라 '어쩔티비'로)
        fixed = dict(read_as)
        words = [w for t in _w.split(text) for w in fixed.get(t, t).split("·")]
        text = " ".join(words)
        link = _w.links(allc, text, stem, _words_cfg()[2])[0]
    tie = lambda c: LINK * link.get(c["id"], 0)
    if semantic:
        sc, sem = blend(allc, text, True)
        for c in allc:
            sc[c["id"]] += name_bonus(c, text) + tie(c)
        cs = visible(allc, allow, text)
        if kind:
            cs = [c for c in cs if c["kind"] == kind]
        if fresh:
            cs = [c for c in cs if c["era"]["status"] != "stale" or name_bonus(c, text)]
    else:
        cs = visible(allc, allow, text)
        if kind:
            cs = [c for c in cs if c["kind"] == kind]
        if fresh:   # 낡은 카드는 빼되, 이름을 그대로 댄 카드는 남긴다
            cs = [c for c in cs if c["era"]["status"] != "stale" or name_bonus(c, text)]
        sc = {c["id"]: score(c, words) + name_bonus(c, text) + tie(c) for c in cs}
        ks = {x.lower() for w in keywords(words) for x in (w, stem(w), *synonyms(w), *synonyms(stem(w))) if len(x) > 1}
        cs = [c for c in cs if link.get(c["id"]) or name_bonus(c, text) or any(k in text_of(c) for k in ks)]      # 한 낱말도 안 든 카드를 '요즘'이라는 이유로 내놓지 않는다
        sem = False
    ranked = sorted(cs, key=lambda c: -sc[c["id"]])
    items = ranked[:limit] if limit is not None else ranked
    return {"results": [{"card": c, "score": sc[c["id"]]} for c in items], "semantic": sem, "read_as": read_as,
            "matched": any(link.get(c["id"]) or name_bonus(c, text) for c in items)}


def cmd_search(a):
    res = search_cards(load(), a.words, kind=a.kind, fresh=a.fresh, allow=a.allow, limit=5, semantic=False)
    for a_, b_ in res["read_as"]:
        print(f"('{a_}' → '{b_}'로 찾음)")
    for item in res["results"]:
        print(f"{item['score']:4.1f}  " + line(item["card"]))
    if not res["results"]:
        print("맞는 카드가 없어요. 짧은 낱말로 바꾸거나, 장면이면 pick으로 찾아 보세요.")


GROUPS = [("장면·짤", {"scene", "image"}), ("소리", {"sound"}), ("문구·형식", {"line", "format"})]


ERA = {"now": 0.3, "steady": 0.2, "classic": 0.1, "stale": -1}


def blend(cards, text, use_sem=True):
    """카드마다 점수 {id: 점수}, 뜻 검색 썼나.
    모델(embed.py)이 있으면 뜻 점수(z) + 낱말 점수(0~1로 맞춤)×0.6 + 유행, 없으면 낱말 점수만."""
    words = text.split()
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    import embed as _e                       # 은어 → 쉬운 뜻 낱말도 같이 찾는다(12/20 '죽빵')
    words_x = words + [w.strip(",;()") for v in _e.slang_plain(text) for w in v.replace(",", " ").split() if len(w) >= 2]
    lex = {c["id"]: score(c, words_x) - ERA[c["era"]["status"]] for c in cards}
    Z = None
    if use_sem:
        sys.path.insert(0, str(pathlib.Path(__file__).parent))
        try:
            import embed
            Z = embed.zscores(cards, [text])
        except Exception as e:      # 모델·패키지 문제면 낱말 검색으로
            print(f"(뜻 검색 못 씀: {e})", file=sys.stderr)
    if Z is None:
        return {c["id"]: lex[c["id"]] + ERA[c["era"]["status"]] for c in cards}, False
    mx = max(max(lex.values()), 1e-6)
    w = 1.0 if len(words) == 1 else 0.6      # 낱말 하나(감정·상황)는 카드 감정 칸에 그대로 있는 게 더 믿을 만함
    return {c["id"]: float(Z[0][k]) + w * max(lex[c["id"]], 0) / mx + ERA[c["era"]["status"]] for k, c in enumerate(cards)}, True


import datetime as _dt

USED_RECENT, USED_OLD = 14, 45      # 최근 쓴 밈 감점: 14일 안 -2.5, 45일 안 -1.0 (12/20 사용자: 썼던 밈을 또 씀)
FOR_KINDS = {"carousel": {"image", "line", "format", "scene"}, "reel": set(KINDS)}


def recent_uses(c, days=USED_OLD):
    """our_uses 중 days일 안에 쓴 것 [(날짜, 편)]."""
    today, out = _dt.date.today(), []
    for u in c.get("our_uses") or []:
        try:
            d = _dt.date.fromisoformat(str(u.get("date"))[:10])
        except ValueError:
            continue
        if (today - d).days <= days:
            out.append((d, u.get("reel")))
    return sorted(out, reverse=True)


def use_penalty(c):
    r = recent_uses(c)
    if not r:
        return 0.0
    return 2.5 if (_dt.date.today() - r[0][0]).days <= USED_RECENT else 1.0


def issue_penalty(c):
    """원본 속 인물에게 확인된 큰 이슈(유죄·활동 중단)가 있으면 risk.person_issue: true → 뒤로 민다(지우지 않음, 12/22 사용자)."""
    return 2.5 if (c.get("risk") or {}).get("person_issue") else 0.0


def picture_penalty(c):
    """캐러셀(--for carousel)은 그림으로 넣을 수 있는 카드가 먼저다(12/22: 10줄 중 글자뿐인 대사·형식이 자주 1등이라 그대로 쓴 게 0개).
    짤 틀 0 · 시각 있는 원본 장면 0.2 · 링크만 0.7 · 그림 없음 1.2, 문구·형식 카드는 틀이 없으면 0.4 더. 이름으로 부른 카드엔 안 쓴다.
    더 세게 걸면 장면에 안 맞는 짤이 올라온다(10줄로 맞춤)."""
    t = c.get("template")
    if isinstance(t, dict) and (t.get("file") or t.get("url")):
        return 0.0
    urls = [u for u in c["fetch"].get("urls") or [] if isinstance(u, dict)]
    p = 0.2 if any(u.get("start") not in (None, "") for u in urls) else 0.7 if urls else 1.2
    return p + (0.4 if c["kind"] in ("line", "format") else 0.0)


def region(c):
    return c["origin"].get("region") or "kr"


def kgroup(c):
    return next(label for label, kinds in GROUPS if c["kind"] in kinds)


def rank_line(allc, text, a):
    """한 줄 → (순위 카드들, 점수 {id: 점수}, 재순위 로짓 {id: 로짓}, 재순위 했나, 뜻 검색 썼나).
    pick·auto·scan이 같이 쓴다. a: allow, recent·issue(keep/back/hide, 없으면 prefs 설정), allow_used(=recent keep), for_, fast, no_sem."""
    sc, sem = blend(allc, text, not getattr(a, "no_sem", False))
    first = dict(sc)            # 감점·이름 가산 전 점수 (재순위 점수에 조금 섞는다)
    named = lambda c: name_bonus(c, text) > 0
    pf = prefs.load()
    recent = getattr(a, "recent", None) or ("keep" if getattr(a, "allow_used", False) else pf["recent"])
    issue = getattr(a, "issue", None) or pf["issue"]
    regular = set(pf["regulars"])
    # 이름을 댄 카드·단골은 최근에 썼어도 그대로
    use_pen = lambda c: 0.0 if recent == "keep" or c["id"] in regular or named(c) else use_penalty(c)
    iss_pen = lambda c: 0.0 if issue == "keep" or named(c) else issue_penalty(c)
    held = lambda c: use_pen(c) + iss_pen(c)
    dropped = lambda c: (recent == "hide" and use_pen(c) > 0) or (issue == "hide" and iss_pen(c) > 0)
    for c in allc:              # 이름·별명을 그대로 댔으면 그 카드가 맨 위 (낡은 카드여도, 최근에 썼어도)
        sc[c["id"]] += name_bonus(c, text)
        sc[c["id"]] -= held(c)
    for_ = getattr(a, "for_", None)
    kinds = FOR_KINDS[for_] if for_ else set(KINDS)
    pic = (lambda c: 0.0 if named(c) else picture_penalty(c)) if for_ == "carousel" else (lambda c: 0.0)
    for c in allc:
        sc[c["id"]] -= pic(c)
    cs = [c for c in visible(allc, getattr(a, "allow", None), text) if (c["era"]["status"] != "stale" or named(c)) and c["kind"] in kinds and not dropped(c)]
    ranked = sorted(cs, key=lambda c: -sc[c["id"]])
    logit, reranked = {}, False
    if ranked and sem and not getattr(a, "fast", False):      # 상위 40장을 재순위(12/20 채점: 1등 적중 8→14/30, 줄당 약 9초)
        import embed
        # 후보 40장은 '최근 씀·인물 이슈' 감점 전 점수로 뽑는다. 감점 뒤에 뽑으면 딱 맞는 카드가 뒤로 밀리는 게 아니라 아예 빠지고
        # 엉뚱한 카드가 1등이 됐다(12/22). 감점은 아래 재순위 점수에서 한 번만.
        top = sorted(cs, key=lambda c: -(sc[c["id"]] + held(c)))[:40]
        rest = [c for c in ranked if c not in top]
        z, lg = embed.final_scores(text, top, [first[c["id"]] for c in top])
        if lg is not None:
            for k, c in enumerate(top):
                logit[c["id"]] = float(lg[k])
                sc[c["id"]] = 10 + float(z[k]) + name_bonus(c, text) - held(c) - pic(c)
            ranked = sorted(top, key=lambda c: -sc[c["id"]]) + rest
            reranked = True
    return ranked, sc, logit, reranked, sem


def pick_options(allc, text, a=None):
    """장면 한 줄 → 선택지 3개 + 더 보기 (출력 없음).
    → {"options": [{"tag", "why", "card", "score"}], "more": [{"card", "score"}], "reranked": bool, "sem": bool}."""
    if a is None:
        a = argparse.Namespace(allow=None, allow_used=False, for_=None, fast=False, no_sem=False, n=3)
    ranked, sc, _lg, reranked, sem = rank_line(allc, text, a)
    if not ranked:
        return {"options": [], "more": [], "reranked": reranked, "sem": sem}
    best = sc[ranked[0]["id"]]
    near = (lambda c: sc[c["id"]] >= best - 1.5) if sem else (lambda c: sc[c["id"]] >= 0.5 * best)
    o1 = ranked[0]
    o2 = None
    if len(ranked) > 1:
        o2 = (next((c for c in ranked[1:] if region(c) != region(o1) and near(c)), None)
              or next((c for c in ranked[1:] if kgroup(c) != kgroup(o1) and near(c)), None) or ranked[1])
    o3 = None
    if len(ranked) > 2:
        o3 = (next((c for c in ranked if c not in (o1, o2) and kgroup(c) not in {kgroup(o1), kgroup(o2)} and near(c)), None)
              or next((c for c in ranked if c not in (o1, o2) and c["era"]["status"] == "now" and near(c)), None)
              or next((c for c in ranked if c not in (o1, o2)), None))
    opts = [c for c in (o1, o2, o3) if c is not None]
    why = {o1["id"]: "1등"}
    if o2 is not None:
        why[o2["id"]] = "다른 나라 쪽" if region(o2) != region(o1) else "다른 종류"
    if o3 is not None:
        why[o3["id"]] = ("다른 종류" if kgroup(o3) not in {kgroup(o1), kgroup(o2)}
                         else ("요즘 밈" if o3["era"]["status"] == "now" else "다음 순위"))
    n = getattr(a, "n", 3)
    more = [c for c in ranked if c not in opts][: max(0, n - 3) if n > 3 else 6]
    return {
        "options": [{"tag": tag, "why": why[c["id"]], "card": c, "score": sc[c["id"]]} for tag, c in zip("ABC", opts)],
        "more": [{"card": c, "score": sc[c["id"]]} for c in more],
        "reranked": reranked,
        "sem": sem,
    }


def cmd_pick(a):
    """장면 한 줄 → 사용자에게 보일 선택지 3개(A 1등 / B 다른 나라 쪽 / C 다른 종류·요즘) + 더 보기.
    최근에 쓴 밈은 감점하고 표시한다. 고른 뒤 meme.py use <id> --reel <편>."""
    text = " ".join(a.words)
    res = pick_options(load(), text, a)
    if not res["options"]:
        sys.exit("후보 없음")
    sem, reranked = res["sem"], res["reranked"]
    print(("(뜻 검색 여러 벡터 + 낱말" + (" + 재순위)" if reranked else ")")) if sem else "(낱말 검색만 — 뜻 검색은 embed.py get)")
    print("선택지 — 사용자에게 셋 다 보이고 고르게 한다 (1등만 가져오지 않는다):")
    for opt in res["options"]:
        c = opt["card"]
        print(f"{opt['tag']}. [{opt['why']} · {'한국' if region(c) == 'kr' else '해외'}] {opt['score']:4.1f}  " + line(c, text))
        if c.get("avoid"):
            print("    피할 때: " + " / ".join(map(str, c["avoid"])))
    if res["more"]:
        print("더 보기: " + " · ".join(f"{m['card']['id']}({m['card']['name']['ko']}, {'한' if region(m['card']) == 'kr' else '해'}, {m['score']:.1f})" for m in res["more"]))
    print("→ 고르면: meme.py use <id> --reel \"<편>\" (최근 쓴 밈은 다음 고르기에서 뒤로 밀린다)")
    if not a.no_sheet:
        a.ids, a.out, a.cols = [opt["card"]["id"] for opt in res["options"]], None, 3
        cmd_sheet(a)


def _lines_of(a):
    """줄 목록: 인자 여러 개(줄마다 따옴표) 또는 --file(한 줄에 하나, #으로 시작하면 건너뜀)."""
    out = [s.strip() for s in (a.lines or []) if s.strip()]
    if a.file:
        out += [s.strip() for s in pathlib.Path(a.file).read_text(encoding="utf-8").splitlines() if s.strip() and not s.strip().startswith("#")]
    if not out:
        sys.exit("줄이 없음 — 인자로 주거나 --file")
    return out


def cmd_scan(a):
    """여러 줄 한 번에 → 줄마다 상위 k장 + 재순위 로짓 (빈 곳 찾기·점검용). --json이면 파일로도."""
    import json as _json
    allc = load()
    res = []
    for text in _lines_of(a):
        ranked, sc, lg, rr, _ = rank_line(allc, text, a)
        top = ranked[: a.k]
        res.append({"line": text, "top": [{"id": c["id"], "name": c["name"]["ko"], "kind": c["kind"], "region": region(c),
                                           "logit": round(lg.get(c["id"], float("nan")), 2), "score": round(sc[c["id"]], 2),
                                           "meaning": c.get("meaning")} for c in top]})
        best = lg.get(top[0]["id"]) if top else None
        flag = "" if best is None else ("  ← 없음" if best < AUTO_MIN_LOGIT else "  ← 약함" if best < AUTO_WEAK_LOGIT else "")
        print(f"\n▶ {text}" + (f"   (1등 로짓 {best:.2f})" if best is not None else "") + flag)
        for c in top:
            print(f"   {lg.get(c['id'], float('nan')):6.2f}  {c['id']}  {c['name']['ko']}  [{c['kind']}·{'한' if region(c) == 'kr' else '해'}]  {str(c.get('meaning') or '')[:50]}")
    if a.json:
        pathlib.Path(a.json).write_text(_json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n저장: {a.json}")


AUTO_MIN_LOGIT = -7.5       # 재순위 1등 로짓이 이보다 낮으면 '맞는 밈 없음'으로 비움
AUTO_WEAK_LOGIT = -5.5      # 이보다 낮으면 '약함' 표시 → 카드 뜻을 읽고 안 맞으면 비운다
# 12/20 채점 30줄: 1등 로짓과 맞음 점수(0~2)의 관계가 약하다(-7점대에도 2점, -5점대에도 0점). 로짓만으로 자르면 맞는 것도 버려서
# 확실히 없는 줄만 비우고, 애매한 줄은 표시해 사람이(에이전트가) 뜻을 읽고 거른다.


def auto_choose(allc, lines, a=None):
    """오토 모드 고르기 로직(출력 없음).
    → [{"line", "pick", "alt", "note", "weak": bool, "empty_reason", "score", "logit", "sem": bool, "reranked": bool}]."""
    if a is None:
        a = argparse.Namespace(allow=None, allow_used=False, for_=None, fast=False, no_sem=False, min_logit=AUTO_MIN_LOGIT)
    min_logit = getattr(a, "min_logit", AUTO_MIN_LOGIT)
    chosen, rows = [], []
    for text in lines:
        ranked, sc, lg, rr, sem = rank_line(allc, text, a)
        if not ranked:
            rows.append({"line": text, "pick": None, "alt": None, "note": "후보 없음",
                         "weak": False, "empty_reason": "후보 없음", "score": None, "logit": None,
                         "sem": sem, "reranked": rr})
            continue
        if rr and lg.get(ranked[0]["id"], 0) < min_logit and not name_bonus(ranked[0], text):
            reason = f"맞는 밈 없음 (1등 {ranked[0]['id']} 로짓 {lg[ranked[0]['id']]:.1f})"
            rows.append({"line": text, "pick": None, "alt": ranked[0], "note": reason,
                         "weak": False, "empty_reason": reason, "score": None, "logit": lg.get(ranked[0]["id"]),
                         "sem": sem, "reranked": rr})
            continue
        def adj(c):
            s = sc[c["id"]]
            # 캐러셀은 장마다 그림이 있어야 하니 짤이 이어져도 깎지 않는다
            if chosen and kgroup(c) == kgroup(chosen[-1]) and not (getattr(a, "for_", None) == "carousel" and c["kind"] in ("image", "scene")):
                s -= 0.7
            if len(chosen) >= 2 and region(chosen[-1]) == region(chosen[-2]) == region(c):
                s -= 0.5
            return s
        pool = [c for c in ranked[:15] if c not in chosen and (not rr or c["id"] in lg)]
        if not pool:
            rows.append({"line": text, "pick": None, "alt": None, "note": "후보 없음",
                         "weak": False, "empty_reason": "후보 없음", "score": None, "logit": None,
                         "sem": sem, "reranked": rr})
            continue
        pool.sort(key=lambda c: -adj(c))
        pick, alt = pool[0], (pool[1] if len(pool) > 1 else None)
        chosen.append(pick)
        note = f"로짓 {lg[pick['id']]:.1f}" if pick["id"] in lg else f"점수 {sc[pick['id']]:.1f}"
        weak = bool(pick["id"] in lg and lg[pick["id"]] < AUTO_WEAK_LOGIT)
        if weak:
            note += "  ⚠약함 — 뜻 읽고 안 맞으면 비우기"
        rows.append({"line": text, "pick": pick, "alt": alt, "note": note,
                     "weak": weak, "empty_reason": None, "score": sc[pick["id"]], "logit": lg.get(pick["id"]),
                     "sem": sem, "reranked": rr})
    return rows


def cmd_auto(a):
    """오토 모드: 장면 줄 여러 개 → 줄마다 밈 하나를 알아서 고른다(사용자에게 묻지 않음).
    - 같은 편 안에서 같은 밈 두 번 금지, 최근 쓴 밈 감점(pick과 같음)
    - 바로 앞 고른 것과 같은 종류 묶음이면 -0.7, 앞 두 개가 같은 나라 쪽이면 -0.5 → 한 가지만 몰리지 않게
    - 재순위 1등 로짓이 AUTO_MIN_LOGIT보다 낮으면 그 줄은 '맞는 밈 없음'(억지로 넣지 않음)
    - --use와 --reel이면 고른 것을 our_uses에 기록"""
    allc = load()
    lines = _lines_of(a)
    rows = auto_choose(allc, lines, a)
    chosen = [r["pick"] for r in rows if r["pick"]]
    print("오토 모드 — 줄마다 하나씩 골랐음 (같은 밈 두 번 금지, 종류·나라 섞기, 약하면 비움)")
    for k, r in enumerate(rows, 1):
        text, pick, alt, note = r["line"], r["pick"], r["alt"], r["note"]
        print(f"\n{k}. {text}")
        if pick:
            print(f"   → {pick['id']}  {pick['name']['ko']}  [{pick['kind']}·{'한국' if region(pick) == 'kr' else '해외'}]  {note}")
            print(f"      {str(pick.get('meaning') or '')[:70]}")
            if pick.get("avoid"):
                print("      피할 때: " + " / ".join(map(str, pick["avoid"]))[:120])
            if alt:
                print(f"      (바꿀 거면: {alt['id']} {alt['name']['ko']})")
        else:
            print(f"   → 비움 — {note}")
    if a.use:
        if not a.reel:
            sys.exit("--use는 --reel과 같이")
        for r in rows:
            if r["pick"]:
                cmd_use(argparse.Namespace(id=r["pick"]["id"], reel=a.reel, note="auto: " + r["line"][:40]))
    if chosen and not a.no_sheet:
        a.ids, a.out, a.cols = [c["id"] for c in chosen], None, min(4, len(chosen))
        cmd_sheet(a)


def cmd_use(a):
    """쓴 기록 한 줄 더한다 → local/uses.json (카드 파일은 건드리지 않음 — 카드는 공유, 기록은 개인)."""
    c = next((c for c in load() if c["id"] == a.id), None)
    if not c:
        sys.exit(f"없는 id: {a.id}")
    uses.record(a.id, a.reel, a.note or "")
    print(f"기록: {a.id} ← {a.reel} ({_dt.date.today()})")


def get_card(allc, card_id):
    """id로 카드 한 장 찾기(없으면 None)."""
    return next((c for c in allc if c["id"] == card_id), None)


def cmd_show(a):
    c = get_card(load(), a.id)
    if not c:
        sys.exit(f"없는 id: {a.id}")
    print(c["_path"].read_text(encoding="utf-8"))
    t = c.get("template")
    if t:
        bx = [b.get("name") or "?" for b in t.get("boxes") or []]
        print("# 틀 재현:", " / ".join(f"{i}.{n}" for i, n in enumerate(bx, 1)) if bx
              else f"칸 없음(반응 짤, --caption {t.get('caption') or 'bottom'} 띠)",
              "· 움직이는 짤(mp4)" if t.get("animated") else "", f"→ meme.py make {c['id']}")


def cmd_list(a):
    for c in visible(load(), a.allow):
        if a.kind and c["kind"] != a.kind:
            continue
        if a.status and c["era"]["status"] != a.status:
            continue
        print(line(c))


def cmd_index(a):
    for c in visible(load(), a.allow):
        if a.fresh and c["era"]["status"] == "stale":
            continue
        al = [str(x) for x in (c.get("aliases") or [])][:4]
        who = str(c["origin"].get("who") or "")
        nm = c["name"]["ko"] + (f" ({', '.join(al)})" if al else "") + (f" [{who}]" if who and len(who) <= 20 else "")
        timed = any(isinstance(u, dict) and u.get("start") is not None for u in (c.get("fetch") or {}).get("urls") or [])
        print(f"{c['id']} | {nm} | {c['kind']}/{STATUS_KO[c['era']['status']]}{'/▶' if timed else ''} | {c['meaning']} | "
              f"{', '.join(c['emotion'])} | {'; '.join(c['use_when'])}")


LABELS = {"people", "works", "situations", "see", "topic", "from", "find"}
WORD_KEYS = {"head", "same", "kind", "near", "en", "work"}


def check_words():
    """사이트 검색의 말 사전(search_words.json) 모양 검사."""
    import json
    f = ROOT / "search_words.json"
    if not f.exists():
        return []
    try:
        groups = json.loads(f.read_text(encoding="utf-8"))["groups"]
    except (ValueError, KeyError, TypeError) as e:
        return [f"search_words.json: 읽을 수 없음 ({e}). 줄 끝 쉼표와 따옴표를 보세요"]
    errs, heads = [], {}
    for g in groups:
        h = g.get("head") if isinstance(g, dict) else None
        if not h:
            errs.append(f"search_words.json: head 없는 묶음 {str(g)[:60]}")
            continue
        ws = {w.strip() for w in str(g.get("same") or "").split(",") if w.strip()}
        if both := heads.get(h, set()) & ws:                  # '배'(탈것·몸)처럼 뜻이 다른 말은 두 묶음이어도 된다
            errs.append(f"search_words.json: '{h}' 묶음이 두 번 있고 {sorted(both)[:3]}도 겹침. 하나로 합치세요")
        heads[h] = heads.get(h, set()) | ws
        if bad := set(g) - WORD_KEYS:
            errs.append(f"search_words.json: '{h}'에 모르는 칸 {sorted(bad)} (허용: {sorted(WORD_KEYS)})")
    return errs


def check_topics(ids):
    """site_topics.json(모음 페이지 규칙): 주소가 겹치거나, 묶음 이름·카드 id가 틀린 곳."""
    p = ROOT / "site_topics.json"
    if not p.exists():
        return []
    d, errs, seen = json.loads(p.read_text(encoding="utf-8")), [], set()
    for t in d["topics"]:
        s = t.get("slug", "?")
        if s in seen or not re.fullmatch(r"[a-z0-9-]+", s):
            errs.append(f"site_topics.json: slug '{s}' 가 겹치거나 영어 소문자·숫자·'-' 가 아님")
        seen.add(s)
        errs += [f"site_topics.json {s}: '{k}' 비어 있음" for k in ("name", "lead", "rule") if not t.get(k)]
        if t.get("group") not in d["groups"]:
            errs.append(f"site_topics.json {s}: groups에 없는 묶음 '{t.get('group')}'")
        errs += [f"site_topics.json {s}: 없는 카드 '{i}' ({k})" for k in ("skip", "top") for i in t.get(k) or [] if i not in ids]
        errs += [f"site_topics.json {s}: 없는 카드 '{i}' (rule.ids)" for i in (t.get("rule") or {}).get("ids") or [] if i not in ids]
        errs += [f"site_topics.json {s}: '{i}' 가 skip과 top에 다 있음" for i in set(t.get("skip") or []) & set(t.get("top") or [])]
    return errs


# 카드 글은 사이트의 밈 페이지에 그대로 나온다(12/23) → 우리끼리만 통하는 말이 남아 있으면 막는다
WORKNOTE = _re.compile(r"외부 제출|큼라|\(인스타공백\)|\bKYM\b|\bycs\b|\bTA #\d|\((?:앞부분만|src 없음)\)|^같은 (?:글|기사|뉴스레터)\s*:|나무위키 \d|카드 (?:원문|메모)|lint")


# labels.people에 공인이 아닌 사람의 신상이 딸려 오는 흔한 모양
PRIVATE_LABEL = _re.compile(r"본명|업로더|게시자|재학 중|재학생|출연 학생|프로필 소개|교장\)|순경|\d년생|인스타 @")


def visitor_text(c):
    """방문자에게 보이는 칸: (칸 이름, 글)"""
    o = c["origin"]
    yield from (("meaning", c.get("meaning")), ("explain", c.get("explain")), ("risk.note", c["risk"].get("note")))
    yield from ((f"origin.{k}", o.get(k)) for k in ("source", "who", "line", "look", "doubt"))
    yield from ((f"{k}[{i}]", x) for k in ("use_when", "avoid", "use_when_en", "avoid_en") for i, x in enumerate(c.get(k) or []))
    yield from ((f"variants[{i}].{k}", v.get(k)) for i, v in enumerate(c.get("variants") or []) for k in ("note", "note_en"))


def check_visitor(c, p):
    errs = []
    if not tags_of(c):                # 위험 태그 카드는 페이지가 없다
        errs += [f"{p}: {k}에 작업 메모처럼 보이는 말: {str(x)[:60]}" for k, x in visitor_text(c) if x and WORKNOTE.search(str(x))]
        errs += [f"{p}: avoid는 '피할 일'을 적는 칸이라 '~하지 않기·금지·피하기'로 끝내면 뜻이 뒤집힘: {x[:60]}" for x in c.get("avoid") or [] if _re.search(r"(?:않기|금지|피하기)$", x)]
    errs += [f"{p}: labels.people에 보통 사람의 이름·신상으로 보이는 말: {x} (공인·창작자가 아니면 뺀다)"
             for x in (c.get("labels") or {}).get("people") or [] if PRIVATE_LABEL.search(str(x))]
    errs += [f"{p}: 영상 설명에 올린 사람 이름으로 보이는 앞머리: {str(u['note'])[:50]} (공식·방송사가 아니면 뺀다 → scripts/note_names.py --write)"
             for u in (c.get("fetch") or {}).get("urls") or [] if note_names.clean(u.get("note")) != u.get("note")]
    if c.get("explain") and not 30 <= len(c["explain"]) <= 220:
        errs.append(f"{p}: explain은 30~220자 (지금 {len(c['explain'])}자)")
    links = [("origin.src", c["origin"].get("src")), ("origin.src2", c["origin"].get("src2"))] + [(f"variants[{i}].src", v.get("src")) for i, v in enumerate(c.get("variants") or [])]
    return errs + [f"{p}: {k}는 링크 하나만: {str(u)[:80]}" for k, u in links if u and not _re.fullmatch(r"https?://\S+", str(u))]


def cmd_check(a):
    errs, ids = check_words(), set()
    for c in load():
        p = c["_path"].name
        for k in REQUIRED:
            if k not in c or c[k] in (None, "", []):
                errs.append(f"{p}: '{k}' 비어 있음")
        if c.get("id") != c["_path"].stem:
            errs.append(f"{p}: id와 파일 이름이 다름")
        if c.get("id") in ids:
            errs.append(f"{p}: id 중복")
        ids.add(c.get("id"))
        for val, allowed, name in [(c.get("kind"), KINDS, "kind"), (c["era"].get("status"), STATUS, "era.status"),
                                   (c["edit"].get("layout"), LAYOUTS, "edit.layout"), (c["edit"].get("audio"), AUDIO, "edit.audio"),
                                   (c["origin"].get("verified"), VERIFIED, "origin.verified"), (c["risk"].get("level"), RISK, "risk.level")]:
            if val not in allowed:
                errs.append(f"{p}: {name}={val!r} (허용: {sorted(allowed)})")
        bad = tags_of(c) - set(TAGS)
        if bad:
            errs.append(f"{p}: risk.tags {sorted(bad)} (허용: {sorted(TAGS)})")
        lab = c.get("labels") or {}
        if bad := set(lab) - LABELS:
            errs.append(f"{p}: labels에 모르는 칸 {sorted(bad)} (허용: {sorted(LABELS)})")
        errs += [f"{p}: labels.{k}는 짧은 말 목록이어야 함" for k, v in lab.items()
                 if not isinstance(v, list) or any(not isinstance(x, str) or not x.strip() for x in v)]
        loc = c["fetch"].get("local")
        if loc and PROJECT is not None and not (PROJECT / loc).exists():
            errs.append(f"{p}: local 파일 없음 {loc}")
        for u in c["fetch"].get("urls") or []:
            if not isinstance(u, dict) or "url" not in u:
                errs.append(f"{p}: urls 항목은 {{url, start, end, note}}")
        errs += check_visitor(c, p)
    errs += check_topics(ids)
    print("\n".join(errs) if errs else f"OK — 카드 {len(ids)}장")
    sys.exit(1 if errs else 0)


def fetch_clip(c, out_dir=None, capture=False, log=None):
    """카드 재료 가져오기(출력 없음 모드 지원).
    → {"ok": bool, "status": str, "path": str | None, "source": str | None, ...}."""
    cid = c["id"]
    out = pathlib.Path(out_dir) if out_dir else CACHE / cid
    out.mkdir(parents=True, exist_ok=True)
    emit = log or (lambda *args: None)
    f = c["fetch"]
    if f.get("local"):
        src = PROJECT / f["local"] if PROJECT is not None else None
        if src is None or not src.exists():
            return {"ok": False, "status": "missing_local", "path": None, "error": f"로컬 파일 없음: {f['local']}"}
        dst = out / src.name
        shutil.copy2(src, dst)
        emit("복사:", dst)
        return {"ok": True, "status": "local_copied", "path": str(dst), "source": str(src), "note": ""}
    if not f.get("urls"):
        emit("받을 링크·시각이 아직 없음. 검색어:", ", ".join(f.get("query") or []))
        emit("→ 원본(공식 채널 우선)을 찾아 카드 fetch.urls에 {url, start, end, note}로 적은 뒤 다시 실행.")
        return {"ok": False, "status": "no_urls", "path": None,
                "error": "받을 링크·시각이 아직 없음", "query": list(f.get("query") or [])}

    def get_direct():
        for i, u in enumerate(u for u in f["urls"] if "giphy.com/media/" in u["url"] or u["url"].endswith(".mp4")):
            dst = out / f"{cid}_gif{i}.mp4"  # GIPHY 등 짧은 원본 파일은 통째로 (짤 자체가 원형)
            try:
                req = urllib.request.Request(u["url"], headers={"User-Agent": "Mozilla/5.0"})
                dst.write_bytes(urllib.request.urlopen(req, timeout=30).read())
                emit("받음:", dst, "|", u.get("note") or "")
                return {"ok": True, "status": "direct", "path": str(dst), "source": u["url"], "note": u.get("note") or ""}
            except Exception as e:
                emit("실패:", u["url"], e)
        return None

    timed = [u for u in f["urls"] if u.get("start")]
    if c["kind"] == "image" or not timed:
        res = get_direct()
        if res:
            return res
    if not timed:
        emit("링크는 있는데 시각(start/end)이 없음 → 영상을 열어 장면 시각을 카드에 적은 뒤 다시 실행:")
        for u in f["urls"]:
            emit("  ", u["url"])
        return {"ok": False, "status": "no_timestamps", "path": None,
                "error": "링크는 있는데 시각(start/end)이 없음", "urls": [u["url"] for u in f["urls"]]}
    if not shutil.which("yt-dlp"):
        return {"ok": False, "status": "no_yt_dlp", "path": None,
                "error": "yt-dlp가 설치되어 있지 않습니다. `pip install yt-dlp`로 설치한 뒤 다시 시도하세요."}
    last_err = ""
    for i, u in enumerate(timed):
        sec = f"*{u.get('start', '0')}-{u.get('end', u.get('start', '0'))}"
        cmd = ["yt-dlp", "--js-runtimes", "node", "--retries", "5", "--fragment-retries", "5",
               "--download-sections", sec, "--force-keyframes-at-cuts",
               "-f", "bv*[height<=1080]+ba/b", "-o", str(out / f"{cid}_{i}.%(ext)s"), u["url"]]
        emit(" ".join(cmd))
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace") if capture else subprocess.run(cmd)
        if r.returncode == 0:
            emit("받음 → 첫 프레임을 열어 카드 origin.look과 같은 장면인지 눈으로 확인할 것")
            files = [p for p in sorted(out.glob(f"{cid}_{i}.*")) if p.suffix not in (".part", ".ytdl")]
            path = str(files[0]) if files else str(out)
            return {"ok": True, "status": "downloaded", "path": path, "source": u["url"],
                    "start": str(u.get("start") or ""), "end": str(u.get("end") or ""), "note": u.get("note") or ""}
        if capture and r.stderr:
            last_err = r.stderr.strip()[-400:]
    res = get_direct()
    if res:
        return res
    return {"ok": False, "status": "all_failed", "path": None,
            "error": "모든 링크 실패 → 카드 urls 고치기" + (f" ({last_err})" if last_err else "")}


def cmd_fetch(a):
    c = get_card(load(), a.id)
    if not c:
        sys.exit(f"없는 id: {a.id}")
    res = fetch_clip(c, out_dir=a.out, capture=False, log=print)
    if res["status"] == "all_failed":
        sys.exit("모든 링크 실패 → 카드 urls 고치기")
    if res["status"] in ("no_yt_dlp", "missing_local"):
        sys.exit(res["error"])


def cmd_config(a):
    """고르기 설정 보기·바꾸기 (local/prefs.json)."""
    by = {c["id"]: c for c in load()}
    k, v = a.key, list(a.values)
    if k in ("recent", "issue") and v:
        if len(v) != 1 or v[0] not in prefs.MODES:
            sys.exit(f"config {k} keep|back|hide (그대로·뒤로·빼기)")
        prefs.update(**{k: v[0]})
    elif k == "regular" and v:
        if v[0] not in ("add", "remove") or len(v) < 2:
            sys.exit("config regular add|remove <id>...")
        if v[0] == "add" and (bad := [x for x in v[1:] if x not in by]):
            sys.exit("없는 id: " + ", ".join(bad))
        prefs.update(**{v[0]: v[1:]})
    d = prefs.load()
    print(f"최근 쓴 밈(recent): {prefs.MODE_KO[d['recent']]}  ·  논란 인물 밈(issue): {prefs.MODE_KO[d['issue']]}")
    print("단골 밈(regular): " + (" · ".join(f"{x}({by[x]['name']['ko']})" if x in by else x for x in d["regulars"]) or "없음"))
    print(f"바꾸기: config recent keep|back|hide · config issue keep|back|hide · config regular add|remove <id>…  ({prefs.PREFS})")


def make_card_image(c, texts=None, caption=None, out=None, width=1080, quiet=False):
    """틀에 글자를 얹어 이미지/mp4 경로(Path)를 돌려준다. quiet=True면 stdout 차단 + SystemExit을 ValueError로."""
    import contextlib, io, make_meme
    if not quiet:
        return make_meme.make(c, texts or [], caption, out, width)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            return make_meme.make(c, texts or [], caption, out, width)
    except SystemExit as e:
        raise ValueError(str(e)) from e


def cmd_make(a):
    import make_meme
    c = get_card(load(), a.id)
    if not c:
        sys.exit(f"없는 id: {a.id}")
    if not a.text and not a.caption:
        make_meme.show_boxes(c)
        return
    make_card_image(c, a.text or [], a.caption, a.out, a.width, quiet=False)
    if a.reel:
        a.note = a.note or "make"
        cmd_use(a)


def cmd_lint(a):
    """대본(텍스트 파일)에 위험 태그 밈의 이름·별명·원문이 들어 있으면 알려 준다."""
    text = pathlib.Path(a.file).read_text(encoding="utf-8")
    flat = _re.sub(r"\s+", "", text)
    found = 0
    for c in load():
        if not tags_of(c):
            continue
        keys = [c["name"].get("ko"), c["name"].get("en"), c["origin"].get("line")] + (c.get("aliases") or [])
        for k in filter(None, keys):
            k2 = _re.sub(r"\s+", "", str(k))
            if len(k2) >= 2 and k2 in flat:
                found += 1
                print(f"⚠ '{k}' → {c['id']} ({', '.join(TAGS.get(t, t) for t in sorted(tags_of(c)))}): {c['risk'].get('note') or ''}")
                break
    print("위험 태그 밈 없음" if not found else f"{found}개 확인 필요")


# ---------- 후보 비교 시트 ----------
THUMBS = CACHE / "_thumbs"
FONT_DIR = (PROJECT / "work" / "fonts") if PROJECT is not None else ROOT / "fonts"


def _yt_id(url):
    m = _re.search(r"(?:youtu\.be/|v=|shorts/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def _secs(t):
    if t in (None, ""):
        return None
    sec = 0.0
    for part in str(t).split(":"):
        sec = sec * 60 + float(part)
    return sec


def _frame(src, at, dst):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", str(src), "-frames:v", "1",
                        "-vf", "scale=640:-2", str(dst)], capture_output=True)
    return r.returncode == 0 and dst.exists()


def thumb(c):
    """카드 한 장의 대표 장면 → cache/_thumbs/<id>.jpg (있으면 그대로). 순서: 받은 재료 > 시각 있는 원본 > GIPHY > 유튜브 표지."""
    THUMBS.mkdir(parents=True, exist_ok=True)
    dst = THUMBS / f"{c['id']}.jpg"
    if dst.exists():
        return dst, "저장된 장면"
    cover = THUMBS / f"{c['id']}_cover.jpg"   # 표지는 따로 둬서, 다음번에 장면 뽑기를 다시 해 본다
    loc = c["fetch"].get("local")
    tf = (c.get("template") or {}).get("file")           # 짤 카드는 빈 틀(글자 박힌 원본 포함)이 곧 장면
    tfp = paths.resolve_rel(tf) if tf else None
    files = ([tfp] if tfp else []) +             ([PROJECT / loc] if loc and PROJECT is not None and (PROJECT / loc).exists() else []) +         (sorted((CACHE / c["id"]).glob("*")) if (CACHE / c["id"]).exists() else [])
    for f in files:
        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
            shutil.copy2(f, dst) if f.suffix.lower() in (".jpg", ".jpeg") else _frame(f, 0, dst)
            return dst, "받은 재료"
        if f.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov") and _frame(f, 0.6, dst):
            return dst, "받은 재료"
    urls = c["fetch"].get("urls") or []
    for u in urls:   # 시각 있는 원본: 장면 가운데 1초만 받아 한 프레임
        vid, st = _yt_id(u["url"]), _secs(u.get("start"))
        if vid and st is not None:
            mid = (st + (_secs(u.get("end")) or st + 2)) / 2
            tmp = THUMBS / f"{c['id']}_clip"
            subprocess.run(["yt-dlp", "--js-runtimes", "node", "-q", "--no-warnings", "-f", "b[height<=480]/bv*[height<=480]/18/b",
                            "--download-sections", f"*{mid:.1f}-{mid + 1:.1f}", "-o", str(tmp) + ".%(ext)s", u["url"]],
                           capture_output=True, timeout=180)
            for f in THUMBS.glob(f"{c['id']}_clip.*"):
                ok = _frame(f, 0.2, dst)
                f.unlink()
                if ok:
                    return dst, f"원본 {u.get('start')}"
    for u in urls:
        if "giphy.com/media/" in u["url"]:
            tmp = THUMBS / f"{c['id']}_g.mp4"
            try:
                req = urllib.request.Request(u["url"], headers={"User-Agent": "Mozilla/5.0"})
                tmp.write_bytes(urllib.request.urlopen(req, timeout=30).read())
                if _frame(tmp, 0.3, dst):
                    tmp.unlink()
                    return dst, "GIPHY"
            except Exception:
                pass
    links = [u["url"] for u in urls] + [x.get("url") for x in (c.get("examples") or []) + (c.get("videos") or []) if isinstance(x, dict)]
    for url in links:
        vid = _yt_id(url)
        if vid:
            if cover.exists():
                return cover, "영상 표지(장면 아님)"
            try:
                req = urllib.request.Request(f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", headers={"User-Agent": "Mozilla/5.0"})
                cover.write_bytes(urllib.request.urlopen(req, timeout=20).read())
                return cover, "영상 표지(장면 아님)"
            except Exception:
                pass
    return None, "장면 없음"


def _bar_box(imgs, thr=14):
    """프레임들에 공통인 검은 여백을 뺀 네모. 어두운 장면을 잘못 자르지 않게, 남는 쪽이 40%보다 작으면 자르지 않는다."""
    from PIL import ImageChops
    m = imgs[0].convert("L")
    for im in imgs[1:]:
        m = ImageChops.lighter(m, im.convert("L"))
    w, h = m.size

    def span(vals, n):
        on = [i for i, v in enumerate(vals) if v > thr]
        return (on[0], on[-1] + 1) if on and on[-1] + 1 - on[0] >= 0.4 * n else (0, n)
    from PIL import Image
    y0, y1 = span(m.resize((1, h), Image.BOX).tobytes(), h)
    x0, x1 = span(m.crop((0, y0, w, y1)).resize((w, 1), Image.BOX).tobytes(), w)
    pad = lambda lo, hi, n: (lo + 2 if lo else 0, hi - 2 if hi < n else n)     # 여백 경계의 번진 줄까지
    (x0, x1), (y0, y1) = pad(x0, x1, w), pad(y0, y1, h)
    return x0, y0, x1, y1


def cmd_still(a):
    """캐러셀에 바로 쓸 큰 장면 그림: 원본 구간만 1080p까지 받아 고르게 n장, 검은 여백은 잘라 cache/<id>/still_1..n.jpg 로."""
    from PIL import Image
    c = get_card(load(), a.id)
    if not c:
        sys.exit(f"없는 id: {a.id}")
    out = CACHE / c["id"]
    tf = (c.get("template") or {}).get("file")
    tp = paths.resolve_rel(tf) if tf else None
    if tp and tp.exists() and not a.at:
        print(f"짤 틀이 있음 → {tp}\n글자를 얹으려면: meme.py make {c['id']} (장면에서 뽑으려면 --at 시각)")
        return
    urls = [u for u in c["fetch"].get("urls") or [] if isinstance(u, dict) and _yt_id(u.get("url"))]
    if not a.at:
        urls = [u for u in urls if u.get("start") not in (None, "")]
    if not urls:
        sys.exit("시각이 적힌 유튜브 원본이 없음 → 카드 fetch.urls에 start·end를 적거나 --at 1:23 으로")
    if not shutil.which("yt-dlp"):
        sys.exit("yt-dlp가 필요합니다: pip install yt-dlp")
    out.mkdir(parents=True, exist_ok=True)
    for u in urls:
        st = _secs(a.at) if a.at else _secs(u["start"])
        en = st + 1 if a.at else (_secs(u.get("end")) or st + 2)
        en = min(max(en, st + 0.5), st + 8)              # 길어도 8초만 받는다
        tmp = out / "_still_src"
        for f in out.glob("_still_src.*"):
            f.unlink()
        try:
            subprocess.run(["yt-dlp", "--js-runtimes", "node", "-q", "--no-warnings", "-f", "bv*[height<=1080]/b[height<=1080]/b",
                            "--download-sections", f"*{st:.1f}-{en:.1f}", "--force-keyframes-at-cuts", "-o", str(tmp) + ".%(ext)s", u["url"]],
                           capture_output=True, timeout=300)
        except subprocess.TimeoutExpired:
            print("5분 넘게 걸려 넘어감:", u["url"])
            continue
        src = next((f for f in out.glob("_still_src.*") if f.suffix not in (".part", ".ytdl")), None)
        if not src:
            print("받기 실패:", u["url"])
            continue
        n = 1 if a.at else max(1, a.n)
        ims = []
        for k in range(n):
            png = out / f"_still_{k}.png"
            at = (en - st) * (k + 0.5) / n
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", str(src), "-frames:v", "1", str(png)], capture_output=True)
            if png.exists():
                with Image.open(png) as im:
                    ims.append(im.convert("RGB"))
                png.unlink()
        src.unlink()
        if not ims:
            print("프레임을 못 뽑음:", u["url"])
            continue
        for f in out.glob("still_*.jpg"):
            f.unlink()
        box = _bar_box(ims)
        for k, im in enumerate(ims, 1):
            dst = out / f"still_{k}.jpg"
            im.crop(box).save(dst, quality=94)
            print(f"{dst}  {box[2] - box[0]}×{box[3] - box[1]}" + (f" (원본 {im.width}×{im.height}, 검은 여백 뺌)" if box != (0, 0, *im.size) else ""))
        print(f"출처: {u['url']} {a.at or u['start']} | {u.get('note') or ''}")
        return
    sys.exit("모든 원본에서 못 뽑음 → 카드 urls 확인")


def _wrap(draw, text, font, width, max_lines):
    lines, cur = [], ""
    for ch in str(text or ""):
        if draw.textlength(cur + ch, font=font) > width:
            lines.append(cur); cur = ch.lstrip()
            if len(lines) == max_lines:
                lines[-1] = lines[-1][:-1] + "…"
                return lines
        else:
            cur += ch
    return lines + ([cur] if cur else [])


def cmd_thumbs(a):
    """대표 장면 미리 뽑기(사이트·시트용). 시각 있는 원본은 유튜브에서 1초씩 받으니 한 번에 한 프로세스만, 사이사이 쉰다."""
    import time
    cs = [c for c in load() if not (THUMBS / f"{c['id']}.jpg").exists()]
    if a.ids:
        cs = [c for c in cs if c["id"] in set(a.ids)]
    done = 0
    for c in cs[: a.limit or None]:
        try:
            path, how = thumb(c)
        except Exception as e:
            path, how = None, f"오류 {e}"
        if path:
            done += 1
        print(f"{c['id']}: {how}", flush=True)
        if how.startswith("원본"):
            time.sleep(a.sleep)
    print(f"끝 — {done}/{len(cs[: a.limit or None])}장")


def cmd_sheet(a):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    by = {c["id"]: c for c in load()}
    cs = [by[i] for i in a.ids if i in by]
    if missing := [i for i in a.ids if i not in by]:
        print("없는 id:", ", ".join(missing))
    if not cs:
        sys.exit("카드 없음")
    F = lambda w, n: ImageFont.truetype(str(FONT_DIR / f"Pretendard-{w}.otf"), n) if (FONT_DIR / f"Pretendard-{w}.otf").exists() \
        else ImageFont.truetype(str(paths.find_font(f"Pretendard-{w}.otf") or paths.find_font()), n)
    fb, fm, fs = F("Bold", 34), F("Medium", 22), F("Regular", 21)
    W, IH, TH, PAD = 560, 315, 300, 24
    cols = min(len(cs), a.cols)
    rows = (len(cs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W + (cols + 1) * PAD, rows * (IH + TH) + (rows + 1) * PAD), "#f4f1ea")
    d = ImageDraw.Draw(sheet)
    for k, c in enumerate(cs):
        x = PAD + (k % cols) * (W + PAD)
        y = PAD + (k // cols) * (IH + TH + PAD)
        d.rounded_rectangle([x, y, x + W, y + IH + TH], 18, fill="white")
        path, how = thumb(c)
        if path:
            im = ImageOps.contain(Image.open(path).convert("RGB"), (W, IH))
            box = Image.new("RGB", (W, IH), "#222")
            box.paste(im, ((W - im.width) // 2, (IH - im.height) // 2))
            sheet.paste(box, (x, y))
        else:
            d.rectangle([x, y, x + W, y + IH], fill="#ddd")
            d.text((x + W // 2, y + IH // 2), {"sound": "소리 밈 — 들어 보기: meme.py fetch " + c["id"]}.get(c["kind"], "장면 없음 (문구 밈)"),
                   font=fm, fill="#777", anchor="mm")
        d.rounded_rectangle([x + 10, y + 10, x + 54, y + 54], 10, fill="#ff5a36")
        d.text((x + 32, y + 32), str(k + 1), font=fb, fill="white", anchor="mm")
        if path: d.text((x + W - 10, y + IH - 10), how, font=fs, fill="white", anchor="rd", stroke_width=2, stroke_fill="black")
        ty = y + IH + 14
        d.text((x + 18, ty), c["name"]["ko"], font=fb, fill="#111"); ty += 46
        tags = "".join(f" ⚠{TAGS[t]}" for t in sorted(tags_of(c)) if t in TAGS)
        d.text((x + 18, ty), f"{c['kind']} · {STATUS_KO[c['era']['status']]} · 위험 {c['risk']['level']}{tags} · {c['origin']['verified']}",
               font=fs, fill="#ff5a36"); ty += 34
        for ln in _wrap(d, c["meaning"], fm, W - 36, 2):
            d.text((x + 18, ty), ln, font=fm, fill="#222"); ty += 30
        if c["origin"].get("line"):
            for ln in _wrap(d, "“" + str(c["origin"]["line"]) + "”", fs, W - 36, 2):
                d.text((x + 18, ty), ln, font=fs, fill="#555"); ty += 28
        src = c["origin"].get("source")
        if src:
            d.text((x + 18, y + IH + TH - 34), _wrap(d, "출처 " + str(src), fs, W - 36, 1)[0], font=fs, fill="#999")
    out = pathlib.Path(a.out) if a.out else paths.OUT_DIR.parent / "meme_sheets" / f"{'_'.join(c['id'] for c in cs)[:80]}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90)
    print(out)


def cmd_dead(a):
    """카드의 유튜브 링크 중 지워졌거나 비공개가 된 영상 찾기.
    i.ytimg.com 표지(mqdefault)가 404면 영상이 없다 — youtube.com이 아니라 표지 서버라 429 걱정이 적다.
    --fix: 그 링크를 fetch.urls·examples에서 빼고 updated를 오늘로 (원본 시각 찾기 대기열이 새 링크를 채운다)."""
    import concurrent.futures as cf, datetime, time
    cards = load()
    ids = {}
    for c in cards:
        for u in ((c.get("fetch") or {}).get("urls") or []) + (c.get("examples") or []):
            url = u.get("url") if isinstance(u, dict) else u
            m = _re.search(r"(?:youtu\.be/|v=|shorts/|embed/)([\w-]{11})", str(url or ""))
            if m:
                ids.setdefault(m[1], set()).add(c["id"])

    def status(v):
        req = urllib.request.Request(f"https://i.ytimg.com/vi/{v}/mqdefault.jpg", method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
        for _ in range(3):
            try:
                return v, urllib.request.urlopen(req, timeout=10).status
            except urllib.error.HTTPError as e:
                return v, e.code
            except Exception:
                time.sleep(2)
        return v, None          # 네트워크 문제는 죽은 걸로 치지 않는다

    with cf.ThreadPoolExecutor(4) as ex:
        res = dict(ex.map(status, ids))
    dead = {v for v, st in res.items() if st == 404}
    unknown = [v for v, st in res.items() if st is None]
    print(f"유튜브 영상 {len(ids)}개 중 없어진 것 {len(dead)}개" + (f", 확인 못 함 {len(unknown)}개" if unknown else ""))
    for v in sorted(dead):
        print(f"  {v}  ← {', '.join(sorted(ids[v]))}")
    if not (a.fix and dead):
        return
    is_dead = lambda u: any(v in str(u.get("url") if isinstance(u, dict) else u) for v in dead)
    for c in cards:
        f = c.get("fetch") or {}
        urls, ex_ = f.get("urls") or [], c.get("examples") or []
        if not any(map(is_dead, urls + ex_)):
            continue
        f["urls"] = [u for u in urls if not is_dead(u)]
        if "examples" in c:
            c["examples"] = [u for u in ex_ if not is_dead(u)]
        c["updated"] = datetime.date.today().isoformat()
        path = c.pop("_path")
        path.write_text(yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
        print(f"  고침 {c['id']}: 남은 링크 {len(f['urls'])}개")


def cmd_stats(a):
    """카드 묶음 현황: 확인 단계·종류·유행·원본 시각·링크 없음·출처 의심. SKILL.md 숫자 고칠 때 쓴다."""
    from collections import Counter
    cs = load()
    has_url = lambda c: bool((c.get("fetch") or {}).get("urls") or (c.get("fetch") or {}).get("local"))
    timed = lambda c: any(isinstance(u, dict) and u.get("start") is not None for u in (c.get("fetch") or {}).get("urls") or [])
    print(f"카드 {len(cs)}장 · 원본 시각 {sum(map(timed, cs))}장 · 링크 없음 {sum(not has_url(c) for c in cs)}장"
          f" · 확인 못 한 점 있음 {sum(bool(c['origin'].get('doubt')) for c in cs)}장 · 위험 태그 {sum(bool(tags_of(c)) for c in cs)}장")
    for title, key, names in [("확인", lambda c: c["origin"]["verified"], {"local": "우리 원본", "checked": "원본 확인", "web": "문서 확인", "memory": "기억뿐"}),
                              ("종류", lambda c: c["kind"], {"scene": "장면", "image": "짤", "sound": "소리", "line": "문구", "format": "형식"}),
                              ("유행", lambda c: c["era"]["status"], STATUS_KO)]:
        n = Counter(map(key, cs))
        print(f"  {title}: " + " · ".join(f"{names.get(k, k)} {v}" for k, v in n.most_common()))
    if a.todo:
        print("\n기억뿐(원본 확인 먼저):", ", ".join(c["id"] for c in cs if c["origin"]["verified"] == "memory"))
        print("링크 없음:", ", ".join(c["id"] for c in cs if not has_url(c)))


def cmd_new(a):
    """빈 카드 틀 만들기 (verified: memory). 채운 뒤 meme.py check."""
    import datetime
    path = CARDS / f"{a.id}.yaml"
    if path.exists():
        sys.exit(f"이미 있음: {path}")
    if not _re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.id):
        sys.exit("id는 영어 소문자-하이픈 (예: muyaho, sad-violin-meme)")
    c = {
        "id": a.id, "name": {"ko": a.ko, "en": a.en or ""}, "aliases": [], "kind": a.kind,
        "origin": {"source": "", "year": None, "who": "", "line": "", "look": "", "verified": "memory", "src": ""},
        "fetch": {"query": [a.ko], "urls": [], "local": None},
        "meaning": "", "emotion": [], "use_when": [], "avoid": [],
        "swap": {"keep": [], "change": []},
        "edit": {"layout": {"sound": "audio_only", "line": "band"}.get(a.kind, "hero"), "sec": 2.0,
                 "audio": "none" if a.kind in ("image", "line") else "original", "note": ""},
        "tts": {"ok": False, "read": ""},
        "era": {"status": "now", "ages": ["20s"], "popular_since": datetime.date.today().strftime("%Y-%m")},
        "risk": {"level": "mid", "note": "", "tags": []},
        "examples": [], "updated": datetime.date.today().isoformat(),
        "labels": {"see": [], "topic": [], "from": [], "find": []},
    }
    path.write_text(yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(f"만듦: {path}\n채울 것: origin(source·line·look·src) · meaning · emotion · use_when · avoid · swap · era · risk"
          "\n사이트 검색에 걸리게 labels도: see(화면에 보이는 것) · topic(갈래) · from(나온 작품·프로그램) · find(사람들이 칠 만한 말)\n다 채우면 meme.py check")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search"); s.add_argument("words", nargs="+"); s.add_argument("--kind"); s.add_argument("--fresh", action="store_true"); s.add_argument("--allow", help="politics,real-incident,sexual,hate 중 켤 것"); s.set_defaults(f=cmd_search)
    s = sp.add_parser("show"); s.add_argument("id"); s.set_defaults(f=cmd_show)
    s = sp.add_parser("list"); s.add_argument("--kind"); s.add_argument("--status"); s.add_argument("--allow"); s.set_defaults(f=cmd_list)
    s = sp.add_parser("index"); s.add_argument("--fresh", action="store_true"); s.add_argument("--allow"); s.set_defaults(f=cmd_index)
    s = sp.add_parser("lint"); s.add_argument("file"); s.set_defaults(f=cmd_lint)
    s = sp.add_parser("check"); s.set_defaults(f=cmd_check)
    s = sp.add_parser("fetch"); s.add_argument("id"); s.add_argument("--out"); s.set_defaults(f=cmd_fetch)
    s = sp.add_parser("make"); s.add_argument("id"); s.add_argument("--text", nargs="*", help="칸 순서대로 글자(\n = 줄바꿈)"); s.add_argument("--caption", help="반응 짤 위·아래 띠 글자"); s.add_argument("--out"); s.add_argument("--width", type=int, default=1080); s.add_argument("--reel", help="쓴 편 이름 → 쓴 기록(local/uses.json)"); s.add_argument("--note"); s.set_defaults(f=cmd_make)
    s = sp.add_parser("use", help="쓴 기록 남기기(다음 고르기에서 뒤로 밀림)"); s.add_argument("id"); s.add_argument("--reel", required=True); s.add_argument("--note"); s.set_defaults(f=cmd_use)
    s = sp.add_parser("pick"); s.add_argument("words", nargs="+"); s.add_argument("--n", type=int, default=3); s.add_argument("--no-sheet", action="store_true"); s.add_argument("--no-sem", action="store_true", help="뜻 검색 끄고 낱말만"); s.add_argument("--allow"); s.add_argument("--for", dest="for_", choices=sorted(FOR_KINDS), help="carousel이면 소리를 빼고 그림 있는 카드(짤 틀·장면)를 먼저"); s.add_argument("--allow-used", action="store_true", help="최근 쓴 밈 감점 끄기"); s.add_argument("--fast", action="store_true", help="재순위 건너뛰기(약 9초 → 1초 안, 덜 정확)"); s.set_defaults(f=cmd_pick)
    for name, fn, hp in (("auto", cmd_auto, "오토 모드: 장면 줄마다 밈 하나씩 알아서"), ("scan", cmd_scan, "여러 줄 한 번에 상위 k장 + 재순위 점수 (빈 곳 찾기)")):
        s = sp.add_parser(name, help=hp); s.add_argument("lines", nargs="*", help="장면 줄(줄마다 따옴표)"); s.add_argument("--file", help="한 줄에 하나")
        s.add_argument("--allow"); s.add_argument("--for", dest="for_", choices=sorted(FOR_KINDS)); s.add_argument("--allow-used", action="store_true"); s.add_argument("--fast", action="store_true")
        if name == "auto":
            s.add_argument("--reel"); s.add_argument("--use", action="store_true", help="고른 것을 쓴 기록(local/uses.json)에 남김(--reel 필요)"); s.add_argument("--no-sheet", action="store_true")
            s.add_argument("--min-logit", type=float, default=AUTO_MIN_LOGIT, help="이보다 약하면 그 줄은 비움")
        else:
            s.add_argument("--k", type=int, default=5); s.add_argument("--json")
        s.set_defaults(f=fn)
    for name in ("pick", "auto", "scan"):       # 이번 한 번만 다르게 (평소 설정은 config)
        q = sp.choices[name]
        q.add_argument("--recent", choices=prefs.MODES, help="최근 쓴 밈: keep 그대로 / back 뒤로 / hide 빼기 (기본은 config 설정)")
        q.add_argument("--issue", choices=prefs.MODES, help="논란 인물 밈: keep / back / hide")
    s = sp.add_parser("config", help="고르기 설정: 최근 쓴 밈·논란 인물 밈(keep|back|hide), 단골 밈"); s.add_argument("key", nargs="?", choices=["recent", "issue", "regular"]); s.add_argument("values", nargs="*"); s.set_defaults(f=cmd_config)
    s = sp.add_parser("stats"); s.add_argument("--todo", action="store_true", help="기억뿐·링크 없음 카드 id 목록"); s.set_defaults(f=cmd_stats)
    s = sp.add_parser("new"); s.add_argument("id"); s.add_argument("--ko", required=True); s.add_argument("--en"); s.add_argument("--kind", choices=sorted(KINDS), default="scene"); s.set_defaults(f=cmd_new)
    s = sp.add_parser("dead"); s.add_argument("--fix", action="store_true"); s.set_defaults(f=cmd_dead)
    s = sp.add_parser("thumbs", help="대표 장면 미리 뽑기 → cache/_thumbs"); s.add_argument("ids", nargs="*"); s.add_argument("--limit", type=int, default=0); s.add_argument("--sleep", type=float, default=3.0); s.set_defaults(f=cmd_thumbs)
    s = sp.add_parser("still", help="캐러셀용 큰 장면 그림(1080p까지, 검은 여백 뺌) → cache/<id>/still_N.jpg"); s.add_argument("id"); s.add_argument("--n", type=int, default=4, help="구간에서 뽑을 장수"); s.add_argument("--at", help="이 시각 한 장만 (예: 1:23.5)"); s.set_defaults(f=cmd_still)
    s = sp.add_parser("sheet"); s.add_argument("ids", nargs="+"); s.add_argument("--out"); s.add_argument("--cols", type=int, default=3); s.set_defaults(f=cmd_sheet)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
