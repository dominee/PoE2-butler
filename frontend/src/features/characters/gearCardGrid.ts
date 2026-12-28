/**
 * Width-aware item-card grid.
 *
 * Columns grow with the container, up to six. A wide pane can fit five or six
 * cards; a portrait or otherwise narrow pane drops columns before cards become
 * so thin that names wrap into a vertical strip. Item cards wrap socket pips
 * under the name when a row is tight, so this minimum can stay compact.
 *
 * The preferred card width is the larger of 9rem and one sixth of the row, so
 * a very wide pane stops at six columns instead of packing eight narrow cards.
 * ``min(100%, …)`` keeps a single card from overflowing a container narrower
 * than the preferred card width.
 */
export const GEAR_CARD_GRID =
  "grid min-w-0 gap-1.5 [grid-template-columns:repeat(auto-fill,minmax(min(100%,max(9rem,calc((100%-1.875rem)/6))),1fr))]";

/** Wider minimum for detailed snapshot cards that include full mod text. */
export const GEAR_DETAIL_CARD_GRID =
  "grid min-w-0 gap-1.5 [grid-template-columns:repeat(auto-fill,minmax(min(100%,14rem),1fr))]";
