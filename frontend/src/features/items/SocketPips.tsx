import type { Item } from "@/api/types";

export type AugmentKind = "rune" | "special_rune" | "soul_core" | "idol";

const KIND_CLASS: Record<AugmentKind, string> = {
  rune: "border-sky-400/80 bg-sky-500/70 text-sky-50",
  special_rune: "border-purple-400/80 bg-purple-500/70 text-purple-50",
  soul_core: "border-red-400/80 bg-red-500/70 text-red-50",
  idol: "border-emerald-400/80 bg-emerald-500/70 text-emerald-50",
};

const KIND_LABEL: Record<AugmentKind, string> = {
  rune: "Rune",
  special_rune: "Special rune",
  soul_core: "Soul core",
  idol: "Idol",
};

export function augmentKindOf(item: Item | undefined): AugmentKind | null {
  const kind = item?.augment_kind;
  if (kind === "rune" || kind === "special_rune" || kind === "soul_core" || kind === "idol") {
    return kind;
  }
  return null;
}

export function augmentNameClass(item: Item): string {
  const kind = augmentKindOf(item);
  if (kind === "rune") return "text-sky-300";
  if (kind === "special_rune") return "text-purple-300";
  if (kind === "soul_core") return "text-red-300";
  if (kind === "idol") return "text-emerald-300";
  return "text-rarity-currency";
}

function socketedForIndex(item: Item, index: number): Item | undefined {
  const byIndex = item.socketed_items.find((si) => si.socket_index === index);
  if (byIndex) return byIndex;
  if (item.socketed_items.every((si) => si.socket_index == null)) {
    return item.socketed_items[index];
  }
  return undefined;
}

export function SocketPips({
  item,
  size = "sm",
}: {
  item: Item;
  size?: "sm" | "md";
}) {
  if (item.sockets.length === 0) return null;
  const dim = size === "md" ? "h-4 w-4 text-[9px]" : "h-3.5 w-3.5 text-[8px]";
  return (
    <span
      className="flex flex-wrap justify-end gap-0.5"
      title={`${item.sockets.length} socket${item.sockets.length > 1 ? "s" : ""}`}
      data-testid="socket-pips"
    >
      {item.sockets.map((socket, index) => {
        const filled = socketedForIndex(item, index);
        const kind = augmentKindOf(filled);
        const gemSocket = socket.type === "gem" || item.rarity === "Gem";
        const cls = kind
          ? KIND_CLASS[kind]
          : gemSocket
            ? "border-ink-600 text-rarity-gem"
            : "border-ink-500 text-ui-muted";
        const label = kind ? KIND_LABEL[kind] : socket.type || "socket";
        return (
          <span
            key={index}
            className={`inline-flex items-center justify-center rounded-full border uppercase ${dim} ${cls}`}
            title={label}
            data-augment={kind ?? "empty"}
          >
            {gemSocket && !kind ? socket.type.slice(0, 1) : ""}
          </span>
        );
      })}
    </span>
  );
}
