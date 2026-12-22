import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { Part } from "../src/api/types";
import { App } from "../src/App";
import { findSection } from "../src/layout/HelpPanel";
import { stateOf } from "../src/pages/parts/Parts";
import { spotsFor } from "../src/pages/wheel/actions";
import { startServer } from "./server";

function open(path: string, change: (server: ReturnType<typeof startServer>) => void = () => undefined) {
  window.location.hash = `#${path}`;
  const server = startServer();
  change(server);
  render(<App />);
  return { server, user: userEvent.setup() };
}
const box = (name: string) => within(findSection(name)!);
const part = (state: Part["state"], uses: string | null = "Needs Missives"): Part => ({ id: "missives", name: "Missives", uses, state });

describe("a Living World part", () => {
  it("says which mod it needs and whether that mod was found", () => {
    expect(stateOf(part("on"))).toEqual({ word: "Works", text: "Needs Missives, which was found.", tone: "ok" });
    expect(stateOf(part("on", null)).text).toBe("Needs no other mod.");
    expect(stateOf(part("off"))).toEqual({ word: "Off", text: expect.stringMatching(/^Needs Missives, and that was not found\. Install it/), tone: "bad" });
  });

  it("is not red when it is only not installed, since that is the player's choice", () => {
    expect(stateOf(part("missing"))).toEqual({ word: "Not installed", text: "Would need Missives." });
  });
});

describe("Living World parts", () => {
  it("shows a part that is off first, and the ones not installed apart", async () => {
    open("/parts", (server) => { server.state.parts.find(({ id }) => id === "touch")!.state = "off"; });
    await screen.findByRole("heading", { level: 3, name: "Parts you have" });
    const have = findSection("Parts you have")!;
    expect(have.querySelector(".row b")?.textContent).toBe("Touch");
    expect(box("Parts you have").getByText(/^Needs Awwww - Interactive Touch.*was not found/).className).toBe("bad");
    expect(box("Parts you could add").getByText("Missives")).toBeTruthy();
    expect(box("Parts you have").queryByText("Missives")).toBeNull();
  });

  it("explains how to fill an empty list", async () => {
    open("/parts", (server) => { server.state.parts = []; });
    expect(await screen.findByText(/No part of Living World was found\. Install Living World with your mod manager/)).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Parts you could add" })).toBeNull();
  });
});

describe("Game and hotkeys", () => {
  it("lets a player in Basic switch off NPCs who walk up, right where they look for it", async () => {
    const { server, user } = open("/game");
    await screen.findByRole("heading", { level: 3, name: "Stop something NPCs do" });
    await user.click(await box("Stop something NPCs do").findByRole("checkbox", { name: /NPCs walk up to you/ }));
    expect(server.changes()).toContainEqual({ method: "PATCH", path: "switches/group.walkups", body: { on: false } });
  });

  it("says how to connect while the game is not there", async () => {
    open("/game", (server) => { server.state.game.connected = false; });
    expect(await screen.findByText(/^Not connected yet\. Start Skyrim from your mod manager/)).toBeTruthy();
  });

  it("names the wheel key as the game's menu does", async () => {
    open("/game");
    expect(await box("Hotkeys").findByText("Open Conversation Wheel")).toBeTruthy();
  });
});

describe("Events and groups", () => {
  it("does not show the switches that Game and hotkeys already shows", async () => {
    localStorage.setItem("lw.mode", "advanced");
    open("/events");
    await screen.findByRole("heading", { level: 1, name: "Events and groups" });
    await screen.findByRole("heading", { level: 3, name: "Mantella settings" });
    expect(screen.queryByText(/NPCs walk up to you/)).toBeNull();
    localStorage.removeItem("lw.mode");
  });
});

describe("the wheel", () => {
  it("explains both choices of Direct", () => {
    const direct = spotsFor({ name: "Lydia" }, true, "More").find((spot) => spot.id === "direct");
    expect(direct?.about).toMatch(/Just this scene: .* Until you release it: NPCs believe what you say/);
  });
});
