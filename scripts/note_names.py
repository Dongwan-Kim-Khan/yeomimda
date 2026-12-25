"""영상 설명(fetch.urls[].note)에 올린 사람 계정 이름을 남기지 않는다. 방송사·회사·공식 채널만 남긴다.  note_names.py [--write]
보통 사람 이름은 카드 어느 칸에도 적지 않는다(SKILL.md). 유튜브 계정 이름이 실명인 사람이 많아서, 12/25에 옛 카드까지 한 번에 지웠다.
import_sweep.py 가 카드를 만들 때 쓰고, meme.py check 가 남은 것을 알려 준다."""
import pathlib
import re
import sys

import yaml

CARDS = pathlib.Path(__file__).resolve().parent.parent / "cards"
# 이름을 남겨도 되는 곳: 방송사·언론·영화사·게임사·음반사·브랜드·기관 (사람 계정은 넣지 않는다)
ORG = re.compile(
    r"KBS|MBC|SBS|tvN|JTBC|Mnet|EBS|YTN|\bENA\b|MBN|CBS|\bABC News|BBC|CNN|HBO|NBC|KNN|UBC|채널A|TV ?조선|TVCHOSUN|TVING|쿠팡플레이|디글|오분순삭|올끌|BBACK|스브스|비디오머그|엠빅|14F|코미디빅리그|개그콘서트"
    r"|연합뉴스|News1|노컷뉴스|한국경제|동아일보|조선일보|Guardian|The Independent|LeHuffPost|Daily Dot|BuzzFeed|Vanity Fair|Entertainment Tonight|Toy People|Know Your Meme|나무위키|GIPHY|Giphy|iStock"
    r"|Netflix|넷플릭스|Movieclips|Marvel|Disney|20th Century|Paramount|Universal Pictures|Warner|Sony|소니뮤직|Hulu|Crunchyroll|Aniplex|アニプレックス|AniplusTV|AniGC|쇼박스|SHOWBOX|플러스엠|롯데|TV-People|Samsung Cinema|A24|바이포엠"
    r"|대웅제약|동아제약|배달의민족|금성사|장수돌침대|국순당|Kellogg|Paldo|HYUNDAI|KCC TV|기아|초록우산|UNICEF|소노호텔|체육공단|광어양식|올리브영|Google|Tesla|Nongshim|삼성전자|에이스토리|KBO|LCK|다이노스|LionsTV|Giants TV|Steinway|Berliner|Musicum"
    r"|배틀그라운드|원신|명조|승리의 여신|디아블로|히어로즈 오브 더 스톰|SEGA|KLEVV|카카오페이지|kakaopage|네이버웹툰"
    r"|HYBE|SMTOWN|1theK|DanalEntertainment|GENIE MUSIC|HoneyWorks|KAMIYADO|GIRLS' GENERATION|Stray Kids|EXO|ILLIT|TWS|MISAMO|Ultimus|Framestore")
SOCIAL = re.compile(r"@|블로그|플리커|틱톡|TikTok|Tumblr|DeviantArt", re.I)      # '공식'이라고 적혀 있어도 개인 계정이면 지운다
HEAD = re.compile(r"\s*(?P<who>.{1,70}?)(?:\s+[—–]\s+|\s+/\s+(?=[^/]{1,20}\s/\s(?:high|mid|low)\b))(?P<rest>\S.*)", re.S)
NOT_WHO = re.compile(r"^['\"‘“〈《]|\. |밈\(|\d초|\d년")                # 제목이나 문장: 올린 사람 이름이 아니다
LABEL = re.compile(r"^(?:인스타그램|Instagram|효과음|시각|원본|문구|밈사전|.*이미지 밈)|GIF|스티커|미확인|\d:\d\d")      # 올린 사람이 아니라 설명인 앞머리


def clean(note):
    """'올린 사람 — 설명'에서 올린 사람을 뗀다. 공식·기관이면 그대로"""
    if not isinstance(note, str):
        return note
    m = HEAD.match(note)
    if not m or note.startswith("밈사전 관련 영상") or NOT_WHO.search(m["who"]):
        return note
    who = m["who"]
    if re.search("비공식|루기우", who):      # '비공식 업로드'의 공식·SBS 에 걸리지 않게
        return m["rest"].strip()
    if ORG.search(who) or ("공식" in who and not SOCIAL.search(who)) or (LABEL.search(who) and not SOCIAL.search(who)):
        return note
    return m["rest"].strip()


def main():
    write, n, cards = "--write" in sys.argv, 0, 0
    for p in sorted(CARDS.glob("*.yaml")):
        s = p.read_text(encoding="utf-8")
        c = yaml.safe_load(s)
        hit = False
        for u in (c.get("fetch") or {}).get("urls") or []:
            v = clean(u.get("note"))
            if v != u.get("note"):
                if "-v" in sys.argv:
                    print(f"{c['id']}: {HEAD.match(u['note'])['who']}")
                u["note"], hit, n = v, True, n + 1
        cards += hit
        if hit and write:
            p.write_text(yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(f"올린 사람 이름 {n}개 (카드 {cards}장)" + ("을 지움" if write else "이 남아 있음"))


if __name__ == "__main__":
    main()
