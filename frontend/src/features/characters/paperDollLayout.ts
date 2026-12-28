/**
 * Shared paper-doll slot definitions.
 *
 * Both the main character doll (PaperDoll.tsx) and the squire doll
 * (SquireGearSection.tsx) import from here so the CSS grid areas and
 * slot metadata are defined in one place.
 */

export type CoreSlotDef = { id: string; label: string; gridArea: string };

// ---------------------------------------------------------------------------
// Knight / main character layout (5 rows × 3 columns)
// ---------------------------------------------------------------------------

export const CHARACTER_GRID_TEMPLATE_AREAS = `
  "weapon helm offhand"
  "weapon amulet offhand"
  "weapon body offhand"
  "gloves body ring"
  "belt boots ring2"
`;

export const CHARACTER_CORE_SLOTS: CoreSlotDef[] = [
  { id: "Helm",       label: "Helm",    gridArea: "helm"   },
  { id: "Amulet",     label: "Amulet",  gridArea: "amulet" },
  { id: "BodyArmour", label: "Body",    gridArea: "body"   },
  { id: "Gloves",     label: "Gloves",  gridArea: "gloves" },
  { id: "Ring",       label: "Ring",    gridArea: "ring"   },
  { id: "Ring2",      label: "Ring",    gridArea: "ring2"  },
  { id: "Belt",       label: "Belt",    gridArea: "belt"   },
  { id: "Boots",      label: "Boots",   gridArea: "boots"  },
];

/** All slot IDs shown on the main character paper doll (excluding weapon columns). */
export const PAPER_DOLL_SLOT_IDS = new Set([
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
]);

// ---------------------------------------------------------------------------
// Squire layout (3 rows × 3 columns — no belt / rings / amulet)
// ---------------------------------------------------------------------------

export const SQUIRE_GRID_TEMPLATE_AREAS = `
  "squire_weapon squire_helm   squire_offhand"
  "squire_weapon squire_body   squire_offhand"
  "squire_gloves squire_body   squire_boots"
`;

export const SQUIRE_CORE_SLOTS: CoreSlotDef[] = [
  { id: "Helm",       label: "Helm",   gridArea: "squire_helm"   },
  { id: "BodyArmour", label: "Body",   gridArea: "squire_body"   },
  { id: "Gloves",     label: "Gloves", gridArea: "squire_gloves" },
  { id: "Boots",      label: "Boots",  gridArea: "squire_boots"  },
];

/** Slot IDs rendered on the squire paper doll (no belt / jewellery). */
export const SQUIRE_DOLL_SLOT_IDS = new Set([
  "Weapon",
  "Weapon2",
  "Offhand",
  "Offhand2",
  "Helm",
  "BodyArmour",
  "Gloves",
  "Boots",
]);
