import type { CharacterDetail, Item } from "@/api/types";
import {
  PAPER_DOLL_SLOT_IDS,
  SQUIRE_DOLL_SLOT_IDS,
} from "@/features/characters/paperDollLayout";

export { PAPER_DOLL_SLOT_IDS };

/**
 * Collect gear for the paper doll from every character detail bucket.
 * Prefer the first item per slot (equipped wins over inventory when listed first).
 */
export function collectPaperDollItems(
  detail: Pick<CharacterDetail, "equipped" | "gems" | "jewels" | "inventory">,
): Item[] {
  const bySlot = new Map<string, Item>();
  for (const item of [...detail.equipped, ...(detail.inventory ?? [])]) {
    const slot = item.inventory_id;
    if (slot && PAPER_DOLL_SLOT_IDS.has(slot) && !bySlot.has(slot)) {
      bySlot.set(slot, item);
    }
  }
  return [...bySlot.values()];
}

/**
 * Collect charm items from equipped (inventory_id === "Charm" or is_charm === true).
 * Sorted by x-position so they appear in flask-bar order.
 */
export function collectCharmItems(
  detail: Pick<CharacterDetail, "equipped" | "inventory">,
): Item[] {
  const charms = [
    ...(detail.equipped ?? []),
    ...(detail.inventory ?? []),
  ].filter((item) => item.inventory_id === "Charm" || item.is_charm);
  // Sort by x so charms appear left-to-right in their flask bar position.
  return charms.slice().sort((a, b) => (a.x ?? 0) - (b.x ?? 0));
}

/**
 * Collect squire gear for the squire paper doll.
 * Only slots that belong on the squire doll (no belt / jewellery).
 */
export function collectSquirePaperDollItems(squire: Item[]): Item[] {
  const bySlot = new Map<string, Item>();
  for (const item of squire) {
    const slot = item.inventory_id;
    if (slot && SQUIRE_DOLL_SLOT_IDS.has(slot) && !bySlot.has(slot)) {
      bySlot.set(slot, item);
    }
  }
  return [...bySlot.values()];
}

/**
 * Collect squire flasks/charms from the squire item array.
 */
export function collectSquireFlaskItems(squire: Item[]): Item[] {
  return squire.filter(
    (item) => item.inventory_id === "Flask" || item.inventory_id === "Charm" || item.is_charm,
  );
}
