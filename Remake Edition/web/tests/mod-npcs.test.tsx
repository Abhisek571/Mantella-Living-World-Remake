import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { App } from "../src/App";
import { modsOf, pickOut } from "../src/pages/people/ModNpcList";
import type { ModNpc } from "../src/api/types";
import { startServer } from "./server";

function open(path: string) {
  window.location.hash = `#${path}`;
  const server = startServer();
  render(<App />);
  return { server, user: userEvent.setup() };
}

/** Opens Set up an NPC and finds the NPCs of the made-up mods. */
async function found() {
  const opened = open("/people/new");
  await opened.user.click(await screen.findByRole("button", { name: "Find NPCs in my mods" }));
  await screen.findByRole("group", { name: "Show" });
  return opened;
}

const list = () => screen.getByRole("group", { name: "Show" }).parentElement!;
const names = () => within(list()).queryAllByRole("listitem").map((item) => item.querySelector("button")!.firstChild!.textContent);
const npc = (name: string, mod: string, override = false): ModNpc =>
  ({ key: `${mod}|${name}`, name, race: "Nord", race_label: "Nord", edid: name, plugin: `${mod}.esp`, mod, base_id: "05000801", override, shared_name: false, person_id: null });

describe("the lists of NPCs from mods", () => {
  it("filter by override, mod and words", () => {
    const npcs = [npc("Lucia", "Lucia"), npc("Inigo", "Inigo", true), npc("Settler 1", "Skyrim Settlers")];
    expect(pickOut(npcs, "new", "", "").map((one) => one.name)).toEqual(["Lucia", "Settler 1"]);
    expect(pickOut(npcs, "done", "", "").map((one) => one.name)).toEqual(["Inigo"]);
    expect(pickOut(npcs, "all", "Skyrim Settlers", "").map((one) => one.name)).toEqual(["Settler 1"]);
    expect(pickOut(npcs, "all", "", "SETTLERS").map((one) => one.name)).toEqual(["Settler 1"]);
    expect(pickOut(npcs, "all", "", "nobody")).toEqual([]);
    expect(modsOf(npcs).map(({ mod }) => mod)).toEqual(["Inigo", "Lucia", "Skyrim Settlers"]);
  });
});

describe("setting up an NPC from the mods", () => {
  it("lists nothing before the player asks, and opens no sound file", async () => {
    const { server } = open("/people/new");
    expect(await screen.findByRole("button", { name: "Find NPCs in my mods" })).toBeTruthy();
    expect(screen.queryByRole("group", { name: "Show" })).toBeNull();
    expect(server.asked.some(({ path }) => path.startsWith("mod-voices"))).toBe(false);
  });

  it("shows pages of NPCs with counts, a search and a mod list", async () => {
    const { user } = await found();
    expect(screen.getByRole("button", { name: "Everyone (46)" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Has an override (0)" })).toBeTruthy();
    expect(within(list()).getByText("Page 1 of 2")).toBeTruthy();
    await user.type(screen.getByRole("searchbox", { name: "Find an NPC from your mods" }), "vilja");
    expect(names()).toEqual(["Vilja"]);
    await user.clear(screen.getByRole("searchbox", { name: "Find an NPC from your mods" }));
    await user.selectOptions(screen.getByRole("combobox", { name: "Mod" }), "Lucia Twin Sisters");
    expect(names()).toEqual(["Lucia"]);
    await user.click(screen.getByRole("button", { name: "Has an override (0)" }));
    expect(screen.getByText(/Nobody in this list/)).toBeTruthy();
  });

  it("keeps two NPCs with one name apart, and saves the one picked by its id", async () => {
    const { server, user } = await found();
    await user.type(screen.getByRole("searchbox", { name: "Find an NPC from your mods" }), "lucia");
    expect(names()).toEqual(["Lucia", "Lucia"]);
    expect(screen.getAllByText(/Another NPC has this name too/)).toHaveLength(2);
    await user.click(screen.getByRole("button", { name: /^Lucia.*Lucia Twin Sisters/ }));
    expect(screen.getByText(/Only this NPC is set up, not others with the same name/)).toBeTruthy();
    expect(screen.queryByRole("textbox", { name: /^Name/ })).toBeNull();
    expect(screen.queryByRole("button", { name: "Add and open them" })).toBeNull();
    await user.type(screen.getByRole("textbox", { name: /^Bio/ }), "The younger twin.");
    await user.click(screen.getByRole("button", { name: "Add and do the next one" }));
    expect(await screen.findByText(/Lucia is set up/)).toBeTruthy();
    expect(server.changes()).toContainEqual({ method: "POST", path: "people", body: { name: "Lucia", race: "Imperial", base_id: "FE000801", bio: "The younger twin.", voice: "" } });
  });

  it("sets up a mod NPC who shares a name with one the game knows, without touching that one", async () => {
    const { server, user } = await found();
    await user.type(screen.getByRole("searchbox", { name: "Find an NPC from your mods" }), "lydia");
    await user.click(screen.getByRole("button", { name: /^Lydia.*Better Housecarls/ }));
    await user.type(screen.getByRole("textbox", { name: /^Bio/ }), "A copy from Better Housecarls.");
    await user.click(screen.getByRole("button", { name: "Add and do the next one" }));
    expect(await screen.findByText(/Lydia is set up/)).toBeTruthy();
    expect(server.changes()).toContainEqual({ method: "POST", path: "people", body: { name: "Lydia", race: "Nord", base_id: "08000802", bio: "A copy from Better Housecarls.", voice: "" } });
  });

  it("opens the Override tab of someone who already has one", async () => {
    const { user } = await found();
    await user.type(screen.getByRole("searchbox", { name: "Find an NPC from your mods" }), "inigo");
    await user.click(screen.getByRole("button", { name: /^Inigo/ }));
    await user.type(screen.getByRole("textbox", { name: /^Bio/ }), "A Khajiit with a past.");
    await user.click(screen.getByRole("button", { name: "Add and do the next one" }));
    expect(await screen.findByText(/Inigo is set up/)).toBeTruthy();
    await user.click(await screen.findByRole("button", { name: /^Has an override \(1\)/ }));
    await user.click(await screen.findByRole("button", { name: /^Inigo.*opens it to change it/ }));
    expect(await screen.findByRole("heading", { name: "Inigo" })).toBeTruthy();
    expect(window.location.hash).toContain("tab=yours");
  });

  it("goes back to typing a name for anyone not listed", async () => {
    const { user } = await found();
    await user.click(screen.getByRole("button", { name: /^Vilja/ }));
    await user.click(screen.getByRole("button", { name: "Type a name instead" }));
    expect(screen.getByRole<HTMLInputElement>("textbox", { name: /^Name/ }).value).toBe("");
  });
});
