import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { App } from "../src/App";
import { startServer } from "./server";

function open(path: string, change?: (server: ReturnType<typeof startServer>) => void) {
  window.location.hash = `#${path}`;
  const server = startServer();
  change?.(server);
  render(<App />);
  return { server, user: userEvent.setup() };
}

/** The line of one part in the "Ready to talk" box. */
async function line(name: string) {
  const row = (await screen.findByText(name, { selector: "b" })).closest(".row");
  if (!row) throw new Error(`No line named ${name} on Home`);
  return row as HTMLElement;
}

describe("Home, Ready to talk", () => {
  it("shows the game, the AI model, the voices and the microphone, before the journal", async () => {
    open("/");
    expect((await line("Game")).textContent).toContain("Connected, playing Dova");
    expect((await line("AI model (LLM)")).textContent).toContain("claude-sonnet-5-5");
    expect((await line("Voices (TTS)")).textContent).toContain("Pocket TTS (free, can copy NPCs' own voices, custom followers too)");
    expect((await line("Microphone (STT)")).textContent).toContain("Off: you type your lines. To speak, switch it on in the game");
    const boxes = [...document.querySelectorAll("section.box")].map((box) => box.getAttribute("data-row"));
    expect(boxes).toEqual(["Ready to talk", "Journal"]);
  });

  it("keeps the model's name beside a test result, and the LLM page shows the result too", async () => {
    const { user } = open("/");
    await user.click(await screen.findByRole("button", { name: "Test: AI model (LLM)" }));
    expect(await screen.findByText(/^claude-sonnet-5-5\. "I am sworn to carry your burdens\." 1\.1 seconds$/)).toBeTruthy();

    await user.click(within(screen.getByRole("navigation", { name: "Pages" })).getByRole("link", { name: "AI and voice" }));
    expect(await screen.findByText(/^"I am sworn to carry your burdens\." 1\.1 seconds$/)).toBeTruthy();
  });

  it("says what to do when the voices fail their test, and keeps the service name", async () => {
    const { server, user } = open("/");
    server.when(({ path }) => (path === "test/voice" ? { status: 200, body: { ok: false, text: "The voice service did not answer.", seconds: null } } : undefined));
    await user.click(await screen.findByRole("button", { name: "Test: Voices (TTS)" }));
    const voices = await line("Voices (TTS)");
    expect(await within(voices).findByText(/Pocket TTS \(free, can copy NPCs' own voices, custom followers too\)\. The voice service did not answer\. If Mantella just started/)).toBeTruthy();
    expect(within(voices).getByRole("link", { name: "Voices (TTS) page" }).getAttribute("href")).toBe("#/voice");
    expect(voices.querySelector(".bad")).toBeTruthy();
  });

  it("puts the fix for a missing API key in the AI model line, in red", async () => {
    open("/", (server) => { server.state.ai.key = "missing"; });
    const ai = await line("AI model (LLM)");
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
    open("/", (server) => { server.state.mic.on = null; });
    expect((await line("Microphone (STT)")).textContent).toContain("Shown after your first talk in the game.");
  });

  it("shows a microphone that is on in green", async () => {
    open("/", (server) => { server.state.mic.on = true; });
    const mic = await line("Microphone (STT)");
    expect(mic.textContent).toContain("On: you speak your lines.");
    expect(mic.querySelector(".ok")).toBeTruthy();
  });
});

describe("Home, Journal", () => {
  it("marks only what is late in red", async () => {
    open("/");
    expect((await screen.findByText("Has not slept for two nights")).className).toBe("soon");
  });

  it("says how the journal fills when it is empty", async () => {
    open("/", (server) => server.when(({ path }) => (path === "today" ? { status: 200, body: { items: [] } } : undefined)));
    expect(await screen.findByText(/^Nothing waits for you yet\./)).toBeTruthy();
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
    expect(await screen.findByText("Skipped. You can test it later on Home, under Ready to talk.")).toBeTruthy();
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
