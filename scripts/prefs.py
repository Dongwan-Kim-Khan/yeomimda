"""고르기 설정 — 쓰는 사람마다 다른 취향은 카드가 아니라 사용자 쪽 파일에 둔다 (12/22 사용자: "최근에 쓴 밈을 계속 쓰고 싶은 사람도 있다").

  위치: uses.json 과 같은 폴더의 prefs.json (paths.LOCAL)
  recent    최근 45일 안에 쓴 밈: keep 그대로 · back 뒤로(기본) · hide 빼기
  issue     논란 인물 밈:         keep 그대로 · back 뒤로(기본) · hide 빼기
  regulars  단골 밈 id 목록 — recent 설정과 상관없이 늘 그대로 추천한다

어느 설정이든 이름·별명을 그대로 대면 나온다. 한 편(auto 한 번) 안에서 같은 밈을 두 번 고르지 않는 규칙은 설정과 별개다.
"""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paths

PREFS = paths.LOCAL / "prefs.json"
MODES = ("keep", "back", "hide")
MODE_KO = {"keep": "그대로", "back": "뒤로", "hide": "빼기"}
DEFAULT = {"recent": "back", "issue": "back", "regulars": []}


def mtime():
    return PREFS.stat().st_mtime if PREFS.exists() else 0


def load():
    d = dict(DEFAULT, regulars=[])
    if PREFS.exists():
        try:
            got = json.loads(PREFS.read_text(encoding="utf-8"))
        except ValueError:
            print(f"(설정 파일을 못 읽어 기본값으로: {PREFS})", file=sys.stderr)
            return d
        for k in ("recent", "issue"):
            if got.get(k) in MODES:
                d[k] = got[k]
        d["regulars"] = [str(x) for x in got.get("regulars") or []]
    return d


def save(d):
    PREFS.parent.mkdir(parents=True, exist_ok=True)
    tmp = PREFS.with_suffix(".tmp")
    tmp.write_text(json.dumps({k: d[k] for k in DEFAULT}, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(PREFS)
    return d


def update(recent=None, issue=None, add=(), remove=()):
    """준 것만 바꿔 저장하고 새 설정을 돌려준다."""
    d = load()
    for k, v in (("recent", recent), ("issue", issue)):
        if v is not None:
            if v not in MODES:
                raise ValueError(f"{k}={v!r} (허용: {', '.join(MODES)})")
            d[k] = v
    d["regulars"] = [x for x in dict.fromkeys(d["regulars"] + list(add)) if x not in set(remove)]
    return save(d)
