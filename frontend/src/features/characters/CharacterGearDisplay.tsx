import type { CharacterDetail, Item, PriceEstimate } from "@/api/types";
import {
  collectCharacterOtherInventory,
  collectCharacterSkillGemsForDisplay,
  collectCharacterSupportGemsForDisplay,
  gemSourceLabel,
  isCharacterSkillGem,
} from "@/features/characters/characterGemFilter";
import { PaperDoll } from "@/features/characters/PaperDoll";
import { collectPaperDollItems, collectCharmItems } from "@/features/characters/paperDollItems";
import { GEAR_CARD_GRID } from "@/features/characters/gearCardGrid";
import { SquireGearSection } from "@/features/characters/SquireGearSection";
import { ItemCard } from "@/features/items/ItemCard";
import type { CurrencyChaosPair } from "@/features/items/itemMetrics";
import { PANE_SECTION_HEADING } from "@/features/items/ItemModPresentation";

/** Maximum number of charm slots shown (PoE2 belt implicit caps at 4). */
const MAX_CHARM_SLOTS = 4;

/** Small inline SVG icons for gem source indicators. */
function SourceIcon({ source }: { source: string }) {
  if (source.startsWith("From "))
    return (
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" className="inline h-3 w-3 shrink-0" fill="currentColor" aria-hidden="true">
        <path d="M11.5 0L16 4.5l-1 1-1-1-7 7 .5.5-1.5 2.5L4 16l-1.5-1.5 1-2.5.5-.5-1-1 .5-.5 1 1 7-7-1-1zM2 12l1 1-.5 1.5L1 16l-.5-1.5L0 13l1.5-.5z"/>
      </svg>
    );
  if (source === "From Skill Tree")
    return (
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" className="inline h-3 w-3 shrink-0" fill="currentColor" aria-hidden="true">
        <circle cx="8" cy="8" r="2.5"/>
        <path d="M8 0v3M8 13v3M0 8h3M13 8h3M2.3 2.3l2.1 2.1M11.6 11.6l2.1 2.1M13.7 2.3l-2.1 2.1M4.4 11.6l-2.1 2.1"/>
        <circle cx="8" cy="8" r="5.5" fill="none" stroke="currentColor" strokeWidth="1"/>
      </svg>
    );
  if (source === "Ascendancy")
    return (
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" className="inline h-3 w-3 shrink-0" fill="currentColor" aria-hidden="true">
        <path d="M8 0l1.5 5h5.5l-4.5 3.3 1.7 5.2L8 10.5l-4.2 3 1.7-5.2L1 5h5.5z"/>
      </svg>
    );
  return null;
}

/** One-line annotation shown below a skill gem card (source + label). */
export function GemSourceAnnotation({ source }: { source: string }) {
  return (
    <p className="mt-0.5 flex items-center gap-1 text-[10px] italic text-ui-muted">
      <SourceIcon source={source} />
      {source}
    </p>
  );
}

export interface CharacterGearDisplayProps {
  detail: CharacterDetail;
  selectedItemId?: string | null;
  onSelectItem?: (item: Item) => void;
  readOnly?: boolean;
  prices?: Record<string, PriceEstimate | null>;
  valuableThreshold?: number;
  currencyChaos?: CurrencyChaosPair | null;
}

export function CharacterGearDisplay({
  detail,
  selectedItemId,
  onSelectItem,
  readOnly = false,
  prices,
  valuableThreshold,
  currencyChaos,
}: CharacterGearDisplayProps) {
  const click = readOnly ? undefined : onSelectItem;
  const skillGems = collectCharacterSkillGemsForDisplay(detail);
  const supportGems = collectCharacterSupportGemsForDisplay(detail);
  const otherInventory = collectCharacterOtherInventory(detail);
  const charms = collectCharmItems(detail).slice(0, MAX_CHARM_SLOTS);
  const equipment = [...(detail.equipped ?? []), ...(detail.squire ?? [])];

  const priceProps = (item: Item) => {
    if (!prices || isCharacterSkillGem(item)) return {};
    return {
      price: prices[item.id] ?? null,
      valuableThreshold,
      currencyChaos,
    };
  };

  return (
    <>
      <PaperDoll
        equipped={collectPaperDollItems(detail)}
        selectedItemId={selectedItemId}
        onSelectItem={click}
        prices={prices}
        valuableThreshold={valuableThreshold}
        currencyChaos={currencyChaos}
      />
      <SquireGearSection
        squire={detail.squire ?? []}
        selectedItemId={selectedItemId}
        onSelectItem={click}
        prices={prices}
        valuableThreshold={valuableThreshold}
        currencyChaos={currencyChaos}
      />
      {charms.length > 0 && (
        <div className="mt-2">
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Charms</h3>
          <div className={GEAR_CARD_GRID} data-testid="charms-grid">
            {charms.map((charm) => (
              <ItemCard
                key={charm.id}
                item={charm}
                selected={selectedItemId === charm.id}
                onClick={click}
                {...priceProps(charm)}
              />
            ))}
          </div>
        </div>
      )}
      {detail.jewels?.length > 0 && (
        <div className="mt-2">
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Jewels</h3>
          <div className={GEAR_CARD_GRID} data-testid="jewels-grid">
            {detail.jewels.map((jewel) => (
              <ItemCard
                key={jewel.id}
                item={jewel}
                selected={selectedItemId === jewel.id}
                onClick={click}
                {...priceProps(jewel)}
              />
            ))}
          </div>
        </div>
      )}
      {skillGems.length > 0 && (
        <div className="mt-2">
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Skill gems</h3>
          <div className={GEAR_CARD_GRID} data-testid="skill-gems-grid">
            {skillGems.map(({ item: gem, fromSocket }) => (
              <ItemCard
                key={gem.id}
                item={gem}
                selected={selectedItemId === gem.id}
                onClick={click}
                sourceLabel={gemSourceLabel(gem, fromSocket, equipment)}
                {...priceProps(gem)}
              />
            ))}
          </div>
        </div>
      )}
      {supportGems.length > 0 && (
        <div className="mt-2">
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Support gems</h3>
          <div className={GEAR_CARD_GRID} data-testid="support-gems-grid">
            {supportGems.map(({ item: gem }) => (
              <ItemCard
                key={gem.id}
                item={gem}
                selected={selectedItemId === gem.id}
                onClick={click}
                {...priceProps(gem)}
              />
            ))}
          </div>
        </div>
      )}
      {otherInventory.length > 0 && (
        <div className="mt-2">
          <h3 className={`mb-1 ${PANE_SECTION_HEADING}`}>Other</h3>
          <div className={GEAR_CARD_GRID} data-testid="other-items-grid">
            {otherInventory.map((item) => (
              <ItemCard
                key={item.id}
                item={item}
                selected={selectedItemId === item.id}
                onClick={click}
                {...priceProps(item)}
              />
            ))}
          </div>
        </div>
      )}
    </>
  );
}
