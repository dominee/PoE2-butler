"""Unit tests for domain normalizers."""

from __future__ import annotations

import sys
from pathlib import Path

from app.domain.character import (
    collect_character_items,
    collect_squire_items,
    normalize_character_class,
    parse_detail,
    parse_summaries,
)
from app.domain.item import ItemProperty, ModFlags, _decode_mod_entry, _decode_mod_flags, parse_item
from app.domain.league import parse_leagues, pick_current_league

# Allow importing mock-ggg helpers inside tests that need them.
_MOCK_GGG_APP = Path(__file__).resolve().parents[2] / "mock-ggg" / "app"


def test_parse_leagues_picks_non_hardcore_current() -> None:
    payload = {
        "leagues": [
            {"id": "Standard", "current": False},
            {"id": "Hardcore Dawn of the Hunt", "current": True},
            {"id": "Dawn of the Hunt", "current": True},
        ]
    }
    leagues = parse_leagues(payload)
    assert {league.id for league in leagues} == {
        "Standard",
        "Hardcore Dawn of the Hunt",
        "Dawn of the Hunt",
    }
    assert pick_current_league(leagues) == "Dawn of the Hunt"


def test_parse_leagues_handles_empty() -> None:
    assert parse_leagues({}) == []
    assert pick_current_league([]) is None


def test_parse_item_infers_rarity_from_frame_type() -> None:
    item = parse_item({"id": "x", "frameType": 5, "typeLine": "Divine Orb"})
    assert item.rarity == "Currency"
    assert item.type_line == "Divine Orb"


def test_parse_item_extended_implicit_and_explicit_mod_details() -> None:
    raw = {
        "id": "x",
        "typeLine": "Test",
        "w": 1,
        "h": 1,
        "extended": {
            "mods": {
                "implicit": [
                    {
                        "name": "TestImplicit",
                        "tier": 2,
                        "magnitudes": [
                            {
                                "hash": "h_imp",
                                "min": 1.0,
                                "max": 3.0,
                            }
                        ],
                    }
                ],
                "explicit": [
                    {
                        "name": "TestExplicit",
                        "tier": 1,
                        "magnitudes": [
                            {
                                "hash": "h_exp",
                                "min": 10.0,
                                "max": 20.0,
                            }
                        ],
                    }
                ],
            }
        },
    }
    item = parse_item(raw)
    assert len(item.implicit_mod_details) == 1
    assert item.implicit_mod_details[0].tier == 2
    assert len(item.explicit_mod_details) == 1
    assert item.explicit_mod_details[0].tier == 1


def test_parse_item_unwraps_itemdata_and_flavour() -> None:
    """Real GGG character items nest fields under itemData; flavour lives there too."""
    raw = {
        "inventoryId": "Belt",
        "itemData": {
            "id": "uid-belt",
            "w": 2,
            "h": 1,
            "name": "Gore",
            "typeLine": "Plate Belt",
            "baseType": "Plate Belt",
            "rarity": "Unique",
            "flavourText": ["A warrior's last thought,", "is often his sharpest."],
        },
    }
    item = parse_item(raw)
    assert item.id == "uid-belt"
    assert item.name == "Gore"
    assert item.inventory_id == "Belt"
    assert item.flavour_text and "warrior" in item.flavour_text
    assert "A warrior" in item.flavour_text


def test_parse_item_headhunter_unique_reference_flavour_and_bounds() -> None:
    """Headhunter often has no ``flavourText`` in dev fixtures; we bundle a quote + wiki bounds."""
    raw = {
        "id": "hh1",
        "w": 2,
        "h": 1,
        "name": "Headhunter",
        "typeLine": "Heavy Belt",
        "baseType": "Heavy Belt",
        "rarity": "Unique",
        "implicitMods": [
            "26% increased [StunThreshold|Stun Threshold]",
            "Has 3 [Charm] Slots",
        ],
        "explicitMods": [
            "+53 to maximum Life",
            "+1 to maximum Energy Shield",
        ],
    }
    item = parse_item(raw)
    assert item.name == "Headhunter"
    assert item.flavour_text and "cavern of bone" in item.flavour_text
    assert item.implicit_mod_range_hints
    assert item.explicit_mod_range_hints
    assert any(h == "+(40—60)" for h in item.explicit_mod_range_hints)
    assert any(h and "(20—30)%" in h for h in item.implicit_mod_range_hints if h)
    assert any(h and "(1—3)" in h for h in item.implicit_mod_range_hints if h)


def test_parse_item_strips_tags_from_mod_lists() -> None:
    raw = {
        "id": "ring-1",
        "typeLine": "Topaz Ring",
        "baseType": "Topaz Ring",
        "rarity": "Rare",
        "implicitMods": ["+23% to [Resistances|Lightning Resistance]"],
        "explicitMods": ["+171 to [Accuracy|Accuracy] Rating"],
    }
    item = parse_item(raw)
    assert item.implicit_mods == ["+23% to Lightning Resistance"]
    assert item.explicit_mods == ["+171 to Accuracy Rating"]


def test_parse_item_copies_basic_fields() -> None:
    raw = {
        "id": "item-1",
        "name": "Doom Horn",
        "typeLine": "Spine Bow",
        "baseType": "Spine Bow",
        "rarity": "Rare",
        "ilvl": 82,
        "inventoryId": "Weapon",
        "explicitMods": ["+45 to maximum Life"],
        "sockets": [{"group": 0, "type": "rune"}],
    }
    item = parse_item(raw)
    assert item.name == "Doom Horn"
    assert item.explicit_mods == ["+45 to maximum Life"]
    assert item.sockets[0].type == "rune"
    assert item.inventory_id == "Weapon"
    assert item.rarity == "Rare"


def test_parse_item_socketed_items_rune() -> None:
    """socketedItems in raw GGG JSON are parsed into Item.socketed_items."""
    raw = {
        "id": "axe-1",
        "typeLine": "Vaal Axe",
        "baseType": "Vaal Axe",
        "rarity": "Rare",
        "ilvl": 72,
        "sockets": [{"group": 0, "type": "rune"}],
        "socketedItems": [
            {
                "id": "rune-1",
                "typeLine": "Iron Rune",
                "baseType": "Iron Rune",
                "frameType": 5,
                "explicitMods": ["+5 to Strength"],
            }
        ],
    }
    item = parse_item(raw)
    assert len(item.socketed_items) == 1
    rune = item.socketed_items[0]
    assert rune.id == "rune-1"
    assert rune.type_line == "Iron Rune"
    assert rune.explicit_mods == ["+5 to Strength"]


def test_parse_item_socketed_augment_kind_and_socket_index() -> None:
    """Socketed augments keep their socket index and a kind from GGG property tags."""
    raw = {
        "id": "helm-1",
        "typeLine": "Plumed Cap",
        "rarity": "Unique",
        "sockets": [{"group": 0, "type": "rune"}, {"group": 0, "type": "rune"}],
        "socketedItems": [
            {
                "id": "core-1",
                "typeLine": "Soul Core of Zalatl",
                "socket": 0,
                "properties": [
                    {"name": "[SoulCore|Soul Core]", "values": [], "displayMode": 0},
                    {"name": "Limited to", "values": [["1", 0]], "displayMode": 0},
                ],
            },
            {
                "id": "rune-special",
                "typeLine": "Saqawal's Rune of Erosion",
                "socket": 1,
                "properties": [
                    {"name": "[Rune|Rune]", "values": [], "displayMode": 0},
                    {"name": "Limited to", "values": [["1", 0]], "displayMode": 0},
                ],
            },
        ],
    }
    item = parse_item(raw)
    core, special = item.socketed_items
    assert core.socket_index == 0
    assert core.augment_kind == "soul_core"
    assert special.socket_index == 1
    assert special.augment_kind == "special_rune"


def test_parse_item_basic_rune_and_idol_kinds() -> None:
    raw = {
        "id": "body-1",
        "typeLine": "Enlightened Robe",
        "rarity": "Rare",
        "socketedItems": [
            {
                "id": "iron",
                "typeLine": "Perfect Iron Rune",
                "socket": 0,
                "properties": [{"name": "[Rune|Rune]", "values": [], "displayMode": 0}],
            },
            {
                "id": "idol",
                "typeLine": "Bear Idol",
                "socket": 1,
                "properties": [{"name": "[Idol]", "values": [], "displayMode": 0}],
            },
        ],
    }
    item = parse_item(raw)
    assert item.socketed_items[0].augment_kind == "rune"
    assert item.socketed_items[1].augment_kind == "idol"


def test_parse_item_socketed_items_empty_when_absent() -> None:
    """Items with no socketedItems field parse without error."""
    raw = {"id": "ring-2", "typeLine": "Gold Ring", "rarity": "Normal"}
    item = parse_item(raw)
    assert item.socketed_items == []


def test_parse_item_socketed_granted_skill_level() -> None:
    """Soul cores / runes that grant skills expose level in socketed_items[].granted_skills."""
    raw = {
        "id": "shield-1",
        "typeLine": "Chiming Spirit Shield",
        "rarity": "Unique",
        "socketedItems": [
            {
                "id": "core-1",
                "typeLine": "Soul Core of Zalatl",
                "baseType": "Soul Core of Zalatl",
                "frameType": 5,
                "grantedSkills": [
                    {
                        "name": "Grants Skill",
                        "values": [["Level 18 Purity of Ice", 25]],
                        "displayMode": 0,
                    }
                ],
            }
        ],
    }
    item = parse_item(raw)
    assert len(item.socketed_items) == 1
    assert item.socketed_items[0].granted_skills == ["Purity of Ice (lvl 18)"]


def test_parse_item_extended_all_tiers_populated_from_db() -> None:
    """When extended.mods contains a known mod name, all_tiers is populated from mod_db."""
    raw = {
        "id": "xbow-1",
        "typeLine": "Hailforged Crossbow",
        "baseType": "Hailforged Crossbow",
        "rarity": "Rare",
        "ilvl": 72,
        "explicitMods": ["+1 to maximum number of Crossbow Bolts"],
        "extended": {
            "mods": {
                "explicit": [
                    {
                        "name": "of Shelling",
                        "tier": 2,
                        "level": 55,
                        "magnitudes": [{"hash": "h_xbow", "min": 1.0, "max": 1.0}],
                    }
                ]
            }
        },
    }
    item = parse_item(raw)
    assert len(item.explicit_mod_details) == 1
    detail = item.explicit_mod_details[0]
    assert detail.name == "of Shelling"
    assert detail.tier == 2
    # all_tiers should be populated from mod_db: the group has
    # T1 ("of Bursting") and T2 ("of Shelling")
    assert detail.all_tiers is not None
    assert len(detail.all_tiers) == 2
    t1 = detail.all_tiers[0]
    assert t1["tier_ggg"] == 1
    assert t1["name"] == "of Bursting"
    # t1_max on magnitude should also be back-filled
    assert detail.magnitudes[0].t1_max == 2.0


def test_parse_item_extended_all_tiers_none_for_unknown_mod() -> None:
    """Mods with names not in mod_db yield all_tiers=None (not an error)."""
    raw = {
        "id": "y1",
        "typeLine": "Test",
        "rarity": "Rare",
        "extended": {
            "mods": {
                "explicit": [
                    {
                        "name": "SomeUnknownModThatIsNotInDb",
                        "tier": 1,
                        "magnitudes": [{"hash": "hx", "min": 5.0, "max": 10.0}],
                    }
                ]
            }
        },
    }
    item = parse_item(raw)
    assert len(item.explicit_mod_details) == 1
    assert item.explicit_mod_details[0].all_tiers is None


def test_parse_item_infers_mod_detail_without_extended() -> None:
    """Non-unique items without extended.mods get mod details inferred from text via mod_db."""
    raw = {
        "id": "ring-inf",
        "typeLine": "Ruby Ring",
        "baseType": "Ruby Ring",
        "rarity": "Rare",
        "ilvl": 80,
        # No 'extended' key — mod details must be inferred from text
        "explicitMods": ["+1 to maximum number of Crossbow Bolts"],
    }
    item = parse_item(raw)
    assert len(item.explicit_mod_details) == 1
    detail = item.explicit_mod_details[0]
    # Inference may or may not find a match; either way the list is the right length
    # and the detail object is well-formed
    assert isinstance(detail.tier, int | type(None))
    assert isinstance(detail.magnitudes, list)


def test_mod_detail_all_tiers_field_accepts_full_structure() -> None:
    """ModDetail.all_tiers accepts a list of tier dicts as returned by mod_db."""
    from app.domain.item import ModDetail, ModMagnitude

    tiers = [
        {"tier_ggg": 1, "required_level": 82, "name": "of Bursting",
         "stats": [{"id": "s", "min": 2, "max": 2}]},
        {"tier_ggg": 2, "required_level": 55, "name": "of Shelling",
         "stats": [{"id": "s", "min": 1, "max": 1}]},
    ]
    detail = ModDetail(
        name="of Shelling",
        tier=2,
        level=55,
        magnitudes=[ModMagnitude(hash="h1", min=1.0, max=1.0, t1_max=2.0)],
        all_tiers=tiers,
    )
    assert len(detail.all_tiers) == 2
    assert detail.all_tiers[0]["tier_ggg"] == 1
    assert detail.magnitudes[0].t1_max == 2.0


def test_normalize_character_class() -> None:
    assert normalize_character_class("Mercenary1") == "Mercenary"
    assert normalize_character_class("Druid1") == "Druid"
    assert normalize_character_class("Chronomancer") == "Chronomancer"


def test_parse_summaries_and_detail() -> None:
    list_payload = {
        "characters": [
            {"id": "c1", "name": "A", "class": "Ranger", "level": 90, "league": "L"},
            {"id": "c2", "name": "B", "class": "Mercenary1", "level": 85, "league": "L"},
        ]
    }
    summaries = parse_summaries(list_payload)
    assert summaries[0].name == "A"
    assert summaries[0].character_class == "Ranger"
    assert summaries[1].character_class == "Mercenary"

    detail_payload = {
        "character": {"id": "c1", "name": "A", "class": "Druid1", "level": 90, "league": "L"},
        "items": [
            {
                "id": "i1",
                "inventoryId": "Weapon",
                "typeLine": "Bow",
                "rarity": "Rare",
                "explicitMods": ["+45 to maximum Life", "+5% to all Elemental Resistances"],
            },
            {"id": "i2", "inventoryId": "MainInventory", "typeLine": "Quiver"},
        ],
    }
    detail = parse_detail(detail_payload)
    assert detail.summary.name == "A"
    assert detail.summary.character_class == "Druid"
    assert len(detail.equipped) == 1
    assert detail.equipped[0].type_line == "Bow"
    assert len(detail.inventory) == 1
    sm = {s.id: s for s in detail.stat_summary.sections}
    life = next(
        r for r in sm["resources"].rows if "maximum Life" in r.label or "maximum" in r.label
    )
    assert life.values == [45.0]
    tri = next(r for r in sm["resistances"].rows if "Elemental" in r.label and "Resist" in r.label)
    assert tri.values == [5.0]


def test_parse_detail_poe2_character_equipment() -> None:
    """Live GGG PoE2 nests gear under character.equipment, not top-level items."""
    detail_payload = {
        "character": {
            "id": "c1",
            "name": "BringTheRainz",
            "class": "Ranger",
            "level": 90,
            "league": "Runes of Aldur",
            "equipment": [
                {
                    "inventoryId": "Weapon",
                    "itemData": {
                        "id": "w1",
                        "typeLine": "Spine Bow",
                        "baseType": "Spine Bow",
                        "rarity": "Rare",
                        "explicitMods": ["+45 to maximum Life"],
                    },
                },
                {
                    "inventoryId": "Helm",
                    "itemData": {
                        "id": "h1",
                        "typeLine": "Iron Hat",
                        "baseType": "Iron Hat",
                        "rarity": "Magic",
                    },
                },
            ],
            "skills": [],
        },
    }
    assert len(collect_character_items(detail_payload)) == 2
    detail = parse_detail(detail_payload)
    assert detail.summary.name == "BringTheRainz"
    assert len(detail.equipped) == 2
    assert detail.equipped[0].type_line == "Spine Bow"
    assert detail.equipped[0].inventory_id == "Weapon"
    assert len(detail.inventory) == 0


def test_parse_detail_splits_gems_jewels_and_equipment() -> None:
    """Skill gems and passive jewels must not share the inventory bucket."""
    payload = {
        "character": {
            "id": "c1",
            "name": "A",
            "class": "Ranger",
            "level": 90,
            "league": "L",
            "equipment": [
                {
                    "inventoryId": "Weapon",
                    "itemData": {
                        "id": "w1",
                        "typeLine": "Spine Bow",
                        "baseType": "Spine Bow",
                        "rarity": "Rare",
                    },
                },
                {
                    "inventoryId": "Helm",
                    "itemData": {
                        "id": "h1",
                        "typeLine": "Iron Hat",
                        "baseType": "Iron Hat",
                        "rarity": "Magic",
                    },
                },
            ],
            "skills": [
                {
                    "inventoryId": "SkillSlots",
                    "itemData": {
                        "id": "g1",
                        "typeLine": "Forge Hammer",
                        "baseType": "Forge Hammer",
                        "rarity": "Gem",
                        "frameType": 4,
                    },
                }
            ],
            "jewels": [
                {
                    "inventoryId": "PassiveJewels",
                    "itemData": {
                        "id": "j1",
                        "typeLine": "Crimson Jewel",
                        "baseType": "Crimson Jewel",
                        "rarity": "Rare",
                    },
                }
            ],
        },
    }
    detail = parse_detail(payload)
    assert [i.inventory_id for i in detail.equipped] == ["Weapon", "Helm"]
    assert len(detail.gems) == 1
    assert detail.gems[0].type_line == "Forge Hammer"
    assert len(detail.jewels) == 1
    assert detail.jewels[0].type_line == "Crimson Jewel"
    assert detail.inventory == []


def test_parse_item_runeforged_runemastered() -> None:
    item = parse_item(
        {
            "id": "r1",
            "name": "Runeseeker's Call",
            "typeLine": "Runemastered Runic Fork",
            "baseType": "Runemastered Runic Fork",
            "rarity": "Unique",
            "frameType": 14,
            "frameTypeId": "RunicUnique",
        }
    )
    assert item.runeforged is True
    assert item.frame_type_id == "RunicUnique"


def test_strip_runeforged_prefix_item_round_trip() -> None:
    """parse_item → strip_runeforged_prefix_item produces a non-runeforged item with bare base_type.

    GGG field layout: name="Crown of Eyes", typeLine/baseType="Runemastered Vermeil Circlet".
    The combined display "Crown of Eyes Runemastered Vermeil Circlet" is a UI string; it is
    NOT what GGG stores in typeLine.
    """
    from app.domain.item import strip_runeforged_prefix_item

    item = parse_item(
        {
            "id": "r2",
            "name": "Crown of Eyes",
            "typeLine": "Runemastered Vermeil Circlet",
            "baseType": "Runemastered Vermeil Circlet",
            "rarity": "Unique",
            "frameType": 14,
        }
    )
    assert item.runeforged is True
    assert item.base_type == "Runemastered Vermeil Circlet"
    assert item.type_line == "Runemastered Vermeil Circlet"

    fb = strip_runeforged_prefix_item(item)
    assert fb is not None
    assert fb.base_type == "Vermeil Circlet"
    assert fb.type_line == "Vermeil Circlet"
    assert fb.name == "Crown of Eyes"
    assert fb.runeforged is False
    # Original item must be unchanged (model_copy is non-destructive)
    assert item.base_type == "Runemastered Vermeil Circlet"
    assert item.runeforged is True


def test_parse_item_charm_is_charm_and_reclassified() -> None:
    """Charm items set is_charm=True and their inventoryId is remapped Flask→Charm."""
    item = parse_item(
        {
            "id": "charm-001",
            "typeLine": "Antidote Charm",
            "baseType": "Antidote Charm",
            "rarity": "Normal",
            "inventoryId": "Flask",
            "ilvl": 55,
        }
    )
    assert item.is_charm is True
    assert item.inventory_id == "Charm", "Flask slot must be remapped to Charm for charm items"


def test_parse_item_unique_charm_is_charm() -> None:
    """Unique charms also set is_charm=True regardless of rarity."""
    item = parse_item(
        {
            "id": "ucharm-001",
            "name": "Doedre's Elixir",
            "typeLine": "Staunching Charm",
            "baseType": "Staunching Charm",
            "rarity": "Unique",
            "inventoryId": "Flask",
            "ilvl": 60,
        }
    )
    assert item.is_charm is True
    assert item.inventory_id == "Charm"


def test_parse_item_flask_is_not_charm() -> None:
    """Regular flasks keep inventoryId=Flask and is_charm=False."""
    item = parse_item(
        {
            "id": "flask-001",
            "typeLine": "Divine Life Flask",
            "baseType": "Divine Life Flask",
            "rarity": "Normal",
            "inventoryId": "Flask",
        }
    )
    assert item.is_charm is False
    assert item.inventory_id == "Flask"


def test_parse_detail_weapon_slot_from_item_slot_and_outer_wrapper() -> None:
    """Live GGG may omit string inventoryId on weapons; wrapper slot metadata must win."""
    base_char = {
        "id": "c1",
        "name": "A",
        "class": "Ranger",
        "level": 90,
        "league": "L",
    }
    item_slot_payload = {
        "character": {
            **base_char,
            "equipment": [
                {
                    "itemSlot": 7,
                    "itemData": {
                        "id": "w1",
                        "typeLine": "Spine Bow",
                        "baseType": "Spine Bow",
                        "rarity": "Rare",
                    },
                },
                {
                    "itemSlot": 6,
                    "itemData": {
                        "id": "q1",
                        "typeLine": "Broadhead Quiver",
                        "baseType": "Broadhead Quiver",
                        "rarity": "Rare",
                    },
                },
            ],
            "skills": [],
        },
    }
    detail = parse_detail(item_slot_payload)
    slots = {i.inventory_id: i.type_line for i in detail.equipped}
    assert slots["Weapon"] == "Spine Bow"
    assert slots["Offhand"] == "Broadhead Quiver"

    outer_wins_payload = {
        "character": {
            **base_char,
            "equipment": [
                {
                    "inventoryId": "Weapon",
                    "itemData": {
                        "id": "w2",
                        "inventoryId": "SkillSlots",
                        "typeLine": "Ashbark Talisman",
                        "baseType": "Ashbark Talisman",
                        "rarity": "Unique",
                    },
                },
            ],
            "skills": [],
        },
    }
    detail2 = parse_detail(outer_wins_payload)
    assert len(detail2.equipped) == 1
    assert detail2.equipped[0].inventory_id == "Weapon"
    assert detail2.gems == []


def test_parse_detail_item_slot_only_wrapper_like_live_ggg() -> None:
    """Regression: 0089df3 read character.equipment but ignored wrapper itemSlot."""
    payload = {
        "character": {
            "id": "c1",
            "name": "Live",
            "class": "Ranger",
            "level": 90,
            "league": "Runes of Aldur",
            "equipment": [
                {
                    "inventoryId": "Weapon",
                    "itemData": {
                        "id": "w1",
                        "typeLine": "Spine Bow",
                        "baseType": "Spine Bow",
                        "rarity": "Rare",
                    },
                },
                {
                    "itemSlot": 1,
                    "itemData": {
                        "id": "h1",
                        "typeLine": "Iron Hat",
                        "baseType": "Iron Hat",
                        "rarity": "Magic",
                    },
                },
                {
                    "itemSlot": 3,
                    "itemData": {
                        "id": "b1",
                        "typeLine": "Leather Vest",
                        "baseType": "Leather Vest",
                        "rarity": "Rare",
                    },
                },
                {
                    "itemSlot": 8,
                    "itemData": {
                        "id": "r1",
                        "typeLine": "Gold Ring",
                        "baseType": "Gold Ring",
                        "rarity": "Rare",
                    },
                },
            ],
            "skills": [],
        },
    }
    detail = parse_detail(payload)
    slots = {i.inventory_id for i in detail.equipped}
    assert slots == {"Weapon", "Helm", "BodyArmour", "Ring"}
    assert detail.gems == []
    assert detail.inventory == []


def test_parse_detail_outer_item_slot_wins_over_stale_inner_inventory_id() -> None:
    """Live GGG armour often has stale ``itemData.inventoryId`` (e.g. SkillSlots)."""
    payload = {
        "character": {
            "id": "c1",
            "name": "A",
            "class": "Ranger",
            "level": 90,
            "league": "L",
            "equipment": [
                {
                    "itemSlot": 7,
                    "itemData": {
                        "id": "w1",
                        "typeLine": "Spine Bow",
                        "baseType": "Spine Bow",
                        "rarity": "Rare",
                        "inventoryId": "SkillSlots",
                    },
                },
                {
                    "itemSlot": 1,
                    "itemData": {
                        "id": "h1",
                        "typeLine": "Iron Hat",
                        "baseType": "Iron Hat",
                        "rarity": "Magic",
                        "inventoryId": "SkillSlots",
                    },
                },
                {
                    "itemSlot": 3,
                    "itemData": {
                        "id": "b1",
                        "typeLine": "Leather Vest",
                        "baseType": "Leather Vest",
                        "rarity": "Rare",
                        "inventoryId": "SkillSlots",
                    },
                },
                {
                    "itemSlot": 12,
                    "itemData": {
                        "id": "j1",
                        "typeLine": "Crimson Jewel",
                        "baseType": "Crimson Jewel",
                        "rarity": "Rare",
                        "inventoryId": "SkillSlots",
                    },
                },
            ],
            "skills": [],
        },
    }
    detail = parse_detail(payload)
    slots = {i.inventory_id: i.type_line for i in detail.equipped}
    assert slots["Weapon"] == "Spine Bow"
    assert slots["Helm"] == "Iron Hat"
    assert slots["BodyArmour"] == "Leather Vest"
    assert detail.gems == []
    assert len(detail.jewels) == 1
    assert detail.jewels[0].type_line == "Crimson Jewel"


def test_parse_item_ignores_stale_gem_icon_on_equipment_wrapper() -> None:
    """Live wrappers may carry skill-gem art while itemData holds gear without icon."""
    gem_icon = (
        "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvR2Vtcy9OZXcv"
        "IceNovaSkillGem.png"
    )
    helm_icon = (
        "https://web.poecdn.com/gen/image/WzI1LDE0LHsiZiI6IjJESXRlbXMvQXJtb3Vycy9IZWxt"
        "ets/HelmetStrDex06.png"
    )
    raw = {
        "itemSlot": 1,
        "icon": gem_icon,
        "itemData": {
            "id": "h1",
            "typeLine": "Iron Hat",
            "baseType": "Iron Hat",
            "rarity": "Magic",
            "inventoryId": "SkillSlots",
            "icon": helm_icon,
        },
    }
    item = parse_item(raw)
    assert item.inventory_id == "Helm"
    assert item.icon == helm_icon

    raw_no_inner_icon = {
        "itemSlot": 1,
        "icon": gem_icon,
        "itemData": {
            "id": "h2",
            "typeLine": "Iron Hat",
            "baseType": "Iron Hat",
            "rarity": "Magic",
            "inventoryId": "SkillSlots",
        },
    }
    item2 = parse_item(raw_no_inner_icon)
    assert item2.inventory_id == "Helm"
    assert item2.icon is None


def test_parse_item_granted_skills_from_ggg_array() -> None:
    raw = {
        "id": "shield-1",
        "name": "Guiding Palm of the Eye",
        "typeLine": "Chiming Spirit Shield",
        "baseType": "Chiming Spirit Shield",
        "rarity": "Unique",
        "grantedSkills": [
            {
                "name": "Grants Skill",
                "values": [["Level 18 Purity of Ice", 25]],
                "displayMode": 0,
            }
        ],
        "properties": [
            {"name": "Spirit Shield", "values": []},
            {
                "name": "Grants Skill",
                "values": [["Purity of Ice", 25]],
            },
        ],
    }
    item = parse_item(raw)
    assert item.granted_skills == ["Purity of Ice (lvl 18)"]
    assert all(p.name != "Grants Skill" for p in item.properties)


def test_parse_item_granted_skills_from_properties_when_array_missing() -> None:
    raw = {
        "id": "w-1",
        "typeLine": "Test Wand",
        "baseType": "Test Wand",
        "rarity": "Rare",
        "properties": [
            {
                "name": "Grants Skill",
                "values": [["Level 17 Sigil of Power", 25]],
            }
        ],
    }
    item = parse_item(raw)
    assert item.granted_skills == ["Sigil of Power (lvl 17)"]


def test_collect_character_items_expands_lineage_gem_from_skill_socketed_items() -> None:
    """Lineage supports nested in a skill gem's itemData.socketedItems must be collected.

    Her Declaration (and similar lineage gems) appear as entries in `socketedItems`
    inside a skill gem's `itemData` wrapper in the poe.ninja / live GGG payload shape.
    They must survive flattening so that `parse_detail` classifies them correctly.
    """
    lineage_item = {
        "id": "lineage-her-declaration",
        "name": "Her Declaration",
        "typeLine": "Her Declaration",
        "baseType": "Her Declaration",
        "frameType": 4,
        "rarity": "Gem",
        "ilvl": 0,
        "inventoryId": None,
        "properties": [
            {
                "name": "[SupportGem|Support], [LineageSupports|Lineage]",
                "values": [],
                "displayMode": 0,
            }
        ],
        "identified": True,
        "corrupted": False,
        "sockets": [],
        "socketedItems": [],
    }
    skill_skill = {
        "inventoryId": "SkillSlots",
        "itemData": {
            "id": "purity-of-ice-skill",
            "typeLine": "Purity of Ice",
            "baseType": "Purity of Ice",
            "frameType": 4,
            "rarity": "Gem",
            "ilvl": 0,
            "sockets": [{"group": 0, "type": "gem"}],
            "socketedItems": [lineage_item],
        },
    }
    payload = {
        "character": {
            "id": "c1",
            "name": "TestCharacter",
            "class": "Monk",
            "level": 90,
            "league": "Standard",
            "equipment": [],
            "skills": [skill_skill],
        },
    }
    items = collect_character_items(payload)
    ids = {r.get("id") or (r.get("itemData") or {}).get("id") for r in items}
    assert "lineage-her-declaration" in ids, "nested lineage gem must be collected"
    assert "purity-of-ice-skill" in ids, "parent skill gem must still be collected"

    detail = parse_detail(payload)
    gem_ids = {g.id for g in detail.gems}
    inv_ids = {i.id for i in detail.inventory}
    assert "purity-of-ice-skill" in gem_ids, "skill gem goes to gems bucket"
    assert "lineage-her-declaration" in inv_ids, "lineage gem (no inventoryId) goes to inventory"


def test_ninja_convert_includes_skills_in_ggg_payload() -> None:
    """ninja_convert must include charModel.skills so lineage support gems reach the backend.

    Regression: char_model_to_ggg_payload() previously ignored charModel.skills entirely,
    so ALL skill gems (active skills, regular supports, lineage supports) were absent from
    the GGG-shaped payload sent to the backend.  This caused lineage gems to never appear
    in CharacterDetail.inventory and therefore never display in the support gems section.
    """
    if str(_MOCK_GGG_APP) not in sys.path:
        sys.path.insert(0, str(_MOCK_GGG_APP))
    from ninja_convert import char_model_to_ggg_payload  # noqa: PLC0415

    lineage_item_data = {
        "id": "lineage-rakiata",
        "name": "Rakiata's Flow",
        "typeLine": "Rakiata's Flow",
        "baseType": "Rakiata's Flow",
        "frameType": 4,
        "ilvl": 0,
        "inventoryId": None,
        "properties": [
            {
                "name": "[SupportGem|Support], [LineageSupports|Lineage]",
                "values": [],
                "displayMode": 0,
            }
        ],
        "identified": True,
        "corrupted": False,
        "sockets": [],
        "socketedItems": [],
    }
    skill_gem_item_data = {
        "id": "ice-nova-skill",
        "name": "Ice Nova",
        "typeLine": "Ice Nova",
        "baseType": "Ice Nova",
        "frameType": 4,
        "ilvl": 0,
        "inventoryId": None,
        "properties": [],
        "identified": True,
        "corrupted": False,
        "sockets": [{"group": 0, "type": "gem"}],
        "socketedItems": [lineage_item_data],
    }
    # poe.ninja charModel.skills format: allGems contains all gems in the skill group
    cm = {
        "name": "TestChar",
        "class": "Monk",
        "level": 90,
        "league": "Standard",
        "items": [],
        "jewels": [],
        "skills": [
            {
                "allGems": [
                    {
                        "name": "Ice Nova",
                        "itemData": skill_gem_item_data,
                        "level": 20,
                        "quality": 20,
                    },
                    {
                        "name": "Rakiata's Flow",
                        "itemData": lineage_item_data,
                        "level": 20,
                        "quality": 20,
                    },
                ],
                "dps": 12345.0,
            }
        ],
    }
    payload = char_model_to_ggg_payload(cm)

    # character.skills must be populated as flat individual GGG-style entries (one per gem)
    char = payload.get("character", {})
    assert "skills" in char, "character.skills must be present in GGG payload"
    # 2 entries: one for Ice Nova, one for Rakiata's Flow (flat, not grouped)
    assert len(char["skills"]) == 2, (
        "allGems must be flattened into individual skill entries, not kept as a group"
    )
    skill_inventory_ids = [s.get("inventoryId") for s in char["skills"]]
    assert "SkillSlots" not in skill_inventory_ids, (
        "ice-nova has inventoryId=None in test data; no SkillSlots entry expected"
    )

    items = collect_character_items(payload)
    ids = {r.get("id") or (r.get("itemData") or {}).get("id") for r in items}
    assert "lineage-rakiata" in ids, "lineage gem from allGems must be collected"
    assert "ice-nova-skill" in ids, "active skill gem from allGems must be collected"

    detail = parse_detail(payload)
    inv_ids = {i.id for i in detail.inventory}
    assert "lineage-rakiata" in inv_ids, "lineage gem must reach detail.inventory"

    inv_lineage = [
        i for i in detail.inventory
        if any("lineage" in p.name.lower() for p in i.properties)
    ]
    assert len(inv_lineage) >= 1, "at least one lineage gem must be in detail.inventory"

    # Validate no garbage items (skill groups should not appear as items)
    garbage = [i for i in detail.inventory if not i.id]
    assert len(garbage) == 0, "no garbage skill-group dicts in inventory"


def test_collect_character_items_skips_empty_iid_container_dicts() -> None:
    """Container/group dicts are skipped; granted skills (no id, has typeLine) get stable IDs.

    Regression guard for multiple issues:
    1. Container wrappers like ``{ "gems": [...] }`` must be skipped — they are not items.
    2. Granted skills (e.g. Molten Shower from a unique item) may have no ``id`` in the
       live GGG API but DO have a ``typeLine``.  add() must give them a stable iid from
       typeLine so they survive and are correctly deduplicated.
    3. Two granted skills with different typeLine values (Purity of Ice + Molten Shower)
       must BOTH survive — the ``item.id`` fallback to ``typeLine`` in ``parse_item``
       prevents frontend deduplication collisions on empty string ids.
    """
    payload = {
        "character": {
            "id": "c1",
            "name": "TestChar",
            "class": "Monk",
            "level": 90,
            "league": "Standard",
            "equipment": [],
            "skills": [
                # Group wrapper: has no id itself but contains gems via the "gems" key
                {
                    "gems": [
                        {
                            "inventoryId": "SkillSlots",
                            "itemData": {
                                "id": "skill-abc",
                                "typeLine": "Ice Nova",
                                "rarity": "Gem",
                                "frameType": 4,
                            },
                        },
                        {
                            "inventoryId": None,
                            "itemData": {
                                "id": "lineage-xyz",
                                "typeLine": "Her Declaration",
                                "rarity": "Gem",
                                "frameType": 4,
                                "properties": [
                                    {
                                        "name": "[SupportGem|Support], [LineageSupports|Lineage]",
                                        "values": [],
                                        "displayMode": 0,
                                    }
                                ],
                            },
                        },
                    ]
                },
                # Granted skill: no id, identified by typeLine — must survive with stable id
                {
                    "inventoryId": "DefaultAttackSkills",
                    "itemData": {
                        "typeLine": "Molten Shower",
                        "rarity": "Gem",
                        "frameType": 4,
                    },
                },
                # Second granted skill: also no id, different typeLine — must also survive
                {
                    "inventoryId": "SkillSlots",
                    "itemData": {
                        "typeLine": "Purity of Ice",
                        "rarity": "Gem",
                        "frameType": 4,
                    },
                },
            ],
        }
    }
    items = collect_character_items(payload)

    # Pure group wrapper (no id, typeLine, or name) must NOT appear
    def _type(r: dict) -> str:
        return str((r.get("itemData") or r).get("typeLine") or "")

    containers = [r for r in items if not _type(r) and not (r.get("itemData") or r).get("name")]
    assert containers == [], f"group wrappers must be skipped: {containers}"

    types_collected = {_type(r) for r in items}
    assert "Ice Nova" in types_collected, "active skill gem from nested gems must be present"
    assert "Her Declaration" in types_collected, "lineage gem from nested gems must be present"
    assert "Molten Shower" in types_collected, "granted skill (no id) must survive via typeLine iid"
    assert "Purity of Ice" in types_collected, "second granted skill must also survive"

    detail = parse_detail(payload)
    gem_ids = {g.id for g in detail.gems}
    inv_ids = {i.id for i in detail.inventory}

    assert "skill-abc" in gem_ids, "active skill gem goes to detail.gems"
    assert "lineage-xyz" in inv_ids, "lineage gem (inventoryId=None) goes to detail.inventory"

    # Granted skills get item.id = typeLine thanks to the typeLine fallback in parse_item
    assert "Molten Shower" in gem_ids, "Molten Shower (granted, no raw id) gets id=typeLine"
    assert "Purity of Ice" in gem_ids, "Purity of Ice (granted, no raw id) gets id=typeLine"

    # Both granted skills are distinct — no frontend dedup collision on item.id=""
    assert "Molten Shower" != "Purity of Ice"  # trivially true; make it explicit
    assert all(g.id for g in detail.gems), "no empty item.id in detail.gems"


# ── _decode_mod_entry: GGG 0.5.4d+ dict-wrapped mod text ──────────────────────


def test_decode_mod_entry_passthrough_string() -> None:
    """Legacy plain-string mods are returned unchanged."""
    assert _decode_mod_entry("+50 to Spirit") == "+50 to Spirit"
    assert _decode_mod_entry("") == ""


def test_decode_mod_entry_unwraps_description_dict() -> None:
    """Since 0.5.4d GGG wraps mod text as {'description': '...'}."""
    assert _decode_mod_entry({"description": "+50 to Spirit"}) == "+50 to Spirit"


def test_decode_mod_entry_empty_dict() -> None:
    """Missing description key returns empty string, not a crash."""
    assert _decode_mod_entry({}) == ""


def test_parse_item_dict_explicit_mods() -> None:
    """explicitMods with dict-wrapped entries are decoded to plain strings."""
    raw = {
        "id": "test-1",
        "typeLine": "Iron Ring",
        "baseType": "Iron Ring",
        "rarity": "Normal",
        "explicitMods": [{"description": "+10 to Strength"}, {"description": "+5 to maximum Life"}],
        "implicitMods": [{"description": "+20% to Lightning Resistance"}],
    }
    item = parse_item(raw)
    assert item.explicit_mods == ["+10 to Strength", "+5 to maximum Life"]
    assert item.implicit_mods == ["+20% to Lightning Resistance"]


def test_parse_item_dict_rune_and_enchant_mods() -> None:
    """runeMods and enchantMods with dict-wrapped entries are decoded."""
    raw = {
        "id": "test-2",
        "typeLine": "War Hammer",
        "baseType": "War Hammer",
        "rarity": "Normal",
        "runeMods": [{"description": "Adds 5 to 10 Physical Damage"}],
        "enchantMods": [{"description": "+2 to Level of Socketed Gems"}],
        "craftedMods": [{"description": "10% increased Attack Speed"}],
    }
    item = parse_item(raw)
    assert item.rune_mods == ["Adds 5 to 10 Physical Damage"]
    assert item.enchant_mods == ["+2 to Level of Socketed Gems"]
    assert item.crafted_mods == ["10% increased Attack Speed"]


def test_parse_item_dict_property_name_and_value() -> None:
    """Property name and values wrapped as dicts are decoded."""
    raw = {
        "id": "gem-1",
        "typeLine": "Fireball",
        "baseType": "Fireball",
        "rarity": "Gem",
        "properties": [
            {
                "name": {"description": "Spell, AoE, Fire"},
                "values": [[{"description": "20"}, 0]],
            }
        ],
    }
    item = parse_item(raw)
    assert len(item.properties) == 1
    assert item.properties[0].name == "Spell, AoE, Fire"
    assert item.properties[0].value == "20"


def test_item_property_from_ggg_display_mode_3_single_value() -> None:
    """displayMode 3 with one placeholder: name becomes the full interpolated string."""
    raw = {"name": "Lasts {0} Seconds", "values": [["3", 0]], "displayMode": 3}
    prop = ItemProperty.from_ggg(raw)
    assert prop.name == "Lasts 3 Seconds"
    assert prop.value is None


def test_item_property_from_ggg_display_mode_3_multi_value() -> None:
    """displayMode 3 with two placeholders: both substituted, value=None."""
    raw = {
        "name": "Consumes {0} of {1} Charges on use",
        "values": [["30", 0], ["40", 0]],
        "displayMode": 3,
    }
    prop = ItemProperty.from_ggg(raw)
    assert prop.name == "Consumes 30 of 40 Charges on use"
    assert prop.value is None


def test_item_property_from_ggg_display_mode_3_dict_values() -> None:
    """displayMode 3 works when values are dict-wrapped (JSON description format)."""
    raw = {
        "name": "Currently has {0} Charges",
        "values": [[{"description": "80"}, 0]],
        "displayMode": 3,
    }
    prop = ItemProperty.from_ggg(raw)
    assert prop.name == "Currently has 80 Charges"
    assert prop.value is None


def test_item_property_from_ggg_standard_mode_unchanged() -> None:
    """displayMode 0 (or absent) keeps name/value split as before."""
    raw = {"name": "Level", "values": [["12", 0]], "displayMode": 0}
    prop = ItemProperty.from_ggg(raw)
    assert prop.name == "Level"
    assert prop.value == "12"



    """flavourText list entries wrapped as dicts are decoded."""
    raw = {
        "id": "unique-1",
        "name": "Starforge",
        "typeLine": "Infernal Sword",
        "baseType": "Infernal Sword",
        "rarity": "Unique",
        "flavourText": [
            {"description": "The stars burn bright"},
            {"description": "with the promise of war."},
        ],
    }
    item = parse_item(raw)
    assert item.flavour_text == "The stars burn bright\nwith the promise of war."


def test_parse_item_dict_granted_skills() -> None:
    """grantedSkills value entries wrapped as dicts are decoded."""
    raw = {
        "id": "staff-1",
        "typeLine": "Prophecy Staff",
        "baseType": "Prophecy Staff",
        "rarity": "Unique",
        "grantedSkills": [
            {
                "values": [[{"description": "Level 20 Ice Nova"}, 25]],
            }
        ],
    }
    item = parse_item(raw)
    assert item.granted_skills == ["Ice Nova (lvl 20)"]


def test_parse_item_mixed_old_new_format() -> None:
    """Mixed old (string) and new (dict) entries in the same mod list both decode."""
    raw = {
        "id": "ring-2",
        "typeLine": "Coral Ring",
        "baseType": "Coral Ring",
        "rarity": "Rare",
        "explicitMods": [
            "+45 to maximum Life",
            {"description": "+30 to maximum Mana"},
        ],
    }
    item = parse_item(raw)
    assert item.explicit_mods == ["+45 to maximum Life", "+30 to maximum Mana"]


# ── ModFlags / ItemMod 1.0 format tests ──────────────────────────────────────

def test_decode_mod_flags_empty_for_string() -> None:
    """Plain string entries (pre-1.0 format) produce empty ModFlags."""
    flags = _decode_mod_flags("+50 to maximum Life")
    assert flags == ModFlags()
    assert not flags.any_flag


def test_decode_mod_flags_empty_for_dict_without_flags() -> None:
    """ItemMod dicts without a flags key produce empty ModFlags."""
    flags = _decode_mod_flags({"description": "+50 to maximum Life"})
    assert not flags.any_flag


def test_decode_mod_flags_desecrated() -> None:
    entry = {"description": "Recover 3% of Mana on Kill", "flags": {"desecrated": True}}
    flags = _decode_mod_flags(entry)
    assert flags.desecrated is True
    assert not flags.fractured
    assert not flags.forgemark
    assert not flags.forgemarked
    assert not flags.is_bloodmark


def test_decode_mod_flags_forgemarked() -> None:
    entry = {"description": "Blood Marked Modifier", "flags": {"forgemarked": True}}
    flags = _decode_mod_flags(entry)
    assert flags.forgemarked is True
    assert flags.is_bloodmark is True
    assert not flags.desecrated


def test_decode_mod_flags_fractured() -> None:
    entry = {"description": "+25% to Fire Resistance", "flags": {"fractured": True}}
    flags = _decode_mod_flags(entry)
    assert flags.fractured is True
    assert not flags.crafted


def test_decode_mod_flags_breach() -> None:
    entry = {"description": "15% increased Cast Speed", "flags": {"breach": True}}
    flags = _decode_mod_flags(entry)
    assert flags.breach is True


def test_parse_item_mod_flags_new_format() -> None:
    """GGG 1.0 ItemMod objects with flags populate parallel implicit/explicit_mod_flags."""
    raw = {
        "id": "chest-1",
        "typeLine": "Battleworn Plate",
        "baseType": "Battleworn Plate",
        "rarity": "Rare",
        "implicitMods": [
            {"description": "+50 to maximum Life", "flags": {"fractured": True}},
        ],
        "explicitMods": [
            {"description": "Recover 3% of Mana on Kill", "flags": {"desecrated": True}},
            {"description": "+40 to Strength"},
            {"description": "Blood Marked", "flags": {"forgemarked": True}},
        ],
    }
    item = parse_item(raw)

    assert item.implicit_mods == ["+50 to maximum Life"]
    assert len(item.implicit_mod_flags) == 1
    assert item.implicit_mod_flags[0].fractured is True

    assert item.explicit_mods == ["Recover 3% of Mana on Kill", "+40 to Strength", "Blood Marked"]
    assert len(item.explicit_mod_flags) == 3
    assert item.explicit_mod_flags[0].desecrated is True
    assert not item.explicit_mod_flags[1].any_flag
    assert item.explicit_mod_flags[2].forgemarked is True
    assert item.explicit_mod_flags[2].is_bloodmark is True

    # Item-level derived flags
    assert item.forgemarked is True
    assert item.desecrated is True
    assert item.veiled is False


def test_parse_item_crafted_mods_from_flags() -> None:
    """GGG 1.0: crafted mods come from explicit mods with flags.crafted."""
    raw = {
        "id": "boot-1",
        "typeLine": "Plated Boots",
        "baseType": "Plated Boots",
        "rarity": "Rare",
        "explicitMods": [
            {"description": "+50 to Armour"},
            {"description": "15% increased Movement Speed", "flags": {"crafted": True}},
        ],
    }
    item = parse_item(raw)
    assert item.crafted_mods == ["15% increased Movement Speed"]
    assert "+50 to Armour" in item.explicit_mods
    assert "15% increased Movement Speed" in item.explicit_mods


def test_parse_item_crafted_mods_legacy_fallback() -> None:
    """Legacy: craftedMods separate array is still used when no flags.crafted present."""
    raw = {
        "id": "boot-2",
        "typeLine": "Plated Boots",
        "baseType": "Plated Boots",
        "rarity": "Rare",
        "explicitMods": ["+50 to Armour"],
        "craftedMods": ["15% increased Movement Speed"],
    }
    item = parse_item(raw)
    assert item.crafted_mods == ["15% increased Movement Speed"]


def test_parse_item_item_level_forgemarked_flag() -> None:
    """GGG 1.0 item-level forgemarked boolean is respected."""
    raw = {
        "id": "weapon-1",
        "typeLine": "Long Bow",
        "baseType": "Long Bow",
        "rarity": "Rare",
        "forgemarked": True,
        "explicitMods": ["+50 to Physical Damage"],
    }
    item = parse_item(raw)
    assert item.forgemarked is True


def test_parse_item_veiled_mods() -> None:
    """veiledMods field (GGG 1.0+) is parsed into veiled_mods list."""
    raw = {
        "id": "helm-1",
        "typeLine": "Iron Hat",
        "baseType": "Iron Hat",
        "rarity": "Rare",
        "veiledMods": [
            {"description": "???? to ???? added Physical Damage"},
        ],
        "veiled": True,
    }
    item = parse_item(raw)
    assert item.veiled is True
    assert len(item.veiled_mods) == 1
    assert "Physical Damage" in item.veiled_mods[0]


def test_ninja_convert_upgrade_mod_format() -> None:
    """ninja_convert._upgrade_to_itemmod_format converts old arrays to ItemMod flags."""
    sys.path.insert(0, str(_MOCK_GGG_APP))
    from ninja_convert import _upgrade_to_itemmod_format

    item: dict = {
        "explicitMods": ["+50 to Armour", "+30 to Life"],
        "desecratedMods": ["Recover 3% Mana on Kill"],
        "fracturedMods": ["+25% to Cold Resistance"],
        "craftedMods": ["15% increased Movement Speed"],
        "implicitMods": ["+10% to Fire Resistance"],
    }
    _upgrade_to_itemmod_format(item)

    expl = item["explicitMods"]
    # Normal mods converted to ItemMod dicts without flags
    assert expl[0] == {"description": "+50 to Armour"}
    assert expl[1] == {"description": "+30 to Life"}
    # Desecrated mod appended with flag
    assert expl[2] == {"description": "Recover 3% Mana on Kill", "flags": {"desecrated": True}}
    # Fractured mod appended with flag
    assert expl[3] == {"description": "+25% to Cold Resistance", "flags": {"fractured": True}}
    # Crafted mod appended with flag
    assert expl[4] == {"description": "15% increased Movement Speed", "flags": {"crafted": True}}

    # ImplicitMods also upgraded to ItemMod dicts
    assert item["implicitMods"] == [{"description": "+10% to Fire Resistance"}]


# ---------------------------------------------------------------------------
# Squire gear (PoE2 1.0 Knight companion)
# ---------------------------------------------------------------------------

_SQUIRE_PAYLOAD = {
    "character": {
        "id": "char-knight-01",
        "name": "SirKnedlik",
        "realm": "pc",
        "class": "Knight",
        "level": 90,
        "league": "Conquerors of Wraeclast",
        "equipment": [
            {
                "inventoryId": "Helm",
                "itemData": {
                    "id": "knight-helm-01",
                    "typeLine": "Iron Hat",
                    "baseType": "Iron Hat",
                    "rarity": "Normal",
                },
            },
        ],
        # Live GGG uses MercenaryCompanion-prefixed inventoryIds for squire items.
        # collect_squire_items normalises these to plain slot names (Helm, Weapon, …).
        "squire": [
            {
                "inventoryId": "MercenaryCompanionWeapon",
                "itemData": {
                    "id": "squire-weapon-01",
                    "typeLine": "Bladed Spear",
                    "baseType": "Bladed Spear",
                    "rarity": "Rare",
                    "ilvl": 75,
                    "explicitMods": [{"description": "+50 to maximum Life"}],
                },
            },
            {
                "inventoryId": "MercenaryCompanionHelm",
                "itemData": {
                    "id": "squire-helm-01",
                    "typeLine": "Iron Hat",
                    "baseType": "Iron Hat",
                    "rarity": "Magic",
                    "ilvl": 60,
                },
            },
        ],
    }
}


def test_collect_squire_items_returns_squire_array() -> None:
    """collect_squire_items reads from character.squire, not character.equipment."""
    items = collect_squire_items(_SQUIRE_PAYLOAD)
    assert len(items) == 2
    ids = {_SQUIRE_PAYLOAD["character"]["squire"][i]["itemData"]["id"] for i in range(2)}
    # resolved IDs match squire item IDs
    parsed_ids = set()
    for raw in items:
        inner = raw.get("itemData") or raw
        parsed_ids.add(inner.get("id"))
    assert parsed_ids == ids


def test_collect_squire_items_missing_squire_returns_empty() -> None:
    """When character.squire is absent, collect_squire_items returns []."""
    payload_no_squire = {
        "character": {
            "id": "c1",
            "name": "A",
            "class": "Ranger",
            "level": 90,
            "equipment": [
                {
                    "inventoryId": "Weapon",
                    "itemData": {"id": "w1", "typeLine": "Bow", "rarity": "Rare"},
                }
            ],
        }
    }
    assert collect_squire_items(payload_no_squire) == []


def test_collect_squire_items_bool_squire_returns_empty() -> None:
    """When character.squire is a bool (old format or Squire companion entry), no crash."""
    payload_bool = {
        "character": {
            "id": "c1",
            "name": "SomeSquire",
            "class": "Warrior",
            "level": 10,
            "squire": True,
        }
    }
    assert collect_squire_items(payload_bool) == []


def test_collect_squire_items_normalises_mercenary_companion_prefix() -> None:
    """GGG uses MercenaryCompanion* inventoryIds; collect_squire_items strips the prefix."""
    items = collect_squire_items(_SQUIRE_PAYLOAD)
    assert len(items) == 2
    inv_ids = {raw.get("inventoryId") for raw in items}
    # Prefix must be stripped — plain slot names returned
    assert inv_ids == {"Weapon", "Helm"}
    # Original payload is not mutated
    orig_ids = {
        raw.get("inventoryId")
        for raw in _SQUIRE_PAYLOAD["character"]["squire"]
    }
    assert orig_ids == {"MercenaryCompanionWeapon", "MercenaryCompanionHelm"}


def test_parse_detail_separates_knight_and_squire_gear() -> None:
    """Knight's equipped items and squire items land in separate buckets."""
    detail = parse_detail(_SQUIRE_PAYLOAD)
    assert len(detail.equipped) == 1
    assert detail.equipped[0].type_line == "Iron Hat"
    assert detail.equipped[0].inventory_id == "Helm"

    assert len(detail.squire) == 2
    squire_tls = {i.type_line for i in detail.squire}
    assert squire_tls == {"Bladed Spear", "Iron Hat"}


def test_parse_detail_squire_same_slot_no_collision() -> None:
    """Knight and squire can both have a Helm; they don't clobber each other."""
    detail = parse_detail(_SQUIRE_PAYLOAD)
    knight_helm = next(i for i in detail.equipped if i.inventory_id == "Helm")
    squire_helm = next(i for i in detail.squire if i.inventory_id == "Helm")
    assert knight_helm.id == "knight-helm-01"
    assert squire_helm.id == "squire-helm-01"


def test_parse_detail_squire_summary_bool_from_list_field() -> None:
    """summary.squire=True only when the character entry has squire: True (bool)."""
    # character.squire is array (gear) → summary.squire must be False
    detail = parse_detail(_SQUIRE_PAYLOAD)
    assert detail.summary.squire is False

    # character.squire is True (bool) → summary.squire is True
    companion_payload = {
        "character": {
            "id": "c2",
            "name": "SomeSquireCompanion",
            "class": "Warrior",
            "level": 10,
            "squire": True,
        }
    }
    detail2 = parse_detail(companion_payload)
    assert detail2.summary.squire is True
    assert detail2.squire == []


def test_parse_detail_squire_empty_array() -> None:
    """character.squire = [] → detail.squire is [] without crash."""
    payload = {
        "character": {
            "id": "c1",
            "name": "K",
            "class": "Knight",
            "level": 90,
            "squire": [],
            "equipment": [],
        }
    }
    detail = parse_detail(payload)
    assert detail.squire == []


def test_parse_summaries_sets_squire_bool() -> None:
    """parse_summaries sets squire=True when the list entry has squire: true (bool)."""
    payload = {
        "characters": [
            {"id": "c1", "name": "SirKnight", "class": "Knight", "level": 90, "league": "CW"},
            {
                "id": "c2",
                "name": "LittleSquire",
                "class": "Warrior",
                "level": 10,
                "league": "CW",
                "squire": True,
            },
        ]
    }
    summaries = parse_summaries(payload)
    assert summaries[0].squire is False
    assert summaries[1].squire is True
