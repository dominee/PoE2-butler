"""Convert poe.ninja charModel / exports to GGG account API character shape.

Used by mock-ggg live fetch and by ``samples/convert.py`` for fixture regeneration.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

FRAME_TO_RARITY = {
    0: "Normal",
    1: "Magic",
    2: "Rare",
    3: "Unique",
    4: "Gem",
    5: "Currency",
    6: "Quest",
    9: "Relic",
}

_STRIP = frozenset({
    "desecrated",
    "desecratedMods",
    "bondedMods",
    "grantedSkills",
    "runeMods",
    "support",
    "gemTabs",
    "gemSkill",
    "gemBackground",
    "weaponRequirements",
    "supportGemRequirements",
    "gemSockets",
    "iconTierText",
    "qualityProperty",
    "artFilename",
    "mutatedMods",
    "mutated",
    "scourgeMods",
    "crucibleMods",
    "fracturedMods",
    "craftedMods",   # now folded into explicitMods with flags.crafted
    "additionalProperties",
    "descrText",
    "secDescrText",
    "prophecyText",
    "note",
    "flavourText",
    "extended",
    "duplicated",
    "synthesised",
    "fractured",
    "replica",
    "stackSize",
})


def _to_itemmod(text: Any) -> dict[str, Any]:
    """Wrap a plain mod string as a GGG 1.0 ItemMod object (no flags)."""
    desc = text.get("description", "") if isinstance(text, dict) else str(text)
    return {"description": desc}


def _to_itemmod_flagged(text: Any, **flags: bool) -> dict[str, Any]:
    """Wrap a plain mod string as a GGG 1.0 ItemMod object with the given flags."""
    desc = text.get("description", "") if isinstance(text, dict) else str(text)
    active_flags = {k: True for k, v in flags.items() if v}
    entry: dict[str, Any] = {"description": desc}
    if active_flags:
        entry["flags"] = active_flags
    return entry


def _upgrade_to_itemmod_format(item: dict[str, Any]) -> None:
    """Convert poe.ninja-style separate mod arrays to GGG 1.0 ItemMod objects in-place.

    poe.ninja charModel format (pre-3.29.0):
    - ``explicitMods``: list[str] — non-flagged mods only
    - ``desecratedMods``: list[str] — desecrated-only mods (green; NOT in explicitMods)
    - ``fracturedMods``: list[str] — fractured mods (amber; NOT in explicitMods)
    - ``craftedMods``: list[str] — bench-crafted mods (blue; NOT in explicitMods)
    - ``mutatedMods``: list[str] — mutated / Vaal mods

    GGG 1.0 format (3.29.0+):
    - ``explicitMods``: list[ItemMod] — ALL explicit mods with per-mod ``flags`` object

    After this function: ``explicitMods`` contains all mods as ItemMod dicts with correct flags.
    The separate arrays are left in place for the caller to strip via ``_STRIP``.
    """
    normal = list(item.get("explicitMods") or [])
    desecrated = list(item.get("desecratedMods") or [])
    fractured = list(item.get("fracturedMods") or [])
    crafted = list(item.get("craftedMods") or [])
    mutated = list(item.get("mutatedMods") or [])

    upgraded: list[dict[str, Any]] = [_to_itemmod(m) for m in normal]
    upgraded += [_to_itemmod_flagged(m, desecrated=True) for m in desecrated]
    upgraded += [_to_itemmod_flagged(m, fractured=True) for m in fractured]
    upgraded += [_to_itemmod_flagged(m, crafted=True) for m in crafted]
    upgraded += [_to_itemmod_flagged(m, mutated=True) for m in mutated]

    # Also upgrade implicit mods (preserve list; no known poe.ninja implicit-flag arrays).
    impl = list(item.get("implicitMods") or [])
    item["implicitMods"] = [_to_itemmod(m) for m in impl]

    item["explicitMods"] = upgraded

CURRENCY_ICONS: dict[str, str] = {
    "Divine Orb": "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvQ3VycmVuY3kvQ3VycmVuY3lNb2RWYWx1ZXMiLCJ3IjoxLCJoIjoxLCJzY2FsZSI6MX1d/e1a54ff97d/CurrencyModValues.png",
    "Chaos Orb": "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvQ3VycmVuY3kvQ3VycmVuY3lSZXJvbGxSYXJlIiwidyI6MSwiaCI6MSwic2NhbGUiOjF9XQ/d119a0d734/CurrencyRerollRare.png",
    "Exalted Orb": "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvQ3VycmVuY3kvQ3VycmVuY3lBZGRNb2RUb1JhcmUiLCJ3IjoxLCJoIjoxLCJzY2FsZSI6MX1d/1e4a9c1e1d/CurrencyAddModToRare.png",
    "Orb of Alteration": "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvQ3VycmVuY3kvQ3VycmVuY3lSZXJvbGxNYWdpYyIsInciOjEsImgiOjEsInNjYWxlIjoxfV0=/85fff943e6/CurrencyRerollMagic.png",
    "Orb of Alchemy": "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvQ3VycmVuY3kvQ3VycmVuY3lVcGdyYWRlVG9SYXJlIiwidyI6MSwiaCI6MSwic2NhbGUiOjF9XQ/667f4e9745/CurrencyUpgradeToRare.png",
    "Orb of Transmutation": "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvQ3VycmVuY3kvQ3VycmVuY3lVcGdyYWRlVG9NYWdpYyIsInciOjEsImgiOjEsInNjYWxlIjoxfV0=/1b6ace67e5/CurrencyUpgradeToMagic.png",
    "Vaal Orb": "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvQ3VycmVuY3kvQ3VycmVuY3lWYWFsIiwidyI6MSwiaCI6MSwic2NhbGUiOjF9XQ/4e04497800/CurrencyVaal.png",
}


def stable_id(name: str) -> str:
    h = hashlib.sha256(name.encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def convert_item_data(raw: dict, *, depth: int = 0) -> dict:
    item = raw.copy()
    item.setdefault("verified", True)
    item.setdefault("identified", True)
    item.setdefault("corrupted", False)
    item.setdefault("doubleCorrupted", False)
    if not item.get("rarity"):
        item["rarity"] = FRAME_TO_RARITY.get(item.get("frameType", 0), "Normal")
    raw_socketed = item.pop("socketedItems", None) or []
    if depth == 0:
        item["socketedItems"] = [
            convert_item_data(si, depth=1) for si in raw_socketed if isinstance(si, dict)
        ]
    # Upgrade poe.ninja string-based separate-array format to GGG 1.0 ItemMod format
    # before stripping the old arrays.
    _upgrade_to_itemmod_format(item)
    for key in _STRIP:
        item.pop(key, None)
    return item


# poe.ninja wraps gear as { itemData, itemSlot }; slot id is authoritative when present.
_POE_NINJA_ITEM_SLOT_TO_INVENTORY_ID: dict[int, str] = {
    1: "Helm",
    2: "Gloves",
    3: "BodyArmour",
    4: "Amulet",
    5: "Boots",
    6: "Offhand",
    7: "Weapon",
    8: "Ring",
    9: "Ring2",
    11: "Belt",
    12: "PassiveJewels",
    14: "Flask",
    15: "Weapon2",
    16: "Offhand2",
}


def convert_item(wrapped: dict) -> dict:
    item = convert_item_data(wrapped["itemData"])
    slot = wrapped.get("itemSlot")
    if isinstance(slot, int):
        mapped = _POE_NINJA_ITEM_SLOT_TO_INVENTORY_ID.get(slot)
        if mapped:
            item["inventoryId"] = mapped
    return item


def convert_skill_group_to_entries(skill: dict) -> list[dict]:
    """Flatten a poe.ninja charModel skill group into individual GGG-style skill entries.

    poe.ninja ``charModel.skills[i]`` groups all gems (active skill + supports + lineage) under
    ``allGems``::

        { "allGems": [{ "name": "Ice Nova", "itemData": {..., "inventoryId": "SkillSlots"}, ... },
                      { "name": "Rakiata's Flow", "itemData": {..., "inventoryId": null}, ... }], ... }

    The live GGG API instead returns **one entry per gem**::

        { "inventoryId": "SkillSlots", "itemData": { "id": "...", "typeLine": "Ice Nova", ... } }

    This function converts the poe.ninja format to match the live GGG format so the backend's
    ``collect_character_items`` path is identical for both data sources.  The active skill keeps its
    ``inventoryId: "SkillSlots"`` (authoritative for ``detail.gems`` classification); supports have
    ``inventoryId: null`` and land in ``detail.inventory``.
    """
    all_gems = skill.get("allGems") or []
    entries: list[dict] = []
    for gem_entry in all_gems:
        if not isinstance(gem_entry, dict):
            continue
        item_data = gem_entry.get("itemData")
        if not isinstance(item_data, dict):
            continue
        converted = convert_item_data(item_data)
        entries.append({
            "inventoryId": converted.get("inventoryId"),
            "itemData": converted,
        })
    return entries


def pack_items(items: list[dict], grid_w: int = 12, grid_h: int = 12) -> list[dict]:
    grid: list[list[bool]] = [[False] * grid_w for _ in range(grid_h * 3)]

    def find_slot(w: int, h: int) -> tuple[int, int] | None:
        for y in range(len(grid) - h + 1):
            for x in range(grid_w - w + 1):
                if all(not grid[yy][xx] for yy in range(y, y + h) for xx in range(x, x + w)):
                    return x, y
        return None

    def mark(x: int, y: int, w: int, h: int) -> None:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                grid[yy][xx] = True

    placed = []
    for item in items:
        w = max(1, item.get("w", 1))
        h = max(1, item.get("h", 1))
        slot = find_slot(w, h)
        if slot is None:
            for _ in range(h):
                grid.append([False] * grid_w)
            slot = find_slot(w, h)
        if slot:
            x, y = slot
            item = dict(item)
            item["x"] = x
            item["y"] = y
            mark(x, y, w, h)
            placed.append(item)
    return placed


def char_model_to_ggg_payload(cm: dict[str, Any], *, id_key: str | None = None) -> dict[str, Any]:
    """GGG-shaped ``{"character": ..., "items": ...}`` from a poe.ninja ``charModel`` dict.

    ``character.skills`` is populated from ``charModel.skills`` so skill gems (active skills,
    supports, and lineage supports) reach the backend's ``collect_character_items`` path.
    """
    name = str(cm["name"])
    key = id_key if id_key is not None else name
    character: dict[str, Any] = {
        "id": stable_id(key),
        "name": name,
        "realm": "pc",
        "class": cm["class"],
        "level": cm["level"],
        "league": cm["league"],
        "experience": 0,
    }
    skill_entries: list[dict] = []
    for s in cm.get("skills", []) or []:
        if isinstance(s, dict):
            skill_entries.extend(convert_skill_group_to_entries(s))
    if skill_entries:
        character["skills"] = skill_entries
    gear = [convert_item(raw) for raw in cm.get("items", []) or []]
    jewels = [convert_item(raw) for raw in cm.get("jewels", []) or []]
    return {"character": character, "items": gear + jewels}


def ninja_model_body_to_ggg(body: dict[str, Any]) -> dict[str, Any]:
    """Parse poe.ninja ``/model/{version}`` JSON (expects ``charModel``)."""
    cm = body.get("charModel")
    if not isinstance(cm, dict):
        raise ValueError("missing_char_model")
    return char_model_to_ggg_payload(cm)


def convert_character_file(path: Path, char_name: str) -> dict[str, Any]:
    import json

    data = json.loads(path.read_text(encoding="utf-8"))
    cm = data["charModel"]
    return char_model_to_ggg_payload(cm, id_key=char_name)
