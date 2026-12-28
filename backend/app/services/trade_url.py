"""Trade search payload and URL builders.

Three flows are supported, each a pure function over a normalized :class:`Item`:

* :func:`build_exact_search` — "find the same item" with a configurable stat
  tolerance (default ``10%``). Each numeric mod becomes a filter with
  ``min = floor(value * (1 - t))`` and ``max = ceil(value * (1 + t))``.
* :func:`build_upgrade_search` — "find an upgrade": each numeric mod becomes
  a hard filter with ``min = floor(value * 0.95)`` and no upper bound.
* :func:`build_weighted_upgrade_search` — "find an upgrade (weighted)": stats
  are combined into a single GGG ``weight`` group.  Each stat's weight derives
  from its current tier (T1=30, T2=20, T3=15, T4+=10).  The group floor is
  ``floor(Σ(baseline × weight) × 0.85)``.  Mods without a resolvable stat id
  are silently skipped.  This generates a more flexible trade search than hard
  per-stat minimums.

Stat text mapping uses a small bundled template→hash map plus optional Redis
catalogue (see :mod:`app.services.trade_stat_catalog`). Filters keep human
``text`` / ``template`` for the clipboard payload; GGG POST bodies use only
``id`` + ``value`` (see :func:`app.services.trade_ggg_body.ggg_search_body_from_result_payload`).
"""

from __future__ import annotations

import base64
import gzip
import json
import math
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from app.domain.item import Item, strip_item_mod_text
from app.services.trade_stat_catalog import bundled_trade_stat_id

# Browser deep-link route on the PoE2 trade site:
#   /trade/search/:realm?/:league?/:state?
# The shorter ``/trade/<league>/<id>`` path redirects to a blank default search.
# Server-side API endpoints stay on pathofexile.com (``/api/trade2/...``).
TRADE_BASE = "https://pathofexile2.com/trade/search/poe2"


# Only values accepted by ``type_filters.filters.rarity.option`` on PoE2 trade.
# Currency / gems / div cards are not rarity filters (GGG returns ``Unknown rarity type``).
RARITY_TO_TRADE_OPTION: dict[str, str | None] = {
    "Normal": "normal",
    "Magic": "magic",
    "Rare": "rare",
    "Unique": "unique",
    "Currency": None,
    "Gem": None,
    "DivinationCard": None,
    "QuestItem": None,
}


@dataclass(frozen=True)
class ParsedMod:
    """A single stat extracted from a mod text line.

    ``template`` replaces each numeric value with ``#`` so that text can later
    be matched against the GGG stat id catalogue.  ``values`` captures the
    numeric parts (either as a single number or a low/high pair).
    """

    text: str
    template: str
    values: list[float]
    is_percent: bool


_NUMBER_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")


def parse_mod_line(text: str) -> ParsedMod:
    """Extract numeric values from a mod line."""
    text = strip_item_mod_text(text)
    matches = _NUMBER_RE.findall(text)
    values = [float(m) for m in matches]
    template = _NUMBER_RE.sub("#", text)
    is_percent = "%" in text
    return ParsedMod(text=text, template=template, values=values, is_percent=is_percent)


_FP_EPS = 1e-9


def _window(value: float, tolerance_pct: float) -> tuple[float, float]:
    """Symmetric ±N% window around ``value``.

    Returns ``(lo, hi)`` with ``lo <= hi`` even when ``value`` is negative.
    """
    t = tolerance_pct / 100.0
    a = value * (1.0 - t)
    b = value * (1.0 + t)
    return (a, b) if a <= b else (b, a)


def _floor_int(value: float) -> int:
    # Guard against floating-point drift like 110.00000000000001 -> ceil -> 111.
    return int(math.floor(value + _FP_EPS))


def _ceil_int(value: float) -> int:
    return int(math.ceil(value - _FP_EPS))


_TIER_WEIGHTS: dict[int, int] = {1: 30, 2: 20, 3: 15}
_DEFAULT_WEIGHT = 10
# GGG anonymous trade API limits weight-group complexity more aggressively than "and" groups.
# Empirically: "and"/6 filters → complexity 14 (ok); "weight"/4 → 400 too-complex.
# 3 weight filters keeps the estimated complexity safely below the anonymous cap.
_WEIGHT_FILTER_CAP = 3


def _tier_weight(tier: int | None) -> int:
    """Map GGG tier (1=best) to a search weight. T4 and below → default."""
    if tier is None or tier not in _TIER_WEIGHTS:
        return _DEFAULT_WEIGHT
    return _TIER_WEIGHTS[tier]


def _bucketize(item: Item) -> list[tuple[str, str]]:
    """Return (bucket, text) pairs for every numeric mod carried by the item."""
    pairs: list[tuple[str, str]] = []
    for mod in item.implicit_mods:
        pairs.append(("implicit", mod))
    for mod in item.explicit_mods:
        pairs.append(("explicit", mod))
    for mod in item.rune_mods:
        pairs.append(("rune", mod))
    for mod in item.enchant_mods:
        pairs.append(("enchant", mod))
    for mod in item.crafted_mods:
        pairs.append(("crafted", mod))
    return pairs


def _stat_filters_for_exact(
    pairs: list[tuple[str, str]], tolerance_pct: float
) -> list[dict[str, Any]]:
    filters: list[dict[str, Any]] = []
    for bucket, text in pairs:
        parsed = parse_mod_line(text)
        if not parsed.values:
            filters.append({"bucket": bucket, "text": parsed.text, "template": parsed.template})
            continue
        # Many mods carry two numbers (e.g. "Adds 18 to 32 Physical Damage").
        # For those we use the *average* as the baseline: a user usually
        # wants similar rolls, not two independent windows.
        baseline = sum(parsed.values) / len(parsed.values)
        lo, hi = _window(baseline, tolerance_pct)
        row: dict[str, Any] = {
            "bucket": bucket,
            "text": parsed.text,
            "template": parsed.template,
            "value": {"min": _floor_int(lo), "max": _ceil_int(hi)},
        }
        sid = bundled_trade_stat_id(bucket, parsed.template)
        if sid:
            row["id"] = sid
        filters.append(row)
    return filters


def _stat_filters_for_upgrade(pairs: list[tuple[str, str]]) -> list[dict[str, Any]]:
    filters: list[dict[str, Any]] = []
    for bucket, text in pairs:
        parsed = parse_mod_line(text)
        if not parsed.values:
            continue  # upgrade only cares about numeric mods
        baseline = sum(parsed.values) / len(parsed.values)
        floor_min = _floor_int(baseline * 0.95)
        row: dict[str, Any] = {
            "bucket": bucket,
            "text": parsed.text,
            "template": parsed.template,
            "value": {"min": floor_min},
        }
        sid = bundled_trade_stat_id(bucket, parsed.template)
        if sid:
            row["id"] = sid
        filters.append(row)
    return filters


def _query_shell(
    item: Item, stats: list[dict[str, Any]], *, exact_sockets: bool = True
) -> dict[str, Any]:
    """Build the GGG PoE2 trade query (``query`` + ``sort``).

    PoE2 expects base item name as a plain string in ``query["type"]``, not
    ``type_filters.filters.type`` (that shape is invalid). Rarity uses
    ``filters.type_filters.filters.rarity`` alongside ``type`` when set.

    **Instant Buyout** uses top-level ``query.status.option = "securable"``.
    The filter metadata groups that as ``status_filters`` in
    ``GET /api/trade2/data/filters``, but ``POST …/search`` rejects
    ``query.filters.status_filters`` (``Unknown filter group``).

    We do **not** send ``trade_filters.sale_type`` with JSON ``null`` for
    “Buyout or Fixed Price”: GGG returns ``Invalid sale type``. Securable
    listings are already instant-buyout scope; omitting ``trade_filters`` keeps
    the payload valid.

    Socket count filtering: ``exact_sockets=True`` (default, exact search) pins
    ``min=max=count``; ``exact_sockets=False`` (upgrade search) sets ``min=count``
    only.  Exceptional (uncorrupted) multi-socket items are rare and priced very
    differently from corrupted ones, so matching the count avoids comparing unequal
    populations.  Filter IDs confirmed from ``GET /api/trade2/data/filters``:
    ``equipment_filters.rune_sockets`` for gear (field renamed "Augmentable Sockets"
    in 0.4.0, id unchanged); ``misc_filters.gem_sockets`` for skill gems.
    """
    query: dict[str, Any] = {"status": {"option": "securable"}}
    if item.base_type:
        query["type"] = item.base_type
    # Uniques are identified by ``name`` + ``type`` (base); ``type`` alone matches every base.
    if item.rarity == "Unique" and item.name.strip():
        query["name"] = item.name.strip()
    filt = query.setdefault("filters", {})
    rarity_option = RARITY_TO_TRADE_OPTION.get(item.rarity)
    if rarity_option:
        tf = filt.setdefault("type_filters", {})
        tf["disabled"] = False
        tf.setdefault("filters", {})["rarity"] = {"option": rarity_option}
    mf = filt.setdefault("misc_filters", {})
    mf["disabled"] = False
    mf_f = mf.setdefault("filters", {})
    mf_f["corrupted"] = {"option": "true" if item.corrupted else "false"}
    mf_f["twice_corrupted"] = {"option": "true" if item.double_corrupted else "false"}
    socket_count = len(item.sockets)
    if socket_count > 0:
        socket_val: dict[str, int] = {"min": socket_count}
        if exact_sockets:
            socket_val["max"] = socket_count
        if item.rarity == "Gem":
            mf_f["gem_sockets"] = socket_val
        else:
            ef = filt.setdefault("equipment_filters", {})
            ef["disabled"] = False
            ef.setdefault("filters", {})["rune_sockets"] = socket_val
    if stats:
        query["stats"] = [{"type": "and", "filters": stats}]
    return {"query": query, "sort": {"price": "asc"}}


def stat_filters_for_exact_item(item: Item, tolerance_pct: float) -> list[dict[str, Any]]:
    """Stat filter rows for an exact search (same rules as :func:`build_exact_search`)."""
    if tolerance_pct < 0:
        raise ValueError("tolerance_pct_must_be_non_negative")
    return _stat_filters_for_exact(_bucketize(item), tolerance_pct)


def build_exact_search_with_stat_filters(
    item: Item,
    stat_filters: list[dict[str, Any]],
    *,
    tolerance_pct: float = 10.0,
    league: str | None = None,
) -> dict[str, Any]:
    """Build exact search payload using a (possibly relaxed) stat filter list."""
    if tolerance_pct < 0:
        raise ValueError("tolerance_pct_must_be_non_negative")
    payload = _query_shell(item, stat_filters)
    payload["mode"] = "exact"
    payload["tolerance_pct"] = tolerance_pct
    return {
        "mode": "exact",
        "league": (league or "").strip(),
        "url": build_trade_url((league or "").strip()),
        "payload": payload,
    }


def build_exact_search(
    item: Item,
    *,
    tolerance_pct: float = 10.0,
    league: str | None = None,
) -> dict[str, Any]:
    """Payload + URL for a "find the same item" trade search.

    ``tolerance_pct`` is the symmetric percentage window around each numeric
    stat. ``0`` collapses the window to the exact value; ``100`` doubles it.
    """
    if tolerance_pct < 0:
        raise ValueError("tolerance_pct_must_be_non_negative")
    stats = stat_filters_for_exact_item(item, tolerance_pct)
    payload = _query_shell(item, stats)
    payload["mode"] = "exact"
    payload["tolerance_pct"] = tolerance_pct
    return {
        "mode": "exact",
        "league": (league or "").strip(),
        "url": build_trade_url((league or "").strip()),
        "payload": payload,
    }


def build_upgrade_search(item: Item, *, league: str | None = None) -> dict[str, Any]:
    """Payload + URL for a "find an upgrade" search.

    Each numeric stat has its lower bound pinned at ``floor(value * 0.95)``
    with no upper bound.  Non-numeric stats are dropped; they cannot anchor
    an upgrade window.
    """
    stats = _stat_filters_for_upgrade(_bucketize(item))
    payload = _query_shell(item, stats, exact_sockets=False)
    payload["mode"] = "upgrade"
    return {
        "mode": "upgrade",
        "league": league or "",
        "url": build_trade_url(league or ""),
        "payload": payload,
    }


def _bucketize_with_tiers(item: Item) -> list[tuple[str, str, int | None]]:
    """Return (bucket, text, tier) triples for every mod carried by the item."""
    result: list[tuple[str, str, int | None]] = []
    for i, mod in enumerate(item.implicit_mods):
        tier = item.implicit_mod_details[i].tier if i < len(item.implicit_mod_details) else None
        result.append(("implicit", mod, tier))
    for i, mod in enumerate(item.explicit_mods):
        tier = item.explicit_mod_details[i].tier if i < len(item.explicit_mod_details) else None
        result.append(("explicit", mod, tier))
    for mod in item.rune_mods:
        result.append(("rune", mod, None))
    for mod in item.enchant_mods:
        result.append(("enchant", mod, None))
    for mod in item.crafted_mods:
        result.append(("crafted", mod, None))
    return result


def _weighted_stat_filters(
    triples: list[tuple[str, str, int | None]],
) -> tuple[list[dict[str, Any]], int]:
    """Build weighted-sum filter entries and compute an initial group value floor.

    All numeric mods are included regardless of whether a bundled stat id exists.
    Entries that have no bundled id yet carry ``template`` + ``bucket`` so that
    :func:`app.services.trade_stat_index.enrich_trade_payload_stat_ids` can fill
    them in from the live GGG stat index.  A ``_bxw`` (baseline × weight) key is
    stored on each entry so the caller can recompute the floor after enrichment
    (dropping entries that still have no ``id``).

    GGG's anonymous trade API counts weight-group complexity higher than ``"and"``
    groups; to stay within its limit the result is capped at
    :data:`_WEIGHT_FILTER_CAP` entries sorted by ``_bxw`` descending (keeping the
    highest-impact stats).

    Returns ``(filters, initial_floor)`` where ``initial_floor`` is computed over
    the selected mods — the caller should call :func:`fix_weight_group_floor` on the
    assembled payload after enrichment to produce the final accurate floor.
    """
    candidates: list[dict[str, Any]] = []
    for bucket, text, tier in triples:
        parsed = parse_mod_line(text)
        if not parsed.values:
            continue
        baseline = sum(parsed.values) / len(parsed.values)
        weight = _tier_weight(tier)
        entry: dict[str, Any] = {
            "value": {"weight": weight},
            "text": parsed.text,
            "template": parsed.template,
            "bucket": bucket,
            "_bxw": baseline * weight,  # stripped by ggg_search_body_from_result_payload
        }
        sid = bundled_trade_stat_id(bucket, parsed.template)
        if sid:
            entry["id"] = sid
        candidates.append(entry)

    # Sort by descending contribution and cap to stay within GGG's anonymous limit.
    candidates.sort(key=lambda e: e["_bxw"], reverse=True)
    filters = candidates[:_WEIGHT_FILTER_CAP]

    weighted_sum = sum(e["_bxw"] for e in filters)
    floor_val = _floor_int(weighted_sum * 0.85)
    return filters, floor_val


def fix_weight_group_floor(payload: dict[str, Any]) -> None:
    """Recompute the weight group floor after stat-id enrichment.

    Call this after :func:`enrich_trade_payload_stat_ids` so the floor only
    counts mods that actually received an ``id`` (others will be dropped by
    :func:`ggg_search_body_from_result_payload`).  Silently skips payloads
    without a ``weight`` stat group.
    """
    stats = (payload.get("query") or {}).get("stats") or []
    for block in stats:
        if not isinstance(block, dict) or block.get("type") != "weight":
            continue
        filters = block.get("filters") or []
        weighted_sum = sum(
            float(f.get("_bxw") or 0.0) for f in filters if isinstance(f, dict) and "id" in f
        )
        block["value"] = {"min": _floor_int(weighted_sum * 0.85)}


def build_weighted_upgrade_search(item: Item, *, league: str | None = None) -> dict[str, Any]:
    """Payload + URL for a weighted-sum upgrade search.

    Weights are derived from the current mod tier (T1=30, T2=20, T3=15,
    T4+=10).  The GGG ``weight`` group floor is
    ``floor(Σ(baseline × weight) × 0.85)`` so that the search finds items
    with stats slightly stronger overall than the current item without
    requiring every individual stat to be higher.

    Mods whose template cannot be resolved to a stat id are silently dropped.
    If no stat ids are resolvable the query falls back to base-type + rarity
    filtering only.
    """
    triples = _bucketize_with_tiers(item)
    weight_filters, floor_val = _weighted_stat_filters(triples)
    payload = _query_shell(item, [], exact_sockets=False)
    if weight_filters:
        payload["query"]["stats"] = [
            {"type": "weight", "filters": weight_filters, "value": {"min": floor_val}}
        ]
    payload["mode"] = "weighted_upgrade"
    return {
        "mode": "weighted_upgrade",
        "league": league or "",
        "url": build_trade_url(league or ""),
        "payload": payload,
    }


def build_trade_url(league: str) -> str:
    """Trade site URL for a league (no search id)."""
    if not league:
        return TRADE_BASE
    return f"{TRADE_BASE}/{quote(league, safe='')}"


def encode_trade_search_id(query: dict[str, Any]) -> str:
    """Encode a trade ``query`` object as the site's search-state id.

    GGG search ids are gzip + URL-safe base64 of the JSON query. Used when the
    POST to ``/api/trade2/search`` fails so the browser still opens the same
    filters instead of a blank default search.
    """
    raw = json.dumps(query, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    compressed = bytearray(gzip.compress(raw, compresslevel=9, mtime=0))
    if len(compressed) > 9:
        compressed[9] = 3  # Unix, matching GGG's gzip OS byte
    return base64.urlsafe_b64encode(bytes(compressed)).decode("ascii").rstrip("=")


def build_trade_url_with_search_id(league: str, search_id: str) -> str:
    """Public trade URL including search id: ``…/trade/search/poe2/<league>/<id>``."""
    base = build_trade_url(league)
    sid = (search_id or "").strip()
    if not sid:
        return base
    return f"{base}/{sid}"
