import type { Item, ItemRarity, PriceEstimate } from "@/api/types";

import { useIsItemPriceInflight } from "@/features/pricing/priceInflightContext";
import type { CurrencyChaosPair } from "./itemMetrics";
import { PriceBadge } from "./PriceBadge";
import { itemIconDisplayUrl } from "./itemRarityFavicon";
import { ModText, modFlagRowClass, modFlagTextClass } from "./ItemModPresentation";
import { isRuneforgedItem, runeforgedBorderClass } from "./itemVisualStyles";

// ── source label icons ──────────────────────────────────────────────────────

function SourceLabelIcon({ label }: { label: string }) {
  if (label === "Ascendancy")
    return (
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" className="inline h-3 w-3 shrink-0" fill="currentColor" aria-hidden>
        <path d="M8 0l1.5 5h5.5l-4.5 3.3 1.7 5.2L8 10.5l-4.2 3 1.7-5.2L1 5h5.5z"/>
      </svg>
    );
  if (label === "From Weapon")
    return (
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" className="inline h-3 w-3 shrink-0" fill="currentColor" aria-hidden>
        <path d="M11.5 0L16 4.5l-1 1-1-1-7 7 .5.5-1.5 2.5L4 16l-1.5-1.5 1-2.5.5-.5-1-1 .5-.5 1 1 7-7-1-1zM2 12l1 1-.5 1.5L1 16l-.5-1.5L0 13l1.5-.5z"/>
      </svg>
    );
  return null;
}

const RARITY_CLASSNAME: Record<ItemRarity, string> = {
  Normal: "text-rarity-normal border-ink-600",
  Magic: "text-rarity-magic border-rarity-magic/40",
  Rare: "text-rarity-rare border-rarity-rare/40",
  Unique: "text-rarity-unique border-rarity-unique/40",
  Currency: "text-rarity-currency border-rarity-currency/40",
  Gem: "text-rarity-gem border-rarity-gem/40",
  DivinationCard: "text-parchment-50 border-ink-600",
  QuestItem: "text-rarity-quest border-rarity-quest/40",
};

/** Rarity color applied to the item name text (follows in-game tooltip style). */
const RARITY_NAME_CLASS: Partial<Record<ItemRarity, string>> = {
  Magic: "text-rarity-magic",
  Rare: "text-rarity-rare",
  Unique: "text-rarity-unique",
  Gem: "text-rarity-gem",
  Currency: "text-rarity-currency",
};

export type ActivityStatus = "new" | "changed" | undefined;

export interface ItemCardProps {
  item: Item;
  selected?: boolean;
  onClick?: (item: Item) => void;
  compact?: boolean;
  price?: PriceEstimate | null;
  valuableThreshold?: number;
  currencyChaos?: CurrencyChaosPair | null;
  activityStatus?: ActivityStatus;
  className?: string;
  /** Optional annotation shown inside the card below the type line (e.g. gem source). */
  sourceLabel?: string | null;
}

const ACTIVITY_DOT: Record<NonNullable<ActivityStatus>, string> = {
  new: "bg-emerald-400",
  changed: "bg-amber-400",
};

export function ItemCard({
  item,
  selected,
  onClick,
  compact,
  price,
  valuableThreshold,
  currencyChaos,
  activityStatus,
  className,
  sourceLabel,
}: ItemCardProps) {
  const runeforged = isRuneforgedItem(item);
  const priceInflight = useIsItemPriceInflight(item.id);
  const showCornerPrice = price !== undefined && price != null;
  const rarityClass = runeforged
    ? runeforgedBorderClass
    : (RARITY_CLASSNAME[item.rarity] ?? RARITY_CLASSNAME.Normal);
  const nameClass = RARITY_NAME_CLASS[item.rarity] ?? "text-parchment-50";
  const stack =
    item.stack_size != null && item.max_stack_size != null
      ? `${item.stack_size}/${item.max_stack_size}`
      : null;
  // For skill gems show gem Level (from properties) instead of ilvl.
  const gemLevel =
    item.rarity === "Gem"
      ? (item.properties.find((p) => p.name.toLowerCase() === "level")?.value ?? null)
      : null;

  return (
    <button
      type="button"
      onClick={onClick ? () => onClick(item) : undefined}
      className={[
        "panel relative w-full text-left border",
        "min-h-[72px] px-3 py-2 transition focus:outline-none focus-visible:ring-2 focus-visible:ring-ember-400/70",
        "hover:border-ember-400/80",
        selected ? "ring-2 ring-ember-400" : "",
        showCornerPrice || priceInflight ? "pb-7" : "",
        rarityClass,
        className ?? "",
      ]
        .filter(Boolean)
        .join(" ")}
      aria-label={`Item ${item.name || item.type_line}`}
      data-testid="item-card"
    >
      {/* Activity status dot */}
      {activityStatus && (
        <span
          className={`absolute right-1.5 top-1.5 z-[3] h-2 w-2 rounded-full ${ACTIVITY_DOT[activityStatus]}`}
          title={activityStatus === "new" ? "New item" : "Changed item"}
        />
      )}
      {showCornerPrice && (
        <div
          className="pointer-events-none absolute bottom-1.5 right-1.5 z-[1] max-w-[calc(100%-0.75rem)]"
          data-testid="item-card-price"
        >
          <PriceBadge
            price={price}
            threshold={valuableThreshold}
            compact
            currencyChaos={currencyChaos}
          />
        </div>
      )}
      {priceInflight && (
        <span
          className="absolute bottom-1.5 right-1.5 z-[2] rounded border border-amber-500/40 bg-amber-500/15 px-1 py-0.5 text-[9px] font-medium uppercase tracking-wide text-amber-200/95"
          title="Hybrid price estimate queued or running"
          data-testid="item-card-updating"
        >
          Updating
        </span>
      )}
      <div className="flex items-start justify-between gap-2">
        {/* Icon thumbnail */}
        {!compact && (
          <img
            src={itemIconDisplayUrl(item)}
            alt=""
            className="mt-0.5 h-8 w-8 shrink-0 object-contain"
            loading="lazy"
            onError={(e) => { (e.currentTarget as HTMLImageElement).style.display = "none"; }}
          />
        )}
        <div className="min-w-0 flex-1">
          {item.name && (
            <div className={`font-display text-sm leading-tight ${nameClass}`}>
              {item.name}
            </div>
          )}
          <div className="break-words text-xs text-parchment-100/80">{item.type_line}</div>
          {sourceLabel && (
            <div className="mt-0.5 flex items-center gap-0.5 text-[10px] italic text-ui-muted">
              <SourceLabelIcon label={sourceLabel} />
              {sourceLabel}
            </div>
          )}
        </div>
        <div className="flex shrink-0 flex-col items-end gap-0.5 text-[10px] uppercase tracking-wide text-ui-muted">
          {gemLevel != null ? (
            <span className="text-rarity-gem">lv {gemLevel}</span>
          ) : (
            item.ilvl != null && <span>ilvl {item.ilvl}</span>
          )}
          {item.rarity === "Gem" && item.sockets.length > 0 && (
            <span
              className="flex flex-wrap justify-end gap-0.5"
              title={`${item.sockets.length} socket${item.sockets.length > 1 ? "s" : ""}`}
            >
              {item.sockets.map((s, i) => (
                <span
                  key={i}
                  className="inline-flex h-3.5 w-3.5 items-center justify-center rounded-full border border-ink-600 text-[8px] uppercase text-rarity-gem"
                  title={s.type}
                >
                  {s.type.slice(0, 1)}
                </span>
              ))}
            </span>
          )}
          {stack && <span>{stack}</span>}
          {item.corrupted && <span className="text-red-400">corrupted</span>}
        </div>
      </div>
      {!compact && item.explicit_mods.length > 0 && (
        <ul className="mt-1 list-none text-[11px] text-rarity-magic/90">
          {item.explicit_mods.map((mod, idx) => {
            const flags = item.explicit_mod_flags?.[idx];
            const hasFlag = flags && Object.values(flags).some(Boolean);
            const rowCls = hasFlag ? modFlagRowClass(flags) : "";
            const txtCls = hasFlag ? modFlagTextClass(flags) : "";
            return (
              <li
                key={`${item.id}-mod-${idx}`}
                className={`break-words leading-snug ${hasFlag ? `rounded border px-1 py-0.5 ${rowCls} ${txtCls}` : ""}`}
              >
                <ModText raw={mod} />
              </li>
            );
          })}
        </ul>
      )}
    </button>
  );
}
