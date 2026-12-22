import { render, screen, within } from "@testing-library/react";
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

describe("the language model page", () => {
  it("says what the model in use is like, and where else speed and cost are set", async () => {
    open("/ai");
    expect(await screen.findByText(/Sonnet: richer answers/)).toBeTruthy();
    expect(within(screen.getByRole("main")).getByRole("link", { name: "Model per task" }).getAttribute("href")).toBe("#/jobs");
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

it("previews reply limits without a request and undoes the available limits", async () => {
  const { server, user } = open("/ai");
  await user.selectOptions(await screen.findByLabelText("Reply preset"), "Brief");
  expect(server.changes()).toEqual([]);
  await user.click(screen.getByRole("button", { name: "Apply preset" }));
  await user.click(await screen.findByRole("button", { name: "Undo" }));
  expect(server.changes().map(change => change.body)).toEqual([
    { values: { max_response_sentences_single: 2 } },
    { values: { max_response_sentences_single: 4 } },
  ]);
});

it("previews and applies a complete context budget", async () => {
  const { server, user } = open("/told");
  await user.selectOptions(await screen.findByLabelText("Context preset"), "Compact");
  expect(server.changes()).toEqual([]);
  await user.click(screen.getByRole("button", { name: "Apply preset" }));
  await screen.findByText("Context preset: saved");
  expect(server.changes()[0]).toMatchObject({ path: "limits", body: { close: 750, others: 200, facts: 150, most: 1000 } });
});

it("previews task assignments and only updates models that differ", async () => {
  const { server, user } = open("/jobs");
  await user.selectOptions(await screen.findByLabelText("Task preset"), "Use main model");
  expect(server.changes()).toEqual([]);
  await user.click(screen.getByRole("button", { name: "Apply preset" }));
  await screen.findByText("Task preset: saved");
  expect(server.changes()[0]?.body).toEqual({ values: {
    game_master_llm_api: "Claude (Anthropic)", game_master_model: "claude-sonnet-5-5",
    summary_llm_api: "Claude (Anthropic)", summary_model: "claude-sonnet-5-5",
  } });
});

it("shows optional gameplay links after setup without changing settings", async () => {
  const { user, server } = open("/first-start");
  for (const name of ["Skip", "Skip", "Got it", "Got it", "Finish"]) {
    await user.click(await screen.findByRole("button", { name }));
  }
  for (const [name, path] of [["NPC actions", "/actions"], ["Conversation events", "/events"], ["Memory budget", "/told"], ["Reply length", "/ai"]] as const) {
    expect(screen.getByRole("link", { name }).getAttribute("href")).toBe("#" + path);
  }
  expect(server.changes()).toEqual([]);
});

it("previews single and group limits together and cancels without writing", async () => {
  const { server, user } = open("/ai");
  const length = server.settings.find(item => item.id === "max_response_sentences_single")!;
  server.settings.push({ ...length, id: "max_response_sentences_multi", value: 12 });
  await user.selectOptions(await screen.findByLabelText("Reply preset"), "Detailed");
  expect(await screen.findByText(/Group .*12 .*16 sentences/)).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Cancel" }));
  expect(screen.queryByRole("button", { name: "Apply preset" })).toBeNull();
  expect(server.changes()).toEqual([]);
});
