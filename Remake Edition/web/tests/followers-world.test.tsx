import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { App } from "../src/App";
import { companions, makeState } from "../dev/data";
import { startServer } from "./server";

type When = Parameters<ReturnType<typeof startServer>["when"]>[0];

function open(path: string, when: When = null) {
  window.location.hash = `#${path}`;
  const server = startServer();
  server.when(when);
  render(<App />);
  return { server, user: userEvent.setup() };
}

/** The state of the save with only these Living World modules installed and on. */
const withModules = (...ids: string[]): When => ({ path }) =>
  path === "state" ? { status: 200, body: { ...makeState(), parts: ids.map((id) => ({ id, name: id, uses: null, state: "on" })) } } : undefined;

describe("Followers", () => {
  it("shows how each follower is, their orders, and who waits", async () => {
    open("/companions", withModules("followers", "survival"));
    const faendal = await screen.findByRole("article", { name: "Faendal" });
    expect(within(faendal).getByText("Has not slept for two nights. Is hungry")).toBeTruthy();

    const lydia = screen.getByRole("article", { name: "Lydia" });
    expect(within(lydia).getByText("Use your bow and stay behind me")).toBeTruthy();
    expect(within(lydia).getByText("Has travelled with you for 30 days")).toBeTruthy();
    expect(await within(lydia).findByText("Fed, rested and unhurt, as far as the game knows.")).toBeTruthy();

    const uthgerd = screen.getByRole("article", { name: "Uthgerd the Unbroken" });
    expect(within(uthgerd).getByText("Waiting where you left them")).toBeTruthy();
    expect(within(uthgerd).getByText("You told her to wait at the Bannered Mare 3 days ago")).toBeTruthy();
  });

  it("does not claim a follower is fine when the Survival module is missing", async () => {
    open("/companions", withModules("followers"));
    const lydia = await screen.findByRole("article", { name: "Lydia" });
    expect(await screen.findByText(/Hunger, tiredness, cold and wounds come from the Living World Survival module.*It is not installed\./)).toBeTruthy();
    expect(within(lydia).queryByText("How they are")).toBeNull();
  });

  it("names the follower framework the orders need", async () => {
    open("/companions", withModules("survival"));
    expect(await screen.findByText(/Orders, waiting and the battle plan .* needs Nether's Follower Framework \(NFF\).*It is not installed\./)).toBeTruthy();
  });

  it("reads a follower from an older server that sends only a note", async () => {
    const older = { ...companions, items: [{ id: "", name: "Mjoll", state: "With you", fights: null, note: "Is badly hurt", bad: true }] };
    open("/companions", ({ path }) => (path === "companions" ? { status: 200, body: older } : undefined));
    const mjoll = await screen.findByRole("article", { name: "Mjoll" });
    expect(within(mjoll).getByText("Is badly hurt")).toBeTruthy();
    expect(within(mjoll).queryByText("On the road")).toBeNull();
    expect(within(mjoll).queryByRole("link")).toBeNull(); // no profile to open without an id
  });

  it("explains how to get a follower when nobody travels along", async () => {
    open("/companions", ({ path }) => (path === "companions" ? { status: 200, body: { items: [], plan: [], plan_ends: null } } : undefined));
    expect(await screen.findByText(/Nobody travels with you right now/)).toBeTruthy();
    expect(screen.getByText(/No plan for the next fight/)).toBeTruthy();
  });
});

describe("Relationships", () => {
  it("says which mod marriages come from when it is missing", async () => {
    open("/love", withModules());
    expect(await screen.findByText("Engaged. Wedding in 4 days, in Riften")).toBeTruthy();
    expect(await screen.findByText(/Living World Relationships module, a part of Living World you install in your mod manager\. It is not installed\./)).toBeTruthy();
  });
});

describe("Deals", () => {
  it("says a debt is made in a talk in Skyrim, and offers no way to add one here", async () => {
    open("/deals");
    expect(await screen.findByText("Ysolda owes you 100 gold")).toBeTruthy();
    expect(screen.getByText(/You cannot add a debt on this page/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: /add|new|borrow|lend/i })).toBeNull();
  });

  it("shows that no hold wants a bounty", async () => {
    const quiet = { debts: [], kept: [], jobs: [], bounties: [] };
    open("/deals", ({ path }) => (path === "deals" ? { status: 200, body: quiet } : undefined));
    expect(await screen.findByText("No bounty")).toBeTruthy();
    expect(screen.getByText("Nobody owes anybody anything.")).toBeTruthy();
  });
});

describe("Rumors and lore", () => {
  it("adds a fact and says who knows it", async () => {
    const { server, user } = open("/skyrim");
    await user.click(await screen.findByRole("button", { name: "Add a fact" }));
    await user.type(screen.getByRole("textbox", { name: /What is true/ }), "Lucan sells fake claws");
    await user.type(screen.getByRole("textbox", { name: /Who knows it/ }), "followers");
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Lucan sells fake claws")).toBeTruthy();
    expect(server.changes()).toEqual([{ method: "POST", path: "lore", body: { text: "Lucan sells fake claws", who: "followers" } }]);
  });

  it("asks before stopping news, and says what that means", async () => {
    const { server, user } = open("/skyrim");
    await user.click(await screen.findByRole("button", { name: "Stop this news: Valtheim Towers cleared" }));
    expect(screen.getByText(/Those who know it already keep knowing it\. This cannot be undone\./)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "No" }));
    expect(server.changes()).toEqual([]);
  });
});

describe("Memories: Start over", () => {
  it("names how much is lost and where the backup goes, and changes nothing on No", async () => {
    const { server, user } = open("/memories");
    expect(await screen.findByText(/Lost: everything they remember/)).toBeTruthy();
    await user.click(await screen.findByRole("button", { name: "Make every NPC forget" }));
    const ask = screen.getByRole("group", { name: "Make every NPC forget" });
    expect(ask.textContent).toMatch(/\d+ NPCs? in .+ forget \d+ memor(y|ies)\. The files move to the folder living_world_memory_removed/);
    await user.click(within(ask).getByRole("button", { name: "No" }));
    expect(server.changes()).toEqual([]);
  });
});
