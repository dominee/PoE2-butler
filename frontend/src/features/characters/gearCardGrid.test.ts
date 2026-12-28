import { describe, expect, it } from "vitest";

import { GEAR_CARD_GRID, GEAR_DETAIL_CARD_GRID } from "./gearCardGrid";

describe("gearCardGrid", () => {
  it("fills columns from container width and keeps a readable card minimum", () => {
    expect(GEAR_CARD_GRID).toContain("auto-fill");
    expect(GEAR_CARD_GRID).toContain("minmax(min(100%,max(9rem,calc((100%-1.875rem)/6))),1fr)");
    expect(GEAR_DETAIL_CARD_GRID).toContain("minmax(min(100%,14rem),1fr)");
  });
});
