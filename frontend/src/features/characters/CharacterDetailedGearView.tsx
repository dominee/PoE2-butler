import type { Item } from "@/api/types";
import { gemSourceLabel, type GemEntry } from "@/features/characters/characterGemFilter";
import { GemSourceAnnotation } from "@/features/characters/CharacterGearDisplay";
import {
  CHARACTER_GRID_TEMPLATE_AREAS,
  CHARACTER_CORE_SLOTS,
} from "@/features/characters/paperDollLayout";
import { GEAR_DETAIL_CARD_GRID } from "@/features/characters/gearCardGrid";
import { SquireGearSection } from "@/features/characters/SquireGearSection";
import {
  collectSquireFlaskItems,
  collectSquirePaperDollItems,
} from "@/features/characters/paperDollItems";
import { ItemExportSnapshot } from "@/features/items/ItemImageExport";
import { PANE_SECTION_HEADING } from "@/features/items/ItemModPresentation";

/** Compact source annotation for the detailed gear view. */
function GemSourceNote({ entry, equipment }: { entry: GemEntry; equipment: Item[] }) {
  const src = gemSourceLabel(entry.item, entry.fromSocket, equipment);
  if (!src) return null;
  return <GemSourceAnnotation source={src} />;
}

const ITEM_CARD = {
  showBranding: false,
  embedded: true,
} as const;

function EmptySlot({ label }: { label: string }) {
  return (
    <div className="grid min-h-[72px] place-items-center rounded-md border border-dashed border-ink-700 text-[10px] text-ui-muted">
      {label}
    </div>
  );
}

function DetailedSideColumn({
  gridArea,
  emptyLabel,
  mainItem,
  swapItem,
}: {
  gridArea: string;
  emptyLabel: string;
  mainItem?: Item;
  swapItem?: Item;
}) {
  const hasAny = Boolean(mainItem) || Boolean(swapItem);
  return (
    <div style={{ gridArea }} className="flex min-h-0 min-w-0 flex-col gap-1.5">
      {!hasAny ? (
        <EmptySlot label={emptyLabel} />
      ) : (
        <>
          {mainItem ? (
            <ItemExportSnapshot item={mainItem} variant="compact" {...ITEM_CARD} />
          ) : (
            <EmptySlot label={emptyLabel} />
          )}
          {swapItem ? (
            <ItemExportSnapshot item={swapItem} variant="compact" {...ITEM_CARD} />
          ) : null}
        </>
      )}
    </div>
  );
}

export interface CharacterDetailedGearViewProps {
  equipped: Item[];
  charms?: Item[];
  jewels?: Item[];
  gems?: GemEntry[];
  supportGems?: Item[];
  squire?: Item[];
  /** ``doll`` = paper-doll slots (web). ``grid`` = compact multi-column (PNG export). */
  layout?: "doll" | "grid";
}

export function CharacterDetailedGearView({
  equipped,
  charms = [],
  jewels = [],
  gems = [],
  supportGems = [],
  squire = [],
  layout = "doll",
}: CharacterDetailedGearViewProps) {
  const bySlot = new Map<string, Item>();
  for (const item of equipped) {
    if (item.inventory_id) bySlot.set(item.inventory_id, item);
  }

  const allItems = [
    ...equipped,
    ...collectSquirePaperDollItems(squire),
    ...collectSquireFlaskItems(squire),
    ...charms,
    ...jewels,
    ...gems.map((g) => g.item),
    ...supportGems,
  ];

  if (layout === "grid") {
    return (
      <div className="space-y-2" data-testid="character-detailed-gear">
        <div className={GEAR_DETAIL_CARD_GRID}>
          {allItems.map((item) => (
            <ItemExportSnapshot key={item.id} item={item} variant="compact" {...ITEM_CARD} />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-3" data-testid="character-detailed-gear">
      <div
        className="grid min-w-0 gap-1.5"
        style={{
          gridTemplateAreas: CHARACTER_GRID_TEMPLATE_AREAS,
          gridTemplateColumns: "minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1fr)",
          gridAutoRows: "minmax(72px, auto)",
        }}
      >
        <DetailedSideColumn
          gridArea="weapon"
          emptyLabel="Main hand"
          mainItem={bySlot.get("Weapon")}
          swapItem={bySlot.get("Weapon2")}
        />
        {CHARACTER_CORE_SLOTS.slice(0, 2).map(({ id, label, gridArea }) => {
          const item = bySlot.get(id);
          return (
            <div key={id} style={{ gridArea }} className="min-w-0">
              {item ? (
                <ItemExportSnapshot item={item} variant="compact" {...ITEM_CARD} />
              ) : (
                <EmptySlot label={label} />
              )}
            </div>
          );
        })}
        <DetailedSideColumn
          gridArea="offhand"
          emptyLabel="Off hand"
          mainItem={bySlot.get("Offhand")}
          swapItem={bySlot.get("Offhand2")}
        />
        {CHARACTER_CORE_SLOTS.slice(2).map(({ id, label, gridArea }) => {
          const item = bySlot.get(id);
          return (
            <div key={id} style={{ gridArea }} className="min-w-0">
              {item ? (
                <ItemExportSnapshot item={item} variant="compact" {...ITEM_CARD} />
              ) : (
                <EmptySlot label={label} />
              )}
            </div>
          );
        })}
      </div>
      <SquireGearSection squire={squire} />
      {charms.length > 0 && (
        <div>
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Charms</h3>
          <div className={GEAR_DETAIL_CARD_GRID} data-testid="detailed-charms-grid">
            {charms.map((item) => (
              <ItemExportSnapshot key={item.id} item={item} variant="compact" {...ITEM_CARD} />
            ))}
          </div>
        </div>
      )}
      {jewels.length > 0 && (
        <div>
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Jewels</h3>
          <div className={GEAR_DETAIL_CARD_GRID} data-testid="detailed-jewels-grid">
            {jewels.map((item) => (
              <ItemExportSnapshot key={item.id} item={item} variant="compact" {...ITEM_CARD} />
            ))}
          </div>
        </div>
      )}
      {gems.length > 0 && (
        <div>
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Skill gems</h3>
          <div className={GEAR_DETAIL_CARD_GRID} data-testid="detailed-skill-gems-grid">
            {gems.map((entry) => (
              <div key={entry.item.id}>
                <ItemExportSnapshot item={entry.item} variant="compact" {...ITEM_CARD} />
                <GemSourceNote entry={entry} equipment={[...equipped, ...squire]} />
              </div>
            ))}
          </div>
        </div>
      )}
      {supportGems.length > 0 && (
        <div>
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Support gems</h3>
          <div className={GEAR_DETAIL_CARD_GRID} data-testid="detailed-support-gems-grid">
            {supportGems.map((item) => (
              <ItemExportSnapshot key={item.id} item={item} variant="compact" {...ITEM_CARD} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/** Paper doll + optional side columns for compact PNG/simple export. */
export function CharacterSimpleExportBody({
  equipped,
  charms = [],
  jewels = [],
  gems = [],
  supportGems = [],
  squire = [],
}: {
  equipped: Item[];
  charms?: Item[];
  jewels?: Item[];
  gems?: Item[];
  supportGems?: Item[];
  squire?: Item[];
}) {
  return (
    <div className="grid grid-cols-[minmax(320px,1fr)_minmax(0,1fr)] items-start gap-4">
      <div>
        <CharacterDetailedGearView
          equipped={equipped}
          charms={charms}
          jewels={jewels}
          squire={squire}
          layout="doll"
        />
      </div>
      {(gems.length > 0 || supportGems.length > 0) && (
        <div className="space-y-2">
          {gems.length > 0 && (
            <div>
              <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Skill gems</h3>
              <div className={GEAR_DETAIL_CARD_GRID}>
                {gems.map((item) => (
                  <ItemExportSnapshot key={item.id} item={item} variant="compact" {...ITEM_CARD} />
                ))}
              </div>
            </div>
          )}
          {supportGems.length > 0 && (
            <div>
              <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Support gems</h3>
              <div className={GEAR_DETAIL_CARD_GRID}>
                {supportGems.map((item) => (
                  <ItemExportSnapshot key={item.id} item={item} variant="compact" {...ITEM_CARD} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
