import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { App } from "../src/App";
import { modelNote } from "../src/pages/ai/services";
import { speechServiceNote } from "../src/pages/microphone/notes";
import { voiceServiceNote, voiceTestHelp } from "../src/pages/voice/notes";
import { startServer } from "./server";

function open(path: string) {
  window.location.hash = `#${path}`;
  const server = startServer();
  render(<App />);
  return { server, user: userEvent.setup() };
}

describe("notes on models and services", () => {
  it("say what a Claude model is like, whatever its version", () => {
    expect(modelNote("claude-haiku-5-5")).toMatch(/fastest and cheapest/);
    expect(modelNote("claude-opus-4-1-20250805")).toMatch(/slowest and the dearest/);
  });

  it("say nothing about a model or service they do not know", () => {
    expect(modelNote("my-own-model")).toBe("");
    expect(voiceServiceNote("xVASynth")).toBe("");
    expect(speechServiceNote("")).toBe("");
  });

  it("go by the start of the service's name, as Mantella writes it", () => {
    expect(voiceServiceNote("Pocket TTS (free)")).toMatch(/usual pick/);
    expect(voiceServiceNote("XTTS (free)")).toMatch(/NVIDIA/);
    expect(speechServiceNote("Moonshine (free)")).toMatch(/English only/);
  });

  it("tell what to do after a failed voice test, by where XTTS runs", () => {
    expect(voiceTestHelp("XTTS (free)", true)).toMatch(/XTTS folder/);
    expect(voiceTestHelp("XTTS (free)", false)).toMatch(/address above/);
    expect(voiceTestHelp("Piper (free)", true)).toMatch(/another voice service/);
  });
});

describe("the voice test", () => {
  it("says why it failed and what to do", async () => {
    const { server, user } = open("/voice");
    server.when(({ path }) => (path === "test/voice" ? { status: 200, body: { ok: false, text: "Pocket TTS could not speak.", seconds: null } } : undefined));
    await user.click(await screen.findByRole("button", { name: "Test: Sample line" }));
    expect(await screen.findByText(/^Pocket TTS could not speak\. To keep playing meanwhile, pick another voice service above\.$/)).toBeTruthy();
  });

  it("gives no advice when it worked", async () => {
    const { user } = open("/voice");
    await user.click(await screen.findByRole("button", { name: "Test: Sample line" }));
    expect(await screen.findByText(/^You should have heard Lydia\. 0\.8 seconds$/)).toBeTruthy();
    expect(screen.queryByText(/pick another voice service above/)).toBeNull();
  });
});

describe("the AI model page", () => {
  it("says what the model in use is like, and where else speed and cost are set", async () => {
    open("/ai");
    expect(await screen.findByText(/Sonnet: richer answers/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Model per task" }).getAttribute("href")).toBe("#/jobs");
  });
});

describe("the microphone page", () => {
  it("asks for the talk key only while push-to-talk is ticked", async () => {
    const { user } = open("/microphone");
    const tick = await screen.findByRole("checkbox", { name: "Push-to-talk" });
    const ticked = (tick as HTMLInputElement).checked;
    expect(Boolean(screen.queryByRole("textbox", { name: "Talk key" }))).toBe(ticked);
    await user.click(tick);
    expect(Boolean(await screen.findByRole("textbox", { name: "Talk key" }).catch(() => null))).toBe(!ticked);
  });
});
