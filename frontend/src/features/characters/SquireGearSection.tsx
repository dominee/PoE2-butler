/**
 * SquireGearSection — paper-doll display of the Knight's squire companion gear.
 *
 * Rendered below the main character doll when `squire` items are present.
 * Squires cannot equip belt or jewellery; layout is 3 rows × 3 cols.
 */

import type { Item, PriceEstimate } from "@/api/types";
import { ItemCard } from "@/features/items/ItemCard";
import type { CurrencyChaosPair } from "@/features/items/itemMetrics";
import {
  SQUIRE_GRID_TEMPLATE_AREAS,
  SQUIRE_CORE_SLOTS,
} from "@/features/characters/paperDollLayout";
import {
  collectSquirePaperDollItems,
  collectSquireFlaskItems,
} from "@/features/characters/paperDollItems";

function EmptySlot({ label }: { label: string }) {
  return (
    <div className="panel grid h-full min-h-[64px] place-items-center border border-dashed border-ink-700 text-xs text-ui-muted">
      {label}
    </div>
  );
}

function SquireSideColumn({
  gridArea,
  emptyLabel,
  mainItem,
  swapItem,
  selectedItemId,
  onSelectItem,
  prices,
  valuableThreshold,
  currencyChaos,
}: {
  gridArea: string;
  emptyLabel: string;
  mainItem?: Item;
  swapItem?: Item;
  selectedItemId?: string | null;
  onSelectItem?: (item: Item) => void;
  prices?: Record<string, PriceEstimate | null>;
  valuableThreshold?: number;
  currencyChaos?: CurrencyChaosPair | null;
}) {
  const hasAny = Boolean(mainItem) || Boolean(swapItem);
  return (
    <div style={{ gridArea }} className="flex min-h-[64px] flex-col gap-2">
      {!hasAny ? (
        <EmptySlot label={emptyLabel} />
      ) : (
        <>
          {mainItem ? (
            <ItemCard
              item={mainItem}
              selected={selectedItemId === mainItem.id}
              onClick={onSelectItem}
              className="min-h-[64px]"
              price={prices ? (prices[mainItem.id] ?? null) : undefined}
              valuableThreshold={valuableThreshold}
              currencyChaos={currencyChaos}
            />
          ) : (
            <EmptySlot label={emptyLabel} />
          )}
          {swapItem && (
            <ItemCard
              item={swapItem}
              selected={selectedItemId === swapItem.id}
              onClick={onSelectItem}
              className="min-h-[64px]"
              price={prices ? (prices[swapItem.id] ?? null) : undefined}
              valuableThreshold={valuableThreshold}
              currencyChaos={currencyChaos}
            />
          )}
        </>
      )}
    </div>
  );
}

export interface SquireGearSectionProps {
  squire: Item[];
  selectedItemId?: string | null;
  onSelectItem?: (item: Item) => void;
  prices?: Record<string, PriceEstimate | null>;
  valuableThreshold?: number;
  currencyChaos?: CurrencyChaosPair | null;
}

export function SquireGearSection({
  squire,
  selectedItemId,
  onSelectItem,
  prices,
  valuableThreshold,
  currencyChaos,
}: SquireGearSectionProps) {
  if (!squire?.length) return null;

  const dollItems = collectSquirePaperDollItems(squire);
  const flasks = collectSquireFlaskItems(squire);
  const bySlot = new Map<string, Item>();
  for (const item of dollItems) {
    if (item.inventory_id) bySlot.set(item.inventory_id, item);
  }

  const weaponMain = bySlot.get("Weapon");
  const weaponSwap = bySlot.get("Weapon2");
  const offMain = bySlot.get("Offhand");
  const offSwap = bySlot.get("Offhand2");

  // Items not in the doll or flask slots (unexpected slots) — show below
  const dollSlots = new Set([
    "Weapon", "Weapon2", "Offhand", "Offhand2",
    "Helm", "BodyArmour", "Gloves", "Boots", "Flask", "Charm",
  ]);
  const otherItems = squire.filter((i) => !dollSlots.has(i.inventory_id ?? ""));

  return (
    <div className="mt-4 border-t border-ink-700 pt-3" data-testid="squire-gear">
      <h3 className="mb-2 font-display text-sm font-semibold tracking-wide text-amber-100/95">
        Squire
      </h3>
      <div
        className="grid gap-2"
        style={{
          gridTemplateAreas: SQUIRE_GRID_TEMPLATE_AREAS,
          gridTemplateColumns: "1fr 1fr 1fr",
          gridAutoRows: "minmax(64px, auto)",
        }}
      >
        <SquireSideColumn
          gridArea="squire_weapon"
          emptyLabel="Main hand"
          mainItem={weaponMain}
          swapItem={weaponSwap}
          selectedItemId={selectedItemId}
          onSelectItem={onSelectItem}
          prices={prices}
          valuableThreshold={valuableThreshold}
          currencyChaos={currencyChaos}
        />

        {SQUIRE_CORE_SLOTS.slice(0, 2).map(({ id, label, gridArea }) => {
          const item = bySlot.get(id);
          return (
            <div key={id} style={{ gridArea }} className="min-h-[64px]">
              {item ? (
                <ItemCard
                  item={item}
                  selected={selectedItemId === item.id}
                  onClick={onSelectItem}
                  className="h-full"
                  price={prices ? (prices[item.id] ?? null) : undefined}
                  valuableThreshold={valuableThreshold}
                  currencyChaos={currencyChaos}
                />
              ) : (
                <EmptySlot label={label} />
              )}
            </div>
          );
        })}

        <SquireSideColumn
          gridArea="squire_offhand"
          emptyLabel="Off hand"
          mainItem={offMain}
          swapItem={offSwap}
          selectedItemId={selectedItemId}
          onSelectItem={onSelectItem}
          prices={prices}
          valuableThreshold={valuableThreshold}
          currencyChaos={currencyChaos}
        />

        {SQUIRE_CORE_SLOTS.slice(2).map(({ id, label, gridArea }) => {
          const item = bySlot.get(id);
          return (
            <div key={id} style={{ gridArea }} className="min-h-[64px]">
              {item ? (
                <ItemCard
                  item={item}
                  selected={selectedItemId === item.id}
                  onClick={onSelectItem}
                  className="h-full"
                  price={prices ? (prices[item.id] ?? null) : undefined}
                  valuableThreshold={valuableThreshold}
                  currencyChaos={currencyChaos}
                />
              ) : (
                <EmptySlot label={label} />
              )}
            </div>
          );
        })}
      </div>

      {/* Flask / Charm strip */}
      {flasks.length > 0 && (
        <div className="mt-2 flex flex-col gap-1">
          <p className="text-[10px] uppercase tracking-widest text-ui-muted">Flasks</p>
          <div
            className="grid gap-2"
            style={{ gridTemplateColumns: `repeat(${Math.min(flasks.length, 5)}, 1fr)` }}
          >
            {flasks.map((flask) => (
              <ItemCard
                key={flask.id}
                item={flask}
                selected={selectedItemId === flask.id}
                onClick={onSelectItem}
                className="min-h-[56px]"
                price={prices ? (prices[flask.id] ?? null) : undefined}
                valuableThreshold={valuableThreshold}
                currencyChaos={currencyChaos}
              />
            ))}
          </div>
        </div>
      )}

      {/* Unrecognised slots — show rather than hide */}
      {otherItems.length > 0 && (
        <div className="mt-2 grid grid-cols-2 gap-1.5">
          {otherItems.map((item) => (
            <ItemCard
              key={item.id}
              item={item}
              selected={selectedItemId === item.id}
              onClick={onSelectItem}
              price={prices ? (prices[item.id] ?? null) : undefined}
              valuableThreshold={valuableThreshold}
              currencyChaos={currencyChaos}
            />
          ))}
        </div>
      )}
    </div>
  );
}
