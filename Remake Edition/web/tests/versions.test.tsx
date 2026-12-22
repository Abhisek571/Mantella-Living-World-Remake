import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { App } from "../src/App";
import { startServer } from "./server";

async function edit() {
  window.location.hash = "#/people/lydia?tab=yours";
  const server = startServer();
  render(<App />);
  const user = userEvent.setup();
  const bio = await screen.findByRole<HTMLTextAreaElement>("textbox", { name: /^Bio/ });
  await user.type(bio, "A cartographer.");
  await user.click(await screen.findByRole("button", { name: "Keep as draft" }));
  return { server, user, bio };
}

it("keeps an NPC draft for this tab without changing the applied version", async () => {
  const { server, user, bio } = await edit();
  await user.type(screen.getByRole("textbox", { name: "Keep as draft: name" }), "Maps{Enter}");
  const draft = await screen.findByRole("option", { name: "Maps (draft)" });
  expect(screen.getByText("Original", { selector: "b" })).toBeTruthy();
  const presets = screen.getByRole("combobox", { name: "Override preset" });
  await user.selectOptions(presets, "Original bio");
  expect(bio.value).toBe("");
  await user.selectOptions(presets, draft);
  expect(bio.value).toBe("A cartographer.");
  await user.click(screen.getByRole("button", { name: "Delete this version" }));
  await user.click(screen.getByRole("button", { name: "Yes, delete it" }));
  expect(screen.queryByRole("option", { name: "Maps (draft)" })).toBeNull();
  expect(bio.value).toBe("A cartographer.");
  expect(server.changes()).toEqual([]);
});

it("refuses a duplicate version name without applying edits", async () => {
  const { server, user, bio } = await edit();
  await user.type(screen.getByRole("textbox", { name: "Keep as draft: name" }), "original{Enter}");
  expect(await screen.findByText(/already have one with that name/)).toBeTruthy();
  expect(bio.value).toBe("A cartographer.");
  expect(server.changes()).toEqual([]);
});

it("offers editable personality, job and knowledge presets in Basic without applying them", async () => {
  window.location.hash = "#/people/lydia?tab=yours";
  const server = startServer();
  render(<App />);
  const user = userEvent.setup();
  const personality = await screen.findByRole<HTMLSelectElement>("combobox", { name: "Personality preset" });
  await user.selectOptions(personality, "Loyal protector");
  const values = screen.getByRole<HTMLInputElement>("textbox", { name: /^Values and limits/ });
  expect(values.value).toContain("Protects");
  await user.type(values, " Loves horses.");
  expect(personality.selectedOptions[0]?.text).toBe("Custom");
  await user.selectOptions(screen.getByRole("combobox", { name: "Job" }), "Guard");
  await user.selectOptions(screen.getByRole("combobox", { name: "Knows as much as" }), "mage");
  expect(server.changes()).toEqual([]);
  await user.click(screen.getByRole("button", { name: "Save" }));
  await screen.findByText("Lydia: saved");
  expect(server.people[0]!.own).toMatchObject({ role: "Guard", levels_like: "mage", values: expect.stringContaining("Loves horses.") });
});

it("keeps the selected version when two presets share a bio", async () => {
  window.location.hash = "#/people/lydia?tab=yours";
  const server = startServer();
  server.people[0]!.versions.push({ id: "Guard", name: "Guard", mine: true, fields: { bio: "", role: "Guard" } });
  render(<App />);
  const user = userEvent.setup();
  const presets = await screen.findByRole<HTMLSelectElement>("combobox", { name: "Override preset" });
  await user.selectOptions(presets, "Guard");
  expect(presets.value).toBe("Guard");
  await user.selectOptions(presets, "Original bio");
  expect(presets.selectedOptions[0]?.text).toBe("Original bio");
  expect(screen.getByRole<HTMLSelectElement>("combobox", { name: "Job" }).value).toBe("Guard");
  expect(server.changes()).toEqual([]);
});

it("keeps both the tab draft and a permanent version with the same name", async () => {
  const { user } = await edit();
  await user.type(screen.getByRole("textbox", { name: "Keep as draft: name" }), "Maps{Enter}");
  await user.click(screen.getByRole("button", { name: "Save" }));
  await screen.findByText("Lydia: saved");
  await user.click(await screen.findByRole("button", { name: "Save as version" }));
  await user.type(screen.getByRole("textbox", { name: "Save as version: name" }), "Maps{Enter}");
  const version = await screen.findByRole<HTMLOptionElement>("option", { name: "Maps" });
  expect(version.selected).toBe(true);
  expect(screen.getByRole("option", { name: "Maps (draft)" })).toBeTruthy();
});

it("keeps playthrough details intact when loading an older draft", async () => {
  window.location.hash = "#/people/lydia?tab=yours";
  const server = startServer();
  const person = server.people[0]!;
  person.own.now = "Moved to Riften.";
  person.versions.push({ id: "Earlier", name: "Earlier", mine: true, fields: { now: "In solitude.", bio: "A scout." } });
  render(<App />);
  const user = userEvent.setup();
  await user.selectOptions(await screen.findByRole("combobox", { name: "Override preset" }), "Earlier");
  await user.click(screen.getByRole("button", { name: "Save" }));
  await screen.findByText("Lydia: saved");
  expect(person.own).toMatchObject({ now: "Moved to Riften.", bio: "A scout." });
});
