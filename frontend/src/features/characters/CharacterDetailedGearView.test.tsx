import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { Item } from "@/api/types";

import { CharacterDetailedGearView } from "./CharacterDetailedGearView";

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

describe("CharacterDetailedGearView", () => {
  it("places jewels, then squire, then skill gems", () => {
    render(
      <CharacterDetailedGearView
        equipped={[item({ id: "helm", inventory_id: "Helm", type_line: "Iron Hat" })]}
        jewels={[item({ id: "jewel1", inventory_id: "PassiveJewels", type_line: "Emerald" })]}
        squire={[item({ id: "squire-helm", inventory_id: "Helm", type_line: "Squire Cap" })]}
        gems={[
          {
            item: item({
              id: "gem1",
              inventory_id: "SkillSlots",
              type_line: "Spark",
              rarity: "Gem",
            }),
            fromSocket: false,
          },
        ]}
      />,
    );
    const jewels = screen.getByText("Jewels");
    const squire = screen.getByTestId("squire-gear");
    const gems = screen.getByText("Skill gems");
    expect(jewels.compareDocumentPosition(squire) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(squire.compareDocumentPosition(gems) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });
});
