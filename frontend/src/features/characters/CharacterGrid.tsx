import type { CharacterSummary } from "@/api/types";

export interface CharacterGridProps {
  characters: CharacterSummary[];
  selected: string | null;
  onSelect: (name: string) => void;
}

export function CharacterGrid({ characters, selected, onSelect }: CharacterGridProps) {
  if (characters.length === 0) {
    return (
      <div className="panel border-ink-800/80 p-4 text-sm text-ui-muted">
        No characters found for this league.
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-1.5">
      {characters.map((character) => (
        <button
          key={character.id}
          type="button"
          onClick={() => onSelect(character.name)}
          className={[
            "panel flex w-full items-center justify-between px-3 py-2.5 text-left",
            "transition hover:border-ember-400/80 focus:outline-none focus-visible:ring-2 focus-visible:ring-ember-400/70",
            selected === character.name ? "ring-2 ring-ember-400" : "",
          ].join(" ")}
        >
          <div className="min-w-0 flex-1">
            <div className="flex min-w-0 items-baseline gap-1.5">
              <span className="truncate font-display text-parchment-50">{character.name}</span>
              {character.squire && (
                <span
                  className="shrink-0 rounded border border-amber-700/60 bg-amber-950/50 px-1 py-px text-[9px] font-bold leading-none text-amber-300"
                  title="Squire — hired companion character (PoE2 1.0)"
                >
                  Squire
                </span>
              )}
            </div>
            <div className="text-xs text-ui-muted">
              Lv {character.level} &middot; {character.class}
            </div>
          </div>
          {selected === character.name && (
            <span className="ml-2 shrink-0 text-xs text-ember-400">&#9654;</span>
          )}
        </button>
      ))}
    </div>
  );
}
