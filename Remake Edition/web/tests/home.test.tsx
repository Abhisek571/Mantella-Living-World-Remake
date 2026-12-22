import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../src/App";
import { verdictOf } from "../src/pages/today/verdict";
import { startServer } from "./server";

function open(path: string, change?: (server: ReturnType<typeof startServer>) => void) {
  window.location.hash = `#${path}`;
  const server = startServer();
  change?.(server);
  render(<App />);
  return { server, user: userEvent.setup() };
}

/** The line of one part in the "Conversation status" box. */
async function line(name: string) {
  const row = (await screen.findByText(name, { selector: "b" })).closest(".row");
  if (!row) throw new Error(`No line named ${name} on Home`);
  return row as HTMLElement;
}

async function showChecks(user: ReturnType<typeof userEvent.setup>) {
  const toggle = await screen.findByRole("button", { name: "Checks and tests" });
  await user.click(toggle);
  return toggle;
}

describe("Home, Conversation status", () => {
  it("keeps the player and last checks visible with diagnostics collapsed", async () => {
    const { user } = open("/");
    expect(await screen.findByText("Playing as Dova")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Test: Language model (LLM)" })).toBeNull();
    const toggle = await showChecks(user);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    await user.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    expect(screen.getByText("Model and voice untested")).toBeTruthy();
  });

  it("shows the game, the language model, the voices and the microphone, before the journal", async () => {
    const { user } = open("/");
    await showChecks(user);
    expect((await line("Game")).textContent).toContain("Connected, playing Dova");
    expect((await line("Language model (LLM)")).textContent).toContain("claude-sonnet-5-5");
    expect((await line("Voices (TTS)")).textContent).toContain("Pocket TTS (free, can copy NPCs' own voices, custom followers too)");
    expect((await line("Microphone (STT)")).textContent).toContain("Off: you type your lines. To speak, switch it on in the game");
    const boxes = [...document.querySelectorAll("section.box")].map((box) => box.getAttribute("data-row"));
    expect(boxes).toEqual(["Conversation status", "Journal", "Latest news", "Your followers", "Last talks", "How NPCs feel about you", "Bounties"]);
  });

  it("keeps the model's name beside a test result, and the LLM page shows the result too", async () => {
    const { user } = open("/");
    await showChecks(user);
    await user.click(await screen.findByRole("button", { name: "Test: Language model (LLM)" }));
    expect(await screen.findByText(/^claude-sonnet-5-5\. "I am sworn to carry your burdens\." 1\.1 seconds$/)).toBeTruthy();

    await user.click(within(screen.getByRole("navigation", { name: "Pages" })).getByRole("link", { name: "Language model (LLM)" }));
    expect(await screen.findByText(/^"I am sworn to carry your burdens\." 1\.1 seconds$/)).toBeTruthy();
  });

  it("keeps the result visible when retrying a previously failed check", async () => {
    sessionStorage.setItem("lw.test.ai", JSON.stringify({ ok: false, text: "Failed", seconds: null }));
    const { user } = open("/");
    await user.click(await screen.findByRole("button", { name: "Test: Language model (LLM)" }));
    expect(await screen.findByText("Model passed, voice untested")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Checks and tests" }).getAttribute("aria-expanded")).toBe("true");
  });

  it("says what to do when the voices fail their test, and keeps the service name", async () => {
    const { server, user } = open("/");
    server.when(({ path }) => (path === "test/voice" ? { status: 200, body: { ok: false, text: "The voice service did not answer.", seconds: null } } : undefined));
    await showChecks(user);
    await user.click(await screen.findByRole("button", { name: "Test: Voices (TTS)" }));
    const voices = await line("Voices (TTS)");
    expect(await within(voices).findByText(/Pocket TTS \(free, can copy NPCs' own voices, custom followers too\)\. The voice service did not answer\. If Mantella just started/)).toBeTruthy();
    expect(within(voices).getByRole("link", { name: "Voices (TTS) page" }).getAttribute("href")).toBe("#/voice");
    expect(voices.querySelector(".bad")).toBeTruthy();
  });

  it("puts the fix for a missing API key in the language model line, in red", async () => {
    open("/", (server) => { server.state.ai.key = "missing"; });
    const ai = await line("Language model (LLM)");
    expect(ai.textContent).toContain("No API key yet, so no NPC can answer.");
    expect(ai.querySelector(".bad")).toBeTruthy();
    expect(within(ai).getByRole("link", { name: "Add the API key" }).getAttribute("href")).toBe("#/ai");
    expect(within(ai).queryByRole("button", { name: /^Test/ })).toBeNull();
  });

  it("tells how to start the game when it is not connected, without red", async () => {
    open("/", (server) => { server.state.game.connected = false; });
    const game = await line("Game");
    expect(game.textContent).toContain("Not connected. Start Skyrim from your mod manager and load a save.");
    expect(game.querySelector(".bad")).toBeNull();
  });

  it("says the microphone state is unknown before the first talk", async () => {
    const { user } = open("/", (server) => { server.state.mic.on = null; });
    await showChecks(user);
    expect((await line("Microphone (STT)")).textContent).toContain("Shown after your first talk in the game.");
  });

  it("shows a microphone that is on in green", async () => {
    const { user } = open("/", (server) => { server.state.mic.on = true; });
    await showChecks(user);
    const mic = await line("Microphone (STT)");
    expect(mic.textContent).toContain("On: you speak your lines.");
    expect(mic.querySelector(".ok")).toBeTruthy();
  });
});

describe("Home, whether NPCs can answer", () => {
  const verdict = (server: ReturnType<typeof startServer>, ai: boolean | null = null, voice: boolean | null = null) => verdictOf(server.state, ai, voice);

  it("names the first thing that keeps NPCs from answering", () => {
    const server = startServer();
    expect(verdict(server)).toEqual({ text: "Model and voice untested", tone: "num" });
    expect(verdict(server, true)).toEqual({ text: "Model passed, voice untested", tone: "num" });
    expect(verdict(server, null, true)).toEqual({ text: "Voice passed, model untested", tone: "num" });
    expect(verdict(server, null, false)).toEqual({ text: "Voice failed, model untested", tone: "soon" });
    expect(verdict(server, true, true)).toEqual({ text: "Model and voice passed their last tests", tone: "ok" });
    expect(verdict(server, true, false)).toEqual({ text: "NPCs can answer, but without a voice", tone: "soon" });
    server.state.game.connected = false;
    expect(verdict(server, true, false)).toEqual({ text: "Not ready: start Skyrim", tone: "soon" });
    expect(verdict(server, false)).toEqual({ text: "Not ready: the language model does not answer", tone: "bad" });
    server.state.ai.key = "missing";
    expect(verdict(server)).toEqual({ text: "Not ready: add an API key", tone: "bad" });
  });

  it("changes the verdict when a test fails", async () => {
    const { server, user } = open("/");
    expect((await screen.findByText("Model and voice untested")).className).toBe("verdict num");
    server.when(({ path }) => (path === "test/ai" ? { status: 200, body: { ok: false, text: "The key was refused.", seconds: null } } : undefined));
    await showChecks(user);
    await user.click(await screen.findByRole("button", { name: "Test: Language model (LLM)" }));
    expect((await screen.findByText("Not ready: the language model does not answer")).className).toBe("verdict bad");
  });
});

describe("Home, Journal", () => {
  it("marks only what is late in red", async () => {
    open("/");
    expect((await screen.findByText("Has not slept for two nights")).className).toBe("soon");
    expect((await screen.findByText("Wants his 250 gold back in 3 days")).className).toBe("");
  });

  it("says how the journal fills when it is empty", async () => {
    open("/", (server) => server.when(({ path }) => (path === "today" ? { status: 200, body: { items: [] } } : undefined)));
    expect(await screen.findByText(/^Nothing waits for you yet\./)).toBeTruthy();
  });
});

describe("Home, your people", () => {
  const box = async (name: string) => within((await screen.findByRole("heading", { level: 3, name })).closest("section")!);

  it("says what is wrong with a follower, and else where they are", async () => {
    open("/");
    const party = await box("Your followers");
    expect((await party.findByText("Has not slept for two nights. Is hungry")).className).toBe("soon");
    expect(party.getByText("Travels with you").className).toBe("");
    expect(party.getByRole("link", { name: "Lydia" }).getAttribute("href")).toBe("#/people/lydia");
  });

  it("lists the five NPCs you talked to last", async () => {
    open("/");
    const talks = await box("Last talks");
    expect(await talks.findByText("Housecarl, Whiterun")).toBeTruthy();
    expect(talks.getByRole("link", { name: "Lydia" }).getAttribute("href")).toBe("#/people/lydia?tab=remembers");
    expect(talks.getAllByText(/^Day \d+$/)).toHaveLength(5);
  });

  it("says so when there is nobody yet", async () => {
    open("/", (server) => server.when(({ path }) => {
      if (path === "companions") return { status: 200, body: { items: [], plan: [], plan_ends: null } };
      return path === "people" ? { status: 200, body: { items: [], total: 0 } } : undefined;
    }));
    expect(await screen.findByText("Nobody travels with you right now.")).toBeTruthy();
    expect(await screen.findByText("You have not talked to anyone yet.")).toBeTruthy();
  });
});

describe("Home, the world", () => {
  const box = async (name: string) => within((await screen.findByRole("heading", { level: 3, name })).closest("section")!);

  it("shows the news, who likes you and only the holds that want gold", async () => {
    open("/", (server) => server.when(({ path }) => (path === "deals"
      ? { status: 200, body: { debts: [], bounties: [{ hold: "Whiterun", gold: 80 }, { hold: "The Rift", gold: 0 }], jobs: [], safekeeping: [] } }
      : undefined)));
    expect(await (await box("Latest news")).findByText("Valtheim Towers cleared")).toBeTruthy();
    expect((await (await box("How NPCs feel about you")).findByRole("link", { name: "Lydia" })).getAttribute("href")).toBe("#/people/lydia");
    const bounties = await box("Bounties");
    expect((await bounties.findByText("80 gold bounty")).className).toBe("bad");
    expect(bounties.queryByText("The Rift")).toBeNull();
  });

  it("says so when nothing happened, nobody has an opinion and no hold wants gold", async () => {
    open("/", (server) => server.when(({ path }) => {
      if (path === "news") return { status: 200, body: { items: [], total: 0 } };
      if (path === "love") return { status: 200, body: { spouse: [], plans: [], standing: [] } };
      return path === "deals" ? { status: 200, body: { debts: [], bounties: [], jobs: [], safekeeping: [] } } : undefined;
    }));
    expect(await screen.findByText(/^No news yet\./)).toBeTruthy();
    expect(await screen.findByText("Nobody has made up their mind about you yet.")).toBeTruthy();
    expect((await screen.findByText("No bounty")).className).toBe("ok");
  });
});

describe("the guide", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("opens and closes with the button of the page, and stays open for the next visit", async () => {
    vi.stubGlobal("innerWidth", 1440);
    const { user } = open("/");
    await screen.findByRole("heading", { level: 1, name: /^Day 43/ }); // before it, the page still loads and is drawn anew
    expect(screen.queryByText("What is going on in your save")).toBeNull();
    await user.click(await screen.findByRole("button", { name: "How this page works" }));
    expect(screen.getByRole("heading", { level: 2, name: "What is going on in your save" })).toBeTruthy();
    expect(localStorage.getItem("lw.guide")).toBe("open");

    await user.keyboard("{Escape}");
    expect(screen.queryByText("What is going on in your save")).toBeNull();
    expect(localStorage.getItem("lw.guide")).toBe("closed");
  });

  it("does not cover the page by itself on a small screen", async () => {
    vi.stubGlobal("innerWidth", 390);
    localStorage.setItem("lw.guide", "open");
    open("/");
    await screen.findByRole("button", { name: "How this page works" });
    expect(screen.queryByText("What is going on in your save")).toBeNull();
  });
});

describe("First start", () => {
  it("says what to do when the voice test fails, and lets the player skip it", async () => {
    const { server, user } = open("/first-start");
    server.when(({ path }) => (path === "test/voice" ? { status: 200, body: { ok: false, text: "The voice service did not answer.", seconds: null } } : undefined));
    await user.click(await screen.findByRole("button", { name: "Check" }));
    await user.click(await screen.findByRole("button", { name: "Next" }));
    await user.click(await screen.findByRole("button", { name: "Play it" }));
    expect(await screen.findByText(/The voice service did not answer\. If Mantella just started/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Skip" }));
    expect(await screen.findByText("Skipped. You can test it later on Home, under Conversation status.")).toBeTruthy();
  });

  it("ends with a button that goes to Home", async () => {
    const { user } = open("/first-start");
    await user.click(await screen.findByRole("button", { name: "Check" }));
    await user.click(await screen.findByRole("button", { name: "Next" }));
    await user.click(await screen.findByRole("button", { name: "Play it" }));
    await user.click(await screen.findByRole("button", { name: "Next" }));
    await user.click(screen.getByRole("button", { name: "Got it" }));
    await user.click(screen.getByRole("button", { name: "Got it" }));
    await user.click(await screen.findByRole("button", { name: "Finish" }));
    await user.click(screen.getByRole("button", { name: "Go to Home" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Day 43, evening, Whiterun" })).toBeTruthy();
  });
});
