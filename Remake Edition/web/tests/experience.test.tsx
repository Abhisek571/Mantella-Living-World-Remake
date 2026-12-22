import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { App } from "../src/App";
import { findSettings, wordsOf } from "../src/pages/search/find";
import { startServer } from "./server";

function visit(path: string) {
  const server = startServer();
  window.location.hash = "#" + path;
  render(<App />);
  return { user: userEvent.setup(), server };
}

it("finds individual actions by internal and player-facing names", () => {
  const setting = { ...startServer().settings[0]!, page: "actions", options: ["LeadTo", "Emote"] };
  for (const query of ["LeadTo", "lead the way", "dance"]) {
    expect(findSettings([setting], wordsOf(query))).toEqual([setting]);
  }
});

it("returns from search to the precise NPC editor", async () => {
  const { user } = visit("/people/lydia?tab=yours");
  await screen.findByText("Back to profile");
  await user.type(screen.getByRole("searchbox", { name: "Search NPCs, memories and settings" }), "voice");
  await user.keyboard("{Escape}");
  expect(await screen.findByText("Back to profile")).toBeTruthy();
});

it("keeps an unsaved prompt when closed and compares the default without writing", async () => {
  localStorage.setItem("lw.mode", "advanced");
  const { user, server } = visit("/prompts");
  const show = async () => user.click(await screen.findByRole("button", { name: "Change: Skyrim Prompt" }));
  await show();
  const prompt = () => screen.getByRole<HTMLTextAreaElement>("textbox", { name: "Skyrim Prompt" });
  await user.type(prompt(), " Extra");
  await user.click(screen.getByRole("button", { name: "Close: Skyrim Prompt" }));
  await show();
  expect(prompt().value).toContain("Extra");
  await user.click(screen.getByText("Compare with default"));
  expect(server.changes()).toEqual([]);
});

it("offers language directly in Basic", async () => {
  visit("/language");
  expect(await screen.findByRole("combobox", { name: "Language" })).toBeTruthy();
  expect(screen.queryByText("End Conversation Keyword(s)")).toBeNull();
});

it("filters the journal by urgency", async () => {
  const { user } = visit("/");
  await screen.findByText(/Wants his 250 gold/);
  await user.selectOptions(screen.getByRole("combobox", { name: "Filter journal" }), "Urgent");
  expect(screen.queryByText(/Wants his 250 gold/)).toBeNull();
  expect(screen.getByText("Has not slept for two nights")).toBeTruthy();
});

it("separates loans owed in each direction", async () => {
  visit("/deals");
  expect(await screen.findByText("You owe 250 gold")).toBeTruthy();
  expect(screen.getByText("Owed to you 100 gold")).toBeTruthy();
});

it("filters individual memories without modifying the record", async () => {
  const { user, server } = visit("/people/lydia");
  await screen.findByText(/Dova and I fought a frost troll/);
  await user.type(screen.getByLabelText("Search this NPC’s memories"), "silver");
  await screen.findByText(/Dova gave me a silver ring/);
  await waitFor(() => expect(screen.queryByText(/Dova and I fought a frost troll/)).toBeNull());
  expect(server.changes()).toEqual([]);
});

it("opens the memory library on demand and filters by game day", async () => {
  const { user } = visit("/memories");
  await user.click(await screen.findByText("Browse memories"));
  await screen.findByText(/Dova and I fought a frost troll/);
  await user.type(screen.getByLabelText("Game day"), "40");
  expect(screen.queryByText(/Dova and I fought a frost troll/)).toBeNull();
  expect(screen.getByText(/Dova gave me a silver ring/)).toBeTruthy();
});

it("shows the conversation frequency dropdown directly in Basic", async () => {
  const server = startServer();
  server.settings.push({ ...server.settings[0]!, id: "mcm.MLW_Chattiness", name: "Chattiness", page: "other",
    type: "choice", shown: true, value: "Normal", options: ["Quiet", "Normal", "Chatty"] });
  window.location.hash = "#/events";
  render(<App />);
  expect((await screen.findByRole<HTMLSelectElement>("combobox", { name: "Chattiness" })).value).toBe("Normal");
});

it("filters news without removing the original stories", async () => {
  const { user, server } = visit("/skyrim");
  await screen.findByText("Nobody knows it was you");
  await user.type(screen.getByLabelText("Search news or places"), "Valtheim");
  await waitFor(() => expect(screen.queryByText("Nobody knows it was you")).toBeNull());
  await user.clear(screen.getByLabelText("Search news or places"));
  expect(await screen.findByText("Nobody knows it was you")).toBeTruthy();
  expect(server.changes()).toEqual([]);
});

it("finds setting IDs with underscores as well as words", () => {
  const setting = { ...startServer().settings[0]!, id: "capture_offset" };
  for (const query of ["capture_offset", "capture offset"]) {
    expect(findSettings([setting], wordsOf(query))).toEqual([setting]);
  }
});
