import { useSwitches, useWorldState } from "../../api/hooks";
import type { Part } from "../../api/types";
import { Page } from "../../layout/Page";
import { SwitchRow } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { Empty, Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { inPlainWords } from "../../text/switches";

const GROUP = "group."; // the id of an Annoyances switch starts with this

/** What each part adds in the game, in a player's words. A part not named here keeps the server's own text. */
const ADDS: Record<string, string> = {
  "integration-hub": "The core, always there: what NPCs remember and know of you, news that spreads, this page and the action wheel.",
  world: "Trade and borrow by talking, settle a bounty with a guard, services, safekeeping, and NPCs who walk up to you.",
  relationships: "Outings, how much NPCs like you, marriage with M.A.R.A.S and family ties with Relations Finder, if you have them.",
  knowledge: "What NPCs know of their trade, their town and the world. A farmer knows other things than a Jarl.",
  survival: "NPCs notice your hunger, cold, wounds and vampirism, and help. Survival Mode adds hunger, Survival Mode Improved adds cold and tiredness.",
  quests: "NPCs use the game's own lines when you agree in a talk: quests, rooms, training and carriages.",
  followers: "Ask anyone along, guards too. Party orders, fighting styles and battle plans.",
  missives: "Job posters and couriers who know their own Missives jobs.",
  touch: "NPCs know when you pat, poke, kiss or hug them, and answer.",
  arousal: "How NPCs feel about you, between adults only.",
  "ostim-expansion": "Scenes adults agree to in a talk. Never with a child in the talk.",
};

const NEEDS = /^Needs /;
const needsOf = (part: Part): string | null => part.uses?.replace(NEEDS, "") || null;
const addsOf = (part: Part): string => ADDS[part.id] ?? part.about ?? "";

/** How a part is, said so the player knows what to do: which mod it needs, and whether that mod was found. */
export function stateOf(part: Part): { word: string; text: string; tone?: "ok" | "bad" } {
  const needs = needsOf(part);
  if (part.state === "missing") return { word: "Not installed", text: needs ? `Would need ${needs}.` : "Needs no other mod." };
  if (part.state === "off") {
    return { word: "Off", text: `Needs ${needs ?? "another mod"}, and that was not found. Install it with your mod manager, then start the game again.`, tone: "bad" };
  }
  return { word: "Works", text: needs ? `Needs ${needs}, which was found.` : "Needs no other mod.", tone: "ok" };
}

const isInstalled = (part: Part): boolean => part.state !== "missing";
const brokenFirst = (a: Part, b: Part): number => Number(a.state !== "off") - Number(b.state !== "off");

export function Parts() {
  const state = useWorldState();
  return (
    <Page name="Living World parts" about="Living World comes in parts. Each part adds something to the game, and some need another mod. You pick the parts when you install Living World in your mod manager. To add or remove one, install it again and change your picks.">
      <Loaded of={state} lines={8}>
        {({ parts, version }) => {
          const installed = parts.filter(isInstalled).sort(brokenFirst);
          const notInstalled = parts.filter((part) => !isInstalled(part));
          const working = installed.filter((part) => part.state === "on").length;
          return <div className="cols">
            <div>
              <Box name="Parts you have" about={installed.length ? `${working} of ${installed.length} work. A part that is off stops only itself; the others keep working.` : undefined}>
                {installed.length === 0
                  ? <Empty>No part of Living World was found. Install Living World with your mod manager, start Skyrim from it and load a save. Then this list fills in.</Empty>
                  : installed.map((part) => <PartRow key={part.id} part={part} />)}
              </Box>
            </div>
            <div>
              <Annoyances />
              {notInstalled.length > 0 && (
                <Box name="Parts you could add" about="Not installed now. Each one works only with the mod it names.">
                  {notInstalled.map((part) => <PartRow key={part.id} part={part} />)}
                </Box>
              )}
              {version && <p className="soft small">Living World version {version}</p>}
            </div>
          </div>;
        }}
      </Loaded>
    </Page>
  );
}

function PartRow({ part }: { part: Part }) {
  const { word, text, tone } = stateOf(part);
  return <Row name={part.name} act={<span className={tone ?? "soft"}>{word}</span>}>{addsOf(part)} <span className={tone === "bad" ? tone : undefined}>{text}</span></Row>;
}

/**
 * The MCM's Annoyances page is no part: it is a few switches, each stopping one kind of NPC behaviour in every part at once.
 * Players look for it here, so all of them are shown here too; each also stands on the page it is about.
 */
function Annoyances() {
  const switches = useSwitches();
  const groups = switches.data?.items.filter(({ id }) => id.startsWith(GROUP)).map(inPlainWords) ?? [];
  return (
    <Box name="Annoyances" about="Not a part, but switches that each stop one kind of NPC behaviour across all parts at once. They are the same as the Annoyances page in the game's Mod Configuration menu: the last change wins, here or there. The game takes a change after the next loading screen.">
      <Loaded of={switches} lines={3}>{() => groups.map((one) => <SwitchRow key={one.id} one={one} />)}</Loaded>
    </Box>
  );
}
