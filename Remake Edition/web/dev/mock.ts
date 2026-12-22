import type { Fact, Lore, Memory, Own, OwnText, SettingValue, Switch } from "../src/api/types";
import * as data from "./data.ts";

/** Answers like the page server, from memory. Used by `npm run dev:mock` and by the tests. */

export type Asked = { method: string; path: string; query: URLSearchParams; body: Record<string, unknown> };
export type Answer = { status: number; body: unknown };
type Handler = (asked: Asked, ...parts: string[]) => unknown;

class Refused extends Error {
  readonly status: number;
  constructor(message: string, status: number) { super(message); this.status = status; }
}
const missing = (what: string) => new Refused(`There is no ${what} like that.`, 404);
/** An answer that is a sound file, not JSON. */
export class Sound {
  readonly bytes: Uint8Array;
  constructor(bytes: Uint8Array) { this.bytes = bytes; }
}

function matches(query: URLSearchParams, ...fields: (string | null)[]) {
  const haystack = fields.join(" ").toLowerCase();
  return (query.get("q") ?? "").toLowerCase().split(/\s+/).every(word => haystack.includes(word));
}

function paged<T>(items: T[], query: URLSearchParams) {
  const [page, size] = [Number(query.get("page") ?? 1), Number(query.get("size") ?? 20)];
  return { items: items.slice((page - 1) * size, page * size), total: items.length };
}
const pickKnown = (news?: { knows: boolean; text: string }) => news && { knows: news.knows, text: news.text };
function findIn<T extends { id: string }>(items: T[], id: string | undefined, what: string): T {
  const found = items.find((one) => one.id === id);
  if (!found) throw missing(what);
  return found;
}
const TOKENS_PER_MEMORY = 90;
/** What stays when the player's own version goes. */
const kept = ({ original, choices, met, levels_now }: Own): Own => ({ original, choices, met, levels_now });

export function createMock() {
  const state = data.makeState();
  const people = data.makePeople();
  const strangers = data.makeStrangers();
  const settings = data.makeSettings();
  const switches = data.makeSwitches();
  const lore = data.makeLore();
  let news = data.makeNews();
  let limits = data.makeLimits();
  let nextId = 100;
  const player = data.makePlayer();
  const describe = (description: string) => Object.assign(player, { description, active: player.presets.find(({ text }) => text === description)?.id ?? null });
  const versionsOf = (one: ReturnType<typeof saved>) => ({ items: one.versions, active: one.versions.find(({ fields }) => fields.bio === (one.own.bio ?? ""))?.id ?? null });
  const saved = (id: string | undefined) => { const one = [...people, ...strangers].find(({ summary }) => summary.id === id); if (!one) throw missing("person"); return one; };
  const putSetting = (id: string, value: SettingValue) => {
    const setting = Object.assign(findIn(settings, id, "setting"), { value });
    if (setting.type === "path") setting.found = value ? /xtts/i.test(String(value)) : null; // made up: only a folder named XTTS is there
    if (id === "tts_service") Object.assign(state.voice, { service: String(value), copies: /xtts/i.test(String(value)) ? "not needed" : "no" });
    return setting;
  };
  const modNpcs = data.makeModNpcs();
  const modOwn = new Map<string, { bio: string; voice: string }>(); // base_id -> the override saved for that one NPC
  let modSearched = false;
  /** As the server marks them: a name shared with another NPC (here or Mantella's) never opens a page of that name. */
  const mantellaNames = new Set([...people, ...strangers].map(({ summary }) => summary.name)); // the made-up save's own NPCs stand in for Mantella's list
  const modNpcsNow = () => {
    const known = [...people, ...strangers];
    const shared = (name: string) => modNpcs.filter((npc) => npc.name === name).length > 1 || mantellaNames.has(name);
    const items = modNpcs.map((npc) => {
      const own = modOwn.get(npc.base_id);
      const page = shared(npc.name) ? undefined : known.find(({ summary }) => summary.name === npc.name);
      return { ...npc, override: !!own, shared_name: shared(npc.name), person_id: own && page ? page.summary.id : null, ...(own && !page ? own : {}) };
    });
    return { running: false, searched: modSearched, done: 0, total: 0, plugin: "", error: "", seconds: modSearched ? 7.4 : null, plugins: modSearched ? 1249 : 0, unnamed_plugins: [], items: modSearched ? items : [] };
  };
  const routes: [method: string, path: RegExp, handler: Handler][] = [
    ["GET", /^state$/, () => state],
    ["GET", /^today$/, () => data.makeToday()],
    ["GET", /^people$/, ({ query }) => {
      const q = (query.get("q") ?? "").toLowerCase();
      const hits = people.map(({ summary, memories }) => ({ ...summary, hit: q ? (memories.find(({ text }) => text.toLowerCase().includes(q))?.text ?? null) : null }));
      const unmet = q ? strangers.filter(({ summary }) => summary.name.toLowerCase().includes(q)).map(({ summary }) => ({ ...summary, hit: null })) : [];
      return paged([...hits.filter((one) => one.hit || one.name.toLowerCase().includes(q)), ...unmet], query);
    }],
    ["GET", /^mod-npcs$/, () => modNpcsNow()],
    ["POST", /^mod-npcs\/search$/, () => { modSearched = true; return modNpcsNow(); }],
    ["POST", /^people$/, ({ body }) => {
      const name = String(body.name);
      const baseId = String(body.base_id ?? "");
      if (baseId) { // as the server: one NPC from the mods, told apart by its id; picked again, saved over
        modOwn.set(baseId, { bio: String(body.bio), voice: String(body.voice ?? "") });
        const page = people.find(({ summary }) => summary.name.toLowerCase() === name.toLowerCase());
        if (page) return page.summary;
      }
      if (!baseId && [...people, ...strangers].some(({ summary }) => summary.name.toLowerCase() === name.toLowerCase())) throw new Refused(`${name} is already there. Open their page and change them instead.`, 409);
      const id = `new${nextId++}`;
      const added = { ...structuredClone(people[0]!), facts: [], memories: [], own: { bio: String(body.bio), voice: String(body.voice ?? "") } };
      added.summary = { ...added.summary, id, name: String(body.name), who: null, memories: 0 };
      added.person = { ...added.person, id, name: String(body.name), who: null };
      people.unshift(added);
      return added.summary;
    }],
    ["GET", /^people\/([^/]+)$/, (_, id) => saved(id).person],
    ["GET", /^people\/([^/]+)\/facts$/, (_, id) => ({ items: saved(id).facts, used: 60, room: limits.facts })],
    ["PATCH", /^people\/([^/]+)\/facts\/([^/]+)$/, ({ body }, id, fact) => Object.assign(findIn<Fact>(saved(id).facts, fact, "fact"), body)],
    ["GET", /^people\/([^/]+)\/memories$/, ({ query }, id) => {
      const { memories } = saved(id);
      return { ...paged(memories.filter(m => matches(query, m.text, m.source)), query), used: Math.min(limits.close, memories.length * TOKENS_PER_MEMORY), room: limits.close };
    }],
    ["POST", /^people\/([^/]+)\/memories$/, ({ body }, id) => {
      const added: Memory = { id: `m${nextId++}`, day: 43, text: String(body.text), source: "Written by you", hidden: false };
      saved(id).memories.unshift(added);
      return added;
    }],
    ["PATCH", /^people\/([^/]+)\/memories\/([^/]+)$/, ({ body }, id, memory) => {
      const found = findIn<Memory>(saved(id).memories, memory, "memory");
      return Object.assign(found, body, body.text ? { id: `m${nextId++}` } : {}); // as the server does: a new text is a new memory
    }],
    ["GET", /^people\/([^/]+)\/own$/, (_, id) => saved(id).own],
    ["PUT", /^people\/([^/]+)\/own$/, ({ body }, id) => { const one = saved(id); const { levels, ...own } = body as OwnText; one.own = { ...kept(one.own), ...own, levels, levels_now: levels ?? one.own.levels_now }; return one.own; }],
    ["DELETE", /^people\/([^/]+)\/own$/, (_, id) => { const one = saved(id); one.own = kept(one.own); return one.own; }],
    ["GET", /^people\/([^/]+)\/prompt$/, (_, id) => ([{ title: "Game facts. These count most", text: saved(id).facts.filter((fact) => fact.known).map((fact) => fact.text).join(" ") }, { title: "Memories", text: saved(id).memories[0]?.text ?? "" }])],
    ["GET", /^people\/([^/]+)\/versions$/, (_, id) => versionsOf(saved(id))],
    ["POST", /^people\/([^/]+)\/versions$/, ({ body }, id) => {
      const [one, name] = [saved(id), String(body.name)];
      one.versions = [...one.versions.filter((old) => old.id !== name), { id: name, name, mine: true, fields: { bio: one.own.bio ?? "", likes: one.own.likes ?? "" } }];
      return versionsOf(one);
    }],
    ["DELETE", /^people\/([^/]+)\/versions\/([^/]+)$/, (_, id, version) => { const one = saved(id); one.versions = one.versions.filter((old) => old.id !== version); return versionsOf(one); }],
    ["POST", /^people\/([^/]+)\/fill$/, (_, id) => ({ fields: { bio: `${saved(id).person.name} grew up on a farm.`, role: "Scout", always_true: ["Can swim"], levels_like: "farmer", levels: saved(id).own.choices!.levels_of!.farmer }, assumed: "the age" })],
    ["GET", /^people\/([^/]+)\/news$/, ({ query }, id) => paged(saved(id).news, query)],
    ["DELETE", /^people\/([^/]+)\/memories$/, (_, id) => { saved(id).memories = []; return { folder: "living_world_memory_removed" }; }],
    ["PUT", /^news\/([^/]+)\/who\/([^/]+)$/, ({ body }, id, who) => Object.assign(findIn(saved(who).news, id, "news"), { knows: body.knows, text: body.knows ? "Was told" : "Forgot it" })],
    ["GET", /^memories\/all$/, () => ({ npcs: people.filter(({ memories }) => memories.length).length, memories: people.reduce((sum, { memories }) => sum + memories.length, 0) })],
    ["DELETE", /^memories\/all$/, () => { for (const one of people) one.memories = []; return { npcs: 0, memories: 0, folder: "living_world_memory_removed" }; }],
    ["GET", /^player$/, () => player],
    ["PUT", /^player$/, ({ body }) => describe(String(body.description))],
    ["POST", /^player\/presets$/, ({ body }) => {
      const [name, text] = [String(body.name), String(body.text)];
      if (player.presets.some((one) => one.name === name && !one.mine)) throw new Refused(`"${name}" is a built-in preset. Pick another name.`, 400);
      player.presets = [...player.presets.filter((one) => one.name !== name), { id: `${name} (mine)`, name, text, mine: true, default: false }];
      return describe(player.description);
    }],
    ["DELETE", /^player\/presets\/([^/]+)$/, (_, id) => { player.presets = player.presets.filter((one) => one.id !== id); return describe(player.description); }],
    ["POST", /^player\/write$/, () => ({ text: "A Breton ex-soldier of thirty who jokes when nervous. A scar runs down the left cheek." })],
    ["GET", /^companions$/, () => data.companions],
    ["GET", /^love$/, () => data.love],
    ["GET", /^deals$/, () => data.deals],
    ["GET", /^news$/, ({ query }) => paged(news.filter(n => matches(query, n.name, n.text)), query)],
    ["GET", /^news\/([^/]+)\/who$/, (_, id) => ({ items: data.knowers.map((one) => ({ ...one, ...pickKnown(people.find(({ summary }) => summary.id === one.person_id)?.news.find((news) => news.id === id)) })) })],
    ["POST", /^news\/([^/]+)\/retract$/, (_, id) => { news = news.filter((one) => one.id !== id); return {}; }],
    ["GET", /^lore$/, ({ query }) => paged(lore.filter(l => matches(query, l.text, l.who)), query)],
    ["POST", /^lore$/, ({ body }) => { const added = { id: `l${nextId++}`, ...body } as Lore; lore.push(added); return added; }],
    ["PATCH", /^lore\/([^/]+)$/, ({ body }, id) => Object.assign(findIn(lore, id, "fact"), body)],
    ["DELETE", /^lore\/([^/]+)$/, (_, id) => { lore.splice(lore.indexOf(findIn(lore, id, "fact")), 1); return {}; }],
    ["GET", /^moments$/, () => data.moments],
    ["GET", /^you$/, () => data.you],
    ["GET", /^switches$/, () => ({ items: switches })],
    ["PATCH", /^switches\/([^/]+)$/, ({ body }, id) => Object.assign(findIn<Switch>(switches, id, "switch"), { on: body.on })],
    ["GET", /^limits$/, () => limits],
    ["PUT", /^limits$/, ({ body }) => (limits = { ...limits, ...body })],
    ["GET", /^settings$/, () => ({ items: settings })],
    ["PUT", /^settings\/([^/]+)$/, ({ body }, id) => putSetting(id!, body.value as SettingValue)],
    ["PATCH", /^settings$/, ({ body }) => ({ items: Object.entries(body.values as Record<string, SettingValue>).map(([id, value]) => putSetting(id, value)) })],
    ["GET", /^models$/, ({ query }) => ({ items: ["claude-sonnet-5-5", "claude-haiku-5-5", "claude-opus-5-5", "claude-fable-5-2"].map((id) => ({ id, name: `${id} (${query.get("service")})` })) })],
    ["GET", /^voices$/, ({ query }) => paged(["FemaleEvenToned", "FemaleNord", "MaleGuard", "MaleNord"].filter((id) => id.toLowerCase().includes((query.get("q") ?? "").toLowerCase())).map((id) => ({ id, name: id, source: "From the game" })), query)],
    ["PUT", /^key$/, () => { state.ai.key = "saved"; return { key: "saved" }; }],
    ["POST", /^test\/ai$/, () => ({ ok: true, text: "\"I am sworn to carry your burdens.\"", seconds: 1.1 })],
    ["POST", /^test\/voice$/, () => ({ ok: true, text: "You should have heard Lydia.", seconds: 0.8 })],
  ];

  function answer(asked: Asked): Answer {
    for (const [method, path, handler] of routes) {
      const match = method === asked.method && path.exec(asked.path);
      if (!match) continue;
      try {
        return { status: 200, body: handler(asked, ...match.slice(1).map(decodeURIComponent)) };
      } catch (error) {
        if (error instanceof Refused) return { status: error.status, body: { error: error.message } };
        throw error;
      }
    }
    return { status: 404, body: { error: "There is nothing here." } };
  }
  return { answer, state, people, settings, switches, player };
}
