import { useEffect, useState } from "react";
import { call, type ApiError } from "../../api/client";
import { useAsk, type Loading } from "../../api/hooks";
import type { ModNpc, ModNpcs } from "../../api/types";
import { Pager } from "../../shared/Pager";

const WATCH_EVERY_MS = 1_000;
const SHOWN = 30;
const EVERY_MOD = "";

export const FILTERS = [
  { id: "all", name: "Everyone" },
  { id: "new", name: "No override yet" },
  { id: "done", name: "Has an override" },
] as const;
export type FilterId = (typeof FILTERS)[number]["id"];

/** The NPCs in one list, from one mod (or every mod), whose name, mod or plugin holds the words looked for. */
export function pickOut(npcs: ModNpc[], filter: FilterId, mod: string, text: string): ModNpc[] {
  const words = text.trim().toLowerCase();
  return npcs.filter((npc) =>
    (filter === "all" || npc.override === (filter === "done"))
    && (mod === EVERY_MOD || npc.mod === mod)
    && (!words || [npc.name, npc.mod, npc.plugin].some((part) => part.toLowerCase().includes(words))));
}

/** Every mod with NPCs in the list, A to Z, with how many. */
export function modsOf(npcs: ModNpc[]): { mod: string; count: number }[] {
  const counts = new Map<string, number>();
  for (const npc of npcs) counts.set(npc.mod, (counts.get(npc.mod) ?? 0) + 1);
  return [...counts].map(([mod, count]) => ({ mod, count })).sort((a, b) => a.mod.localeCompare(b.mod));
}

export type ModNpcsFound = { found: Loading<ModNpcs>; search: () => Promise<void>; trouble: string };

/** The NPCs found in the player's mods. While a look runs, it is asked again every second. */
export function useModNpcs(): ModNpcsFound {
  const [watching, setWatching] = useState(false);
  const [trouble, setTrouble] = useState("");
  const found = useAsk<ModNpcs>("mod-npcs", { every: watching ? WATCH_EVERY_MS : undefined });
  const running = found.data?.running ?? false;
  useEffect(() => { if (!running && watching && found.data) setWatching(false); }, [running, watching, found.data]);
  const search = async () => {
    setTrouble("");
    try {
      await call<ModNpcs>("POST", "mod-npcs/search");
      setWatching(true);
      found.again();
    } catch (error) {
      setTrouble((error as ApiError).message);
    }
  };
  return { found, search, trouble };
}

/** The button that looks through the mods, how far it is, and what it found. */
export function SearchMods({ found, search, trouble }: ModNpcsFound) {
  const data = found.data;
  const count = data?.items.length ?? 0;
  const unnamed = data?.unnamed_plugins.length ?? 0;
  return (
    <div className="mod-search">
      <div className="act left">
        <button type="button" className="btn main" disabled={data?.running} onClick={() => void search()}>
          {data?.searched ? "Find NPCs in my mods again" : "Find NPCs in my mods"}
        </button>
        {data?.running && <span role="status">Looking through your mods: {data.total ? `${data.done} of ${data.total} plugins` : "starting"}</span>}
      </div>
      {!data?.searched && !data?.running && <p className="soft small">Reads the plugins (.esp, .esm and .esl files) of the mods you have turned on and lists the NPCs they add. It takes a few seconds, changes nothing and sends nothing anywhere. Run it again after you add or remove mods.</p>}
      {data?.searched && !data.running && (
        <p className="soft small">
          Found {count} {count === 1 ? "NPC" : "NPCs"} in {data.plugins} plugins. Only adults with a name of their own are listed: no children, creatures or NPCs that many share, such as Bandit.
          {unnamed > 0 && ` ${unnamed} ${unnamed === 1 ? "plugin keeps its" : "plugins keep their"} names in separate translation files, so ${unnamed === 1 ? "its" : "their"} NPCs are not listed: type those names below.`}
        </p>
      )}
      {(trouble || data?.error) && <p className="bad" role="alert">{trouble || `The search stopped: ${data?.error}`}</p>}
    </div>
  );
}

type ListProps = { found: ModNpcsFound; picked: string; onPick: (npc: ModNpc) => void; onOpen: (id: string) => void };

/** Every NPC the player's mods add, in the lists a new playthrough needs. Someone with a page of their own opens it instead. */
export function ModNpcList({ found, picked, onPick, onOpen }: ListProps) {
  const [text, setText] = useState("");
  const [filter, setFilter] = useState<FilterId>("all");
  const [mod, setMod] = useState(EVERY_MOD);
  const [page, setPage] = useState(1);
  const data = found.found.data;
  if (!data?.searched || data.running) return null;
  const everyone = data.items;
  const npcs = pickOut(everyone, filter, mod, text);
  const shown = npcs.slice((page - 1) * SHOWN, page * SHOWN);
  const choose = (id: FilterId) => { setFilter(id); setPage(1); };
  return (
    <div className="unfold finder">
      <div className="tabs" role="group" aria-label="Show">
        {FILTERS.map(({ id, name }) => (
          <button key={id} type="button" aria-pressed={id === filter} onClick={() => choose(id)}>{name} ({pickOut(everyone, id, mod, "").length})</button>
        ))}
      </div>
      <div className="field" data-row="Mod">
        <b>Mod</b>
        <select aria-label="Mod" value={mod} onChange={(event) => { setMod(event.target.value); setPage(1); }}>
          <option value={EVERY_MOD}>Every mod ({everyone.length})</option>
          {modsOf(everyone).map(({ mod: one, count }) => <option key={one} value={one}>{one} ({count})</option>)}
        </select>
      </div>
      <input
        type="search" aria-label="Find an NPC from your mods" placeholder="Name or mod" value={text}
        onChange={(event) => { setText(event.target.value); setPage(1); }} onKeyDown={(event) => { if (event.key === "Enter") event.preventDefault(); }}
      />
      {npcs.length === 0 && <p className="soft">Nobody in this list. Pick another list or mod above, or try a part of the name or of the mod.</p>}
      <ul>
        {shown.map((npc) => (
          <li key={npc.key}>
            {npc.person_id
              ? <button type="button" onClick={() => onOpen(npc.person_id!)}>{npc.name}<small>{lineOf(npc)} Has an override: opens it to change it.</small></button>
              : <button type="button" aria-pressed={npc.key === picked} onClick={() => onPick(npc)}>{npc.name}<small>{lineOf(npc)} {npc.override ? "Has an override: pick to change it." : "No override yet."}</small></button>}
          </li>
        ))}
      </ul>
      <Pager page={page} size={SHOWN} total={npcs.length} onPage={setPage} />
    </div>
  );
}

/** Race and where they come from; for a name others share, what tells this one apart. */
function lineOf(npc: ModNpc): string {
  const from = `${npc.race_label || "Race unknown"}. From ${npc.mod} (${npc.plugin}).`;
  return npc.shared_name ? `${from} Another NPC has this name too; this one is ${npc.edid || npc.key} in the mod's files.` : from;
}
