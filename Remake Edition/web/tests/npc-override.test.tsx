import { readFileSync } from "node:fs";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { ModVoice } from "../src/api/types";
import { App } from "../src/App";
import { findSection } from "../src/layout/HelpPanel";
import { playthroughOf } from "../src/layout/playthrough";
import { npcsOf, pickOut, standingOf } from "../src/pages/people/modNpcs";
import { startServer } from "./server";

function open(path: string, change: (server: ReturnType<typeof startServer>) => void = () => undefined) {
  window.location.hash = `#${path}`;
  const server = startServer();
  change(server);
  render(<App />);
  return { server, user: userEvent.setup() };
}

describe("a tick in the NPC form", () => {
  // the bug: the form's own two columns put the name into the 19px column of the tick, one or two letters a line
  it("keeps the name in the wide column and the tick in the narrow one", () => {
    const css = readFileSync("src/pages/people/editor.css", "utf8");
    const columns = [...css.matchAll(/\.npc-editor \.tick-row label \{ grid-template-columns: ([^;]+);/g)].map((found) => found[1]);
    expect(columns.length).toBeGreaterThan(0);
    for (const value of columns) expect(value).toMatch(/^minmax\(0, 1fr\) \d+px$/);
  });
});

describe("the name of a playthrough", () => {
  it("is the character's", () => {
    expect(playthroughOf("Dova")).toBe("Dova's playthrough");
    expect(playthroughOf("Ulfric Stormcloaks")).toBe("Ulfric Stormcloaks' playthrough");
  });

  it("stands in the NPC list and in Start over", async () => {
    open("/people");
    expect(await screen.findByText(/Everyone you have talked to in Dova's playthrough/)).toBeTruthy();
    window.location.hash = "#/memories";
    expect(await screen.findByText(/All memories in Dova's playthrough/)).toBeTruthy();
  });
});

describe("an NPC's override", () => {
  it("is the tab where the bio is written, and says what an override is", async () => {
    const { user } = open("/people/lydia");
    await user.click(await screen.findByRole("button", { name: "Change the bio in the override" }));
    expect(await screen.findByText(/Your override is who Lydia is in every playthrough/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Override", pressed: true })).toBeTruthy();
    expect(screen.queryByRole("textbox", { name: /^How they are doing now/ })).toBeNull();
  });

  it("leaves what is true now to the playthrough, on Profile, saved with the override unchanged", async () => {
    const { server, user } = open("/people/lydia");
    const box = within((await screen.findByRole("heading", { level: 3, name: "Right now in Dova's playthrough" })).closest("section")!);
    await user.type(box.getByRole("textbox", { name: /^How they are doing now/ }), "Sore feet.");
    await user.click(box.getByRole("button", { name: "Save" }));
    await screen.findByText("Lydia: saved");
    const put = server.changes().find(({ method }) => method === "PUT");
    expect(put).toMatchObject({ path: "people/lydia/own", body: { now: expect.stringMatching(/Sore feet\.$/), talks_may_change: true } });
  });

  it("asks to talk first to someone never met", async () => {
    open("/people/guard0");
    expect(await screen.findByText(/Talk to Whiterun Guard 1 once in the game first/)).toBeTruthy();
  });
});

describe("Annoyances on Living World parts", () => {
  it("is explained as no part, with its switches right there", async () => {
    const { server, user } = open("/parts");
    await waitFor(() => expect(findSection("Annoyances")).toBeTruthy());
    const box = within(findSection("Annoyances")!);
    expect(box.getByText(/Not a part, but switches that each stop/)).toBeTruthy();
    await user.click(await box.findByRole("checkbox", { name: /NPCs walk up to you/ }));
    expect(server.changes()).toContainEqual({ method: "PATCH", path: "switches/group.walkups", body: { on: false } });
  });

  it("shows Touch working with the sample mods", async () => {
    open("/parts");
    expect(await screen.findByText(/Works. It needs Awwww - Interactive Touch/)).toBeTruthy();
  });
});

const voice = (id: string, own: boolean, installed: boolean, npcs: { name: string; override?: boolean }[]): ModVoice =>
  ({ id, own, installed, mod: `${id} mod`, lines: 100, npcs: npcs.map((npc) => ({ person_id: null, ...npc })) });

describe("NPCs from the player's mods", () => {
  const all = npcsOf([
    voice("Sofia", true, true, [{ name: "Sofia", override: true }]), voice("Kaidan", true, false, [{ name: "Kaidan" }]),
    voice("Guards", false, false, [{ name: "Guard", override: true }, { name: "Amelie" }]),
  ]);
  const names = (filter: Parameters<typeof pickOut>[1], text = "") => pickOut(all, filter, text).map(({ name }) => name);

  it("fall into the lists a new playthrough needs", () => {
    expect(names("all")).toEqual(["Amelie", "Guard", "Kaidan", "Sofia"]);
    expect(names("no-override")).toEqual(["Amelie", "Kaidan"]);
    expect(names("to-extract")).toEqual(["Kaidan"]);
    expect(names("set-up")).toEqual(["Sofia"]);
    expect(names("generic")).toEqual(["Amelie", "Guard"]);
  });

  it("are found by name or mod inside a list, and not at all by something else", () => {
    expect(names("generic", "guards mod")).toEqual(["Amelie", "Guard"]);
    expect(names("to-extract", "sofia")).toEqual([]);
  });

  it("say plainly how each stands", () => {
    expect(all.map(standingOf)).toEqual([
      "No override yet, generic voice shared with other NPCs", "Has an override, generic voice shared with other NPCs",
      "No override yet, own voice in the mod, not set up yet", "Has an override, voice set up",
    ]);
  });

  it("show their lists with how many are in each", async () => {
    const { user } = open("/people/new");
    await user.click(await screen.findByRole("button", { name: "Search my mods" }));
    await user.click(await screen.findByRole("button", { name: /^Own voice to extract \(\d+\)$/ }));
    expect(screen.getByRole("button", { name: /^Kaidan/ }).textContent).toMatch(/No override yet, own voice in the mod, not set up yet/);
    expect(screen.queryByRole("button", { name: /^Sofia/ })).toBeNull();
    await user.click(screen.getByRole("button", { name: /^Voice set up/ }));
    expect(screen.getByRole("button", { name: /^Sofia/ })).toBeTruthy();
  });
});
