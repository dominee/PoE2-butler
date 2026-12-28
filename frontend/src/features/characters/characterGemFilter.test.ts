import { describe, expect, it } from "vitest";

import type { Item } from "@/api/types";
import {
  collectCharacterOtherInventory,
  collectCharacterSkillGemsForDisplay,
  collectCharacterSupportGemsForDisplay,
  filterCharacterGemsForPricing,
  filterNotableCharacterGems,
  isCharacterSkillGem,
  isDisplayedInSkillGemsSection,
  isDisplayedInSupportGemsSection,
  isLineageSupportGem,
  isNotableCharacterGem,
  shouldIncludeCharacterGemInPricing,
  gemSourceLabel,
} from "./characterGemFilter";

function gem(partial: Partial<Item> & Pick<Item, "id" | "type_line">): Item {
  return {
    inventory_id: "SkillSlots",
    w: 1,
    h: 1,
    x: null,
    y: null,
    name: "",
    base_type: partial.type_line,
    rarity: "Gem",
    ilvl: null,
    identified: true,
    corrupted: false,
    properties: [],
    requirements: [],
    implicit_mods: [],
    implicit_mod_details: [],
    explicit_mods: [],
    explicit_mod_details: [],
    socketed_items: [],
    rune_mods: [],
    enchant_mods: [],
    crafted_mods: [],
    sockets: [],
    stack_size: null,
    max_stack_size: null,
    icon: null,
    ...partial,
  };
}

describe("isCharacterSkillGem / display sections", () => {
  it("hides tiered generic supports like Brutality I", () => {
    const item = gem({
      id: "1",
      type_line: "Brutality I",
      properties: [{ name: "[SupportGem|Support], [Physical]", value: null }],
    });
    expect(isCharacterSkillGem(item)).toBe(false);
    expect(isDisplayedInSkillGemsSection(item)).toBe(false);
    expect(isDisplayedInSupportGemsSection(item)).toBe(false);
  });

  it("shows Lineage supports in support section only", () => {
    const item = gem({
      id: "2",
      type_line: "Rakiata's Flow",
      properties: [{ name: "[SupportGem|Support], [LineageSupports|Lineage]", value: null }],
    });
    expect(isLineageSupportGem(item)).toBe(true);
    expect(isCharacterSkillGem(item)).toBe(false);
    expect(isDisplayedInSkillGemsSection(item)).toBe(false);
    expect(isDisplayedInSupportGemsSection(item)).toBe(true);
  });

  it("shows active skill gems in skill section only", () => {
    const item = gem({
      id: "3",
      type_line: "Ice Nova",
      properties: [{ name: "Spell, AoE, Cold", value: null }],
    });
    expect(isCharacterSkillGem(item)).toBe(true);
    expect(isDisplayedInSkillGemsSection(item)).toBe(true);
    expect(isDisplayedInSupportGemsSection(item)).toBe(false);
  });

  it("shows ascendancy skills in skill section", () => {
    const item = gem({
      id: "4",
      type_line: "Ascendancy Skill",
      inventory_id: "AscendancySkills",
    });
    expect(isCharacterSkillGem(item)).toBe(true);
    expect(isDisplayedInSkillGemsSection(item)).toBe(true);
  });

  it("shows item-granted skills in skill section", () => {
    const item = gem({
      id: "5",
      type_line: "Molten Shower",
      inventory_id: null,
      properties: [{ name: "Spell, Fire", value: null }],
    });
    expect(isCharacterSkillGem(item)).toBe(true);
    expect(isDisplayedInSkillGemsSection(item)).toBe(true);
  });
});

describe("shouldIncludeCharacterGemInPricing", () => {
  it("includes only Lineage supports", () => {
    const lineage = gem({
      id: "b",
      type_line: "Rakiata's Flow",
      properties: [{ name: "Support, Lineage", value: null }],
    });
    const skill = gem({
      id: "a",
      type_line: "Ice Nova",
      properties: [{ name: "Spell, Cold", value: null }],
    });
    expect(shouldIncludeCharacterGemInPricing(lineage)).toBe(true);
    expect(shouldIncludeCharacterGemInPricing(skill)).toBe(false);
  });
});

describe("filterNotableCharacterGems / filterCharacterGemsForPricing", () => {
  it("filters display vs pricing lists differently", () => {
    const gems = [
      gem({ id: "a", type_line: "Brutality I", properties: [{ name: "Support, Physical", value: null }] }),
      gem({ id: "b", type_line: "Rakiata's Flow", properties: [{ name: "Support, Lineage", value: null }] }),
      gem({ id: "c", type_line: "Ice Nova", properties: [{ name: "Spell, Cold", value: null }] }),
    ];
    expect(filterNotableCharacterGems(gems).map((g) => g.id)).toEqual(["b", "c"]);
    expect(filterCharacterGemsForPricing(gems).map((g) => g.id)).toEqual(["b"]);
  });
});

describe("isNotableCharacterGem", () => {
  it("includes both skill and support display sections", () => {
    const skill = gem({ id: "3", type_line: "Ice Nova" });
    const lineage = gem({
      id: "2",
      type_line: "Rakiata's Flow",
      properties: [{ name: "Support, Lineage", value: null }],
    });
    expect(isNotableCharacterGem(skill)).toBe(true);
    expect(isNotableCharacterGem(lineage)).toBe(true);
  });
});

describe("collectCharacterSkillGemsForDisplay", () => {
  it("merges gems and inventory item-granted skills, excluding lineage", () => {
    const skillInGems = gem({ id: "g1", type_line: "Fireball" });
    const grantedInInventory = gem({
      id: "inv1",
      type_line: "Purity of Ice",
      inventory_id: null,
    });
    const lineage = gem({
      id: "lin1",
      type_line: "Rakiata's Flow",
      properties: [{ name: "Support, Lineage", value: null }],
    });
    const detail = {
      gems: [skillInGems, lineage],
      inventory: [
        grantedInInventory,
        gem({ id: "brut", type_line: "Brutality I", properties: [{ name: "Support", value: null }] }),
      ],
    };
    expect(collectCharacterSkillGemsForDisplay(detail).map((g) => g.item.id)).toEqual(["g1", "inv1"]);
  });
});

describe("collectCharacterSupportGemsForDisplay", () => {
  it("collects lineage supports from gems and inventory", () => {
    const lineage = gem({
      id: "lin1",
      type_line: "Rakiata's Flow",
      properties: [{ name: "Support, Lineage", value: null }],
    });
    const skill = gem({ id: "g1", type_line: "Fireball" });
    const detail = { gems: [skill, lineage], inventory: [] };
    expect(collectCharacterSupportGemsForDisplay(detail).map((g) => g.item.id)).toEqual(["lin1"]);
  });
});

describe("collectCharacterOtherInventory", () => {
  it("excludes skill and support gems shown in their sections", () => {
    const granted = gem({ id: "inv1", type_line: "Molten Shower", inventory_id: null });
    const lineage = gem({
      id: "lin1",
      type_line: "Rakiata's Flow",
      properties: [{ name: "Support, Lineage", value: null }],
    });
    const flask = { ...gem({ id: "f1", type_line: "Flask" }), rarity: "Unique" as const, inventory_id: "Flask" };
    const detail = { gems: [lineage], inventory: [granted, flask] };
    expect(collectCharacterOtherInventory(detail).map((i) => i.id)).toEqual(["f1"]);
  });

  it("excludes charm items from otherInventory (charms shown in their own section)", () => {
    const normalItem = gem({ id: "ring1", type_line: "Iron Ring", inventory_id: null, rarity: "Normal" });
    const charm = {
      ...gem({ id: "c1", type_line: "Antidote Charm" }),
      inventory_id: "Charm" as const,
      is_charm: true,
    };
    const detail = { gems: [], inventory: [normalItem, charm] };
    const other = collectCharacterOtherInventory(detail);
    expect(other.map((i) => i.id)).not.toContain("c1");
    expect(other.map((i) => i.id)).toContain("ring1");
  });
});

describe("nested socketed_items (Her Declaration bug)", () => {
  it("finds a lineage gem in skill.socketed_items via collectCharacterSupportGemsForDisplay", () => {
    const lineage = gem({
      id: "her-declaration",
      type_line: "Her Declaration",
      inventory_id: null,
      properties: [{ name: "[SupportGem|Support], [LineageSupports|Lineage]", value: null }],
    });
    const skill = gem({
      id: "purity-of-ice",
      type_line: "Purity of Ice",
      properties: [{ name: "Spell, AoE, Cold", value: null }],
      socketed_items: [lineage],
    });
    const detail = { gems: [skill], inventory: [] };
    const found = collectCharacterSupportGemsForDisplay(detail).map((g) => g.item.id);
    expect(found).toContain("her-declaration");
    expect(found).not.toContain("purity-of-ice");
  });

  it("does not surface generic supports nested in skill socketed_items", () => {
    const genericSupport = gem({
      id: "magnified-area",
      type_line: "Magnified Area II",
      inventory_id: null,
      properties: [{ name: "[SupportGem|Support], [AoESkill|AoE]", value: null }],
    });
    const skill = gem({
      id: "lightning-bolt",
      type_line: "Lightning Bolt",
      properties: [{ name: "Spell, Lightning", value: null }],
      socketed_items: [genericSupport],
    });
    const detail = { gems: [skill], inventory: [] };
    const skills = collectCharacterSkillGemsForDisplay(detail).map((g) => g.item.id);
    const supports = collectCharacterSupportGemsForDisplay(detail).map((g) => g.item.id);
    expect(skills).toContain("lightning-bolt");
    expect(supports).not.toContain("magnified-area");
  });

  it("deduplicates when lineage appears both in inventory and skill.socketed_items", () => {
    const lineage = gem({
      id: "her-declaration",
      type_line: "Her Declaration",
      inventory_id: null,
      properties: [{ name: "Support, Lineage", value: null }],
    });
    const skill = gem({
      id: "skill1",
      type_line: "Fireball",
      socketed_items: [lineage],
    });
    const detail = { gems: [skill], inventory: [lineage] };
    const found = collectCharacterSupportGemsForDisplay(detail);
    expect(found.filter((g) => g.item.id === "her-declaration")).toHaveLength(1);
  });

  it("finds a lineage gem in inventory skill socketed_items (skill in inventory, not gems)", () => {
    // Regression: when a skill gem has inventory_id=null it lands in detail.inventory.
    // walkCharacterGemCandidates must still recurse its socketed_items.
    const lineage = gem({
      id: "her-declaration",
      type_line: "Her Declaration",
      inventory_id: null,
      properties: [{ name: "[SupportGem|Support], [LineageSupports|Lineage]", value: null }],
    });
    const skill = gem({
      id: "purity-of-ice",
      type_line: "Purity of Ice",
      inventory_id: null,
      properties: [{ name: "Spell, AoE, Cold", value: null }],
      socketed_items: [lineage],
    });
    // skill is in inventory (not gems) — happens when inventoryId is null/missing
    const detail = { gems: [], inventory: [skill] };
    const found = collectCharacterSupportGemsForDisplay(detail).map((g) => g.item.id);
    expect(found).toContain("her-declaration");
    expect(found).not.toContain("purity-of-ice");
    const skillGems = collectCharacterSkillGemsForDisplay(detail).map((g) => g.item.id);
    expect(skillGems).toContain("purity-of-ice");
  });
});

describe("gemSourceLabel", () => {
  it("labels Heart of Ice from the body armour that grants it", () => {
    const skill = gem({
      id: "heart",
      type_line: "Heart of Ice",
      inventory_id: null,
    });
    const armour = gem({
      id: "body",
      type_line: "Enlightened Robe",
      name: "Torment Wrap",
      rarity: "Unique",
      inventory_id: "BodyArmour",
      granted_skills: ["Heart of Ice (lvl 18)"],
    });
    expect(gemSourceLabel(skill, false, [armour])).toBe("From Body Armour");
  });

  it("labels a weapon-granted skill as From Weapon", () => {
    const skill = gem({ id: "soulrend", type_line: "Soulrend", inventory_id: null });
    const weapon = gem({
      id: "staff",
      type_line: "Rending Staff",
      rarity: "Rare",
      inventory_id: "Weapon",
      granted_skills: ["Soulrend (lvl 18)"],
    });
    expect(gemSourceLabel(skill, false, [weapon])).toBe("From Weapon");
  });

  it("falls back to From equipment when no grant matches", () => {
    const skill = gem({ id: "x", type_line: "Mystery Skill", inventory_id: null });
    expect(gemSourceLabel(skill, false, [])).toBe("From equipment");
  });

  it("does not label gems nested in another gem", () => {
    const nested = gem({ id: "n", type_line: "Fireball", inventory_id: null });
    expect(gemSourceLabel(nested, true, [])).toBeNull();
  });
});
