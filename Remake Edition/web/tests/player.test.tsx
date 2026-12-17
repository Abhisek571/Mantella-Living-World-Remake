import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { App } from "../src/App";
import { startServer } from "./server";

function open(when: Parameters<ReturnType<typeof startServer>["when"]>[0] = null) {
  window.location.hash = "#/you";
  const server = startServer();
  server.when(when);
  render(<App />);
  return { server, user: userEvent.setup() };
}
const box = (name: string) => screen.findByRole("heading", { level: 3, name }).then((head) => head.closest("section") as HTMLElement);

describe("the Player page", () => {
  it("starts with the part the player writes, then the part the game fills in", async () => {
    open();
    await box("Your character");
    const titles = screen.getAllByRole("heading", { level: 3 }).map((head) => head.textContent);
    expect(titles.slice(0, 2)).toEqual(["Your character", "What NPCs see"]);
    const mine = await box("Your character");
    expect(within(mine).getByRole("group", { name: "Presets" })).toBeTruthy();
    expect(within(mine).getByRole("textbox", { name: /^Description/ })).toBeTruthy();
  });

  it("shows what the game tells NPCs, with nothing to change there", async () => {
    open();
    const seen = await box("What NPCs see");
    expect(await within(seen).findByText("Your name")).toBeTruthy();
    expect(within(seen).getByText("Thane. People greet you by name")).toBeTruthy();
    expect(within(seen).getByText(/cannot change it here/)).toBeTruthy();
    expect(within(seen).queryByRole("textbox")).toBeNull();
    expect(within(seen).queryByRole("button")).toBeNull();
  });

  it("says how the game part fills in when there is no save yet", async () => {
    open(({ path }) => (path === "you" ? { status: 200, body: { name: null, items: [], places: [] } } : undefined));
    const seen = await box("What NPCs see");
    expect(await within(seen).findByText(/Start Skyrim from your mod manager and load a save/)).toBeTruthy();
    expect(within(seen).getByText(/Thane titles in each hold show up here/)).toBeTruthy();
    expect(within(seen).queryByText("Your name")).toBeNull();
  });

  it("says what failed when the game part cannot be read", async () => {
    open(({ path }) => (path === "you" ? { status: 400, body: { error: "The save could not be read." } } : undefined));
    const seen = await box("What NPCs see");
    expect(await within(seen).findByText("The save could not be read.")).toBeTruthy();
    expect(within(seen).getByRole("button", { name: "Try again" })).toBeTruthy();
  });

  it("goes back to the default preset and says so", async () => {
    const { server, user } = open();
    await user.click(await screen.findByRole("button", { name: "Go back to Traveller" }));
    await screen.findByText("Player: back to Traveller");
    expect(server.player.active).toBe("Traveller");
    expect(screen.queryByRole("button", { name: "Go back to Traveller" })).toBeNull();
  });

  it("asks Claude for a description only when notes are written", async () => {
    const { server, user } = open();
    await user.click(await screen.findByRole("button", { name: "Write it from my notes" }));
    expect(screen.getByRole("button", { name: "Write it" }).hasAttribute("disabled")).toBe(true);
    expect(server.changes()).toEqual([]);
    await user.type(screen.getByRole("textbox", { name: /^Write it from my notes/ }), "Breton");
    await user.click(screen.getByRole("button", { name: "Write it" }));
    await waitFor(() => expect(screen.getByText(/The new description is in the box above/)).toBeTruthy());
  });
});
