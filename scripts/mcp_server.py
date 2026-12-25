"""MCP server (stdio) for 여밈다 (Yeomimda) — Korean Meme Cards.

Built with the official Python MCP SDK (`mcp==2.4.0`; falls back to FastMCP on mcp<2).
Run:
    python scripts/mcp_server.py
"""
from __future__ import annotations

import pathlib
import sys
from typing import Any

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore[no-redef]

import os
os.environ.setdefault("MEME_INDEX_BACKGROUND", "1")   # 첫 호출에 카드 벡터를 만드느라 수 분 멈추지 않게 (embed.zscores)
import api

mcp = MCPServer(
    "yeomimda",
    instructions=(
        "Search, pick, inspect, fetch clips, and generate template images from "
        "Korean & global meme cards. Risk-tagged cards (e.g., hate) are hidden by default."
    ),
)


@mcp.tool()
def search_memes(
    query: str,
    limit: int = 10,
    kind: str | None = None,
) -> dict[str, Any]:
    """Search meme cards by name, alias, slang, meaning, or what the picture shows (똥개 -> dog memes).

    Typos and initial-consonant shorthand (무야오, ㅇㅉㅌㅂ) are read as the closest known name and reported in `read_as`.

    Optional `kind` filter: scene, image, sound, line, or format.
    If the semantic embedding model is not installed, falls back to keyword + slang search with `semantic: false`.

    Korean example: search_memes(query="죽빵치고싶다", limit=5)
    """
    return api.search_memes(query=query, limit=limit, kind=kind)


@mcp.tool()
def pick_memes(
    line: str,
    for_carousel: bool = False,
    recent: str | None = None,
) -> dict[str, Any]:
    """Recommend 3 diverse meme options (A: top match, B: different region/kind, C: different kind/trending) plus extra candidates for a single scene line.

    Recently used memes rank lower by default. If the user wants to reuse memes, pass `recent="keep"` for this call ("back" = lower, "hide" = exclude), or save it with `meme_preferences`. Set `for_carousel=True` to exclude audio-only sound memes and rank cards with a usable picture (template or timed clip) first.

    Korean example: pick_memes(line="기말 범위 보고 현타")
    """
    return api.pick_memes(line=line, for_carousel=for_carousel, recent=recent)


@mcp.tool()
def auto_memes(
    lines: list[str],
    for_carousel: bool = False,
    recent: str | None = None,
) -> dict[str, Any]:
    """Automatically choose one meme per script line without duplicates, mixing kinds and regions.

    Weak matches are flagged (`weak: true`) and very weak lines are left empty (`pick: null`) with `empty_reason`.

    Korean example: auto_memes(lines=["조회수 갑자기 터짐", "마감 1시간 전 멘붕", "결국 해냈다"])
    """
    return api.auto_memes(lines=lines, for_carousel=for_carousel, recent=recent)


@mcp.tool()
def get_meme(id: str) -> dict[str, Any]:
    """Get full details of a meme card by ID, including usage guidance (edit, tts, swap, avoid, risk) and template boxes.

    Korean example: get_meme(id="muyaho")
    """
    return api.get_meme(card_id=id)


@mcp.tool()
def fetch_meme_clip(id: str) -> dict[str, Any]:
    """Download the timestamped source clip (via yt-dlp) or direct media file for a meme card and return its local file path.

    Returns a friendly error if yt-dlp is not installed or if the card has no timestamped source URLs.

    Korean example: fetch_meme_clip(id="muyaho")
    """
    return api.fetch_meme_clip(card_id=id)


@mcp.tool()
def make_meme_image(
    id: str,
    texts: list[str] | None = None,
    caption: str | None = None,
) -> dict[str, Any]:
    """Render Korean/English text onto a meme card's blank template image or animated GIF/MP4 and return the output file path.

    Pass `texts` in template box order (use `get_meme` to see boxes) and/or `caption` for a top/bottom reaction band.

    Korean example: make_meme_image(id="drake-hotline-bling", texts=["밤새서 수동 편집", "AI로 5분 컷"])
    """
    return api.make_meme_image(card_id=id, texts=texts or [], caption=caption)


@mcp.tool()
def record_meme_use(
    id: str,
    project: str,
    note: str = "",
) -> dict[str, Any]:
    """Record that a meme card was used in a project (saved to local/uses.json) so future picks penalize recent repeats.

    Korean example: record_meme_use(id="muyaho", project="ep01-demo", note="오프닝 환호 컷")
    """
    return api.record_meme_use(card_id=id, project=project, note=note)


@mcp.tool()
def meme_preferences(
    recent: str | None = None,
    issue: str | None = None,
    add_regulars: list[str] | None = None,
    remove_regulars: list[str] | None = None,
) -> dict[str, Any]:
    """Read or save the user's ranking preferences. Call with no arguments to see them; change them only when the user asks.

    `recent`: memes used in the last 45 days. `issue`: memes of real people in confirmed scandals.
    Both take "keep" (rank as usual), "back" (rank lower, default) or "hide" (exclude).
    `add_regulars` / `remove_regulars`: card IDs of the user's signature memes, which never get the recent-use penalty.

    Korean example: meme_preferences(recent="keep")  /  meme_preferences(add_regulars=["muyaho"])
    """
    return api.meme_preferences(recent=recent, issue=issue, add_regulars=add_regulars, remove_regulars=remove_regulars)


def main() -> None:
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
