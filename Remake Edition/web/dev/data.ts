import type { Companions, Deals, Fact, Heard, Levels, Limits, Lore, Love, Memory, ModVoice, Moments, News, Own, Person, PersonSummary, Player, Setting, State, Switch, Today, Version, You } from "../src/api/types";

/** A made-up save, for working on the page without Mantella and for the tests. Never part of the build. */

const part = (id: string, name: string, uses: string | null, state: State["parts"][number]["state"] = "on") => ({ id, name, uses, state });

export const makeState = (): State => ({
  version: "2.0.0",
  worlds: [{ id: "dova", name: "Dova" }],
  world: "dova",
  newest: "dova",
  game: { connected: true, player: "Dova", day: 43, hour: 19, place: "Whiterun" },
  ai: { service: "Claude (Anthropic)", model: "claude-sonnet-5-5", key: "saved" },
  voice: { service: "Pocket TTS (free)", copies: "no" },
  mic: { on: false },
  can: ["voices", "memory_search"],
  parts: [
    // as the server words it: "uses" names what a module needs, whether it is there or not; "state" says which
    part("world", "World", "Needs Address Library for SKSE Plugins"), part("knowledge", "Knowledge", null), part("relationships", "Relationships", null),
    part("followers", "Followers", "Needs Nether's Follower Framework"), part("touch", "Touch", "Needs Awwww - Interactive Touch or I'm Glad You're Here"), part("missives", "Missives", "Needs Missives", "missing"),
  ],
});

export const makeToday = (): Today => ({
  items: [
    { id: "1", who: "Belethor", person_id: "belethor", text: "Wants his 250 gold back in 3 days", kind: "debt", urgent: false, page: "deals" },
    { id: "2", who: "Camilla Valerius", person_id: "camilla", text: "The wedding is in 4 days. She asked you to walk by the river tonight", kind: "wedding", urgent: false, page: "love" },
    { id: "3", who: "Faendal", person_id: "faendal", text: "Has not slept for two nights", kind: "companion", urgent: true, page: "companions" },
    { id: "4", who: "Whiterun", person_id: null, text: "Talks about what you did at Valtheim Towers", kind: "news", urgent: false, page: "skyrim" },
    { id: "5", who: "Lydia", person_id: "lydia", text: "Would like to see the sea at Solitude one day", kind: "wish", urgent: false, page: "memories" },
  ],
});

type Save = { summary: PersonSummary; person: Person; facts: Fact[]; memories: Memory[]; own: Own; versions: Version[]; news: Heard[] };

const levels = (village: number, hold: number, skyrim: number, tamriel: number, politics: number, magic: number, daedra: number, ancient: number, underworld: number, wilds: number): Levels =>
  ({ village, hold, skyrim, tamriel, politics, magic, daedra, ancient, underworld, wilds });
const LEVELS_OF: Record<string, Levels> = {
  default: levels(4, 2, 2, 1, 2, 1, 1, 1, 1, 2), farmer: levels(5, 2, 1, 1, 1, 1, 1, 1, 1, 4), mage: levels(3, 3, 3, 3, 2, 5, 4, 4, 1, 1), thief: levels(4, 4, 3, 1, 2, 1, 2, 1, 5, 1),
};
const makeHeard = (): Heard[] => [
  { id: "n1", name: "You cleared Valtheim Towers", knows: true, text: "Saw it themselves" },
  { id: "n2", name: "Nazeem was robbed", knows: false, text: "Has not heard of it" },
];

const memory = (id: string, day: number, text: string): Memory => ({ id, day, text, source: "Written after a talk", hidden: false });

function person(id: string, name: string, who: string, parts: Partial<Person>, facts: [string, string][], memories: string[]): Save {
  return {
    summary: { id, name, who, last_day: 42, memories: memories.length, close: id === "lydia", companion: id === "lydia" },
    person: { id, name, who, stand: null, feels: null, knows: null, good_at: null, bad_at: null, thought: null, ...parts },
    facts: facts.map(([text, source], at) => ({ id: `f${at}`, text, source, known: true })),
    memories: memories.map((text, at) => memory(`m${at}`, 42 - at, text)),
    own: {
      original: { bio: `A short bio of ${name}, from the game.`, voice: "Her own voice type" }, met: memories.length > 0, levels_now: LEVELS_OF.default,
      choices: { age: ["child", "adult", "elder"], levels_like: Object.keys(LEVELS_OF), levels_of: LEVELS_OF },
    },
    versions: [{ id: "Default", name: "Original", mine: false, fields: { bio: "" } }], news: makeHeard(),
  };
}

const LYDIA = [
  "Dova and I fought a frost troll on the steps to High Hrothgar.", "We camped under the cliffs near Riverwood.", "Dova gave me a silver ring to keep safe.", "We cleared Valtheim Towers. I took an arrow.",
  "I kept watch while Dova slept outside Rorikstead.", "Dova paid a beggar in Whiterun twice.", "We argued about leaving the prisoners.",
];
const MORE_PEOPLE = 15;

export const makePeople = (): Save[] => [
  person("lydia", "Lydia", "Housecarl, Whiterun", {
    stand: "Trusts you. Travels with you for 12 days", feels: "Calm, and a little proud of you", knows: "Whiterun well, the Companions a little",
    good_at: "Blades", bad_at: "Lying", thought: "Dova takes the first watch so I can sleep. I will not say that I noticed.",
  }, [["You travel with Dova, for 12 days now.", "Companions, read for this answer"], ["You keep a silver ring for Dova.", "Deals, 2 days ago"]], LYDIA),
  person("camilla", "Camilla Valerius", "Merchant, Riverwood", { stand: "Loves you" }, [["You are engaged to Dova.", "Love and family, read for this answer"]], ["Dova brought back the golden claw."]),
  ...[["Hulda", "Innkeeper, Whiterun"], ["Farengar Secret-Fire", "Court wizard, Whiterun"], ["Faendal", "Hunter, Riverwood"], ["Alvor", "Blacksmith, Riverwood"],
    ["Balgruuf the Greater", "Jarl of Whiterun"], ["Danica Pure-Spring", "Priest of Kynareth, Whiterun"], ["Mikael", "Bard, Whiterun"], ["Brynjolf", "Thief, Riften"],
    ["Severio Pelagia", "Farmer, Whiterun"], ["Kharjo", "Khajiit"]].map(([name, who]) => person(name!.split(" ")[0]!.toLowerCase(), name!, who!, {}, [], [`Dova talked with me. I am ${name}.`])),
  person("belethor", "Belethor", "Merchant, Whiterun", { stand: "A good customer, nothing more" }, [["Dova owes you 250 gold, due in 3 days.", "Deals, read for this answer"]], ["Dova borrowed 250 gold for a horse."]),
  ...Array.from({ length: MORE_PEOPLE }, (_, at) => person(`guard${at}`, `Whiterun Guard ${at + 1}`, "Guard", {}, [], [])),
];

/** In Mantella's character list but never talked to in this playthrough: only the search finds them, as on the server. */
export const makeStrangers = (): Save[] => [
  person("serana", "Serana", "Vampire, Dimhollow Crypt", {}, [], []),
  person("ysolda", "Ysolda", "Merchant, Whiterun", {}, [], []),
];

const line = (id: string, name: string, text: string, tone: "good" | "bad" | null = null, person_id: string | null = null) => ({ id, name, text, tone, person_id });

export const companions: Companions = {
  items: [
    { id: "lydia", name: "Lydia", state: "With you", fights: "Fights with the bow", note: "Has travelled with you for 30 days", bad: false, needs: [], orders: "Use your bow and stay behind me" },
    { id: "faendal", name: "Faendal", state: "With you", fights: null, note: "Has not slept for two nights", bad: true, needs: ["Has not slept for two nights", "Is hungry"], orders: null },
    { id: "", name: "Uthgerd the Unbroken", state: "Waiting for you", fights: null, note: "You told her to wait at the Bannered Mare 3 days ago", bad: false, needs: [], orders: "Wait here" },
  ],
  plan: [{ name: "Lydia", part: "Stays close to you" }, { name: "Faendal", part: "Shoots from behind" }],
  plan_ends: "It ends after the next big fight, or after 12 hours.",
};
export const love: Love = {
  partners: [line("1", "Camilla Valerius", "Engaged. Wedding in 4 days, in Riften", "good", "camilla")],
  outings: [line("1", "Tonight", "A walk by the river with Camilla Valerius")],
  standing: [line("1", "Lydia", "Trusts you", "good", "lydia"), line("2", "Lucan Valerius", "Not sure about his new brother", "bad")],
};
export const deals: Deals = {
  debts: [{ id: "1", text: "You owe Belethor 250 gold", state: "Due in 3 days", late: false, yours: true }, { id: "2", text: "Ysolda owes you 100 gold", state: "2 days late", late: true, yours: false }],
  kept: [line("1", "Lydia", "A silver ring", null, "lydia")],
  jobs: [line("1", "Alvor", "Wants 10 iron ore. Pays 150 gold")],
  bounties: [{ hold: "Whiterun", gold: 80 }],
};
export const makeNews = (): News[] => [
  { id: "n1", name: "Valtheim Towers cleared", text: "All of Whiterun knows. Riverwood hears it tomorrow", can_retract: true },
  { id: "n2", name: "Nazeem was robbed", text: "Nobody knows it was you", tone: "good" },
];
export const knowers = [{ id: "1", name: "Belethor", person_id: "belethor", knows: true, text: "Yes. He heard it in the market." }, { id: "2", name: "Camilla Valerius", person_id: "camilla", knows: false, text: "Not yet." }];
export const makeLore = (): Lore[] => [{ id: "l1", text: "The mill's saw broke", who: "People in Riverwood" }];
export const moments: Moments = {
  moments: [{ id: "1", name: "Frost troll", text: "With Lydia, on the steps to High Hrothgar", day: 12, person_id: "lydia" }],
  promises: [{ id: "1", name: "You to Ysolda", text: "A mammoth tusk", kept: null }, { id: "2", name: "Lydia to you", text: "To wake you before dawn", kept: true }],
  wishes: [line("1", "Faendal", "To hunt in the Rift")],
};
const preset = (name: string, text: string, standard = false) => ({ id: name, name, text, mine: false, default: standard });
export const makePlayer = (): Player => ({
  description: "A sellsword in battered armour with a worn blade. Speaks little, watches the door and expects to be paid.", active: "Sellsword",
  presets: [
    preset("Traveller", "A traveller in worn clothes, dusty from the road. Friendly and curious.", true),
    preset("Sellsword", "A sellsword in battered armour with a worn blade. Speaks little, watches the door and expects to be paid."),
    preset("Quiet stranger", "A quiet stranger in a hooded cloak. Says little about themselves."),
    preset("Scholar", "A scholar with ink on the fingers. Asks many questions."),
  ],
});
export const you: You = {
  name: "Dova",
  items: [line("1", "Dova", "Nord, Thane of Whiterun, wears a hood"), line("2", "Hungry", "Your companions know. Strangers see it too"), line("3", "Wounds", "None", "good")],
  places: [line("1", "Whiterun", "Thane. People greet you by name", "good"), line("2", "Everywhere else", "A stranger")],
};
export const makeSwitches = (): Switch[] => [
  { id: "group.reminders", page: "events", name: "Less chatter", help: "Remarks and reminders stop until you turn this off.", on: false },
  { id: "group.walkups", page: "events", name: "NPCs start talking to you", help: "They walk up.", on: true },
  { id: "hub.stranger_names", page: "you", name: "Strangers do not know your name", help: "Until you say it.", on: true },
  { id: "group.money", page: "deals", name: "Money and bounties", help: "Letters.", on: true },
  { id: "group.scenes", page: "love", name: "Scene interruptions", help: "A no.", on: true },
  { id: "followers.orders", page: "companions", name: "Remember orders", help: "Orders stay.", on: true },
  { id: "world.debts_real", page: "deals", name: "Ask me before gold changes hands", help: "A box shows the price first.", on: true },
  { id: "hub.basic_bios", page: "people", name: "People remember your talks", help: "Each from their own point of view.", on: true },
];
export const makeLimits = (): Limits => ({ close: 1500, others: 400, facts: 200, most: 2000 });

const SERVICES = ["Claude (Anthropic)"]; // the server offers only Claude
const base = { group: "General", options: null, min: null, max: null, shown: true };
const setting = (id: string, name: string, page: string, type: Setting["type"], value: Setting["value"], more: Partial<Setting> = {}): Setting =>
  ({ ...base, id, name, page, type, value, default: value, help: `What ${name} does.`, ...more });
const MODEL = "claude-sonnet-5-5";
const choice = (id: string, name: string, page: string, value: string, options: string[], more: Partial<Setting> = {}) => setting(id, name, page, "choice", value, { options, ...more });

export const makeSettings = (): Setting[] => [
  choice("llm_api", "Single NPC LLM Service", "ai", "Claude (Anthropic)", SERVICES, { free: true }),
  choice("model", "Single NPC Model", "ai", MODEL, [], { free: true }),
  setting("max_response_sentences_single", "Max Sentences per Response", "ai", "int", 4, { min: 1, max: 999 }),
  choice("multi_npc_llm_api", "Multi-NPC Service", "ai", "Claude (Anthropic)", SERVICES, { group: "Groups" }),
  choice("multi_npc_model", "Multi-NPC Model", "ai", MODEL, [], { group: "Groups", free: true }),
  choice("game_master_llm_api", "Game Master Service", "ai", "Claude (Anthropic)", SERVICES, { group: "Groups" }),
  choice("game_master_model", "Game Master Model", "ai", "claude-haiku-5-5", [], { group: "Groups", free: true }),
  choice("summary_llm_api", "Summary Service", "ai", "Claude (Anthropic)", SERVICES, { group: "Summaries" }),
  choice("summary_model", "Summary Model", "ai", "claude-haiku-5-5", [], { group: "Summaries", free: true }),
  choice("tts_service", "TTS Service", "voice", "Pocket TTS (free)", ["Pocket TTS (free)", "XTTS (free)", "Piper (free)"]),
  setting("xtts_url", "XTTS URL", "voice", "text", "http://127.0.0.1:8020"), // Mantella Remake shows it whatever the service
  setting("xtts_server_folder", "XTTS Folder", "voice", "path", ""),
  setting("ptt_enabled", "Enable PTT", "microphone", "bool", false, { help: "Push to talk." }),
  setting("ptt_hotkey", "PTT Hotkey", "microphone", "text", "V"),
  choice("stt_service", "Speech-to-Text Service", "microphone", "Moonshine (free)", ["Moonshine (free)", "Whisper (free)"]),
  setting("auto_launch_ui", "Auto Launch UI", "game", "bool", true),
  setting("inner_monologue_enabled", "Save Private Thoughts", "told", "bool", true),
  setting("personal_reflection_enabled", "Save Personal Reflection", "told", "bool", true),
  setting("actions_one_on_one", "One-on-one actions", "actions", "many", ["Follow", "Wait"], { options: ["Attack", "Follow", "Trade", "Wait"] }),
  setting("prompt", "Skyrim Prompt", "prompts", "long", "You are {name}.\nStay in character."),
  choice("language", "Language", "language", "en", ["en", "de", "fr"], { group: "Language" }),
  setting("end_conversation_keyword", "End Conversation Keyword(s)", "language", "text", "goodbye, bye", { group: "Language" }),
  setting("vision_enabled", "Vision", "vision", "bool", false), setting("port", "Port", "other", "int", 4999, { min: 0, max: 65535 }),
  setting("npc_initiative_threshold", "NPC Initiative Threshold", "events", "float", 0.6, { min: 0, max: 1 }),
];

/** Voices found in made-up mods: followers with and without an override and a voice set up, one NPC already on the page, shared voices. */
export const makeModVoices = (): ModVoice[] => [
  { id: "InigoVoice", npcs: [{ name: "Inigo", person_id: null }], mod: "Inigo", lines: 1840, own: true, installed: false },
  { id: "MM_AsheVoice", npcs: [{ name: "Ashe", person_id: null }], mod: "Ashe - Crystal Heart", lines: 3393, own: true, installed: false },
  { id: "LydiaModVoice", npcs: [{ name: "Lydia", person_id: "lydia" }], mod: "Lydia Revoiced", lines: 210, own: true, installed: false, taken: true }, // XTTS has its own
  { id: "GuardPackVoice", npcs: ["Guard 1", "Guard 2", "Guard 3", "Guard 4"].map((name) => ({ name, person_id: null })), mod: "Guard Voices", lines: 300, own: false, installed: false },
  { id: "SofiaVoice", npcs: [{ name: "Sofia", person_id: null, override: true }], mod: "Sofia - The Funny Female Follower", lines: 2700, own: true, installed: true },
  { id: "AuriVoice", npcs: [{ name: "Auri", person_id: null, override: true }], mod: "Auri - Snow Elf Follower", lines: 1500, own: true, installed: false },
  { id: "KaidanVoice", npcs: [{ name: "Kaidan", person_id: null }], mod: "Kaidan", lines: 1100, own: true, installed: false },
  { id: "ViljaVoice", npcs: [{ name: "Vilja", person_id: null }], mod: "Vilja in Skyrim", lines: 5200, own: true, installed: true },
  { id: "FemaleYoungEager", npcs: ["Hroki", "Ysolde the Bard", "Brina Merilis", "Amelie"].map((name) => ({ name, person_id: null })), mod: "Interesting NPCs", lines: 900, own: false, installed: false },
  { id: "MaleNordCommander", npcs: [{ name: "Captain Valmir", person_id: null, override: true }, ...["Hadring", "Thorek", "Oskar"].map((name) => ({ name, person_id: null }))], mod: "Immersive Wenches", lines: 420, own: false, installed: false },
];

const TONE_RATE = 8000;
const TONE_SECONDS = 1;
const TONE_HERTZ = 220;
/** A one-second hum as a 16 bit mono WAV, standing in for a clip of a voice. */
export function toneWav(): Uint8Array {
  const count = TONE_RATE * TONE_SECONDS;
  const view = new DataView(new ArrayBuffer(44 + count * 2));
  const text = (at: number, word: string) => [...word].forEach((letter, i) => view.setUint8(at + i, letter.charCodeAt(0)));
  text(0, "RIFF"); view.setUint32(4, 36 + count * 2, true); text(8, "WAVE"); text(12, "fmt ");
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true); view.setUint32(24, TONE_RATE, true);
  view.setUint32(28, TONE_RATE * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true); text(36, "data"); view.setUint32(40, count * 2, true);
  for (let i = 0; i < count; i++) view.setInt16(44 + i * 2, Math.round(Math.sin((2 * Math.PI * TONE_HERTZ * i) / TONE_RATE) * 8000), true);
  return new Uint8Array(view.buffer);
}
