"""Programmatic API for 여밈다 (Yeomimda) — Korean Meme Cards (used by MCP server and other integrations).

All public functions redirect stdout to stderr during execution so nothing leaks
onto stdio transports (e.g., MCP over stdio). Cards and embedding models are
loaded lazily on first call so server startup stays fast.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import functools
import pathlib
import sys
from typing import Any

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import meme
import prefs
import uses

SEMANTIC_HINT = (
    "Semantic search model is not installed (using keyword + slang search). "
    "Run `python scripts/embed.py get` to enable semantic search."
)

_cards_cache: list[dict[str, Any]] | None = None
_base_uses: dict[str, list[dict[str, Any]]] = {}
_uses_mtime: float | None = None


def _no_stdout(fn):
    """Ensure the wrapped function never writes anything to stdout."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        with contextlib.redirect_stdout(sys.stderr):
            return fn(*args, **kwargs)
    return wrapper


def _load_cards() -> list[dict[str, Any]]:
    """Load YAML cards once and refresh local usage records whenever uses.json changes."""
    global _cards_cache, _base_uses, _uses_mtime
    if _cards_cache is None:
        raw_cards = []
        base_uses: dict[str, list[dict[str, Any]]] = {}
        for p in sorted(meme.CARDS.glob("*.yaml")):
            d = meme.yaml.load(
                p.read_text(encoding="utf-8"),
                Loader=getattr(meme.yaml, "CSafeLoader", meme.yaml.SafeLoader),
            )
            d["_path"] = p
            base_uses[d["id"]] = list(d.get("our_uses") or [])
            raw_cards.append(d)
        _cards_cache = raw_cards
        _base_uses = base_uses
        _uses_mtime = None

    cur_mtime = uses.mtime()
    if _uses_mtime != cur_mtime:
        local_uses = uses.all_uses()
        for c in _cards_cache:
            cid = c["id"]
            c["our_uses"] = list(_base_uses.get(cid, [])) + list(local_uses.get(cid, []))
        _uses_mtime = cur_mtime
    return _cards_cache


def _format_urls(fetch_obj: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for u in (fetch_obj or {}).get("urls") or []:
        if isinstance(u, dict) and u.get("url"):
            item: dict[str, Any] = {"url": str(u["url"])}
            if u.get("start") is not None:
                item["start"] = str(u["start"])
            if u.get("end") is not None:
                item["end"] = str(u["end"])
            if u.get("note"):
                item["note"] = str(u["note"])
            out.append(item)
    return out


def summarize_card(c: dict[str, Any]) -> dict[str, Any]:
    """Convert a raw YAML card into a clean, human-readable summary dict."""
    origin = c.get("origin") or {}
    fetch = c.get("fetch") or {}
    risk = c.get("risk") or {}
    era = c.get("era") or {}
    name = c.get("name") or {}
    ru = meme.recent_uses(c)
    return {
        "id": c["id"],
        "name": {
            "ko": str(name.get("ko") or ""),
            "en": str(name.get("en") or ""),
        },
        "kind": c.get("kind"),
        "region": meme.region(c),
        "era": era.get("status"),
        "meaning": str(c.get("meaning") or ""),
        "use_when": [str(x) for x in (c.get("use_when") or [])],
        "avoid": [str(x) for x in (c.get("avoid") or [])],
        "origin_line": origin.get("line"),
        "origin_look": origin.get("look"),
        "source": origin.get("source"),
        "urls": _format_urls(fetch),
        "risk": {
            "level": risk.get("level"),
            "tags": list(risk.get("tags") or []),
            "note": str(risk.get("note") or ""),
        },
        "verified": origin.get("verified"),
        "recent_uses": [{"date": d.isoformat(), "project": proj} for d, proj in ru],
        "has_template": bool(c.get("template")),
    }


def full_card(c: dict[str, Any]) -> dict[str, Any]:
    """Return full card details including usage/editing guidance (edit, tts, swap, avoid, risk)."""
    origin = c.get("origin") or {}
    fetch = c.get("fetch") or {}
    risk = c.get("risk") or {}
    era = c.get("era") or {}
    edit = c.get("edit") or {}
    tts = c.get("tts") or {}
    swap = c.get("swap") or {}
    name = c.get("name") or {}
    ru = meme.recent_uses(c)

    data: dict[str, Any] = {
        "id": c["id"],
        "name": {
            "ko": str(name.get("ko") or ""),
            "en": str(name.get("en") or ""),
        },
        "aliases": [str(x) for x in (c.get("aliases") or [])],
        "kind": c.get("kind"),
        "region": meme.region(c),
        "meaning": str(c.get("meaning") or ""),
        "explain": str(c.get("explain") or ""),
        "emotion": [str(x) for x in (c.get("emotion") or [])],
        "use_when": [str(x) for x in (c.get("use_when") or [])],
        "avoid": [str(x) for x in (c.get("avoid") or [])],
        "origin": {
            "region": meme.region(c),
            "source": origin.get("source"),
            "year": origin.get("year"),
            "who": origin.get("who"),
            "line": origin.get("line"),
            "look": origin.get("look"),
            "verified": origin.get("verified"),
            "src": origin.get("src"),
            "doubt": origin.get("doubt"),
        },
        "fetch": {
            "query": [str(x) for x in (fetch.get("query") or [])],
            "urls": _format_urls(fetch),
            "local": fetch.get("local"),
        },
        "edit": dict(edit),
        "tts": dict(tts),
        "swap": dict(swap),
        "era": dict(era),
        "risk": {
            "level": risk.get("level"),
            "tags": list(risk.get("tags") or []),
            "note": str(risk.get("note") or ""),
        },
        "recent_uses": [{"date": d.isoformat(), "project": proj} for d, proj in ru],
        "updated": str(c.get("updated") or ""),
    }
    if c.get("template"):
        t = c["template"]
        data["template"] = {
            "url": t.get("url"),
            "page": t.get("page"),
            "size": t.get("size"),
            "blank": t.get("blank", True),
            "animated": bool(t.get("animated")),
            "caption": t.get("caption"),
            "note": t.get("note"),
            "boxes": [
                {
                    "index": i,
                    "name": b.get("name"),
                    "style": b.get("style"),
                    "align": b.get("align", "center"),
                    "valign": b.get("valign", "middle"),
                }
                for i, b in enumerate(t.get("boxes") or [], 1)
            ],
        }
    if c.get("variants"):
        data["variants"] = list(c["variants"])
    if c.get("labels"):
        data["labels"] = {k: v for k, v in c["labels"].items() if v and k != "find"}     # find: words for the site search only
    if c.get("examples"):
        data["examples"] = list(c["examples"])
    return data


BUILDING_HINT = (
    "Semantic search is warming up: card vectors are being built in the background (first run only, a few minutes). "
    "These results use keyword + slang search; try again shortly. "
    "(뜻 검색 준비 중 — 처음 한 번 카드 벡터를 만드는 중이라 지금은 낱말 검색 결과예요.)"
)


def _attach_semantic_meta(payload: dict[str, Any], sem: bool) -> dict[str, Any]:
    payload["semantic"] = bool(sem)
    if not sem:
        try:
            import embed as _e
            building = _e.available() and _e.index_building()
        except Exception:                    # noqa: BLE001
            building = False
        payload["install_hint"] = BUILDING_HINT if building else SEMANTIC_HINT
    return payload


@_no_stdout
def search_memes(
    query: str,
    limit: int = 10,
    kind: str | None = None,
    allow: str | None = None,
) -> dict[str, Any]:
    """Search memes by name, alias, slang, or meaning."""
    query = (query or "").strip()
    if not query:
        return {"ok": False, "error": "Query must not be empty.", "results": []}
    if kind is not None and kind not in meme.KINDS:
        return {
            "ok": False,
            "error": f"Invalid kind '{kind}'. Allowed: {sorted(meme.KINDS)}",
            "results": [],
        }
    limit = max(1, min(int(limit), 50))
    allc = _load_cards()
    res = meme.search_cards(allc, query, kind=kind, fresh=False, allow=allow, limit=limit, semantic=True)
    items = [
        {"score": round(float(item["score"]), 2), **summarize_card(item["card"])}
        for item in res["results"]
    ]
    out: dict[str, Any] = {
        "ok": True,
        "query": query,
        "count": len(items),
        "results": items,
    }
    if res.get("read_as"):                   # typo / initial-consonant shorthand that was read as a known name
        out["read_as"] = [{"from": a, "to": b} for a, b in res["read_as"]]
    if items and not res.get("matched", True):
        out["note"] = "No card matches this by name or label; these are only close in meaning. (이름·꼬리표로 맞은 카드는 없고 뜻이 비슷한 것만이에요.)"
    return _attach_semantic_meta(out, res["semantic"])


@_no_stdout
def pick_memes(
    line: str,
    for_carousel: bool = False,
    allow: str | None = None,
    allow_used: bool = False,
    recent: str | None = None,
    fast: bool = False,
) -> dict[str, Any]:
    """Pick 3 diverse options (A/B/C) plus extra candidates for a single scene line."""
    if recent is not None and recent not in prefs.MODES:
        return {"ok": False, "error": f"Invalid recent '{recent}'. Allowed: {list(prefs.MODES)}"}
    line = (line or "").strip()
    if not line:
        return {"ok": False, "error": "Line must not be empty.", "options": [], "more": []}
    allc = _load_cards()
    ns = argparse.Namespace(
        allow=allow,
        allow_used=allow_used,
        recent=recent,
        for_="carousel" if for_carousel else None,
        fast=fast,
        no_sem=False,
        n=3,
    )
    res = meme.pick_options(allc, line, ns)
    options = [
        {
            "tag": opt["tag"],
            "why": opt["why"],
            "score": round(float(opt["score"]), 2),
            "card": summarize_card(opt["card"]),
        }
        for opt in res["options"]
    ]
    more = [
        {
            "score": round(float(m["score"]), 2),
            "card": summarize_card(m["card"]),
        }
        for m in res["more"]
    ]
    out: dict[str, Any] = {
        "ok": True,
        "line": line,
        "for_carousel": bool(for_carousel),
        "reranked": bool(res["reranked"]),
        "options": options,
        "more": more,
    }
    return _attach_semantic_meta(out, res["sem"])


@_no_stdout
def auto_memes(
    lines: list[str],
    for_carousel: bool = False,
    allow: str | None = None,
    allow_used: bool = False,
    recent: str | None = None,
    fast: bool = False,
) -> dict[str, Any]:
    """Automatically assign one meme per line (no duplicates, mixed kinds/regions, empty if weak)."""
    if recent is not None and recent not in prefs.MODES:
        return {"ok": False, "error": f"Invalid recent '{recent}'. Allowed: {list(prefs.MODES)}"}
    cleaned = [str(s).strip() for s in (lines or []) if str(s).strip()]
    if not cleaned:
        return {"ok": False, "error": "At least one non-empty line is required.", "items": []}
    allc = _load_cards()
    ns = argparse.Namespace(
        allow=allow,
        allow_used=allow_used,
        recent=recent,
        for_="carousel" if for_carousel else None,
        fast=fast,
        no_sem=False,
        min_logit=meme.AUTO_MIN_LOGIT,
    )
    rows = meme.auto_choose(allc, cleaned, ns)
    sem = any(r.get("sem") for r in rows)
    reranked = any(r.get("reranked") for r in rows)
    items = []
    for r in rows:
        items.append(
            {
                "line": r["line"],
                "pick": summarize_card(r["pick"]) if r["pick"] else None,
                "alt": summarize_card(r["alt"]) if r["alt"] else None,
                "note": r["note"],
                "weak": bool(r["weak"]),
                "empty_reason": r["empty_reason"],
                "score": round(float(r["score"]), 2) if r.get("score") is not None else None,
                "logit": round(float(r["logit"]), 2) if r.get("logit") is not None else None,
            }
        )
    out: dict[str, Any] = {
        "ok": True,
        "for_carousel": bool(for_carousel),
        "reranked": reranked,
        "count": len(items),
        "items": items,
    }
    return _attach_semantic_meta(out, sem)


@_no_stdout
def get_meme(card_id: str, allow: str | None = None) -> dict[str, Any]:
    """Return full card information including edit, tts, swap, avoid, and risk details."""
    card_id = (card_id or "").strip()
    allc = _load_cards()
    c = meme.get_card(allc, card_id)
    if not c:
        return {"ok": False, "error": f"Meme card not found: {card_id}"}
    ok_tags = set(filter(None, (allow or "").split(",")))
    if "hate" in meme.tags_of(c) and "hate" not in ok_tags:
        return {"ok": False, "error": f"Card '{card_id}' is hidden by default due to risk tag (hate)."}
    return {"ok": True, "card": full_card(c)}


@_no_stdout
def fetch_meme_clip(card_id: str, out_dir: str | None = None) -> dict[str, Any]:
    """Download the timestamped clip (or copy local/direct source) for a meme card."""
    card_id = (card_id or "").strip()
    allc = _load_cards()
    c = meme.get_card(allc, card_id)
    if not c:
        return {"ok": False, "id": card_id, "status": "not_found", "path": None, "error": f"Meme card not found: {card_id}"}
    if "hate" in meme.tags_of(c):
        return {"ok": False, "id": card_id, "status": "hidden", "path": None, "error": f"Card '{card_id}' is hidden due to risk tag (hate)."}
    res = meme.fetch_clip(c, out_dir=out_dir, capture=True, log=None)
    res["id"] = card_id
    return res


@_no_stdout
def make_meme_image(
    card_id: str,
    texts: list[str] | None = None,
    caption: str | None = None,
    out: str | None = None,
    width: int = 1080,
) -> dict[str, Any]:
    """Render text onto a meme card's blank template image/video and return the output file path."""
    card_id = (card_id or "").strip()
    allc = _load_cards()
    c = meme.get_card(allc, card_id)
    if not c:
        return {"ok": False, "id": card_id, "path": None, "error": f"Meme card not found: {card_id}"}
    if "hate" in meme.tags_of(c):
        return {"ok": False, "id": card_id, "path": None, "error": f"Card '{card_id}' is hidden due to risk tag (hate)."}
    t = c.get("template")
    if not t:
        return {"ok": False, "id": card_id, "path": None, "error": f"Card '{card_id}' does not have a template."}
    text_list = [str(x) for x in (texts or [])]
    if not text_list and not caption:
        boxes = [
            {"index": i, "name": b.get("name"), "style": b.get("style")}
            for i, b in enumerate(t.get("boxes") or [], 1)
        ]
        return {
            "ok": False,
            "id": card_id,
            "path": None,
            "error": "Provide texts (for template boxes) or caption (for reaction band).",
            "template_boxes": boxes,
            "caption_default": t.get("caption") or ("bottom" if not boxes else None),
        }
    try:
        dst = meme.make_card_image(c, text_list, caption, out, width, quiet=True)
    except Exception as e:
        return {"ok": False, "id": card_id, "path": None, "error": str(e)}
    dst_path = pathlib.Path(dst)
    return {
        "ok": True,
        "id": card_id,
        "path": str(dst_path),
        "exists": dst_path.exists(),
        "animated": dst_path.suffix.lower() == ".mp4",
    }


@_no_stdout
def record_meme_use(card_id: str, project: str, note: str = "") -> dict[str, Any]:
    """Record usage of a meme card in local/uses.json so future picks penalize recent repeats."""
    card_id = (card_id or "").strip()
    project = (project or "").strip()
    if not project:
        return {"ok": False, "error": "Project name must not be empty."}
    allc = _load_cards()
    c = meme.get_card(allc, card_id)
    if not c:
        return {"ok": False, "error": f"Meme card not found: {card_id}"}
    uses.record(card_id, project, note or "")
    # Force cache refresh on next read
    global _uses_mtime
    _uses_mtime = None
    return {
        "ok": True,
        "id": card_id,
        "project": project,
        "date": datetime.date.today().isoformat(),
        "note": note or "",
    }


@_no_stdout
def meme_preferences(
    recent: str | None = None,
    issue: str | None = None,
    add_regulars: list[str] | None = None,
    remove_regulars: list[str] | None = None,
) -> dict[str, Any]:
    """Read or change ranking preferences stored in local/prefs.json (only the given values change)."""
    for k, v in (("recent", recent), ("issue", issue)):
        if v is not None and v not in prefs.MODES:
            return {"ok": False, "error": f"Invalid {k} '{v}'. Allowed: {list(prefs.MODES)}"}
    allc = _load_cards()
    missing = [x for x in add_regulars or [] if not meme.get_card(allc, x)]
    if missing:
        return {"ok": False, "error": f"Meme card not found: {', '.join(missing)}"}
    if recent or issue or add_regulars or remove_regulars:
        d = prefs.update(recent, issue, add_regulars or [], remove_regulars or [])
    else:
        d = prefs.load()
    return {"ok": True, **d}
