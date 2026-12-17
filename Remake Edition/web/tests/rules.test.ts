import { describe, expect, it } from "vitest";
import type { Setting } from "../src/api/types";
import { whenAndWhere } from "../src/pages/today/whenAndWhere";
import { isEmpty, toForm, toServer } from "../src/pages/people/ownFields";
import { findSettings, wordsOf } from "../src/pages/search/find";
import { spotsFor } from "../src/pages/wheel/actions";
import { problemWith } from "../src/settings/rules";
import { makeSettings } from "../dev/data.ts";

const number: Setting = { id: "n", name: "Number", help: "", page: "ai", group: "", type: "int", value: 4, default: 4, min: 1, max: 999, shown: true };

describe("typed numbers", () => {
  it("takes what fits and explains what does not", () => {
    expect(problemWith(number, "8")).toBeUndefined();
    expect(problemWith(number, "0")).toBe("From 1 to 999.");
    expect(problemWith(number, "2.5")).toBe("Type a whole number.");
    expect(problemWith(number, "")).toBe("Type a number.");
    expect(problemWith({ ...number, type: "float" }, "2,5")).toBeUndefined();
  });
});

describe("the head of Today", () => {
  const game = { connected: true, player: "Dova", day: 43, hour: 19, place: "Whiterun" };
  it("leaves out what is not known", () => {
    expect(whenAndWhere(game)).toBe("Day 43, evening, Whiterun");
    expect(whenAndWhere({ ...game, hour: 0, place: null })).toBe("Day 43, night");
    expect(whenAndWhere({ ...game, day: null })).toBe("Today");
    expect(whenAndWhere(undefined)).toBe("Today");
  });
});

describe("the player's own version", () => {
  it("goes to the form and back without a change", () => {
    const own = { bio: "Brave.", always_true: ["One.", "Two."], talks_may_change: false, original: { bio: "x", voice: "y" } };
    expect(toServer(toForm(own))).toMatchObject({ bio: "Brave.", always_true: ["One.", "Two."], talks_may_change: false, voice: "" });
  });
  it("knows when the player wrote nothing", () => {
    expect(isEmpty(toForm({ original: { bio: "x", voice: "y" } }))).toBe(true);
    expect(isEmpty(toForm({ talks_may_change: false }))).toBe(false);
  });
});

describe("the search in settings", () => {
  it("puts a hit in the name before one in the explanation, and needs every word", () => {
    expect(findSettings(makeSettings(), wordsOf("ptt"))[0]?.id).toBe("ptt_enabled");
    expect(findSettings(makeSettings(), wordsOf("push to talk")).map((one) => one.id)).toEqual(["ptt_enabled"]);
    expect(findSettings(makeSettings(), wordsOf("model dragon"))).toEqual([]);
  });
});

describe("the wheel", () => {
  const names = (person: Parameters<typeof spotsFor>[0], inTalk: boolean) => spotsFor(person, inTalk, null).map((spot) => spot.name);
  it("keeps every option on its spot", () => {
    expect(names({ name: "Guard" }, false)).toEqual(["Talk", "Tell everyone", "Approach", "Show", "My party", "Ask along", "Make a deal", "More..."]);
    expect(names({ name: "Lydia", party: true }, true)).toEqual(["Interrupt", "Tell everyone", "Approach", "Show", "My party", "Orders...", "Make a deal", "More..."]);
  });
  it("has the second rings of the game", () => {
    const ring = (id: "More" | "Orders") => spotsFor({ name: "Lydia", party: true }, true, id).map((spot) => spot.name);
    expect(ring("More")).toEqual(["To us", "Around us", "Surprise", "A scene", "Private", "Less chatter", "Game dialogue", "Direct"]);
    expect(ring("Orders")).toEqual(["Wait, follow", "Come here", "Fight style", "Fight plan", "Gear", "Keep safe", "Take a rest", "Part ways"]);
  });
  it("says why an option cannot be used now", () => {
    const more = (inTalk: boolean) => Object.fromEntries(spotsFor({ name: "Guard" }, inTalk, "More").map(({ name, no }) => [name, no]));
    expect(more(true)["A scene"]).toBe("Not during a talk");
    expect(more(false)["Private"]).toBe("Only during a talk");
    expect(more(false)["Direct"]).toBe("Only during a talk");
    expect(more(false)["A scene"]).toBeUndefined();
    const approach = (inTalk: boolean) => spotsFor({ name: "Guard" }, inTalk, null)[2]?.no;
    expect([approach(true), approach(false)]).toEqual(["Not during a talk", undefined]);
  });
});
