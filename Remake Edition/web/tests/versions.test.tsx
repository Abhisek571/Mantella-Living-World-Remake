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
  const draft = await screen.findByRole("button", { name: "Maps (draft)" });
  expect(screen.getByText("Original", { selector: "b" })).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Original" }));
  expect(bio.value).toBe("");
  await user.click(draft);
  expect(bio.value).toBe("A cartographer.");
  await user.click(screen.getByRole("button", { name: "Delete this version" }));
  await user.click(screen.getByRole("button", { name: "Yes, delete it" }));
  expect(screen.queryByRole("button", { name: "Maps (draft)" })).toBeNull();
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
