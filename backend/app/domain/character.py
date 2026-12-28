"""Character domain model."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.domain.item import Item, parse_item, resolve_item_inventory_id
from app.domain.stat_summary import EquipmentStatSummary, summarize_equipment

_CLASS_SUFFIX_RE = re.compile(r"\d+$")


def normalize_character_class(raw: str) -> str:
    """Strip GGG instance suffix (``Mercenary1`` → ``Mercenary``)."""
    s = raw.strip()
    if not s:
        return s
    return _CLASS_SUFFIX_RE.sub("", s)


class CharacterSummary(BaseModel):
    id: str
    name: str
    realm: str = "pc"
    character_class: str = Field(alias="class")
    level: int = 0
    league: str | None = None
    experience: int | None = None
    # PoE2 1.0+: True when this character is a Squire (hired mercenary companion).
    # Squires have a limited equipment set and appear on the character list.
    squire: bool = False

    model_config = {"populate_by_name": True}


class CharacterDetail(BaseModel):
    summary: CharacterSummary
    equipped: list[Item] = Field(default_factory=list)
    gems: list[Item] = Field(default_factory=list)
    jewels: list[Item] = Field(default_factory=list)
    inventory: list[Item] = Field(default_factory=list)
    # PoE2 1.0 Knight: gear equipped on the squire companion.
    # Items here are separate from the knight's own equipped list; same slot names
    # may appear in both (e.g. both knight and squire have a Helm).
    squire: list[Item] = Field(default_factory=list)
    # Cumulative mod rollups; see :mod:`app.domain.stat_summary`.
    stat_summary: EquipmentStatSummary = Field(default_factory=EquipmentStatSummary)
    snapshot_fetched_at: datetime | None = None
    is_historical: bool = False


_EQUIPPED_SLOTS = {
    "Weapon",
    "Weapon2",
    "Offhand",
    "Offhand2",
    "Helm",
    "BodyArmour",
    "Gloves",
    "Boots",
    "Amulet",
    "Ring",
    "Ring2",
    "Belt",
    "Flask",
    "Charm",
}

# Squire companion equipment (PoE2 1.0 Knight ascendancy).
# Squires cannot equip belt or jewellery (no Belt, Amulet, Ring, Ring2, PassiveJewels).
_SQUIRE_SLOTS = {
    "Weapon",
    "Weapon2",
    "Offhand",
    "Offhand2",
    "Helm",
    "BodyArmour",
    "Gloves",
    "Boots",
    "Flask",
    "Charm",
}

_GEM_SLOTS = {"SkillSlots", "AscendancySkills", "DefaultAttackSkills"}
_JEWEL_SLOTS = {"PassiveJewels"}


def _expand_nested_item_dicts(raw: object) -> list[dict[str, Any]]:
    """Walk skill-gem trees from live GGG or poe.ninja payloads.

    Handles three shapes:

    - Flat: ``{ id, typeLine, socketedItems: [...] }`` (poe.ninja top-level allGems)
    - Wrapped: ``{ inventoryId, itemData: { …, socketedItems: [...] } }`` (live GGG skills)
    - Grouped: ``{ gems: [{ inventoryId, itemData: {...} }, ...] }`` (live GGG skill groups)

    Returns the raw dict itself plus all recursively found child item dicts.
    Container/group dicts with no id of their own are included here; the caller's
    ``add()`` function filters them out before storing.
    """
    if not isinstance(raw, dict):
        return []
    out: list[dict[str, Any]] = [raw]
    for key in ("allGems", "gems", "socketedItems"):
        for child in raw.get(key) or []:
            out.extend(_expand_nested_item_dicts(child))
    # Live GGG wraps skill gem data under itemData; also recurse into its gem lists
    inner = raw.get("itemData")
    if isinstance(inner, dict):
        for key in ("allGems", "gems", "socketedItems"):
            for child in inner.get(key) or []:
                out.extend(_expand_nested_item_dicts(child))
    return out


def collect_character_items(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten item dicts from GGG character detail JSON (PoE1, PoE2, and mock shapes).

    Live PoE2 OAuth returns gear under ``character.equipment`` (and ``character.skills``);
    mock / Poe.ninja fixtures use a top-level ``items`` array; PoE1 may use ``inventory``.
    """
    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(raw: object) -> None:
        if not isinstance(raw, dict):
            return
        inner = raw.get("itemData")
        _inner = inner if isinstance(inner, dict) else {}
        # Resolve the best available stable identity for this item dict.
        # Live GGG may omit "id" for granted skills; fall back to typeLine so
        # that items with the same type are still correctly deduplicated.
        iid = str(
            raw.get("id")
            or _inner.get("id")
            or raw.get("typeLine")
            or _inner.get("typeLine")
            or raw.get("name")
            or _inner.get("name")
            or ""
        ).strip()
        if not iid:
            # Pure container/group dicts (e.g. { "gems": [...] }) have no id,
            # typeLine, or name — skip them entirely; they are not items.
            return
        if iid in seen:
            return
        seen.add(iid)
        out.append(raw)

    for raw in payload.get("items") or []:
        add(raw)
    for raw in payload.get("equipment") or []:
        add(raw)

    char = payload.get("character")
    if isinstance(char, dict):
        for key in ("equipment", "inventory", "rucksack", "jewels"):
            for raw in char.get(key) or []:
                add(raw)
        for raw in char.get("skills") or []:
            for expanded in _expand_nested_item_dicts(raw):
                add(expanded)

    return out


_MERCENARY_COMPANION_PREFIX = "MercenaryCompanion"


def collect_squire_items(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Return raw item dicts from the squire's gear (``character.squire`` array).

    ``character.squire`` is ``?array of Item`` in GGG PoE2 character detail payloads
    (PoE2 1.0 Knight ascendancy companion).  Returns an empty list when the field is
    absent, ``null``, a boolean, or any non-list value.

    Live GGG uses ``MercenaryCompanion*`` prefixed inventory IDs for squire slots
    (e.g. ``"MercenaryCompanionHelm"``).  These are normalised to standard slot names
    (e.g. ``"Helm"``) before returning so downstream bucketing against ``_SQUIRE_SLOTS``
    works without special-casing.
    """
    char = payload.get("character") or {}
    squire_raw = char.get("squire")
    if not isinstance(squire_raw, list):
        return []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    def _item_id(raw: dict[str, Any]) -> str:
        inner = raw.get("itemData")
        if isinstance(inner, dict):
            return str(inner.get("id") or raw.get("id") or "").strip()
        return str(raw.get("id") or "").strip()

    def _normalize(raw: dict[str, Any]) -> dict[str, Any]:
        """Strip MercenaryCompanion prefix from inventoryId when present."""
        inv_id = raw.get("inventoryId", "")
        if isinstance(inv_id, str) and inv_id.startswith(_MERCENARY_COMPANION_PREFIX):
            return {**raw, "inventoryId": inv_id[len(_MERCENARY_COMPANION_PREFIX):]}
        return raw

    for raw in squire_raw:
        if not isinstance(raw, dict):
            continue
        iid = _item_id(raw)
        if not iid or iid in seen:
            continue
        seen.add(iid)
        out.append(_normalize(raw))
    return out


def parse_summaries(payload: dict[str, Any]) -> list[CharacterSummary]:
    raw = payload.get("characters") or []
    out: list[CharacterSummary] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        out.append(
            CharacterSummary(
                id=str(entry.get("id") or entry.get("name") or ""),
                name=str(entry.get("name", "")),
                realm=str(entry.get("realm", "pc")),
                **{"class": normalize_character_class(str(entry.get("class", "")))},
                level=int(entry.get("level", 0)),
                league=entry.get("league"),
                experience=entry.get("experience"),
                # squire: True only when the list entry explicitly says squire=True (bool).
                # An array value means this is a Knight's squire-gear field, not a Squire character.
                squire=entry.get("squire") is True,
            )
        )
    return out


def _parse_items_into_buckets(
    raws: list[dict[str, Any]],
    equipped_slot_set: frozenset[str],
) -> tuple[list[Item], list[Item], list[Item], list[Item]]:
    """Parse raw item dicts into (equipped, gems, jewels, inventory) buckets.

    ``equipped_slot_set`` defines which inventory IDs land in ``equipped``; use
    ``_EQUIPPED_SLOTS`` for the knight's gear or ``_SQUIRE_SLOTS`` for squire gear.
    Gems and jewels are only relevant for the knight; squire raws won't have them.
    """
    equipped: list[Item] = []
    gems: list[Item] = []
    jewels: list[Item] = []
    inventory: list[Item] = []
    for raw in raws:
        if not isinstance(raw, dict):
            continue
        item = parse_item(raw)
        iid = resolve_item_inventory_id(raw) or item.inventory_id
        if item.is_charm and iid == "Flask":
            iid = "Charm"
        if iid and item.inventory_id != iid:
            item = item.model_copy(update={"inventory_id": iid})
        if iid in equipped_slot_set:
            equipped.append(item)
        elif iid in _GEM_SLOTS:
            gems.append(item)
        elif iid in _JEWEL_SLOTS:
            jewels.append(item)
        else:
            inventory.append(item)
    return equipped, gems, jewels, inventory


def parse_detail(payload: dict[str, Any]) -> CharacterDetail:
    char = payload.get("character") or {}

    # summary.squire: True only when this character IS a Squire companion (bool field).
    # character.squire as an array means Knight's squire gear — that populates detail.squire.
    squire_field = char.get("squire")
    summary = CharacterSummary(
        id=str(char.get("id") or char.get("name") or ""),
        name=str(char.get("name", "")),
        realm=str(char.get("realm", "pc")),
        **{"class": normalize_character_class(str(char.get("class", "")))},
        level=int(char.get("level", 0)),
        league=char.get("league"),
        experience=char.get("experience"),
        squire=squire_field is True,
    )

    equipped, gems, jewels, inventory = _parse_items_into_buckets(
        collect_character_items(payload), frozenset(_EQUIPPED_SLOTS)
    )

    # Squire companion gear — separate bucket; same slot names may appear for both
    # the knight and the squire (e.g. both wearing a Helm).
    squire_equipped, _, _, _ = _parse_items_into_buckets(
        collect_squire_items(payload), frozenset(_SQUIRE_SLOTS)
    )

    return CharacterDetail(
        summary=summary,
        equipped=equipped,
        gems=gems,
        jewels=jewels,
        inventory=inventory,
        squire=squire_equipped,
        stat_summary=summarize_equipment(equipped),
    )
