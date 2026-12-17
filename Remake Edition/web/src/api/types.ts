/** Everything the page server sends and takes. `type`, not `interface`: Refine's generics need the open shape. */

/** soon = wants attention, but nothing is wrong yet. */
export type Tone = "good" | "bad" | "soon" | null;

export type Line = { id: string; name: string; text: string; tone?: Tone; person_id?: string | null };

export type PartState = "on" | "off" | "missing";
export type Part = { id: string; name: string; uses: string | null; about?: string | null; state: PartState };
export type World = { id: string; name: string };
/** Extras the server may offer. The page hides the button of one it does not name. */
export type Extra = "voices" | "memory_search";

export type State = {
  version: string;
  worlds: World[];
  world: string | null;
  /** The save of the last talk, whichever one was asked for. */
  newest: string | null;
  game: { connected: boolean; player: string | null; day: number | null; hour: number | null; place: string | null };
  ai: { service: string; model: string; key: KeyState };
  voice: { service: string; copies?: "yes" | "no" | "not needed" };
  mic: { on: boolean | null };
  parts: Part[];
  can?: Extra[];
};
export type KeyState = "saved" | "missing" | "not needed";

export type TodayItem = {
  id: string;
  who: string;
  person_id: string | null;
  text: string;
  kind: "debt" | "wedding" | "promise" | "wish" | "news" | "companion";
  urgent: boolean;
  /** It should have been done by now. */
  late?: boolean;
  page?: string | null;
};
export type Today = { items: TodayItem[] };

export type PersonSummary = {
  id: string;
  name: string;
  who: string | null;
  last_day: number | null;
  memories: number;
  close: boolean;
  companion: boolean;
  hit?: string | null;
};
export type Person = {
  id: string;
  name: string;
  who: string | null;
  stand: string | null;
  feels: string | null;
  knows: string | null;
  good_at: string | null;
  bad_at: string | null;
  thought: string | null;
  /** Added by the player, not met in the game. */
  custom?: boolean;
};
export type Fact = { id: string; text: string; source: string; known: boolean; can_change?: boolean };
export type Facts = { items: Fact[]; used: number; room: number };
export type Memory = { id: string; day: number | null; text: string; source: string | null; hidden: boolean };
export type PromptPart = { title: string; text: string };

/** The player's own version of a person. Empty means: keep what the game has. */
export type OwnText = {
  bio: string;
  values: string;
  always_true: string[];
  voice: string;
  race: string;
  sex: string;
  age: string;
  role: string;
  religion: string;
  war_side: string;
  likes: string;
  dislikes: string;
  levels_like: string;
  /** null: they follow from who the NPC is. */
  levels: Levels | null;
  /** Kept in this save: their situation as they see it, and what others hear about them. */
  now: string;
  told_others: string;
  talks_may_change: boolean;
};
/** How much they know, 1 to 5. */
export type Levels = Record<"village" | "hold" | "skyrim" | "tamriel" | "politics" | "magic" | "daedra" | "ancient" | "underworld" | "wilds", number>;
export type Own = Partial<OwnText> & {
  original?: { bio: string | null; voice: string | null };
  choices?: { age?: string[]; levels_like?: string[]; levels_of?: Record<string, Levels> };
  levels_now?: Levels;
  /** They have talked, so this save has a place for them. */
  met?: boolean;
};
export type Version = { id: string; name: string; mine: boolean; fields: Partial<OwnText> };
/** active: the one in use, null for a bio that was not kept under a name. */
export type Versions = { items: Version[]; active: string | null };
export type Filled = { fields: Partial<OwnText>; assumed: string | null };
export type NewPerson = { name: string; race?: string; bio: string; voice?: string };

/** needs: hunger, tiredness, cold or wounds the game reports. orders: what the player told them. Older servers send neither. */
export type Companion = { id: string; name: string; state: string; fights: string | null; note: string | null; bad: boolean; needs?: string[]; orders?: string | null };
export type Companions = { items: Companion[]; plan: { name: string; part: string }[]; plan_ends: string | null; plan_text?: string | null };

export type Love = { partners: Line[]; outings: Line[]; family?: Line[]; standing: Line[] };

export type Debt = { id: string; text: string; state: string; late: boolean; yours: boolean; person_id?: string | null };
export type Deals = { debts: Debt[]; kept: Line[]; jobs: Line[]; bounties: { hold: string; gold: number }[] };

export type News = { id: string; name: string; text: string; tone?: Tone; day?: number | null; can_retract?: boolean };
export type Knower = { id: string; name: string; knows: boolean; text: string; person_id?: string | null };
export type Lore = { id: string; text: string; who: string };

export type Moment = { id: string; name: string; text: string; day?: number | null; person_id?: string | null };
export type Pledge = { id: string; name: string; text: string; kept: boolean | null; late?: boolean; person_id?: string | null };
export type Moments = { moments: Moment[]; promises: Pledge[]; wishes: Line[] };

/** One piece of news from an NPC's side. */
export type Heard = { id: string; name: string; knows: boolean; text: string };
export type AllMemories = { npcs: number; memories: number };

export type PlayerPreset = { id: string; name: string; text: string; mine: boolean; default: boolean };
export type Player = { description: string; active: string | null; presets: PlayerPreset[] };
export type You = { name: string | null; items: Line[]; places: Line[] };

export type Switch = { id: string; page: string; name: string; help: string; on: boolean };
export type Limits = { close: number; others: number; facts: number; most: number };

export type SettingValue = string | number | boolean | string[];
export type SettingType = "bool" | "int" | "float" | "text" | "long" | "choice" | "many" | "path";
export type Setting = {
  id: string;
  name: string;
  help: string;
  page: string;
  group: string;
  /** A smaller heading under the group. */
  part?: string | null;
  type: SettingType;
  value: SettingValue;
  default: SettingValue;
  options?: string[] | null;
  /** Other words for some options. */
  option_names?: Record<string, string> | null;
  option_help?: Record<string, string> | null;
  min?: number | null;
  max?: number | null;
  shown: boolean;
  /** Mantella keeps it off its own page. */
  hidden?: boolean;
  free?: boolean;
  /** A folder setting: whether the folder is on this PC. null: not a folder, or empty. */
  found?: boolean | null;
};

export type Model = { id: string; name: string };
export type Voice = { id: string; name: string; source?: string | null };
export type TestResult = { ok: boolean; text: string; seconds: number | null };
export type Listing<T> = { items: T[]; total?: number };

/** An NPC of the player's mods who speaks with this voice; person_id once they are on the NPC page. */
/** override: the player wrote a bio of their own for them, which counts in every playthrough. */
export type ModNpc = { name: string; person_id: string | null; override?: boolean };
/** A recorded voice one of the player's mods brings. `own`: used by three NPCs at most (a follower's own voice). */
/** pick_as: the name to pick for an NPC once XTTS has it. file: where it went. taken: XTTS has its own voice of that name. */
export type ModVoice = {
  id: string; npcs: ModNpc[]; mod: string; lines: number; own: boolean; installed: boolean;
  pick_as?: string; file?: string | null; taken?: boolean;
};
/** install: XTTS reads a clip under the voice's name. copies: the service copies voices from the game by itself. none: fixed voices. */
export type ModVoiceUse = "install" | "copies" | "none";
export type ModVoices = {
  running: boolean; progress: string | null; error: string | null; searched: boolean; unread: number;
  service: string; use: ModVoiceUse; items: ModVoice[];
};
export type ModClip = { id: string; ready: boolean; seconds: number; text: string };
