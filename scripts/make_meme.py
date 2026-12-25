"""틀 재현: 카드 template(빈 틀 + 글자 칸)에 글자를 얹어 짤 이미지·mp4를 만든다. meme.py make 가 부른다.

- 글자 규칙(채널 12/18 확정): outline = 흰 글씨 + 굵은 검정 테두리(크기/10), 상자 없음, 자간 크기×0.06. Pretendard Black.
  dark = 검은 글씨, light = 흰 글씨(둘 다 테두리 없음).
- 테두리가 이웃 글자를 덮지 않게 테두리를 먼저 다 그리고 그 위에 글씨를 올린다.
- 움직이는 틀(gif/mp4)은 글자 레이어를 투명 PNG로 한 장 만들어 ffmpeg overlay로 모든 프레임에 얹는다.
"""
import sys, pathlib, subprocess, json, datetime, shutil, urllib.request

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paths                                   # 경로·글꼴 후보는 paths.py 한 곳에서 (MEME_CARDS_HOME 지원)

ROOT = paths.ROOT
PROJECT = paths.PROJECT                        # 개인 작업 프로젝트(.claude/skills 안 + work/ 폴더) 안에서만 값이 있음, 그 밖에선 None
CACHE = paths.CACHE
OUT_DIR = paths.OUT_DIR
FONTS = paths.font_candidates()
STYLES = {"outline", "dark", "light"}
ALIGNS = {"left", "center", "right"}
VALIGNS = {"top", "middle", "bottom"}
VIDEO_EXT = {".gif", ".mp4", ".webm", ".mov", ".m4v"}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
BAND_H = 0.24          # 반응 짤 위·아래 띠 높이(이미지 높이 비율)
TRACK = {"outline": 0.06, "dark": 0.02, "light": 0.02}


def font_path():
    for p in FONTS:
        if p.exists():
            return str(p)
    sys.exit("글꼴 없음: fonts/Pretendard-Black.otf 를 두거나 한글 굵은 글꼴을 깔아 주세요 (찾은 위치: " + ", ".join(str(p) for p in FONTS[:4]) + " …)")


_fcache = {}


def get_font(size):
    if size not in _fcache:
        _fcache[size] = ImageFont.truetype(font_path(), size)
    return _fcache[size]


# ───────── 글자 맞추기 ─────────
def _wlen(font, s, track):
    if not s:
        return 0.0
    return sum(font.getlength(ch) for ch in s) + track * (len(s) - 1)


def _greedy(paragraph, font, track, limit):
    """한 문단을 낱말 단위로 줄바꿈. 한 낱말이 limit보다 길면 글자 단위."""
    out, cur = [], ""
    for w in paragraph.split(" "):
        if w == "":
            continue
        if _wlen(font, w, track) > limit:        # 너무 긴 낱말 → 글자 단위
            if cur:
                out.append(cur); cur = ""
            piece = ""
            for ch in w:
                if piece and _wlen(font, piece + ch, track) > limit:
                    out.append(piece); piece = ch
                else:
                    piece += ch
            cur = piece
            continue
        t = (cur + " " + w) if cur else w
        if cur and _wlen(font, t, track) > limit:
            out.append(cur); cur = w
        else:
            cur = t
    if cur or not out:
        out.append(cur)
    return out


def wrap(text, font, track, limit, balance=True):
    lines = []
    for para in text.split("\n"):
        ls = _greedy(para, font, track, limit)
        if balance and len(ls) > 1:                # 줄 수는 그대로, 가장 좁은 폭으로 → 마지막 줄만 짧아지는 걸 막는다
            lo, hi = max([_wlen(font, w, track) for w in para.split(" ") if w] + [1.0]), float(limit)   # 낱말은 안 쪼갬
            for _ in range(14):
                if lo >= hi:
                    break
                mid = (lo + hi) / 2
                if len(_greedy(para, font, track, mid)) <= len(ls):
                    hi = mid
                else:
                    lo = mid
            ls = _greedy(para, font, track, hi)
        lines += ls
    return lines


def fit(text, bw, bh, style, max_size, min_size=14):
    """칸(bw×bh px)에 들어가는 가장 큰 글자 크기와 줄들."""
    text = text.replace("\\n", "\n")
    tr = TRACK[style]
    words = [w for w in text.replace("\n", " ").split(" ") if w]
    for keep_words in (True, False):               # 먼저 낱말이 안 쪼개지는 크기, 안 되면 글자 단위로 쪼개서라도 큰 글씨
        for size in range(int(max_size), min_size - 1, -2):
            f = get_font(size)
            sw = max(2, round(size / 10)) if style == "outline" else 0
            track = size * tr
            avail_w = bw - 2 * sw
            if keep_words and any(_wlen(f, w, track) > avail_w for w in words):
                continue
            lines = wrap(text, f, track, avail_w)
            lh = size * 1.2
            if len(lines) * lh <= bh - 2 * sw and all(_wlen(f, l, track) <= avail_w + 0.5 for l in lines):
                return size, lines, sw, track, lh
    size = min_size
    f = get_font(size)
    sw = max(2, round(size / 10)) if style == "outline" else 0
    track = size * tr
    return size, wrap(text, f, track, bw - 2 * sw), sw, track, size * 1.2


def draw_box(layer, text, x, y, w, h, style, align="center", valign="middle", max_size=None):
    """투명 레이어 위에 칸 하나의 글자를 그린다 (x,y,w,h = 픽셀)."""
    if not text.strip():
        return
    size, lines, sw, track, lh = fit(text, w, h, style, max_size or h)
    f = get_font(size)
    d = ImageDraw.Draw(layer)
    total = lh * len(lines)
    top = y + {"top": sw, "middle": (h - total) / 2, "bottom": h - total - sw}[valign]
    fill = {"outline": "white", "dark": (0, 0, 0, 255), "light": "white"}[style]
    items = []
    for i, ln in enumerate(lines):
        lw = _wlen(f, ln, track)
        sx = {"left": x + sw, "center": x + (w - lw) / 2, "right": x + w - sw - lw}[align]
        cy = top + i * lh + lh / 2
        cx = sx
        for ch in ln:
            items.append((cx, cy, ch))
            cx += f.getlength(ch) + track
    if style == "outline":                          # 테두리 먼저(이웃 글자를 덮지 않게), 그 위에 흰 글씨
        for cx, cy, ch in items:
            d.text((cx, cy), ch, font=f, fill="black", stroke_width=sw, stroke_fill="black", anchor="lm")
    for cx, cy, ch in items:
        d.text((cx, cy), ch, font=f, fill=fill, anchor="lm")


# ───────── 틀 찾기 ─────────
def resolve_source(c):
    """template.file → fetch.local → template.url(받아서 cache/_templates에 저장). 경로를 돌려준다."""
    t = c.get("template") or {}
    if t.get("file"):
        f = paths.resolve_rel(t["file"])
        if f:
            return f
    loc = (c.get("fetch") or {}).get("local")
    if loc and PROJECT is not None and (PROJECT / loc).exists():
        return PROJECT / loc
    url = t.get("url")
    if not url:
        sys.exit(f"{c['id']}: 빈 틀 파일도 url도 없음 → template.file/url을 채운다 (import_templates.py)")
    ext = pathlib.Path(url.split("?")[0]).suffix.lower() or ".jpg"
    dst = CACHE / "_templates" / f"{c['id']}{ext}"
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        dst.write_bytes(urllib.request.urlopen(req, timeout=40).read())
        print("틀 받음:", dst)
    return dst


def ffprobe_size(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "json", str(path)], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    return int(s["width"]), int(s["height"])


# ───────── 칸 목록·만들기 ─────────
def band_box(side):
    return {"name": "위 띠 글자" if side == "top" else "아래 띠 글자",
            "x": 0.03, "y": 0.0 if side == "top" else 1 - BAND_H, "w": 0.94, "h": BAND_H,
            "style": "outline", "align": "center", "valign": "middle", "_band": True}


def show_boxes(c):
    t = c.get("template")
    if not t:
        sys.exit(f"{c['id']}: template 없음 (빈 틀·글자 칸이 아직 안 들어간 카드)")
    print(f"{c['id']} — {c['name']['ko']} / 틀 {t.get('file') or t.get('url')} {t.get('size') or ''}"
          f"{' (움직이는 짤 → mp4)' if t.get('animated') else ''}{'' if t.get('blank', True) else ' ⚠글자 박힌 틀'}")
    boxes = t.get("boxes") or []
    for i, b in enumerate(boxes, 1):
        print(f"  {i}. {b.get('name')}  [{b.get('style')}, {b.get('align', 'center')}/{b.get('valign', 'middle')}, "
              f"{b['w']:.2f}×{b['h']:.2f}]")
    if not boxes:
        print(f"  칸 없음(반응 짤) → --caption \"글자\" ({t.get('caption') or 'bottom'} 띠)")
    elif t.get("caption"):
        print(f"  + 위·아래 띠도 가능: --caption (기본 {t['caption']})")
    if t.get("note"):
        print("  메모:", t["note"])
    print(f'  예: meme.py make {c["id"]} --text ' + " ".join('"…"' for _ in boxes) if boxes
          else f'  예: meme.py make {c["id"]} --caption "…"')


def make(c, texts, caption, out, width):
    t = c.get("template")
    if not t:
        sys.exit(f"{c['id']}: template 없음")
    boxes = list(t.get("boxes") or [])
    texts = [x for x in (texts or [])]
    if len(texts) > len(boxes):
        sys.exit(f"글자 {len(texts)}개인데 칸은 {len(boxes)}개 ({', '.join(b.get('name', '?') for b in boxes) or '칸 없음 → --caption'})")
    jobs = []
    for b, tx in zip(boxes, texts):
        jobs.append((b, tx))
    if caption:
        jobs.append((band_box(t.get("caption") or "bottom"), caption))

    src = resolve_source(c)
    animated = bool(t.get("animated")) or src.suffix.lower() in VIDEO_EXT
    if animated:
        sw0, sh0 = ffprobe_size(src)
    else:
        im = ImageOps.exif_transpose(Image.open(src))
        im.seek(0) if getattr(im, "is_animated", False) else None
        sw0, sh0 = im.size
    W = int(width) // 2 * 2
    H = round(sh0 * W / sw0) // 2 * 2
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if not animated:
        probe = im.convert("L").resize((W, H))
    # 같은 스타일·비슷한 높이의 칸은 글자 크기를 하나로 맞춘다(드레이크·그루 칸마다 크기가 달라 보였음, 12/20)
    plan = []
    for b, tx in jobs:
        bx, by, bw, bh = b["x"] * W, b["y"] * H, b["w"] * W, b["h"] * H
        style = b.get("style", "outline")
        if b.get("_band") and not animated:   # 흰 띠(밝은 바탕) 위 글자는 검은 글씨가 표준 → 밝으면 dark
            region = probe.crop((int(bx), int(by), int(bx + bw), int(by + bh)))
            if sum(region.getdata()) / max(1, region.width * region.height) > 200:
                style = "dark"
        mx = min(bh, W * 0.11) if b.get("_band") else bh
        own = fit(tx, bw, bh, style, mx)[0] if tx.strip() else None
        plan.append([b, tx, bx, by, bw, bh, style, mx, own])
    for p in plan:
        if p[0].get("_band") or p[8] is None:
            continue
        peers = [q[8] for q in plan if q[8] is not None and not q[0].get("_band") and q[6] == p[6]
                 and 0.6 <= q[5] / p[5] <= 1.67]
        p[7] = min(p[7], min(peers))
    for b, tx, bx, by, bw, bh, style, mx, own in plan:
        draw_box(layer, tx, bx, by, bw, bh, style, b.get("align", "center"), b.get("valign", "middle"), mx)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%m%d_%H%M%S")
    if out:
        dst = pathlib.Path(out)
        dst.parent.mkdir(parents=True, exist_ok=True)
    else:
        dst = OUT_DIR / f"{c['id']}_{stamp}.{'mp4' if animated else 'png'}"
    if animated:
        dst = dst.with_suffix(".mp4")
        png = dst.with_suffix(".text.png")
        layer.save(png)
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-i", str(png), "-filter_complex",
               f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p[o]",
               "-map", "[o]", "-map", "0:a?", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
               "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(dst)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        png.unlink(missing_ok=True)
        if r.returncode:
            sys.exit("ffmpeg 실패:\n" + r.stderr[-800:])
    else:
        base = im.convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
        base.alpha_composite(layer)
        base.convert("RGB").save(dst)
    print("만듦:", dst)
    return dst
