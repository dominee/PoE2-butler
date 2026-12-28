import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { CharacterDetail, Item } from "@/api/types";

import { CharacterGearDisplay } from "./CharacterGearDisplay";

function item(partial: Partial<Item> & Pick<Item, "id" | "type_line">): Item {
  return {
    inventory_id: null,
    w: 1,
    h: 1,
    x: null,
    y: null,
    name: "",
    base_type: partial.type_line,
    rarity: "Rare",
    ilvl: 80,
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

const detail: CharacterDetail = {
  summary: {
    id: "1",
    name: "SirKnedlik",
    realm: "poe2",
    class: "Knight",
    level: 90,
    league: "Conquerors of Wraeclast",
    experience: 1000,
  },
  equipped: [
    item({ id: "helm", inventory_id: "Helm", type_line: "Iron Hat" }),
  ],
  gems: [
    item({
      id: "gem1",
      inventory_id: "SkillSlots",
      type_line: "Spark",
      rarity: "Gem",
    }),
  ],
  jewels: [item({ id: "jewel1", inventory_id: "PassiveJewels", type_line: "Emerald" })],
  inventory: [],
  squire: [item({ id: "squire-helm", inventory_id: "Helm", type_line: "Squire Cap" })],
};

describe("CharacterGearDisplay", () => {
  it("places jewels, then squire, then skill gems", () => {
    render(<CharacterGearDisplay detail={detail} readOnly />);
    const jewels = screen.getByText("Jewels");
    const squire = screen.getByTestId("squire-gear");
    const gems = screen.getByText("Skill gems");
    expect(jewels.compareDocumentPosition(squire) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(squire.compareDocumentPosition(gems) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("uses a four-column skill gem grid on wide screens", () => {
    render(<CharacterGearDisplay detail={detail} readOnly />);
    expect(screen.getByTestId("skill-gems-grid").className).toContain("lg:grid-cols-4");
    expect(screen.getByTestId("skill-gems-grid").className).toContain("grid-cols-2");
  });
});
