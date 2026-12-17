import { describe, expect, it } from "vitest";
import type { Setting, SettingValue } from "../src/api/types";
import { byId, choiceOf, JOBS, valuesFor, valuesForMain, valuesNow } from "../src/pages/jobs/jobs";

const settingsOf = (values: Record<string, SettingValue>) =>
  byId(Object.entries(values).map(([id, value]): Setting => ({ id, value, default: value, name: id, help: "", page: "ai", group: "", type: "text", shown: true })));
const job = (name: string) => JOBS.find((one) => one.name === name)!;

const all = settingsOf({
  llm_api: "OpenRouter", model: "cheap",
  multi_npc_llm_api: "OpenRouter", multi_npc_model: "cheap",
  summary_llm_api: "OpenAI", summary_model: "other",
  thoughts_llm_api: "OpenRouter", thoughts_model: "cheap", thoughts_use_summary_model: true,
  game_master_llm_api: "OpenRouter", game_master_model: "cheap", game_master_use_decision_model: true,
});

describe("one model for everything", () => {
  it("knows which jobs use the main model", () => {
    expect(choiceOf(job("Dialogue (group)"), all)).toBe("main");
    expect(choiceOf(job("Conversation summary"), all)).toBe("own");
    expect(choiceOf(job("Inner monologue"), all)).toBe("follows");
    expect(choiceOf(job("Speaker selection"), all)).toBe("special");
  });

  it("takes only the jobs along that used the main model", () => {
    expect(valuesForMain(all, "NanoGPT", "new")).toEqual({ llm_api: "NanoGPT", model: "new", multi_npc_llm_api: "NanoGPT", multi_npc_model: "new" });
  });

  it("switches on a job's own model when one is picked for it", () => {
    expect(valuesFor(job("Inner monologue"), all, "OpenAI", "deep")).toEqual({ thoughts_llm_api: "OpenAI", thoughts_model: "deep", thoughts_use_summary_model: false });
  });

  it("remembers the old values for Undo", () => {
    expect(valuesNow(all, valuesForMain(all, "NanoGPT", "new"))).toEqual({ llm_api: "OpenRouter", model: "cheap", multi_npc_llm_api: "OpenRouter", multi_npc_model: "cheap" });
  });
});
