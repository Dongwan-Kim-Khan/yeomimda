"""경로 한 곳에서 정하기 — 이 컴퓨터 밖에서도 돌게 (12/20 공개 포장).

  ROOT     스킬·플러그인 폴더(이 파일의 한 단계 위). 카드·synonyms.json·site/index.html·fonts/ 가 여기 있다(읽기만).
  PROJECT  이 폴더가 `<프로젝트>/.claude/skills/meme-cards` 안에 있고 `<프로젝트>/work/` 가 있으면 그 프로젝트 폴더, 아니면 None.
           (원작자의 작업 프로젝트 안에서만 값이 있다 — 거기선 지금까지 하던 대로 PROJECT/work/... 에 결과를 둔다)
  HOME     쓰기 위치(받은 재료 cache/, 쓴 기록 local/, 만든 site/cards.js).
           $MEME_CARDS_HOME 이 있으면 거기 → 없고 PROJECT 안이면 ROOT(지금과 같음) → 아니면 ~/.meme-cards
  CACHE    HOME/cache      LOCAL  HOME/local      OUT_DIR  만든 짤 (PROJECT 안이면 PROJECT/work/meme_make, 아니면 HOME/out/meme_make)

글꼴 후보(`font_candidates()`): ROOT/fonts/Pretendard-Black.otf → HOME/fonts → PROJECT/work/fonts → OS 한글 굵은 글꼴(윈도 맑은고딕 Bold,
맥 AppleSDGothicNeo, 리눅스 NotoSansCJK).
"""
import glob, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _project():
    if ROOT.parent.name == "skills" and ROOT.parents[1].name == ".claude":
        p = ROOT.parents[2]
        if (p / "work").is_dir():
            return p
    return None


PROJECT = _project()
_env = os.environ.get("MEME_CARDS_HOME")
if _env:
    HOME = pathlib.Path(_env).expanduser()
elif PROJECT is not None:
    HOME = ROOT
else:
    HOME = pathlib.Path.home() / ".meme-cards"

CACHE = HOME / "cache"
LOCAL = HOME / "local"
SITE_OUT = HOME / "site"            # 만든 cards.js (HOME == ROOT 이면 ROOT/site 와 같은 폴더)
OUT_DIR = (PROJECT / "work" / "meme_make") if (PROJECT is not None and not _env) else (HOME / "out" / "meme_make")
FONT_NAME = "Pretendard-Black.otf"


def font_candidates(name=FONT_NAME):
    """글꼴 파일 후보를 우선순위대로 (존재 여부는 부르는 쪽이 본다)."""
    c = [ROOT / "fonts" / name, HOME / "fonts" / name]
    if PROJECT is not None:
        c.append(PROJECT / "work" / "fonts" / name)
    c += [
        pathlib.Path(r"C:\Windows\Fonts\malgunbd.ttf"),                                  # 윈도: 맑은 고딕 Bold
        pathlib.Path("/System/Library/Fonts/AppleSDGothicNeo.ttc"),                      # 맥
        pathlib.Path("/System/Library/Fonts/Supplemental/AppleGothic.ttf"),
        pathlib.Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),             # 리눅스
        pathlib.Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc"),
        pathlib.Path("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc"),
        pathlib.Path("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"),
    ]
    c += [pathlib.Path(p) for p in sorted(glob.glob("/usr/share/fonts/**/NotoSansCJK*Bold*", recursive=True))]
    return c


def find_font(name=FONT_NAME):
    for p in font_candidates(name):
        if p.exists():
            return p
    return None


def resolve_rel(rel):
    """카드의 상대 경로(예: template.file = cache/_templates/x.jpg)를 실제 파일로. HOME 쪽을 먼저, 없으면 ROOT 쪽. 없으면 None."""
    for base in (HOME, ROOT):
        p = base / rel
        if p.exists():
            return p
    return None
