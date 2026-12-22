import { useSettings, useWorldState } from "../../api/hooks";
import type { Setting } from "../../api/types";
import { HelpButton } from "../../layout/HelpPanel";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { SettingPick } from "../../settings/SettingPick";
import { useSettingSaver } from "../../settings/useSettingSaver";
import { Box } from "../../shared/Box";
import { LineInput } from "../../shared/inputs";
import { Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { SiteLink } from "../../shared/SiteLink";
import { TestRow, useTest } from "../../shared/TestRow";
import { KeyRow } from "../ai/KeyRow";
import { voiceServiceNote, voiceTestHelp } from "./notes";

const COPY_SERVICE = "Hugging Face";

const isXtts = (service: Setting | undefined): boolean => String(service?.value).startsWith("XTTS");

export function VoicePage() {
  const settings = useSettings();
  const { data: state } = useWorldState();
  const copies = state?.voice.copies;
  const test = useTest("voice", true);
  const find = (id: string) => settings.data?.items.find((one) => one.id === id);
  const [service, address, folder] = [find("tts_service"), find("xtts_url"), find("xtts_server_folder")];
  const xtts = isXtts(service);
  const here = isHere(String(address?.value ?? ""));
  return (
    <Page name="Voices (TTS)" about="Choose how NPC dialogue sounds. You can still read subtitles if speech is unavailable.">
      <div className="cols">
        <div>
          <Loaded of={settings}>
            {() => <>
              <Box name="Voice service" about="Selecting a service saves it immediately. Test a sample line to verify playback.">
                {service && <SettingPick setting={service} name="Voice service" more={<HelpButton id="voice" name="Voice service" />}>{voiceServiceNote(String(service.value))}</SettingPick>}
                {/* XTTS never copies the game's voices: it gets them one by one on the NPC page */}
                {copies && copies !== "not needed" && !xtts && (
                  <KeyRow
                    name="Copy the game's voices" service={COPY_SERVICE} state={copies === "yes" ? "saved" : "missing"}
                    missing={<>Off: NPCs get a voice of the same kind. Turn it on with a free sign-in at <SiteLink site="huggingface.co" />, once: paste a key from there</>} more={<HelpButton id="ownvoice" />}
                  />
                )}
              </Box>
              {xtts && (address || folder) && (
                <Box name="Where XTTS runs" about="XTTS is a program of its own. It can run on this PC, or on another PC with a strong graphics card.">
                  {address && <XttsRows setting={address} />}
                  {folder && <XttsFolder setting={folder} />}
                </Box>
              )}
            </>}
          </Loaded>
          <Box name="Test" about="Plays one sample line through your default speakers. Test again after changing services.">
            <TestRow test={test} name="Sample line" before="Not tried yet" failed={voiceTestHelp(String(service?.value ?? ""), here)} />
          </Box>
        </div>
        <div><NoSound /></div>
      </div>
      <AllSettings page="voice" />
    </Page>
  );
}

/** For "I hear nothing": where the sound gets lost, in the order a player meets it. */
function NoSound() {
  return (
    <Box name="No sound?" about="Find the line that fits what you see.">
      <Row name="The test fails">The red text under Test says what is missing</Row>
      <Row name="The test works, but you hear nothing">The test plays on this PC's default speakers. Check the volume in Windows, and which speakers Windows uses</Row>
      <Row name="You hear the test, but not NPCs in the game">NPC lines play as game dialogue. Check the Voice volume in Skyrim's settings, under Audio</Row>
    </Box>
  );
}

const THIS_PC = "http://127.0.0.1:8020";
const isHere = (address: string): boolean => /\/\/(localhost|127\.0\.0\.1)\b/.test(address);
const addressProblem = (text: string): string | undefined =>
  /^https?:\/\/[^\s/]+/.test(text) ? undefined : "Type the whole address, like http://192.168.1.20:8020";

/** Where XTTS is installed, so Mantella can start it. */
function XttsFolder({ setting }: { setting: Setting }) {
  const { shown, change } = useSettingSaver(setting);
  const folder = String(shown);
  const now = folderNow(folder, setting.found);
  return (
    <Row name="XTTS folder" act={<LineInput name="XTTS folder" value={folder} placeholder="The folder of XTTS" onSave={(text) => void change(text.trim())} />}>
      <span className={now.tone}>{now.text}</span> The folder you unpacked XTTS into, the one with xtts-api-server-mantella.exe in it. Mantella starts XTTS from there. To add a voice of your own, put its file in the speakers folder inside it.
    </Row>
  );
}

/** found: what the server saw for the saved folder. */
function folderNow(folder: string, found: boolean | null | undefined): { text: string; tone?: "ok" | "bad" } {
  if (!folder) return { text: "Not set yet." };
  if (found === true) return { text: "Found on this PC.", tone: "ok" };
  if (found === false) return { text: "There is no such folder on this PC. Check the spelling.", tone: "bad" };
  return { text: "" };
}

/** XTTS only needs an address, wherever it runs. */
function XttsRows({ setting }: { setting: Setting }) {
  const { shown, change } = useSettingSaver(setting);
  const address = String(shown);
  const here = isHere(address);
  return (
    <>
      <Row name="Runs on" act={!here && <button type="button" className="btn" onClick={() => void change(THIS_PC)}>Use this PC</button>}>
        {here ? "This PC. Mantella starts it from the XTTS folder when it is not running yet" : "Another PC or a rented server. Start it there yourself"}
      </Row>
      <Row name="Address" act={<LineInput name="Address" value={address} check={addressProblem} onSave={(text) => void change(text.trim())} />}>
        For another PC, type the address it shows when XTTS starts
      </Row>
    </>
  );
}
