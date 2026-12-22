import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { App } from "../src/App";
import type { Setting } from "../src/api/types";
import { startServer } from "./server";

function open(page: string, settings: Partial<Setting>[]) {
  const server = startServer();
  window.location.hash = "#/" + page;
  server.settings.splice(0, server.settings.length, ...settings.map(item => ({
    name: item.id!, group: page, page, help: "", type: "int" as const, value: 3, default: 3, shown: true, ...item,
  } as Setting)));
  render(<App />);
  return { server, user: userEvent.setup() };
}

it("finds the underlying action ID and previews an additive preset for one conversation only", async () => {
  const context = { type: "many" as const, options: ["LeadTo", "Emote", "ModAction"], value: ["ModAction"], default: ["LeadTo"] };
  const { server, user } = open("actions", [
    { ...context, id: "actions_one_on_one" }, { ...context, id: "actions_group" },
  ]);
  await user.type(await screen.findByRole("searchbox", { name: "Search actions" }), "LeadTo");
  expect(screen.getByRole("checkbox", { name: "Lead the way" })).toBeTruthy();
  await user.selectOptions(screen.getByLabelText("Action preset"), "Social");
  expect(screen.getByRole("status", { name: "Preset preview" }).textContent).toContain("Dance and gestures");
  expect(server.changes()).toEqual([]);
  await user.click(screen.getByRole("button", { name: "Apply preset" }));
  await screen.findByText(/actions_one_on_one: saved/);
  expect(server.changes()).toEqual([{ path: "settings/actions_one_on_one", method: "PUT", body: { value: ["ModAction", "Emote"] } }]);
});

it("previews valid event limits, saves them together and supports undo", async () => {
  const { server, user } = open("events", [
    { id: "group_conversation_max_npc_turns", min: 1, max: 10 },
    { id: "shout_max_npc_turns", min: 1, max: 10 },
    { id: "npc_event_max_lines_without_player", min: 2, max: 4 },
  ]);
  await user.selectOptions(await screen.findByLabelText("Conversation preset"), "Lively");
  expect(server.changes()).toEqual([]);
  await user.click(screen.getByRole("button", { name: "Apply preset" }));
  await user.click(await screen.findByRole("button", { name: "Undo" }));
  await screen.findByText(/put back/);
  expect(server.changes().map(c => c.body.values)).toEqual([
    { group_conversation_max_npc_turns: 5, shout_max_npc_turns: 4 },
    { group_conversation_max_npc_turns: 3, shout_max_npc_turns: 3 },
  ]);
});

it("keeps the original action when saving fails and resets the preview when changing conversation", async () => {
  const context = { type: "many" as const, options: ["Emote", "Brawl"], value: ["Brawl"], default: ["Emote"] };
  const { server, user } = open("actions", [
    { ...context, id: "actions_one_on_one" }, { ...context, id: "actions_group" },
  ]);
  server.when(req => req.method === "PUT" ? { status: 400, body: { error: "No changes accepted." } } : undefined);
  await user.selectOptions(await screen.findByLabelText("Action preset"), "Defaults");
  expect(screen.getByRole("status", { name: "Preset preview" }).textContent).toContain("Disable Start a brawl");
  await user.click(screen.getByRole("button", { name: "Apply preset" }));
  await screen.findByText(/No changes accepted/);
  expect(screen.getByRole<HTMLInputElement>("checkbox", { name: "Start a brawl" }).checked).toBe(true);
  await user.selectOptions(screen.getByLabelText("Conversation type"), "actions_group");
  expect(screen.queryByRole("button", { name: "Apply preset" })).toBeNull();
});
