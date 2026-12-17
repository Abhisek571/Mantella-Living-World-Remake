import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { App } from "../src/App";
import { RACES, RELIGIONS } from "../src/pages/people/ownFields";
import { voiceServiceName } from "../src/pages/voice/notes";
import { presetSaved } from "../src/pages/you/Describe";
import { PickOrType } from "../src/shared/PickOrType";
import { startServer } from "./server";

function open(path: string) {
  window.location.hash = `#${path}`;
  const server = startServer();
  render(<App />);
  return { server, user: userEvent.setup() };
}

/** The list on its own, holding its value as a form does; reset puts a value in from outside. */
function Holder({ start = "" }: { start?: string }) {
  const [value, setValue] = useState(start);
  return (
    <>
      <PickOrType name="Race" empty="Let the game decide" groups={RACES} value={value} onChange={setValue} />
      <output aria-label="saved">{value}</output>
      <button type="button" onClick={() => setValue("")}>Reset</button>
    </>
  );
}
const valueOf = () => screen.getByLabelText("saved").textContent;

describe("a list with a box for other values", () => {
  it("saves a known value as Mantella writes it", async () => {
    const user = userEvent.setup();
    render(<Holder />);
    await user.selectOptions(screen.getByRole("combobox", { name: "Race" }), "Dunmer (Dark Elf)");
    expect(valueOf()).toBe("Dunmer");
    expect(screen.queryByRole("textbox")).toBeNull();
  });

  it("opens a box for a race a mod adds, and keeps what is typed", async () => {
    const user = userEvent.setup();
    render(<Holder start="Nord" />);
    await user.selectOptions(screen.getByRole("combobox", { name: "Race" }), "Other, type it in...");
    expect(valueOf()).toBe("");
    await user.type(screen.getByRole("textbox", { name: "Race, in your own words" }), "Snow Elf");
    expect(valueOf()).toBe("Snow Elf");
    expect((screen.getByRole("combobox", { name: "Race" }) as HTMLSelectElement).value).toBe("__other__");
  });

  it("shows a saved value that is not in the list in the box", () => {
    render(<Holder start="Reachman" />);
    expect((screen.getByRole("textbox", { name: "Race, in your own words" }) as HTMLInputElement).value).toBe("Reachman");
  });

  it("counts a value in other capitals as the known one, without changing it", () => {
    render(<Holder start="nord" />);
    expect((screen.getByRole("combobox", { name: "Race" }) as HTMLSelectElement).value).toBe("Nord");
    expect(valueOf()).toBe("nord");
    expect(screen.queryByRole("textbox")).toBeNull();
  });

  it("closes the box again when the form is cleared from outside", async () => {
    const user = userEvent.setup();
    render(<Holder />);
    await user.selectOptions(screen.getByRole("combobox", { name: "Race" }), "Other, type it in...");
    await user.type(screen.getByRole("textbox"), "Falmer");
    await user.click(screen.getByRole("button", { name: "Reset" }));
    expect(screen.queryByRole("textbox")).toBeNull();
    expect((screen.getByRole("combobox", { name: "Race" }) as HTMLSelectElement).value).toBe("");
  });

  it("groups gods into Divines and Daedric Princes, with the server's word for all Nine", () => {
    expect(RELIGIONS.map((group) => group.name)).toEqual(["The Divines", "Daedric Princes"]);
    expect(RELIGIONS[0]!.choices[0]!.value).toBe("the Nine Divines");
  });
});

describe("the NPC override", () => {
  it("saves the picked religion and side as the server reads them", async () => {
    const { server, user } = open("/people/lydia?tab=yours");
    await user.selectOptions(await screen.findByRole("combobox", { name: "Religion" }), "Talos");
    await user.selectOptions(screen.getByRole("combobox", { name: "Side in the civil war" }), "Stormcloaks");
    await user.selectOptions(screen.getByRole("combobox", { name: "Sex" }), "Female");
    await user.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() => expect(server.changes().some(({ method }) => method === "PUT")).toBe(true));
    const body = server.changes().find(({ method }) => method === "PUT")!.body;
    expect(body).toMatchObject({ religion: "Talos", war_side: "Stormcloaks", sex: "female" });
  });
});

describe("saving a Player preset", () => {
  it("says the preset is not in use yet when the text is not saved", () => {
    expect(presetSaved("Blue mage", true)).toBe("Blue mage: preset saved. Press Save to use it");
    expect(presetSaved("Blue mage", false)).toBe("Blue mage: preset saved");
  });

  it("has a button that says what it keeps", async () => {
    const { user } = open("/you");
    await user.click(await screen.findByRole("button", { name: "Save as preset" }));
    expect(screen.getByRole("button", { name: "Save preset" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Keep" })).toBeNull();
  });
});

describe("Pocket TTS by name", () => {
  it("says in its brackets that it copies NPCs' own voices, custom followers too", () => {
    expect(voiceServiceName("Pocket TTS (free)")).toBe("Pocket TTS (free, can copy NPCs' own voices, custom followers too)");
    expect(voiceServiceName("Pocket TTS")).toBe("Pocket TTS (can copy NPCs' own voices, custom followers too)");
    expect(voiceServiceName("XTTS (free)")).toBe("XTTS (free)");
  });

  it("shows those words in the list and on Home, but saves Mantella's own value", async () => {
    const { server, user } = open("/voice");
    const list = await screen.findByRole("combobox", { name: "Voice service" });
    expect(screen.getByRole("option", { name: "Pocket TTS (free, can copy NPCs' own voices, custom followers too)" })).toBeTruthy();
    await user.selectOptions(list, "XTTS (free)");
    await user.selectOptions(list, "Pocket TTS (free, can copy NPCs' own voices, custom followers too)");
    await waitFor(() => expect(server.changes().at(-1)?.body).toMatchObject({ value: "Pocket TTS (free)" }));
  });
});
