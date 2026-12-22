import { Gameplay } from "../../settings/Gameplay";
import { Link } from "react-router";
import { useSettings, useSwitches, useWorldState } from "../../api/hooks";
import { pointAt, HelpButton } from "../../layout/HelpPanel";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { SettingTick } from "../../settings/SettingTick";
import { SwitchRow } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { inPlainWords } from "../../text/switches";
import { whenAndWhere } from "../today/whenAndWhere";
import { WheelTry } from "../wheel/WheelPage";

export const IN_GAME = "pause menu, Mod Configuration, Mantella, General";

/** The keys live in the game's menu, so the page gives their names there and what each is for. The one key everyone needs comes first. */
const KEYS = [
  { name: "Open Conversation Wheel", about: "The one key you need. Look at an NPC and hold it: everything you can do with them, starting a talk too. It has no key until you set one." },
  { name: "Open Text Prompt", about: "Opens a box to type your line. H, unless you change it. With nobody talking, your line goes to whoever is around." },
  { name: "Speak Your Line (Dual Input)", about: "Say one line into the microphone. Only there once Dual Input (Type or Speak) is on, in the same menu. It offers V the first time." },
  { name: "Start Conversation / Add NPC", about: "Starts a talk with the NPC you look at, or brings them into the talk. Not needed: Talk on the wheel starts one too." },
  { name: "End Conversation / Remove NPC", about: "Ends the talk, or takes the NPC you look at out of it. Not needed: saying goodbye ends a talk too." },
  { name: "Interrupt NPCs", about: "Stops the NPC who is speaking, so it is your turn. Also on the wheel." },
  { name: "Show Them What You See", about: "Sends one picture of your screen along with your next line. Also on the wheel." },
  { name: "Add Custom Game Event", about: "Type something that happens, such as \"A storm rolls in\", and NPCs nearby know it." },
];

export function Game() {
  const state = useWorldState();
  const settings = useSettings();
  const bindings = settings.data?.items.filter(s => ["mcm.MLW_Hotkey", "mcm.MLW_TalkKey", "mcm.MLW_CommandKey", "mcm.MLW_ConsoleKey"].includes(s.id) && s.shown && !s.hidden);
  const launch = settings.data?.items.find((one) => one.id === "auto_launch_ui");
  return (
    <Page name="Game and hotkeys" about="Assign keys in Skyrim. Use this page to check your connection and try the wheel.">
      <nav className="jump-links" aria-label="Game sections">
        {["Hotkeys", "A key does nothing?", "Stop something NPCs do", "Action wheel"].map(name => (
          <button key={name} type="button" className="link" onClick={() => pointAt(name)}>{name}</button>
        ))}
      </nav>
      <div className="cols">
        <div>
          <Box name="Game" about="This page shows your save once Skyrim runs with Mantella. Start Skyrim from your mod manager and load a save.">
            <Loaded of={state} lines={1}>
              {({ game }) => (
                <Row name="Skyrim" tone={game.connected ? "ok" : undefined} act={<HelpButton id="game" />}>
                  {game.connected ? `Connected. ${whenAndWhere(game)}` : "Not connected yet. Start Skyrim from your mod manager and load a save"}
                </Row>
              )}
            </Loaded>
            {launch && <SettingTick setting={launch} name="Open this page with the game">Ticked: this page opens in your browser by itself when Mantella starts with Skyrim</SettingTick>}
          </Box>
          <Box name="Hotkeys" about={`You set the keys in the game, not here: ${IN_GAME}, under Controls. Most have no key until you pick one.`} act={<HelpButton id="wheel" name="Wheel key" />}>
            {KEYS.map(({ name, about }) => <Row key={name} name={name}>{about}</Row>)}
          </Box>
          {!!bindings?.length && <Box name="Living World key assignments" about="These are the key codes reported by Living World. Rebind them in Skyrim’s Mod Configuration menu.">
            {bindings.map(s => <Row key={s.id} name={s.name}>{Number(s.value) > 0 ? "Key code " + s.value : "Unassigned"}</Row>)}
          </Box>}
          <Gameplay group="In-game controls" />
          <KeyTrouble />
        </div>
        <div>
          <StopIt />
          <WheelTry />
        </div>
      </div>
      <AllSettings page="game" />
    </Page>
  );
}

/** For "I press the key and nothing happens", the usual reasons, most common first. */
function KeyTrouble() {
  return (
    <Box name="A key does nothing?" about="Go down the list until one fits.">
      <Row name="No key is set">Most keys start with none. Pick one in the game: {IN_GAME}</Row>
      <Row name="Another mod uses the same key">Pick a key that nothing else uses</Row>
      <Row name="It stopped working mid-game">Pick the key again in the same menu: {IN_GAME}. Picking a key sets it up anew</Row>
      <Row name="Speak Your Line does nothing">Switch on Dual Input (Type or Speak) in the same menu, and set up speech recognition under <Link to="/microphone">Microphone (STT)</Link></Row>
      <Row name="A talk starts, nobody answers">Open Checks and tests on <Link to="/">Home</Link> to check the connection and test the model and voice.</Row>
    </Box>
  );
}

/** For "NPCs do something I do not want": the switches for NPCs who start talking, and where the rest are. */
function StopIt() {
  const switches = useSwitches();
  const mine = switches.data?.items.filter((one) => one.page === "events").map(inPlainWords) ?? [];
  return (
    <Box name="Stop something NPCs do" about="A switch here counts in the game after the next loading screen, or once you open Mod Configuration. Nothing is lost: switch it on again any time.">
      <Loaded of={switches} lines={2}>{() => mine.map((one) => <SwitchRow key={one.id} one={one} />)}</Loaded>
      <Row name="Quiet for a while">In the game: open the wheel, pick More..., then Less chatter. Remarks and reminders stop until you pick it again</Row>
      <Row name="NPCs attack or follow you">In the game: {IN_GAME}, under NPC Actions. Untick Allow Aggro or Allow Follow (Experimental)</Row>
      <Row name="Something else">
        Many pages have switches of their own, such as <Link to="/companions">Followers</Link>, <Link to="/love">Relationships</Link>, <Link to="/deals">Deals</Link> and <Link to="/memories">Memories</Link>. Choose allowed behavior in <Link to="/actions">Actions</Link> and adjust conversations in <Link to="/events">Events and groups</Link>.
      </Row>
    </Box>
  );
}
