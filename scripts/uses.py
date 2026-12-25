"""쓴 기록(our_uses) — 카드 파일이 아니라 사용자 쪽 파일에 둔다 (12/20 공개 준비: 카드는 공유, 쓴 기록은 개인).

  위치: $MEME_CARDS_HOME/local/uses.json (없으면: 작업 프로젝트 안에선 이 스킬 폴더의 local/uses.json, 그 밖에선 ~/.meme-cards/local/uses.json)
  형식: {"<카드 id>": [{"reel": "편 이름", "date": "2026-12-20", "note": "..."}]}

카드를 읽는 곳(meme.load·site.py)은 merge()로 c["our_uses"]에 합쳐 쓴다. 옛 카드에 our_uses가 남아 있으면 그것도 같이 본다.
"""
import datetime, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paths                                  # HOME: $MEME_CARDS_HOME → (작업 프로젝트 안이면 스킬 폴더) → ~/.meme-cards

ROOT = paths.ROOT
HOME = paths.HOME
USES = paths.LOCAL / "uses.json"
_cache, _mtime = None, None


def mtime():
    return USES.stat().st_mtime if USES.exists() else 0


def all_uses():
    """파일이 바뀌면 다시 읽는다(사이트 서버처럼 오래 도는 곳에서도 새 기록이 보이게)."""
    global _cache, _mtime
    if _cache is None or _mtime != mtime():
        _cache = json.loads(USES.read_text(encoding="utf-8")) if USES.exists() else {}
        _mtime = mtime()
    return _cache


def merge(c):
    """카드 dict에 쓴 기록을 합친다(카드 안 기록 + 사용자 파일 기록)."""
    c["our_uses"] = list(c.get("our_uses") or []) + list(all_uses().get(c["id"], []))
    return c


def record(card_id, reel, note=""):
    """쓴 기록 한 줄 추가."""
    global _cache, _mtime
    d = dict(all_uses())
    d.setdefault(card_id, []).append({"reel": reel, "date": datetime.date.today().isoformat(), "note": note or ""})
    USES.parent.mkdir(parents=True, exist_ok=True)
    tmp = USES.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(USES)
    _cache, _mtime = d, mtime()
