export type ItemRarity =
  | "Normal"
  | "Magic"
  | "Rare"
  | "Unique"
  | "Currency"
  | "Gem"
  | "DivinationCard"
  | "QuestItem";

export interface ItemProperty {
  name: string;
  value: string | null;
}

export interface Socket {
  group: number;
  type: string;
}

export interface ModMagnitude {
  hash: string;
  min: number | null;
  max: number | null;
  /** T1 maximum from the bundled mod DB. Null when data is unavailable. */
  t1_max: number | null;
}

/** One tier entry from the RePoE mod DB (populated by ingest_repoe_mods.py). */
export interface TierEntry {
  /** GGG-style tier number: 1 = best (T1), highest number = worst. */
  tier_ggg: number;
  /** Minimum item level required to roll this tier. */
  required_level: number;
  /** Display name of this tier (e.g. "of the Volcano"). */
  name: string;
  /** Stat ranges; index 0 is the primary stat. */
  stats: Array<{ id: string; min: number | null; max: number | null }>;
}

/** Per-modifier flags from GGG ItemMod.flags (PoE2 1.0+).
 *  Drives coloured row backgrounds in the item detail pane.
 *  Empty / all-false for mods parsed from pre-1.0 snapshots. */
export interface ModFlags {
  fractured?: boolean;
  mutated?: boolean;
  crafted?: boolean;
  veiled?: boolean;
  breach?: boolean;
  /** Desecration-league reforged mod — green background. */
  desecrated?: boolean;
  /** Forgemark slot marker — blood-red background. */
  forgemark?: boolean;
  /** Resulting Bloodmark / Forgemark mod — blood-red background. */
  forgemarked?: boolean;
}

/** Per-modifier metadata from GGG ``extended.mods``.  Present only when the
 *  GGG API returns the extended object; otherwise the array is empty. */
export interface ModDetail {
  name: string;
  tier: number | null; // 1 = T1 (best)
  level: number | null;
  magnitudes: ModMagnitude[];
  /** All tiers for this mod family, T1-first. Null when not in DB. */
  all_tiers?: TierEntry[] | null;
}

export interface Item {
  id: string;
  inventory_id: string | null;
  w: number;
  h: number;
  x: number | null;
  y: number | null;
  /** GGG / extended: armour class, ring, etc. (PoE2 item text) */
  item_class?: string | null;
  name: string;
  type_line: string;
  base_type: string;
  rarity: ItemRarity;
  ilvl: number | null;
  identified: boolean;
  corrupted: boolean;
  double_corrupted?: boolean;
  properties: ItemProperty[];
  requirements: ItemProperty[];
  implicit_mods: string[];
  /** Per implicit when GGG returns ``extended.mods.implicit`` (same shape as explicit). */
  implicit_mod_details: ModDetail[];
  /** Parallel to implicit_mods — per-mod flags (GGG 1.0+). Empty for pre-1.0 snapshots. */
  implicit_mod_flags?: ModFlags[];
  explicit_mods: string[];
  explicit_mod_details: ModDetail[];
  /** Parallel to explicit_mods — per-mod flags (GGG 1.0+). Empty for pre-1.0 snapshots. */
  explicit_mod_flags?: ModFlags[];
  socketed_items: Item[];
  rune_mods: string[];
  granted_skills?: string[];
  enchant_mods: string[];
  crafted_mods: string[];
  /** Veiled mods added in PoE2 1.0 (veiledMods field). */
  veiled_mods?: string[];
  sockets: Socket[];
  /** Index of this item inside a parent item's sockets (GGG ``socket``). */
  socket_index?: number | null;
  /** rune | special_rune | soul_core | idol */
  augment_kind?: string | null;
  stack_size: number | null;
  max_stack_size: number | null;
  icon: string | null;
  /** PoE2 GGG ``frameTypeId`` when present (e.g. ``RunicUnique`` for Runemastered gear). */
  frame_type_id?: string | null;
  /** Runemastered / Runeforged league item (light blue in-game outline). */
  runeforged?: boolean;
  /** True when the item is a PoE2 charm (base_type ends with "Charm"; inventoryId remapped to "Charm"). */
  is_charm?: boolean;
  /** PoE2 1.0+: item has at least one Forgemark / Bloodmark mod (blood-red). */
  forgemarked?: boolean;
  /** PoE2 1.0+: item has at least one Desecrated mod (green). */
  desecrated?: boolean;
  /** PoE2 1.0+: item has at least one Veiled mod. */
  veiled?: boolean;
  /** Normalized from the API (GGG `flavourText` / US `flavorText` parsed in the backend). */
  flavour_text?: string | null;
  /**
   * Wiki / community “type” roll range, parallel to each implicit (same order). Empty when
   * unknown or not a bundled unique. Not a per-snapshot GGG field.
   */
  implicit_mod_range_hints?: (string | null)[];
  /**
   * Same for explicit mods, parallel to explicit_mods.
   */
  explicit_mod_range_hints?: (string | null)[];
  /** If present, raw GGG camelCase (some clients); detail pane also reads this. */
  flavourText?: string | null;
  flavorText?: string | null;
  trailer_note?: string | null;
}

export interface CharacterSummary {
  id: string;
  name: string;
  realm: string;
  class: string;
  level: number;
  league: string | null;
  experience: number | null;
  /**
   * PoE2 1.0+: true when this character IS a Squire companion in the account list
   * (i.e. a hired companion character, not the Knight who owns the squire).
   * Distinct from `CharacterDetail.squire` which is the squire's gear array.
   */
  squire?: boolean;
}

/** Rolled-up mod line from equipment (template key + one or more numbers). */
export interface StatRow {
  key: string;
  label: string;
  values: number[];
  value_shape?: "auto";
}

export interface StatSection {
  id: string;
  label: string;
  sort_index: number;
  rows: StatRow[];
  /** Average T1 quality across mods in this section (0–100; >100 = overroll). */
  quality_pct?: number | null;
}

/** Per-section mod rollups from the backend; see `stat_summary` domain. */
export interface EquipmentStatSummary {
  sections: StatSection[];
}

export interface CharacterDetail {
  summary: CharacterSummary;
  equipped: Item[];
  gems: Item[];
  jewels: Item[];
  inventory: Item[];
  /**
   * PoE2 1.0 Knight: gear equipped on the squire companion.
   * Items here are independent of the knight's own equipped list — same slot names
   * may appear in both (e.g. both knight and squire wearing a Helm).
   * Empty for non-Knight characters or Knights without a geared squire.
   */
  squire?: Item[];
  /** Templated mod rollups (all numeric mod lines, grouped by section heuristics). */
  stat_summary?: EquipmentStatSummary;
  /** Set when loaded from GET /api/characters/{name}/snapshots/{id}. */
  snapshot_fetched_at?: string | null;
  is_historical?: boolean;
}

export interface CharacterSnapshotChange {
  kind: "new" | "changed" | "removed";
  label: string;
}

export interface CharacterSnapshotMeta {
  id: number | null;
  fetched_at: string;
  is_current: boolean;
  changes: CharacterSnapshotChange[];
}

export interface CharacterSnapshotsResponse {
  character_name: string;
  snapshots: CharacterSnapshotMeta[];
}

export interface League {
  id: string;
  realm: string;
  description: string | null;
  current: boolean;
}

export interface LeaguesResponse {
  leagues: League[];
  current: string | null;
  preferred: string | null;
}

export interface CharactersResponse {
  league: string | null;
  characters: CharacterSummary[];
}

export interface MeCapabilities {
  stash_available: boolean;
  leagues_inferred: boolean;
}

export interface Me {
  id: string;
  account_name: string;
  realm: string;
  preferred_league: string | null;
  trade_tolerance_pct: number;
  capabilities: MeCapabilities;
}

export interface RefreshResponse {
  profile: boolean;
  leagues: boolean;
  characters: boolean;
  errors: string[];
}

export interface AppriseQueued {
  ok: boolean;
  league: string;
}

export interface InflightPriceJobItem {
  item_id: string;
  status: "queued" | "running";
  item_name: string;
  message: string;
}

export interface InflightPriceJobsResponse {
  league: string;
  items: InflightPriceJobItem[];
}

export interface TradeSearchResponse {
  mode: "exact" | "upgrade" | "weighted_upgrade";
  league: string;
  url: string;
  payload: Record<string, unknown>;
  tolerance_pct?: number | null;
}

export interface ItemTextResponse {
  text: string;
}

export interface CreateShareResponse {
  share_id: string;
  public_path: string;
}

/** Response from `GET /api/public/items/{share_id}` (unauthenticated). */
export interface PublicItemResponse {
  league: string;
  item: Item;
}

export interface CreateCharacterShareResponse {
  share_id: string;
  public_path: string;
}

/** Response from `GET /api/public/characters/{share_id}` (unauthenticated). */
export interface PublicCharacterResponse {
  league: string;
  character_name: string;
  view_mode: "simple" | "detailed";
  character: CharacterDetail;
}

export interface Prefs {
  trade_tolerance_pct: number;
  preferred_league: string | null;
  valuable_threshold_chaos: number;
}

export interface PriceEstimate {
  value: number;
  unit: "chaos" | "divine" | "exalted";
  chaos_equiv: number;
  source: string;
  confidence: number;
  note: string | null;
  /** e.g. ``aggregator`` | ``trade_median`` | ``poe2scout`` */
  estimate_method?: string | null;
  sample_size?: number | null;
  relaxation_steps?: number | null;
}

export interface PriceJobState {
  status: "queued" | "running" | "completed" | "failed";
  step: string;
  message: string;
  result: PriceEstimate | null;
  error: string | null;
  user_id: string;
  item_id: string;
  item_name?: string;
  league: string;
  /** ISO-8601 UTC, set on each job state write */
  updated_at?: string;
}

export interface PricingResponse {
  league: string;
  prices: Record<string, PriceEstimate | null>;
}

/** GET /api/pricing/currency-rates */
export interface CurrencyRatesResponse {
  league: string;
  chaos_per_divine: number;
  chaos_per_exalted: number;
  exalted_per_divine: number | null;
  source: string;
}

export interface StashColour {
  r: number;
  g: number;
  b: number;
}

export interface StashTabSummary {
  id: string;
  name: string;
  type: string;
  index: number;
  colour: StashColour | null;
}

export interface StashListResponse {
  league: string;
  tabs: StashTabSummary[];
}

export interface StashTab {
  tab: StashTabSummary;
  items: Item[];
}

// ── cross-tab search ──────────────────────────────────────────────────────────

export interface StashSearchResult {
  tab_id: string;
  tab_name: string;
  tab_index: number;
  items: Item[];
}

export interface StashSearchResponse {
  league: string;
  query: string;
  results: StashSearchResult[];
  total_items: number;
}

// ── activity log ──────────────────────────────────────────────────────────────

export interface ChangedItem {
  old: Item;
  new: Item;
}

export interface ActivityEntry {
  tab_id: string;
  tab_name: string;
  new_items: Item[];
  changed_items: ChangedItem[];
  removed_items: Item[];
}

export interface ActivityResponse {
  league: string;
  has_prev: boolean;
  total_new: number;
  total_changed: number;
  entries: ActivityEntry[];
  /** Character gear diffs — one entry per character with equipped item changes. */
  gear_entries: ActivityEntry[];
}

// ── API key management (Discord bot / machine access) ─────────────────────────

export interface ApiKeyStatus {
  id: string;
  prefix: string;
  name: string | null;
  created_at: string;
  last_used_at: string | null;
}

export interface ApiKeyCreated extends ApiKeyStatus {
  /** The full secret key — shown once and never stored. Copy it immediately. */
  full_key: string;
}

export interface AppNotification {
  id: string;
  title: string;
  message: string;
  notification_type: "info" | "warning" | "error" | string;
  created_at: string;
}

