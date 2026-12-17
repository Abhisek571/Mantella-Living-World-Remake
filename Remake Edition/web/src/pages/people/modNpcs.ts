import type { ModNpc, ModVoice } from "../../api/types";

/** One NPC of the player's mods, with the voice their mod gives them. */
export type ModNpcRow = ModNpc & { voice: ModVoice };

/** The lists a player needs before a new playthrough. Each test says whether an NPC belongs in it. */
export const FILTERS = [
  { id: "all", name: "Everyone", test: () => true },
  { id: "no-override", name: "No override yet", test: (npc: ModNpcRow) => !npc.override },
  { id: "to-extract", name: "Own voice to extract", test: ({ voice }: ModNpcRow) => voice.own && !voice.installed },
  { id: "set-up", name: "Voice set up", test: ({ voice }: ModNpcRow) => voice.installed },
  { id: "generic", name: "Uses a generic voice", test: ({ voice }: ModNpcRow) => !voice.own },
] as const;
export type FilterId = (typeof FILTERS)[number]["id"];

/** Every NPC of every voice found, by name. */
export const npcsOf = (voices: ModVoice[]): ModNpcRow[] =>
  voices.flatMap((voice) => voice.npcs.map((npc) => ({ ...npc, voice }))).sort((a, b) => a.name.localeCompare(b.name));

/** The NPCs in one list whose name or mod holds the typed text. */
export function pickOut(npcs: ModNpcRow[], filter: FilterId, text: string): ModNpcRow[] {
  const wanted = text.trim().toLowerCase();
  const { test } = FILTERS.find(({ id }) => id === filter) ?? FILTERS[0];
  return npcs.filter((npc) => test(npc) && (!wanted || `${npc.name} ${npc.voice.mod}`.toLowerCase().includes(wanted)));
}

/** How one NPC stands, in the player's words: override and voice. */
export function standingOf({ override, voice }: ModNpcRow): string {
  const bio = override ? "Has an override" : "No override yet";
  const sound = voice.installed ? "voice set up" : voice.own ? "own voice in the mod, not set up yet" : "generic voice shared with other NPCs";
  return `${bio}, ${sound}`;
}
