"""조사 결과(JSON: 카드 칸을 그대로 담은 목록 — 아래 형식) → 밈 카드 YAML.

  import_sweep.py <json...> [--drop id,id] [--dry]

- 이미 있는 카드(id 또는 이름·다른 이름이 같은 것)는 건너뛴다(덮어쓰지 않음).
- src가 있으면 verified: web(문서로 확인, 원본 영상은 아직), 없으면 memory. 원본 시각(start·end)까지 있으면 checked.
- 원본 URL에 시각이 없으면 비워 둔다 → 쓸 때 start/end를 채운다.
- explain·meaning_en·use_when_en·avoid_en이 있으면 그대로 옮긴다(12/23, 편집용 클립 묶음부터).
"""
import sys, json, re, argparse, pathlib, datetime
import yaml
import note_names                            # 영상 설명에서 올린 사람 이름을 뗀다

ROOT = pathlib.Path(__file__).resolve().parents[1]
CARDS = ROOT / "cards"
TODAY = datetime.date.today().isoformat()
LAYOUT = {"scene": "hero", "image": "hero", "sound": "audio_only", "line": "band", "format": "full"}
SEC = {"scene": 2.5, "image": 2.0, "sound": 1.0, "line": 2.0, "format": 4.0}
STATUS = {"now", "steady", "classic", "stale"}
AGES = {"10s", "20s", "30s", "40s"}
LABELS = ("people", "works", "situations", "see", "topic", "from", "find")


def norm(s):
    return re.sub(r"[\s\W_]+", "", str(s or "")).lower()


def secs(t):
    """'1:02.5' → 62.5"""
    r = 0.0
    for p in str(t).split(":"):
        r = r * 60 + float(p)
    return r


def existing():
    ids, names = set(), set()
    for p in CARDS.glob("*.yaml"):
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        ids.add(d["id"])
        for n in [d["name"].get("ko"), d["name"].get("en")] + list(d.get("aliases") or []):
            if norm(n):
                names.add(norm(n))
    return ids, names


def to_card(x, group):
    kind = x.get("kind") if x.get("kind") in LAYOUT else "line"
    risk = x.get("risk") if x.get("risk") in {"low", "mid", "high"} else "mid"
    status = x.get("status") if x.get("status") in STATUS else "steady"
    ages = [a for a in (x.get("ages") or []) if a in AGES] or ["20s"]
    url = x.get("url")
    sec = min(8.0, max(1.0, round((secs(x["end"]) - secs(x["start"])) * 2) / 2)) if x.get("start") and x.get("end") else SEC[kind]   # 원본 구간을 잡았으면 그 길이
    origin = {"source": x.get("source"), "year": x.get("year"), "who": x.get("who"), "line": x.get("line"),
              "look": x.get("look"), "verified": "checked" if x.get("start") else "web" if x.get("src") else "memory", "src": x.get("src")}
    if x.get("region") in ("kr", "global"):   # 안 적으면 사이트·추천이 전부 '한국 밈'으로 본다
        origin = {"region": x["region"], **origin}
    if x.get("src2"):   # 2출처 게이트(합의안 5)
        origin["src2"] = x["src2"]
    if x.get("korea_note"):
        origin["korea_note"] = x["korea_note"]
    return {
        "id": x["id"], "name": {"ko": x.get("ko"), "en": x.get("en")}, "aliases": x.get("aliases") or [],
        "kind": kind, "group": group, "origin": origin,
        "fetch": {"query": x.get("query") or [],
                  "urls": ([{"url": url, "start": x.get("start"), "end": x.get("end"),
                             "note": note_names.clean(x.get("url_note")) or ("자막으로 시각 확인" if x.get("start") else "시각 미확인")}] if url else [])
                  + [{"url": v["url"], "start": None, "end": None, "note": note_names.clean(v.get("note")) or "관련 영상, 원본인지 미확인"}
                     for v in (x.get("videos") or []) + [r if isinstance(r, dict) else
                                                     {"url": r.split()[0], "note": r[len(r.split()[0]):].strip(" ()") or None}
                                                     for r in x.get("refs") or [] if r]
                     if v.get("url") and v.get("url") != url and re.search(r"youtu|tiktok|instagram|giphy", v["url"])],
                  "local": None},
        "meaning": x.get("meaning"), **({"explain": x["explain"]} if x.get("explain") else {}),
        **({"meaning_en": x["meaning_en"]} if x.get("meaning_en") else {}),
        "emotion": x.get("emotion") or [], "use_when": x.get("use_when") or [],
        **({"use_when_en": x["use_when_en"]} if x.get("use_when_en") else {}),
        "avoid": x.get("avoid") or [], **({"avoid_en": x["avoid_en"]} if x.get("avoid_en") else {}),
        "swap": {"keep": x.get("keep") or [], "change": x.get("change") or []},
        "edit": {"layout": LAYOUT[kind], "sec": sec, "audio": "original" if kind in ("sound", "scene") or (kind == "format" and re.search(
                     r"챌린지|댄스|춤|노래|곡|BGM|dance", " ".join(map(str, [x.get("ko"), x.get("en"), x.get("meaning")])), re.I)) else "none", "note": x.get("edit_note"),
                 **({"example": {"situation": x["example"][0], "text": x["example"][1]}} if isinstance(x.get("example"), list) and len(x["example"]) == 2 else {})},
        "tts": {"ok": kind == "line" and risk == "low", "read": None},
        "era": {"status": status, "ages": ages, "popular_since": x.get("popular_since")},
        "risk": {"level": "high" if x.get("tags") else risk, "note": x.get("risk_note"),
                 **({"tags": x["tags"]} if x.get("tags") else {}),
                 **({"person_issue": True} if x.get("person_issue") else {})},
        "examples": x.get("examples") or [], "updated": TODAY,
        **({"labels": {k: x.get(k) or [] for k in LABELS}} if any(x.get(k) for k in LABELS) else {}),
        **({"variants": [v for v in x["variants"] if isinstance(v, dict) and v.get("text")]} if x.get("variants") else {}),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--drop", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    drop = set(filter(None, a.drop.split(",")))
    ids, names = existing()
    made, skipped = 0, []
    for f in a.files:
        d = json.load(open(f, encoding="utf-8"))
        group = d.get("group") or pathlib.Path(f).stem
        for x in d["items"]:
            keys = {norm(x.get("ko")), norm(x.get("en"))} | {norm(n) for n in x.get("aliases") or []}
            keys.discard("")
            if x["id"] in drop:
                skipped.append(f"{x['id']}(제외)"); continue
            if x["id"] in ids or keys & names:
                skipped.append(f"{x['id']}(중복)"); continue
            if not x.get("meaning") or not x.get("emotion") or not x.get("use_when"):
                skipped.append(f"{x['id']}(뜻·감정·쓸 때 빔)"); continue
            c = to_card(x, group)
            ids.add(c["id"]); names |= keys
            if not a.dry:
                (CARDS / f"{c['id']}.yaml").write_text(
                    yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
            made += 1
    print(f"새 카드 {made}장, 건너뜀 {len(skipped)}: {', '.join(skipped)}")


if __name__ == "__main__":
    main()
