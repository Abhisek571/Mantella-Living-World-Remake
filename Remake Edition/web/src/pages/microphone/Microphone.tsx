import { useSettings, useWorldState } from "../../api/hooks";
import type { Setting } from "../../api/types";
import { HelpButton } from "../../layout/HelpPanel";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { SettingPick } from "../../settings/SettingPick";
import { SettingTick } from "../../settings/SettingTick";
import { useSettingSaver } from "../../settings/useSettingSaver";
import { Box } from "../../shared/Box";
import { LineInput } from "../../shared/inputs";
import { Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { speechServiceNote } from "./notes";

const IN_GAME = "pause menu, Mod Configuration, Mantella, General";

export function Microphone() {
  const state = useWorldState();
  const settings = useSettings();
  return (
    <Page name="Microphone (STT)" about="With the microphone, or STT (speech to text), you speak to NPCs instead of typing. What you say is written down and sent as your line. The services offered here run on this PC and cost nothing.">
      <Box name="On or off" about={`You switch the microphone in the game, not here: ${IN_GAME}.`}>
        <Loaded of={state} lines={1}>
          {({ mic }) => (
            <Row name="Microphone" tone={mic.on ? "ok" : undefined} act={<HelpButton id="mic" />}>
              {mic.on === null ? "Shown once you talk to someone in the game" : mic.on ? "On: you speak" : "Off: you type"}
            </Row>
          )}
        </Loaded>
        <Row name="Type or speak">With Dual Input on, you pick with every line: one key types, another speaks. Also in the game, in the same menu</Row>
      </Box>
      <Loaded of={settings}>{({ items }) => <Choices settings={items} />}</Loaded>
      <NotHeard />
      <AllSettings page="microphone" />
    </Page>
  );
}

function Choices({ settings }: { settings: Setting[] }) {
  const find = (id: string) => settings.find((one) => one.id === id);
  const [hold, key, service] = [find("ptt_enabled"), find("ptt_hotkey"), find("stt_service")];
  return (
    <>
      {hold && (
        <Box name="Push-to-talk" about="Ticked: it only listens while you hold a key, so other sounds in your room never count as a line. Not ticked: it listens all the time during a talk.">
          <SettingTick setting={hold} name="Push-to-talk">Hold a key while you speak</SettingTick>
          {key && hold.value === true && <KeyName setting={key} />}
        </Box>
      )}
      {service && (
        <Box name="Speech recognition" about="The program that writes down what you say.">
          <SettingPick setting={service} name="Speech recognition service">{speechServiceNote(String(service.value))}</SettingPick>
        </Box>
      )}
    </>
  );
}

/** For "the microphone does not hear me": there is no test here, so the usual reasons, most common first. */
function NotHeard() {
  return (
    <Box name="It does not hear you?" about="Go down the list until one fits.">
      <Row name="Microphone is off">Switch it on in the game: {IN_GAME}</Row>
      <Row name="Push-to-talk is ticked">Hold the talk key the whole time you speak</Row>
      <Row name="Windows uses another microphone">Pick yours as the default input in Windows sound settings, and let desktop apps use the microphone under Windows privacy settings</Row>
      <Row name="It gets your words wrong">Speak in the language set under Language, in Advanced. Moonshine understands English only</Row>
    </Box>
  );
}

const keyProblem = (text: string): string | undefined => (text.trim() ? undefined : "Type the name of a key.");

function KeyName({ setting }: { setting: Setting }) {
  const { shown, change } = useSettingSaver(setting);
  return (
    <Row name="Talk key" act={<LineInput name="Talk key" value={String(shown)} check={keyProblem} onSave={(text) => void change(text.trim())} />}>
      The key you hold while you speak
    </Row>
  );
}
