import { SettingRow } from "../../settings/SettingRow";
import { useSettings } from "../../api/hooks";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { SettingPick } from "../../settings/SettingPick";
import { Box } from "../../shared/Box";
import { Empty, Loaded } from "../../shared/Loaded";

const languages = new Intl.DisplayNames(["en"], { type: "language" });
function display(code: string) {
  if (!/^[a-z]{2,3}(-[a-z]{2})?$/i.test(code)) return code;
  return languages.of(code) ?? code;
}

export function Language() {
  const settings = useSettings();
  return (
    <Page name="Language" about="Choose the language NPCs use. Advanced includes the exact words used for individual responses.">
      <Box name="Spoken language">
        <Loaded of={settings}>{({ items }) => {
          const language = items.find(one => one.id === "language");
          if (language && !language.options?.length) return <SettingRow setting={language} />;
          if (!language) return <Empty>No language choices reported by Mantella.</Empty>;
          return <SettingPick name="Language" setting={language} labelOf={display}>Saves automatically. Speech recognition also depends on the microphone service.</SettingPick>;
        }}</Loaded>
      </Box>
      <AllSettings page="language" />
    </Page>
  );
}
