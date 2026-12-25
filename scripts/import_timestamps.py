"""원본 장면 시각 결과(JSON 배열: id, url, start, end, channel, official, how, confidence, note) → 카드 fetch.urls.

  import_timestamps.py <json...>

- 시각까지 있는 링크는 맨 앞에(공식 채널 먼저), 같은 url이 이미 있으면 시각만 채운다.
- confidence high·mid이고 how가 subs/frames/watched면 origin.verified를 web·memory → checked로 올린다.
- note는 링크 note로 남긴다(실제 대사가 카드 line과 다를 때 사람이 보고 고침).
"""
import sys, json, pathlib, datetime, re
import yaml

CARDS = pathlib.Path(__file__).resolve().parents[1] / "cards"
TODAY = datetime.date.today().isoformat()


def main():
    got = timed = upgraded = webbed = dropped = 0
    doubted = []
    missing = []
    for f in sys.argv[1:]:
        for r in json.load(open(f, encoding="utf-8")):
            p = CARDS / f"{r.get('id')}.yaml"
            if not p.exists():
                missing.append(r.get("id")); continue
            c = yaml.safe_load(p.read_text(encoding="utf-8"))
            o = c["origin"]
            # 문서 확인(src): 기억뿐 카드 → web. '확인 안 됨:'이면 올리지 않고 표시만
            unverified = str(r.get("note") or "").startswith("확인 안 됨")
            if r.get("src") and not unverified:
                o.setdefault("src", None)
                if not o.get("src"):
                    o["src"] = r["src"]
                if o["verified"] == "memory":
                    o["verified"] = "web"; webbed += 1
            if unverified:
                o["doubt"] = r["note"]; doubted.append(r["id"])
            if not r.get("url"):
                bad = set(re.findall(r"기존 링크 틀림:\s*(\S+)", str(r.get("note") or "")))
                if bad:
                    n0 = len(c["fetch"]["urls"]); c["fetch"]["urls"] = [u for u in c["fetch"]["urls"] if u.get("url") not in bad]
                    dropped += n0 - len(c["fetch"]["urls"])
                c["updated"] = TODAY
                p.write_text(yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
                missing.append(r.get("id")); continue
            note = " / ".join(filter(None, [r.get("channel"), "공식" if r.get("official") else None,
                                             r.get("how"), r.get("confidence"), r.get("note")]))
            entry = {"url": r["url"], "start": r.get("start"), "end": r.get("end"), "note": note}
            # '기존 링크 틀림: <url>' 이라고 적힌 링크는 뺀다 (검색 제목만 보고 붙였던 엉뚱한 영상)
            wrong = set(re.findall(r"기존 링크 틀림:\s*(\S+)", str(r.get("note") or "")))
            urls = [u for u in c["fetch"]["urls"] if u.get("url") != r["url"] and u.get("url") not in wrong]
            dropped += len(c["fetch"]["urls"]) - len(urls) - (1 if any(u.get("url") == r["url"] for u in c["fetch"]["urls"]) else 0)
            urls.insert(0 if r.get("start") else len(urls), entry)
            c["fetch"]["urls"] = urls
            got += 1
            if r.get("start"):
                timed += 1
                if (r.get("confidence") in ("high", "mid") and r.get("how") in ("subs", "frames", "watched", "audio")
                        and c["origin"]["verified"] in ("web", "memory")):
                    c["origin"]["verified"] = "checked"; upgraded += 1
            c["updated"] = TODAY
            p.write_text(yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(f"링크 {got}장 (시각 {timed}, checked로 올림 {upgraded}, 문서로 web 올림 {webbed}, 틀린 링크 뺌 {dropped}) / 링크 못 찾음 {len(missing)}: {', '.join(map(str, missing))}")
    if doubted:
        print("확인 안 됨(origin.doubt 표시):", ", ".join(doubted))


if __name__ == "__main__":
    main()
