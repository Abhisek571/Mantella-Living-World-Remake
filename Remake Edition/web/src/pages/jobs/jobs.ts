import type { Setting } from "../../api/types";
import type { Values } from "../../settings/useSettingSaver";

/** The tasks Mantella sends to an LLM, and the settings that choose the model of each. */
export type Job = {
  name: string;
  about: string;
  /** When Mantella sends this request. */
  when: string;
  service: string;
  model: string;
  /** A setting that must have `whenOwn` before the job's own service and model count. */
  gate?: { id: string; whenOwn: boolean; otherwise: string };
  /** The job has another way of its own while this setting is on. */
  special?: { id: string; name: string };
};

export const MAIN = { service: "llm_api", model: "model" };
const LIKE_SUMMARIES = "Same as Conversation summary";

export const JOBS: Job[] = [
  { name: "Dialogue (group)", about: "NPC lines in a group conversation", when: "for every line in a group", service: "multi_npc_llm_api", model: "multi_npc_model" },
  {
    name: "Speaker selection", about: "Picks which NPC answers next in a group", when: "each turn of a group", service: "game_master_llm_api", model: "game_master_model",
    special: { id: "game_master_use_decision_model", name: "A small decision model" },
  },
  {
    name: "Action selection", about: "Function calling: follow, trade, attack and Living World's actions", when: "with every line, when actions are on",
    service: "advanced_actions_llm_api", model: "advanced_actions_model",
    gate: { id: "advanced_actions_own_model", whenOwn: true, otherwise: "Same as the dialogue model" },
  },
  { name: "Conversation summary", about: "Writes what the NPC remembers of the talk", when: "once, when a talk ends", service: "summary_llm_api", model: "summary_model" },
  {
    name: "Inner monologue", about: "What the NPC privately thinks of you", when: "once, after a talk", service: "thoughts_llm_api", model: "thoughts_model",
    gate: { id: "thoughts_use_summary_model", whenOwn: false, otherwise: LIKE_SUMMARIES },
  },
  {
    name: "Reflection", about: "Looks back over many talks with you", when: "now and then", service: "reflection_llm_api", model: "reflection_model",
    gate: { id: "reflection_use_summary_model", whenOwn: false, otherwise: LIKE_SUMMARIES },
  },
  { name: "NPC events", about: "What NPCs say and do near you without you", when: "in the background", service: "npc_event_llm_api", model: "npc_event_model" },
  { name: "Bio generation", about: "Writes a bio for an NPC that has none (Mantella's Bio Editor)", when: "when a bio is written", service: "bio_llm_api", model: "bio_llm_model" },
  {
    name: "Vision", about: "Reads a screenshot sent with a line", when: "when a screenshot is sent", service: "vision_llm_api", model: "vision_model",
    gate: { id: "custom_vision_model", whenOwn: true, otherwise: "Same as the dialogue model" },
  },
  {
    name: "Fallback", about: "Answers when the main model fails", when: "only after an error", service: "fallback_llm_api", model: "fallback_model",
    gate: { id: "fallback_llm_enabled", whenOwn: true, otherwise: "Off. The talk stops on an error" },
  },
];

export type ById = Map<string, Setting>;
export const byId = (settings: Setting[]): ById => new Map(settings.map((setting) => [setting.id, setting]));

const textOf = (all: ById, id: string): string => String(all.get(id)?.value ?? "");
export const mainModel = (all: ById): { service: string; model: string } => ({ service: textOf(all, MAIN.service), model: textOf(all, MAIN.model) });

const isOwn = (job: Job, all: ById): boolean => !job.gate || all.get(job.gate.id)?.value === job.gate.whenOwn;

/** Whether the job has its service and model in this version of Mantella. */
export const exists = (job: Job, all: ById): boolean => all.has(job.service) && all.has(job.model);

export const isSpecial = (job: Job, all: ById): boolean => job.special !== undefined && all.get(job.special.id)?.value === true;

/** "main" = the same model as the main one. "follows" = it has none of its own and takes another job's. */
export function choiceOf(job: Job, all: ById): "main" | "follows" | "special" | "own" {
  if (isSpecial(job, all)) return "special";
  if (!isOwn(job, all)) return "follows";
  const main = mainModel(all);
  return textOf(all, job.service) === main.service && textOf(all, job.model) === main.model ? "main" : "own";
}

/** The settings to write so that this job uses this model. */
export function valuesFor(job: Job, all: ById, service: string, model: string): Values {
  const values: Values = { [job.service]: service, [job.model]: model };
  if (job.gate && all.has(job.gate.id)) values[job.gate.id] = job.gate.whenOwn;
  if (job.special && all.has(job.special.id)) values[job.special.id] = false;
  return values;
}

/** The main model changes, and every job that used it goes along. Jobs with another model keep it. */
export function valuesForMain(all: ById, service: string, model: string): Values {
  const values: Values = { [MAIN.service]: service, [MAIN.model]: model };
  for (const job of JOBS) {
    if (exists(job, all) && choiceOf(job, all) === "main") Object.assign(values, { [job.service]: service, [job.model]: model });
  }
  return values;
}

/** What these settings are now, for Undo. */
export function valuesNow(all: ById, next: Values): Values {
  const now: Values = {};
  for (const id of Object.keys(next)) {
    const setting = all.get(id);
    if (setting) now[id] = setting.value;
  }
  return now;
}
