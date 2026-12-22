import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { App } from "../src/App";
import { startServer } from "./server";

function open(path: string) {
  window.location.hash = "#" + path;
  const server = startServer();
  render(<App />);
  return { server, user: userEvent.setup() };
}

it("previews roleplay details and adds them once without replacing a player's own words", async () => {
  const { server, user } = open("/you");
  const description = await screen.findByRole<HTMLTextAreaElement>("textbox", { name: /^Description/ });
  await user.clear(description);
  await user.type(description, "From Riften.");
  await user.click(screen.getByText("Build a description"));
  await user.selectOptions(screen.getByRole("combobox", { name: "Speaking style" }), "Blunt");
  await user.selectOptions(screen.getByRole("combobox", { name: "Occupation" }), "Bard");
  expect(description.value).toBe("From Riften.");
  await user.click(screen.getByRole("button", { name: "Add to description" }));
  expect(description.value).toContain("From Riften.");
  expect(description.value).toContain("Works as a bard.");
  expect(description.value).toContain("Speaks plainly");
  expect(server.changes()).toEqual([]);
  await user.click(screen.getByRole("button", { name: "Scholar" }));
  await user.click(screen.getByRole("button", { name: "Restore previous text" }));
  expect(description.value).toContain("Speaks plainly");
});

it("keeps the game's original bio when adding a new roleplay detail", async () => {
  const { server, user } = open("/people/lydia?tab=yours");
  const bio = await screen.findByRole<HTMLTextAreaElement>("textbox", { name: /^Bio/ });
  await user.click(screen.getByText("Add roleplay details"));
  await user.selectOptions(screen.getByRole("combobox", { name: "Temperament" }), "Calm");
  await user.click(screen.getByRole("button", { name: "Add to bio" }));
  expect(bio.value).toContain(server.people[0]!.own.original!.bio!);
  expect(bio.value).toContain("Keeps a level head");
  expect(server.changes()).toEqual([]);
});

it("can undo a preset selection without discarding the earlier NPC draft", async () => {
  const { server, user } = open("/people/lydia?tab=yours");
  const bio = await screen.findByRole<HTMLTextAreaElement>("textbox", { name: /^Bio/ });
  await user.type(bio, "From Dawnstar.");
  await user.selectOptions(screen.getByRole("combobox", { name: "Override preset" }), "Original bio");
  await user.click(screen.getByRole("button", { name: "Undo preset" }));
  expect(bio.value).toBe("From Dawnstar.");
  expect(server.changes()).toEqual([]);
});
