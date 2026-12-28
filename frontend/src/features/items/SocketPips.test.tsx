import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { Item } from "@/api/types";
import { SocketPips } from "./SocketPips";

function gear(partial: Partial<Item>): Item {
  return {
    id: "g1",
    inventory_id: "Helm",
    w: 2,
    h: 2,
    x: null,
    y: null,
    name: "",
    type_line: "Plumed Cap",
    base_type: "Plumed Cap",
    rarity: "Unique",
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

describe("SocketPips", () => {
  it("colours filled sockets by augment kind", () => {
    render(
      <SocketPips
        item={gear({
          sockets: [
            { group: 0, type: "rune" },
            { group: 0, type: "rune" },
          ],
          socketed_items: [
            gear({
              id: "core",
              type_line: "Soul Core of Zalatl",
              rarity: "Currency",
              socket_index: 0,
              augment_kind: "soul_core",
            }),
            gear({
              id: "special",
              type_line: "Saqawal's Rune of Erosion",
              rarity: "Currency",
              socket_index: 1,
              augment_kind: "special_rune",
            }),
          ],
        })}
      />,
    );
    const pips = screen.getByTestId("socket-pips").querySelectorAll("[data-augment]");
    expect(pips[0]).toHaveAttribute("data-augment", "soul_core");
    expect(pips[1]).toHaveAttribute("data-augment", "special_rune");
  });

  it("leaves empty sockets neutral", () => {
    render(
      <SocketPips
        item={gear({
          sockets: [{ group: 0, type: "rune" }],
          socketed_items: [],
        })}
      />,
    );
    expect(screen.getByTestId("socket-pips").querySelector("[data-augment]")).toHaveAttribute(
      "data-augment",
      "empty",
    );
  });
});
