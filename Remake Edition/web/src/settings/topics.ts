import type { Setting } from "../api/types";
import { headOf } from "./rules";

const topics: Record<string, string> = {
  game: "Game and hotkeys", voice: "Voices", ai: "Model settings", told: "Prompt context", events: "Events and groups",
  actions: "Actions", language: "Language", microphone: "Microphone", prompts: "Prompts", vision: "Vision",
  memories: "Memory and knowledge", love: "Relationships", quests: "Quests", companions: "Followers",
  people: "Characters", logs: "Logs and troubleshooting", other: "System and startup",
};

/** Give unclassified settings a player-facing home without changing server identifiers. */
export function destination({ id, page, group }: Setting) {
  if (page !== "other") return page;
  if (/^mcm\.MLWQ_|^mlwq\./i.test(id)) return "quests";
  if (/^mcm\.MRB_|intimacy/.test(id)) return "love";
  if (/log_|DebugLog|stage_timing|^log$/.test(id)) return "logs";
  if (/^mcm\.MLWW_|Quiet|Chattiness|NeverForce|greeting|event/.test(id)) return "events";
  if (/^mcm\./.test(id)) return "game";
  if (/^hub\.(lore|knowledge|trim|bio_|command_forget)/.test(id)) return "memories";
  if (/^hub\.(command|console|action|short_actions|disabled_rules)/.test(id)) return "actions";
  if (/^bio_|character|npc_data|mod_facts/.test(id)) return "people";
  if (/llm|model|token/.test(id)) return "ai";
  if (/voice|audio/.test(id)) return "voice";
  if (/quest/i.test(group)) return "quests";
  return page;
}

export const topicOf = (one: Setting) => topics[destination(one)] ?? headOf(one);

export function sectionOf(one: Setting): string {
  const { id, page } = one;
  if (page === "prompts") {
    if (/fallout/.test(id)) return "Fallout";
    if (/game_master/.test(id)) return "Game master";
    if (/initiative/.test(id)) return "NPC initiative";
    if (/memory|summar|reflection|monologue/.test(id)) return "Memory and reflection";
    if (/event|shout/.test(id)) return "Events and shouts";
    if (/multi|radiant/.test(id)) return "Group conversations";
    if (/^skyrim/.test(id)) return "Dialogue";
    return "System instructions";
  }
  if (page === "language") {
    if (/^mlw|^maras|^relationships/.test(id)) return "Living World responses";
    if (/^mae|^osla/.test(id)) return "Expansion responses";
    return id.endsWith("_npc_response") ? "Custom responses" : "Conversation keywords";
  }
  if (page === "other") return topicOf(one);
  return headOf(one);
}
