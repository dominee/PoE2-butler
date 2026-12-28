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
  it("places the squire under the main doll, then charms, jewels, and skill gems", () => {
    render(
      <CharacterDetailedGearView
        equipped={[item({ id: "helm", inventory_id: "Helm", type_line: "Iron Hat" })]}
        charms={[item({ id: "charm1", inventory_id: "Charm", type_line: "Ruby Charm", is_charm: true })]}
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
    const helm = screen.getByText("Iron Hat");
    const squire = screen.getByTestId("squire-gear");
    const charms = screen.getByText("Charms");
    const jewels = screen.getByText("Jewels");
    const gems = screen.getByText("Skill gems");
    expect(helm.compareDocumentPosition(squire) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(squire.compareDocumentPosition(charms) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(charms.compareDocumentPosition(jewels) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(jewels.compareDocumentPosition(gems) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });
});
