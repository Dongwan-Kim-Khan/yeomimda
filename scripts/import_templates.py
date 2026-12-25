"""빈 틀 결과(JSON 배열: id, url, page, file, size, blank, animated, boxes, caption, note) → 카드 template 칸.

  import_templates.py <result.json...>

- 결과 파일: result_*.json (카드 id별 template 칸 — 아래 형식).
- url이 null이면(빈 틀을 못 찾음) 건너뛰고 이유(note)만 출력. 같은 id를 다시 넣으면 template을 통째로 덮어쓴다.
- template 칸은 fetch 바로 뒤에 둔다. note에 '카드 고칠 것'이 있으면 카드는 그대로 두고 출력만(사람이 반영).
- template.file이 가리키는 이미지가 로컬에 없으면 알려 준다(cache는 git에 안 들어감 → make가 url로 다시 받는다).
"""
import sys, json, pathlib, datetime
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
CARDS = ROOT / "cards"
TODAY = datetime.date.today().isoformat()
KEYS = ["url", "page", "file", "size", "blank", "animated", "boxes", "caption", "note"]
BOX_KEYS = ["name", "x", "y", "w", "h", "style", "align", "valign"]


def clean_box(b):
    o = {k: b[k] for k in BOX_KEYS if k in b}
    for k in ("x", "y", "w", "h"):
        if k in o:
            o[k] = round(float(o[k]), 3)
    o.setdefault("align", "center")
    o.setdefault("valign", "middle")
    return o


def main():
    put, skipped, fixes, nofile, missing = [], [], [], [], []
    for f in sys.argv[1:]:
        for r in json.load(open(f, encoding="utf-8")):
            cid = r.get("id")
            p = CARDS / f"{cid}.yaml"
            if not p.exists():
                missing.append(cid); continue
            note = str(r.get("note") or "")
            if "카드 고칠 것" in note:
                fixes.append((cid, note))
            if not r.get("url"):
                skipped.append((cid, note)); continue
            t = {k: r.get(k) for k in KEYS}
            t["blank"] = bool(t["blank"]) if t["blank"] is not None else True
            t["animated"] = bool(t["animated"])
            t["boxes"] = [clean_box(b) for b in (r.get("boxes") or [])]
            if t["size"]:
                t["size"] = [int(x) for x in t["size"]]
            if t["file"] and not (ROOT / t["file"]).exists():
                nofile.append(cid)
            c = yaml.safe_load(p.read_text(encoding="utf-8"))
            new = {}
            for k, v in c.items():            # fetch 바로 뒤에 template (이미 있으면 그 자리에서 덮어씀)
                if k == "template":
                    continue
                new[k] = v
                if k == "fetch":
                    new["template"] = t
            new.setdefault("template", t)
            new["updated"] = TODAY
            p.write_text(yaml.safe_dump(new, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
            put.append(cid)
    print(f"template {len(put)}장 넣음" + (f" / url 없어 건너뜀 {len(skipped)}장" if skipped else "")
          + (f" / 카드 없음: {', '.join(map(str, missing))}" if missing else ""))
    for cid, note in skipped:
        print(f"  건너뜀 {cid}: {note[:120]}")
    if fixes:
        print("카드 고칠 것(손으로 반영):")
        for cid, note in fixes:
            print(f"  {cid}: {note}")
    if nofile:
        print("template.file 이미지가 로컬에 없음(make 때 url로 받음):", ", ".join(nofile))


if __name__ == "__main__":
    main()
