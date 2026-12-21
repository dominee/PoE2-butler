/**
 * Shared mod / tier UI used by the item detail pane and PNG export.
 */

import type { ModDetail, ModFlags } from "@/api/types";
import { parseModParts } from "@/utils/modText";

import { computeModRollMetrics, tierBoundaryPcts } from "./modRollMetrics";
import { modTextRangeHint } from "./modTextRange";
import { PercentBar } from "./PercentBar";

/** Uppercase pane section titles (Stats, Prefixes, Public link, …). */
export const PANE_SECTION_HEADING =
  "text-[10px] font-semibold uppercase tracking-widest text-parchment-50/95";

// ── tier badge ──────────────────────────────────────────────────────────────

function tierBadgeClass(tier: number): string {
  if (tier === 1) {
    return "bg-amber-500/30 text-amber-200 border-amber-400/50 shadow-[0_0_6px_rgba(245,158,11,0.2)]";
  }
  if (tier === 2) {
    return "bg-yellow-600/25 text-yellow-200 border-yellow-500/45";
  }
  if (tier <= 4) {
    return "bg-lime-900/30 text-lime-300/90 border-lime-600/40";
  }
  if (tier <= 6) {
    return "bg-ink-600/60 text-ink-300 border-ink-500";
  }
  return "bg-ink-700/60 text-ink-500 border-ink-600";
}

function TierBadge({ tier, totalTiers }: { tier: number; totalTiers?: number | null }) {
  const label = totalTiers != null ? `T${tier}/${totalTiers}` : `T${tier}`;
  const title =
    totalTiers != null
      ? `Affix tier ${tier} of ${totalTiers} (T1 = best, T${totalTiers} = lowest)`
      : `Affix tier ${tier} (1 = best)`;
  return (
    <span
      className={`inline-flex shrink-0 items-center rounded border px-1 py-px text-[9px] font-bold leading-none ${tierBadgeClass(tier)}`}
      title={title}
    >
      {label}
    </span>
  );
}

// ── mod text ────────────────────────────────────────────────────────────────

/** Render a mod string with numeric values highlighted. */
export function ModText({ raw }: { raw: string }) {
  const parts = parseModParts(raw);
  return (
    <span>
      {parts.map((part, i) =>
        part.isNum ? (
          <strong key={i} className="font-semibold tabular-nums text-white">
            {part.text}
          </strong>
        ) : (
          <span key={i} className="text-parchment-100">
            {part.text}
          </span>
        ),
      )}
    </span>
  );
}

// ── explicit (and detailed implicit) line ─────────────────────────────────

/**
 * One mod line: tier chip, GGG string, range/T1 hints, and up to two roll bars
 * (within this affix’s tier range vs % of T1 max).
 *
 * For uniques, set ``showRollHints={false}``: GGG magnitudes / regex on mod text
 * are often a poor match for the item’s possible rolls.
 */
export function ExplicitModLine({
  mod,
  detail,
  flags,
  showRollHints = true,
  /** Wiki-style type range for this mod line, shown right-aligned (uniques with bundled data). */
  referenceRangeText,
  /**
   * 0–100: roll position in the type range (wiki); shown when reference data and a parseable value
   * exist. Mutually independent from GGG tier / T1 bars.
   */
  typeRollPercent,
}: {
  mod: string;
  detail: ModDetail | undefined;
  /** Per-mod flags from GGG 1.0 ItemMod.flags (desecrated, forgemarked, fractured, …). */
  flags?: ModFlags | null;
  showRollHints?: boolean;
  referenceRangeText?: string | null;
  typeRollPercent?: number | null;
}) {
  const tier = detail?.tier ?? null;
  const totalTiers = detail?.all_tiers?.length ?? null;
  const mag = detail?.magnitudes?.[0];
  const m = showRollHints ? computeModRollMetrics(mod, detail) : null;
  const t1Max = mag?.t1_max ?? null;
  const tierMarkers =
    showRollHints && t1Max != null ? tierBoundaryPcts(detail, t1Max) : [];
  const hasGggRange = showRollHints && mag?.min != null && mag?.max != null;
  const fromModText =
    showRollHints && !hasGggRange ? modTextRangeHint(mod) : null;
  const showBars =
    showRollHints && (m?.withinTierPct != null || m?.vsT1Pct != null);
  const showRefCol = Boolean(referenceRangeText?.trim());
  const showTypeQuality = typeRollPercent != null;
  const showMetaRow = hasGggRange || fromModText != null;
  const showUnderline =
    tier != null || showMetaRow || showBars || showRefCol || showTypeQuality;

  // League-flag row styling (1.0+)
  const hasFlag = flags && Object.values(flags).some(Boolean);
  const flagRowClass = hasFlag ? modFlagRowClass(flags) : "";
  const flagTextClass = hasFlag ? modFlagTextClass(flags) : "";

  return (
    <li
      className={`break-words leading-snug ${
        showUnderline || hasFlag
          ? `rounded border px-2 py-1.5 ${flagRowClass || "border-ink-700/40 bg-ink-800/20"}`
          : ""
      } ${flagTextClass}`}
    >
      {/* header: tier badge + flag badge + mod text + optional reference range */}
      <div
        className={`flex items-baseline gap-1.5 ${
          showUnderline || hasFlag ? "pb-1.5" : ""
        }`}
      >
        {tier != null && <TierBadge tier={tier} totalTiers={totalTiers} />}
        {hasFlag && <ModFlagBadge flags={flags!} />}
        <div className="min-w-0 flex-1">
          <div
            className={`flex w-full min-w-0 items-baseline gap-3 ${
              referenceRangeText?.trim() ? "justify-between" : ""
            }`}
          >
            <div className="min-w-0 flex-1 text-[13px] leading-relaxed tracking-[0.01em]">
              <ModText raw={mod} />
            </div>
            {referenceRangeText?.trim() ? (
              <span
                className="shrink-0 whitespace-nowrap text-right font-mono text-[11px] text-parchment-200/85 tabular-nums"
                title="Community-sourced type roll range (not a snapshot of this one item)"
              >
                {referenceRangeText.trim()}
              </span>
            ) : null}
          </div>
        </div>
      </div>

      {/* sub-rows: type quality, range, roll bar */}
      {(showTypeQuality || showMetaRow || showBars) && (
        <div className="space-y-1">
          {showTypeQuality && typeRollPercent != null && (
            <div className="flex items-center gap-2 text-[10px]">
              <span
                className="w-20 shrink-0 text-parchment-300/80"
                title="How close this roll is to the best end of the wiki / type range for this mod"
              >
                Type quality
              </span>
              <div className="min-w-0 flex-1">
                <PercentBar
                  size="md"
                  pct={typeRollPercent}
                  showValue
                  variant="default"
                  tierLabel="0% = type min, 100% = best in wiki range; reduced = lower is better"
                />
              </div>
            </div>
          )}
          {showMetaRow && (
            <div className="flex items-baseline gap-2 text-[10px]">
              <span className="w-20 shrink-0 text-parchment-300/80">Range</span>
              <span>
                {hasGggRange ? (
                  <>
                    <span className="font-mono text-amber-200/90">
                      {mag!.min} – {mag!.max}
                      {mag!.min === mag!.max ? " (fixed)" : ""}
                    </span>
                    {m?.hasT1 && mag?.t1_max != null && (
                      <span className="ml-2 text-parchment-200/70">
                        T1 cap:{" "}
                        <span className="font-mono text-amber-300/70">{mag.t1_max}</span>
                      </span>
                    )}
                    {tier != null &&
                      detail?.all_tiers != null &&
                      (() => {
                        const currentTier = detail.all_tiers.find(
                          (t) => t.tier_ggg === tier,
                        );
                        return currentTier ? (
                          <span className="ml-2 text-parchment-200/60">
                            ilvl {currentTier.required_level}+
                          </span>
                        ) : null;
                      })()}
                  </>
                ) : (
                  <span className="font-mono text-amber-200/85">{fromModText}</span>
                )}
              </span>
            </div>
          )}
          {showBars && m && (
            <div className="flex items-center gap-2 text-[10px]">
              <span className="w-20 shrink-0 text-parchment-300/80">Roll</span>
              <div className="min-w-0 flex-1">
                <PercentBar
                  variant="t1"
                  size="md"
                  pct={m.vsT1Pct ?? m.withinTierPct}
                  tierLabel={
                    m.vsT1Pct != null
                      ? "Band = tier range · tick = your roll · scale = T1 max"
                      : "Roll position within this tier's range"
                  }
                  bandMin={m.bandMinPct}
                  bandMax={m.bandMaxPct}
                  tierMarkers={tierMarkers}
                />
              </div>
            </div>
          )}
        </div>
      )}
    </li>
  );
}

export function ModSection({ title, mods, tone }: { title: string; mods: string[]; tone: string }) {
  if (mods.length === 0) {
    return null;
  }
  return (
    <div>
      <h4 className={PANE_SECTION_HEADING}>{title}</h4>
      <ul className={`mt-1 space-y-0.5 text-sm ${tone}`}>
        {mods.map((mod, idx) => (
          <li key={idx} className="break-words leading-snug">
            <ModText raw={mod} />
          </li>
        ))}
      </ul>
    </div>
  );
}

export function GrantedSkillsSection({ skills }: { skills: string[] }) {
  if (skills.length === 0) {
    return null;
  }
  return (
    <div>
      <h4 className={PANE_SECTION_HEADING}>Grants</h4>
      <ul className="mt-1 space-y-0.5 text-sm text-rarity-gem">
        {skills.map((skill, idx) => (
          <li key={idx} className="break-words leading-snug">
            {skill}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function ModDivider() {
  return <div className="my-1 border-t border-amber-950/20" />;
}

// ── 1.0 league mod flag styling ──────────────────────────────────────────────

/**
 * Returns Tailwind classes (background + border + text colour) that communicate
 * the semantic origin of a mod.
 *
 * | flag            | colour  | meaning                               |
 * |-----------------|---------|---------------------------------------|
 * | desecrated      | green   | Desecration-league reforged mod       |
 * | forgemark(ed)   | red     | Conquerors Bloodmark / Forgemark mod  |
 * | fractured       | amber   | Fracturing-locked mod                 |
 * | breach          | purple  | Breach intrinsic mod                  |
 * | crafted         | blue    | Bench-crafted mod                     |
 * | mutated         | teal    | Mutated / Vaal mod                    |
 * | veiled          | slate   | Veiled / unknown mod                  |
 */
export function modFlagRowClass(flags: ModFlags | undefined | null): string {
  if (!flags) return "";
  if (flags.forgemark || flags.forgemarked) {
    // Blood-red — Conquerors of Wraeclast Bloodmark / Forgemark
    return "bg-red-950/50 border-red-700/60 shadow-[inset_0_0_0_1px_rgba(185,28,28,0.35)]";
  }
  if (flags.desecrated) {
    // Toxic green — Desecration / Abyss-style reforged mod
    return "bg-emerald-950/50 border-emerald-700/55 shadow-[inset_0_0_0_1px_rgba(5,150,105,0.3)]";
  }
  if (flags.fractured) {
    // Golden amber — fracturing locked mods
    return "bg-amber-950/45 border-amber-700/55";
  }
  if (flags.breach) {
    // Purple — breach mods
    return "bg-purple-950/50 border-purple-700/55";
  }
  if (flags.crafted) {
    // Blue — bench crafted mods
    return "bg-blue-950/50 border-blue-700/55";
  }
  if (flags.mutated) {
    // Teal — Vaal / mutated mods
    return "bg-teal-950/50 border-teal-700/55";
  }
  if (flags.veiled) {
    // Slate — veiled / unknown mods
    return "bg-slate-800/40 border-slate-600/40";
  }
  return "";
}

/** Tailwind text colour for a mod line based on its flag. */
export function modFlagTextClass(flags: ModFlags | undefined | null): string {
  if (!flags) return "";
  if (flags.forgemark || flags.forgemarked) return "text-red-200";
  if (flags.desecrated) return "text-emerald-300";
  if (flags.fractured) return "text-amber-200";
  if (flags.breach) return "text-purple-200";
  if (flags.crafted) return "text-blue-200";
  if (flags.mutated) return "text-teal-200";
  if (flags.veiled) return "text-slate-300";
  return "";
}

/** Small pill badge (Bloodmark / Desecrated / Fractured / Breach) shown after the tier badge. */
function ModFlagBadge({ flags }: { flags: ModFlags }) {
  if (flags.forgemark || flags.forgemarked) {
    return (
      <span
        className="inline-flex shrink-0 items-center rounded border border-red-700/60 bg-red-900/60 px-1 py-px text-[9px] font-bold leading-none text-red-200"
        title="Bloodmark mod — Conquerors of Wraeclast Forgemark reforge"
      >
        ♦ Bloodmark
      </span>
    );
  }
  if (flags.desecrated) {
    return (
      <span
        className="inline-flex shrink-0 items-center rounded border border-emerald-600/55 bg-emerald-950/60 px-1 py-px text-[9px] font-bold leading-none text-emerald-300"
        title="Desecrated mod — added by league Desecration currency"
      >
        ✦ Desecrated
      </span>
    );
  }
  if (flags.fractured) {
    return (
      <span
        className="inline-flex shrink-0 items-center rounded border border-amber-600/55 bg-amber-950/60 px-1 py-px text-[9px] font-bold leading-none text-amber-200"
        title="Fractured mod — permanently locked"
      >
        ⬡ Fractured
      </span>
    );
  }
  if (flags.breach) {
    return (
      <span
        className="inline-flex shrink-0 items-center rounded border border-purple-600/55 bg-purple-950/60 px-1 py-px text-[9px] font-bold leading-none text-purple-200"
        title="Breach mod"
      >
        ◈ Breach
      </span>
    );
  }
  if (flags.crafted) {
    return (
      <span
        className="inline-flex shrink-0 items-center rounded border border-blue-600/55 bg-blue-950/60 px-1 py-px text-[9px] font-bold leading-none text-blue-200"
        title="Bench-crafted mod"
      >
        ✦ Crafted
      </span>
    );
  }
  return null;
}
