import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { getWorld } from "../src/api/client";
import { App } from "../src/App";
import { findSection } from "../src/layout/HelpPanel";
import { PAGES } from "../src/pages";
import { startServer } from "./server";

function open(path = "/", when: Parameters<ReturnType<typeof startServer>["when"]>[0] = null) {
  window.location.hash = `#${path}`;
  const server = startServer();
  server.when(when);
  render(<App />);
  return { server, user: userEvent.setup() };
}
const heading = (name: string | RegExp) => screen.findByRole("heading", { level: 1, name });
const tabs = (section: string) => within(screen.getByRole("navigation", { name: section })).getAllByRole("link").map((link) => link.textContent);
const links = () => within(screen.getByRole("navigation", { name: "Pages" })).getAllByRole("link").map((link) => link.textContent);

describe("the tutorial beside each page", () => {
  // every step names a section that is on the page, so clicking it always leads somewhere
  for (const page of PAGES) {
    it(`points only at sections that are on ${page.name}`, async () => {
      localStorage.setItem("lw.mode", "advanced");
      open(page.path);
      await screen.findByRole("heading", { level: 1 });
      for (const step of page.guide.steps) {
        if (!("section" in step)) continue;
        await waitFor(() => expect(findSection(step.section), `${page.name}: ${step.section}`).toBeTruthy(), { timeout: 3000 });
      }
      cleanup();
    });
  }
});

describe("the NPC list", () => {
  it("has a search box that asks the server for matching NPCs", async () => {
    const { server, user } = open("/people");
    await user.type(await screen.findByRole("searchbox", { name: "Search NPCs by name, memory or fact" }), "Lydia");
    await waitFor(() => expect(server.asked.some(({ path, query }) => path === "people" && query.get("q") === "Lydia")).toBe(true));
    expect(await screen.findByText(/NPC found for "Lydia"/)).toBeTruthy();
  });
});

describe("Basic and Advanced", () => {
  it("shows the extra pages and all settings only in Advanced, and remembers it", async () => {
    const { user } = open("/ai");
    await heading("AI model (LLM)");
    expect(links()).toEqual(["Home", "Player", "NPCs", "Followers", "World", "AI and voice", "Settings"]);
    expect(tabs("AI and voice")).toEqual(["AI model (LLM)", "Voices (TTS)", "Microphone (STT)"]);
    expect(screen.queryByText("All Mantella settings for this page")).toBeNull();

    await user.click(screen.getByRole("button", { name: "Advanced" }));
    expect(links()).toHaveLength(7);
    expect(tabs("AI and voice")).toContain("Model per task");
    await user.click(await screen.findByText("Summaries", { selector: "h3" }));
    expect(await screen.findByText("Summary Model")).toBeTruthy();
    expect(localStorage.getItem("lw.mode")).toBe("advanced");
  });

  it("shows no tab of Advanced in Basic, also not on a page of Advanced opened by a link", async () => {
    open("/other");
    await screen.findByRole("button", { name: "Switch to Advanced" });
    expect(tabs("Settings")).toEqual(["Game and hotkeys", "Living World parts"]);
  });

  it("explains a page of Advanced to someone in Basic", async () => {
    const { user } = open("/prompts");
    await user.click(await screen.findByRole("button", { name: "Switch to Advanced" }));
    expect(await screen.findByText("Skyrim Prompt")).toBeTruthy();
  });
});

describe("saving", () => {
  it("saves a choice at once and puts it back with Undo", async () => {
    const { server, user } = open("/deals");
    const tick = await screen.findByRole("checkbox", { name: "Debts you type are real" });
    await user.click(tick);
    await screen.findByText("Debts you type are real: saved");
    expect((tick as HTMLInputElement).checked).toBe(false);

    await user.click(screen.getByRole("button", { name: "Undo" }));
    await screen.findByText("Debts you type are real: put back");
    await waitFor(() => expect((tick as HTMLInputElement).checked).toBe(true));
    expect(server.changes().map(({ body }) => body)).toEqual([{ on: false }, { on: true }]);
  });

  it("goes back to the old value when saving fails, and can try again", async () => {
    const { server, user } = open("/deals");
    server.when(({ method }) => (method === "PATCH" ? { status: 500, body: { error: "The file is locked." } } : undefined));
    const tick = await screen.findByRole("checkbox", { name: "Debts you type are real" });
    await user.click(tick);
    await screen.findByText(/not saved. The file is locked./);
    await waitFor(() => expect((tick as HTMLInputElement).checked).toBe(true));

    server.when(null);
    await user.click(screen.getByRole("button", { name: "Try again" }));
    await screen.findByText("Debts you type are real: saved");
    await waitFor(() => expect((tick as HTMLInputElement).checked).toBe(false));
  });

  it("does not send a number that does not fit", async () => {
    localStorage.setItem("lw.mode", "advanced");
    const { server, user } = open("/told");
    const field = await screen.findByRole("textbox", { name: "Followers, friends, family" });
    await user.clear(field);
    await user.type(field, "lots{Enter}");
    expect(screen.getByRole("alert").textContent).toMatch(/whole number/);
    expect(server.changes()).toEqual([]);
  });

  it("changes the main model and the jobs that use it together", async () => {
    const { server, user } = open("/ai");
    await user.click(await screen.findByRole("button", { name: "Change: Model" }));
    await user.click(await screen.findByRole("button", { name: /claude-haiku-5-5/ }));
    await screen.findByText("AI model: saved");
    expect(server.changes()).toEqual([{
      method: "PATCH", path: "settings",
      body: { values: { llm_api: "Claude (Anthropic)", model: "claude-haiku-5-5", multi_npc_llm_api: "Claude (Anthropic)", multi_npc_model: "claude-haiku-5-5" } },
    }]);
  });
});

describe("one person", () => {
  it("has four tabs, also in Basic", async () => {
    const { user } = open("/people/lydia");
    expect(await screen.findByText("Trusts you. Travels with you for 12 days")).toBeTruthy();
    const tabs = screen.getByRole("group", { name: "About Lydia" });
    expect(within(tabs).getAllByRole("button").map((tab) => tab.textContent)).toEqual(["Profile", "What they know", "Memories", "Override"]);

    await user.click(within(tabs).getByRole("button", { name: "What they know" }));
    await user.click(await screen.findByRole("checkbox", { name: "You keep a silver ring for Dova." }));
    await screen.findByText(/silver ring for Dova.: saved/);
    expect(screen.queryByText("What the AI (LLM) reads about them")).toBeNull();
  });

  it("keeps the place in the list when you pick someone further down", async () => {
    const { user } = open("/people");
    await user.click(await screen.findByRole("button", { name: "Older" }));
    await user.click(await screen.findByRole("link", { name: /Whiterun Guard 15/ }));
    expect(await screen.findByRole("heading", { level: 2, name: "Whiterun Guard 15" })).toBeTruthy();
    expect(screen.getByText("Page 2 of 2")).toBeTruthy();
  });

  it("shows five memories at a time, and hides one", async () => {
    const { server, user } = open("/people/lydia");
    await user.click(await screen.findByRole("button", { name: "Memories" }));
    expect(await screen.findAllByRole("button", { name: /^Forget:/ })).toHaveLength(5);
    expect(screen.getAllByText("Page 1 of 2")).toHaveLength(2); // the list of people and the memories

    await user.click(screen.getAllByRole("button", { name: /^Forget:/ })[0]!);
    await screen.findByText("Lydia forgot this");
    expect(server.changes()).toEqual([{ method: "PATCH", path: "people/lydia/memories/m0", body: { hidden: true } }]);
  });

  it("puts a changed memory back, although its id is new", async () => {
    const { server, user } = open("/people/belethor");
    await user.click(await screen.findByRole("button", { name: "Memories" }));
    await user.click(await screen.findByRole("button", { name: /^Edit: Dova borrowed/ }));
    await user.type(screen.getByRole("textbox", { name: "Memory" }), " He paid.");
    await user.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByText("Dova borrowed 250 gold for a horse. He paid.");
    await user.click(await screen.findByRole("button", { name: "Undo" }));
    await screen.findByText("Memory: put back");
    expect(server.people.find(({ summary }) => summary.id === "belethor")!.memories[0]!.text).toBe("Dova borrowed 250 gold for a horse.");
  });

  it("keeps what was typed until it is saved, then goes back to the original", async () => {
    const { server, user } = open("/people/lydia");
    await user.click(await screen.findByRole("button", { name: "Override" }));
    await user.type(await screen.findByRole("textbox", { name: /^Bio/ }), "Hates boats.");
    await user.click(screen.getByRole("button", { name: "Profile" }));
    await user.click(screen.getByRole("button", { name: "Override" }));
    expect(((await screen.findByRole("textbox", { name: /^Bio/ })) as HTMLTextAreaElement).value).toBe("Hates boats.");

    await user.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByText("Lydia: saved");
    expect(server.people[0]!.own).toMatchObject({ bio: "Hates boats." });
    await user.click(await screen.findByRole("button", { name: "Back to the original" }));
    await screen.findByText("Lydia: back to the original");
    expect(server.people[0]!.own.bio).toBeUndefined();
  });

  it("keeps the typed text when saving fails", async () => {
    const { server, user } = open("/people/lydia");
    await user.click(await screen.findByRole("button", { name: "Override" }));
    const bio = await screen.findByRole("textbox", { name: /^Bio/ });
    await user.type(bio, "Hates boats.");
    server.when(({ method }) => (method === "PUT" ? "closed" : undefined));
    await user.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByText(/Lydia: not saved. Mantella is not running./);
    expect((bio as HTMLTextAreaElement).value).toBe("Hates boats.");
  });
});

describe("the player's description", () => {
  const box = () => screen.findByRole<HTMLTextAreaElement>("textbox", { name: /^Description/ });

  it("starts from a preset, and is in use only once it is saved", async () => {
    const { server, user } = open("/you");
    expect((await screen.findByRole("button", { name: "Sellsword" })).getAttribute("aria-pressed")).toBe("true");
    await user.click(screen.getByRole("button", { name: "Scholar" }));
    expect((await box()).value).toMatch(/^A scholar/);
    expect(server.changes()).toEqual([]);
    // picked but not saved: only marked as in the form, the saved one keeps the mark of the one in use
    expect(screen.getByRole("button", { name: "Scholar" }).className).not.toContain("in-use");
    expect(screen.getByRole("button", { name: "Sellsword" }).className).toContain("in-use");
    await user.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByText("Player: saved");
    expect(server.player.active).toBe("Scholar");
    await user.click(await screen.findByRole("button", { name: "Undo" }));
    await waitFor(() => expect(server.player.active).toBe("Sellsword"));
  });

  it("keeps own words as a preset, which can be deleted again", async () => {
    const { server, user } = open("/you");
    await user.clear(await box());
    await user.type(await box(), "A tired healer.");
    await user.click(screen.getByRole("button", { name: "Save as preset" }));
    await user.type(await screen.findByRole("textbox", { name: "Save as preset: name" }), "Healer{Enter}");
    expect((await screen.findByRole("button", { name: "Healer" })).getAttribute("aria-pressed")).toBe("true");
    expect((await box()).value).toBe("A tired healer.");
    await user.click(screen.getByRole("button", { name: "Delete this preset" }));
    await waitFor(() => expect(server.player.presets).toHaveLength(4));
  });

  it("says why a name is refused, and keeps it open", async () => {
    const { user } = open("/you");
    await user.click(await screen.findByRole("button", { name: "Save as preset" }));
    await user.type(await screen.findByRole("textbox", { name: "Save as preset: name" }), "Scholar{Enter}");
    expect(await screen.findByText(/is a built-in preset. Pick another name/)).toBeTruthy();
    expect(screen.getByRole("textbox", { name: "Save as preset: name" })).toBeTruthy();
  });

  it("writes a draft from notes without saving it", async () => {
    const { server, user } = open("/you");
    await user.click(await screen.findByRole("button", { name: "Write it from my notes" }));
    await user.type(await screen.findByRole("textbox", { name: /^Write it from my notes/ }), "Breton, 30");
    await user.click(screen.getByRole("button", { name: "Write it" }));
    await waitFor(async () => expect((await box()).value).toMatch(/^A Breton/));
    expect(server.player.active).toBe("Sellsword");
  });
});

describe("editing an NPC", () => {
  it("has the whole form in Basic", async () => {
    open("/people/lydia?tab=yours");
    for (const name of ["Background", "Knowledge", "Voice"]) expect(await screen.findByRole("heading", { level: 3, name })).toBeTruthy();
    for (const name of [/^Race/, /^Likes/, /^Always true/]) expect(screen.getByRole("textbox", { name })).toBeTruthy();
    expect(screen.getAllByRole("slider")).toHaveLength(10);
  });

  it("keeps a version, and puts the original back in the form", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    await user.type(await screen.findByRole("textbox", { name: /^Bio/ }), "Lydia the pirate.");
    await user.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByText("Lydia: saved");
    await user.click(await screen.findByRole("button", { name: "Save as version" }));
    await user.type(await screen.findByRole("textbox", { name: "Save as version: name" }), "Pirate{Enter}");
    expect((await screen.findByRole("button", { name: "Pirate" })).getAttribute("aria-pressed")).toBe("true");
    expect(server.people[0]!.own.bio).toBe("Lydia the pirate.");
    await user.click(screen.getByRole("button", { name: "Original" }));
    expect(screen.getByRole<HTMLTextAreaElement>("textbox", { name: /^Bio/ }).value).toBe("");
    expect(server.people[0]!.own.bio).toBe("Lydia the pirate.");
  });

  it("takes the levels of a kind of person, then one level of its own", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    await user.selectOptions(await screen.findByRole("combobox", { name: "Knows as much as" }), "mage");
    const magic = screen.getByRole<HTMLInputElement>("slider", { name: "Magic" });
    expect(magic.value).toBe("5");
    fireEvent.change(magic, { target: { value: "2" } });
    await user.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByText("Lydia: saved");
    expect(server.people[0]!.own).toMatchObject({ levels_like: "mage", levels: { magic: 2, daedra: 4 } });
  });

  it("fills the form from notes, and keeps what was always true", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    await user.type(await screen.findByRole("textbox", { name: /^Always true/ }), "Hates boats");
    await user.click(screen.getByRole("button", { name: "Let the AI fill this in" }));
    await user.click(await screen.findByRole("button", { name: "Write it" }));
    expect(await screen.findByText(/the AI guessed: the age/)).toBeTruthy();
    expect(screen.getByRole<HTMLTextAreaElement>("textbox", { name: /^Always true/ }).value).toBe("Hates boats\nCan swim");
    expect(server.people[0]!.own.bio).toBeUndefined();
  });

  it("says what is missing for someone you never talked to", async () => {
    open("/people/guard0");
    expect(await screen.findByText(/Talk to Whiterun Guard 1 once in the game/)).toBeTruthy();
    expect(screen.queryByRole("textbox", { name: /^What others say about them/ })).toBeNull();
  });
});

describe("setting up NPCs from your mods", () => {
  it("finds a follower, fills in name and voice, and goes on to the next one", async () => {
    const { server, user } = open("/people");
    await user.click(await screen.findByRole("button", { name: "Set up NPCs from your mods" }));
    await user.click(await screen.findByRole("button", { name: "Search my mods" }));
    await user.click(await screen.findByRole("button", { name: /^Inigo/ }));
    expect(screen.getByRole<HTMLInputElement>("textbox", { name: /^Name/ }).value).toBe("Inigo");
    expect(await screen.findByLabelText("The voice of Inigo from their mod")).toBeTruthy();
    expect(screen.getByText(/copies this voice from the game by itself the first time Inigo talks/)).toBeTruthy();
    await user.type(screen.getByRole("textbox", { name: /^Bio/ }), "A Khajiit with a past.");
    await user.click(screen.getByRole("button", { name: "Add and do the next one" }));
    expect(await screen.findByText(/Inigo is set up/)).toBeTruthy();
    expect(server.changes()).toContainEqual({ method: "POST", path: "people", body: { name: "Inigo", race: "", bio: "A Khajiit with a past.", voice: "InigoVoice" } });
    expect(screen.getByRole<HTMLInputElement>("textbox", { name: /^Name/ }).value).toBe("");
    await waitFor(() => expect(screen.getAllByText(/Already on your NPC list: opens their override/)).toHaveLength(2)); // Lydia, and now Inigo
  });

  it("lists NPCs with a shared voice apart, under their own list", async () => {
    const { user } = open("/people/new");
    await user.click(await screen.findByRole("button", { name: "Search my mods" }));
    await user.click(await screen.findByRole("button", { name: /^Uses a generic voice/ }));
    expect(screen.getByRole("button", { name: /^Guard 1/ })).toBeTruthy();
    expect(screen.queryByRole("button", { name: /^Ashe/ })).toBeNull();
  });
});

describe("NPCs you have not met", () => {
  it("are found by the search", async () => {
    const { user } = open("/people");
    await user.type(await screen.findByRole("searchbox", { name: "Search NPCs by name, memory or fact" }), "Serana");
    expect(await screen.findByRole("link", { name: /^Serana/ })).toBeTruthy();
  });

  it("get a bio from the top of the page: a name the game knows leads to their own page", async () => {
    const { user } = open("/people");
    await user.click(await screen.findByRole("button", { name: "Write a bio for any NPC" }));
    expect(await screen.findByRole("heading", { name: "Write a bio for any NPC" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Search my mods" })).toBeNull();
    await user.type(screen.getByRole("textbox", { name: /^Name/ }), "Serana");
    await user.click(await screen.findByRole("link", { name: "Open the page of Serana" }));
    expect(await screen.findByRole("heading", { name: "Serana" })).toBeTruthy();
  });
});

describe("an NPC's voice", () => {
  it("is in the Override tab without opening anything, with their mod's voice and a test line", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    await user.click(await screen.findByRole("button", { name: "Search my mods" }));
    await user.click(await screen.findByRole("button", { name: "Use this voice for Lydia" }));
    expect(await screen.findByText(/Lydia gets this voice when you save/)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Hear a test line" }));
    await waitFor(() => expect(server.changes()).toContainEqual({ method: "POST", path: "test/voice", body: { voice: "LydiaModVoice" } }));
    await user.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByText("Lydia: saved");
    expect(server.people[0]!.own.voice).toBe("LydiaModVoice");
  });

  it("is given to XTTS only after the player says they may use it", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    server.state.voice.service = "XTTS";
    await user.click(await screen.findByRole("button", { name: "Search my mods" }));
    const give = await screen.findByRole("button", { name: "Give this voice to XTTS" });
    expect((give as HTMLButtonElement).disabled).toBe(true);
    await user.click(screen.getByRole("checkbox", { name: "I may use this voice" }));
    await user.click(give);
    expect(await screen.findByText("XTTS has this voice.")).toBeTruthy();
    expect(screen.getByText("C:\\XTTS\\speakers\\en\\lydiamodvoice\\lydiamodvoice.wav")).toBeTruthy();
    expect(screen.getByText("lydiamodvoice", { selector: "b" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Take it out of XTTS" }));
    await waitFor(() => expect(server.changes().at(-1)).toMatchObject({ method: "DELETE", path: "mod-voices/install" }));
  });
});

describe("XTTS", () => {
  it("takes a name of the player's own for a voice, and says that name is the one to pick", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    server.state.voice.service = "XTTS";
    await user.click(await screen.findByRole("button", { name: "Search my mods" }));
    await user.type(await screen.findByRole("textbox", { name: /^Name this voice/ }), "Raspy elf");
    await user.click(screen.getByRole("checkbox", { name: "I may use this voice" }));
    await user.click(screen.getByRole("button", { name: "Give this voice to XTTS" }));
    expect(await screen.findByText("raspyelf", { selector: "b" })).toBeTruthy();
    expect(screen.getByText(/That is the name you gave it/)).toBeTruthy();
    expect(server.changes()).toContainEqual({ method: "POST", path: "mod-voices/install", body: { voice: "LydiaModVoice", allowed: true, replace: false, name: "Raspy elf" } });
    await user.click(screen.getByRole("button", { name: "Use this voice for Lydia" }));
    expect(await screen.findByText(/Lydia gets this voice when you save/)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Take it out of XTTS" }));
    await waitFor(() => expect(server.asked.filter(({ method }) => method === "DELETE").map(({ query }) => query.get("voice"))).toEqual(["raspyelf"]));
  });

  it("offers to replace a voice of the same name before anything is tried", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    server.state.voice.service = "XTTS";
    await user.click(await screen.findByRole("button", { name: "Search my mods" }));
    expect(await screen.findByRole("checkbox", { name: "Replace it" })).toBeTruthy();
    expect(screen.getByText(/XTTS already has a voice of its own named lydiamodvoice/)).toBeTruthy();
  });

  it("asks for its folder, says whether it is there, and leaves out what other services need", async () => {
    const { user } = open("/voice");
    expect(await screen.findByText(/Copy the game's voices/)).toBeTruthy();
    await user.selectOptions(screen.getByRole("combobox", { name: "Voice service" }), "XTTS (free)");
    const folder = await screen.findByRole("textbox", { name: "XTTS folder" });
    expect(screen.getByText("Not set yet.")).toBeTruthy();
    await waitFor(() => expect(screen.queryByText(/Copy the game's voices/)).toBeNull());
    await user.type(folder, "D:/Tools/Nothing{Enter}");
    expect(await screen.findByText(/There is no such folder on this PC/)).toBeTruthy();
    await user.clear(folder);
    await user.type(folder, "D:/Tools/XTTS{Enter}");
    expect(await screen.findByText("Found on this PC.")).toBeTruthy();
  });
});

describe("what NPCs heard and remember", () => {
  it("can be told and taken away", async () => {
    const { server, user } = open("/people/lydia?tab=knows");
    await user.click(await screen.findByRole("button", { name: "Tell them: Nazeem was robbed" }));
    await screen.findByText("Lydia knows it now");
    await user.click(await screen.findByRole("button", { name: "Make them forget it: Nazeem was robbed" }));
    await screen.findByText("Lydia forgot it");
    expect(server.people[0]!.news[1]!.knows).toBe(false);
  });

  it("is wiped for everyone only after a second click", async () => {
    const { server, user } = open("/memories");
    await user.click(await screen.findByRole("button", { name: "Make every NPC forget" }));
    expect(server.changes()).toEqual([]);
    await user.click(screen.getByRole("button", { name: "Yes, wipe them" }));
    expect(await screen.findByText("Nobody remembers you yet")).toBeTruthy();
    expect(server.people.every(({ memories }) => memories.length === 0)).toBe(true);
  });
});

describe("the search bar", () => {
  it("finds a memory, a choice and a setting, and goes back when cleared", async () => {
    const { user } = open("/people");
    const box = screen.getByRole("searchbox", { name: "Search NPCs, memories and settings" });
    await user.type(box, "troll");
    expect(await screen.findByText("Dova and I fought a frost troll on the steps to High Hrothgar.")).toBeTruthy();

    await user.clear(box);
    await heading("NPCs");
    await user.type(box, "debt");
    expect(await screen.findByRole("checkbox", { name: "Debts you type are real" })).toBeTruthy();

    await user.clear(box);
    await user.type(box, "ptt");
    await user.click(await screen.findByRole("button", { name: "Show them" }));
    expect(await screen.findByRole("checkbox", { name: "Enable PTT" })).toBeTruthy();
  });

  it("says so when nothing fits", async () => {
    const { user } = open("/");
    await user.type(screen.getByRole("searchbox"), "xyzzy");
    expect(await screen.findByText(/Nothing found/)).toBeTruthy();
  });
});

describe("links to a person", () => {
  it("opens the tab that the address names", async () => {
    open("/people/lydia?tab=remembers");
    expect(await screen.findByText("Dova and I fought a frost troll on the steps to High Hrothgar.")).toBeTruthy();
  });

  it("lead from a memory found by the search to what the person remembers", async () => {
    open("/search?q=troll");
    expect((await screen.findByRole("link", { name: "Lydia" })).getAttribute("href")).toBe("#/people/lydia?tab=remembers");
  });
});

describe("the settings of a page", () => {
  it("can be filtered across all groups", async () => {
    localStorage.setItem("lw.mode", "advanced");
    const { user } = open("/ai");
    await user.type(await screen.findByRole("searchbox", { name: "Filter the settings of this page" }), "summary model");
    expect(await screen.findByText("Summary Model")).toBeTruthy();
    expect(screen.queryByText("Multi-NPC Model")).toBeNull();
  });

  it("has no filter box for a few settings", async () => {
    localStorage.setItem("lw.mode", "advanced");
    open("/language");
    expect(await screen.findByText("End Conversation Keyword(s)")).toBeTruthy();
    expect(screen.queryByRole("searchbox", { name: "Filter the settings of this page" })).toBeNull();
  });

  it("does not list again what the page shows above it", async () => {
    localStorage.setItem("lw.mode", "advanced");
    open("/microphone");
    expect(await screen.findByText("Mantella's settings for this page are all shown above.")).toBeTruthy();
    expect(within(screen.getByRole("main")).getAllByText(/^(Push-to-talk|Enable PTT)$/, { selector: "b" })).toHaveLength(1);
  });

  it("says why a page has none, instead of an empty block", async () => {
    localStorage.setItem("lw.mode", "advanced");
    const { server } = open("/language");
    server.when(({ path }) => (path === "settings" ? { status: 200, body: { items: [], total: 0 } } : undefined));
    expect(await screen.findByText("Mantella has no settings for this page in the version you have.")).toBeTruthy();
  });
});

describe("the ? of a row", () => {
  it("names the row it stands in", async () => {
    open("/ai");
    expect(await screen.findByRole("button", { name: "What is Model?" })).toBeTruthy();
    expect(await screen.findByRole("button", { name: "What is Sentences per answer?" })).toBeTruthy();
    cleanup();
    open("/voice");
    expect(await screen.findByRole("button", { name: "What is Voice service?" })).toBeTruthy();
  });
});

describe("what a person knows", () => {
  it("only speaks of unticking when something can be unticked", async () => {
    const { server } = open("/people/lydia?tab=knows");
    expect(await screen.findByText(/Untick one to make Lydia forget it/)).toBeTruthy();
    cleanup();
    for (const fact of server.people[0]!.facts) fact.can_change = false;
    render(<App />);
    expect(await screen.findAllByText(/Cannot be unticked/)).toHaveLength(2);
    expect(screen.queryByText(/Untick one/)).toBeNull();
  });
});

describe("which save is shown", () => {
  const loadInGame = async (server: ReturnType<typeof startServer>, id: string, name: string) => {
    Object.assign(server.state, { newest: id, world: id, worlds: [{ id: "dova", name: "Dova" }, { id, name }] });
    window.dispatchEvent(new Event("visibilitychange")); // back from the game: the page asks again
    await screen.findByText(`Now showing ${name}.`);
  };
  const worldsOf = (server: ReturnType<typeof startServer>, from = 0) =>
    server.asked.slice(from).filter(({ path }) => path !== "state").map(({ query }) => query.get("world"));

  it("names the save in every call", async () => {
    const { server } = open("/people/lydia?tab=remembers");
    await screen.findByText("Dova and I fought a frost troll on the steps to High Hrothgar.");
    const calls = server.asked.filter(({ path }) => path.startsWith("people"));
    expect(calls.length).toBeGreaterThan(0);
    expect(calls.every(({ query }) => query.get("world") === "dova")).toBe(true);
  });

  it("goes along when another save is loaded, and drops a text that was open", async () => {
    const { server, user } = open("/people/lydia?tab=remembers");
    await user.click(await screen.findByRole("button", { name: "Add a memory" }));
    await user.type(await screen.findByRole("textbox", { name: "What Lydia remembers" }), "Only for Dova");
    await loadInGame(server, "nyri", "Nyri");
    const after = server.asked.length;

    expect(screen.queryByDisplayValue("Only for Dova")).toBeNull();
    await waitFor(() => expect(window.location.hash).toBe("#/people"));
    await user.click(screen.getByRole("link", { name: "World" }));
    await user.click(screen.getByRole("link", { name: "Deals" }));
    await screen.findByText("You owe Belethor 250 gold");
    expect(new Set(worldsOf(server, after))).toEqual(new Set(["nyri"]));
    expect(server.changes()).toEqual([]);
  });

  it("does not offer the unsaved version of a person to the same name in another save", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    await user.type(await screen.findByRole("textbox", { name: /^Bio/ }), "Hates boats.");
    await loadInGame(server, "nyri", "Nyri");
    window.location.hash = "#/people/lydia?tab=yours";
    const bio = await screen.findByRole<HTMLTextAreaElement>("textbox", { name: /^Bio/ });
    expect(bio.value).toBe("");
  });

  it("does not write a failed change of one save into another", async () => {
    const { server, user } = open("/people/lydia?tab=remembers");
    server.when(({ method }) => (method === "GET" ? undefined : "closed"));
    await user.click((await screen.findAllByRole("button", { name: /^Forget:/ }))[0]!);
    const retry = await screen.findByRole("button", { name: "Try again" });
    server.when(null);
    await loadInGame(server, "nyri", "Nyri");
    const before = server.changes().length;
    await user.click(retry);
    expect(await screen.findByText(/It belongs to another character/)).toBeTruthy();
    expect(server.changes()).toHaveLength(before);
  });

  it("stays on an older save the player picked", async () => {
    const server = startServer();
    server.state.worlds = [{ id: "dova", name: "Dova" }, { id: "old", name: "Old" }];
    render(<App />);
    const user = userEvent.setup();
    await user.selectOptions(await screen.findByRole("combobox", { name: "Character" }), "old");
    await waitFor(() => expect(worldsOf(server).at(-1)).toBe("old"));
    window.dispatchEvent(new Event("visibilitychange"));
    await waitFor(() => expect(screen.getByRole<HTMLSelectElement>("combobox", { name: "Character" }).value).toBe("old"));
    expect(screen.queryByText(/Now showing/)).toBeNull();
  });

  it("keeps the first start open when a new player gets the first save", async () => {
    const server = startServer();
    Object.assign(server.state, { newest: null, world: null, worlds: [] });
    window.location.hash = "#/first-start";
    render(<App />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Skip" }));
    Object.assign(server.state, { newest: "dova", world: "dova", worlds: [{ id: "dova", name: "Dova" }] });
    window.dispatchEvent(new Event("visibilitychange"));
    await waitFor(() => expect(getWorld()).toBe("dova"));
    expect(screen.queryByLabelText("Key for Claude (Anthropic)")).toBeNull();
  });
});

describe("when something is not there", () => {
  it("says that Mantella is closed, and keeps the page", async () => {
    open("/deals", () => "closed");
    expect((await screen.findByRole("alert")).textContent).toContain("Mantella is not running.");
    expect(await heading("Deals")).toBeTruthy();
  });

  it("offers to try again after an error", async () => {
    const { server, user } = open("/love", ({ path }) => (path === "love" ? { status: 404, body: { error: "The save could not be read." } } : undefined));
    await screen.findByText("The save could not be read.");
    server.when(null);
    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Engaged. Wedding in 4 days, in Riften")).toBeTruthy();
  });

  it("opens the first start by itself for a new player without a key", async () => {
    localStorage.removeItem("lw.started");
    window.location.hash = "#/";
    const server = startServer();
    server.state.ai.key = "missing";
    render(<App />);
    await heading("First start");
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText("Key for Claude (Anthropic)"), "test-key");
    await user.click(screen.getByRole("button", { name: "Save" }));
    await user.click(await screen.findByRole("button", { name: "Check" }));
    expect(await screen.findByText(/sworn to carry your burdens/)).toBeTruthy();
  });

  it("says where a key for Claude comes from and saves it for that service", async () => {
    window.location.hash = "#/ai";
    const server = startServer();
    Object.assign(server.state.ai, { service: "Claude (Anthropic)", key: "missing" });
    render(<App />);
    await heading("AI model (LLM)");
    const user = userEvent.setup();
    expect((await screen.findByRole("link", { name: "platform.claude.com" })).getAttribute("href")).toBe("https://platform.claude.com");
    await user.click(screen.getByRole("button", { name: "Add: API key" }));
    expect(screen.getByRole("link", { name: "platform.claude.com/settings/keys" }).getAttribute("href")).toBe("https://platform.claude.com/settings/keys");
    await user.click(screen.getByRole("button", { name: "Close: API key" }));
    expect(screen.queryByRole("combobox", { name: "AI service" })).toBeNull(); // Claude is the only service: nothing to pick
    await user.click(screen.getByRole("button", { name: "Add: API key" }));
    await user.type(screen.getByLabelText("Key for Claude (Anthropic)"), "test-key");
    await user.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() => expect(server.changes()).toContainEqual({ method: "PUT", path: "key", body: { service: "Claude (Anthropic)", key: "test-key" } }));
  });
});
