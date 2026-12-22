import { Gameplay } from "../../settings/Gameplay";
import { useState } from "react";
import { Link } from "react-router";
import { useSettings } from "../../api/hooks";
import type { Setting } from "../../api/types";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { problemWith } from "../../settings/rules";
import { SettingRow } from "../../settings/SettingRow";
import { useManySettings, type Values } from "../../settings/useSettingSaver";
import { Box } from "../../shared/Box";
import { Pick } from "../../shared/inputs";
import { Empty, Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";

const LIMITS = [
  { id: "group_conversation_max_npc_turns", name: "Group replies before your turn", Quiet: 1, Balanced: 3, Lively: 5 },
  { id: "shout_max_npc_turns", name: "Replies to a shout", Quiet: 1, Balanced: 2, Lively: 4 },
  { id: "npc_event_max_lines_without_player", name: "Lines in a scene without you", Quiet: 4, Balanced: 8, Lively: 12 },
];

export function Events() {
  const settings = useSettings();
  return (
    <Page name="Events and groups" about="Choose how often NPCs start talking, how long conversations run and what they hear about battles.">
      <Gameplay group="Conversation frequency" />
      <Box name="Conversation limits" about="Longer conversations can make more model requests and cost more. Individual limits save when you press Enter or leave the field.">
        <Loaded of={settings}>{({ items }) => {
          const available = items.filter(s => s.page === "events" && s.shown && !s.hidden);
          const limits = LIMITS.flatMap(rule => {
            const setting = available.find(s => s.id === rule.id && s.type === "int");
            return setting ? [{ rule, setting }] : [];
          });
          return limits.length ? <>
            <ConversationPreset limits={limits} />
            {limits.map(({ rule, setting }) => <SettingRow key={setting.id} setting={{ ...setting, name: rule.name }} />)}
          </> : <Empty>Mantella has no conversation limits available here.</Empty>;
        }}</Loaded>
      </Box>
      <Box name="Starting conversations">
        <Row name="Approaches and reminders" act={<Link to="/game">Game and hotkeys</Link>}>
          Choose whether nearby NPCs can start a conversation or comment on your day.
        </Row>
        <Loaded of={settings}>{({ items }) => items.filter(s => s.id === "npc_initiative_threshold" && s.shown && !s.hidden).map(s => (
          <SettingRow key={s.id} setting={{ ...s, name: "Confidence needed to approach you" }}
            where="Higher values make approaches less likely. Only applies when NPC initiative and the decision model are enabled." />
        ))}</Loaded>
      </Box>
      <Gameplay group="Battle reports" />
      <AllSettings page="events" />
    </Page>
  );
}

type Limit = { rule: typeof LIMITS[number]; setting: Setting };

function ConversationPreset({ limits }: { limits: Limit[] }) {
  const [preset, choose] = useState("");
  const [saving, setSaving] = useState(false);
  const write = useManySettings();
  const next: Values = {};
  const before: Values = {};
  const preview: string[] = [];
  for (const { rule, setting } of limits) {
    if (!preset) break;
    const value = preset === "Defaults" ? setting.default : rule[preset as "Quiet" | "Balanced" | "Lively"];
    if (typeof value !== "number" || problemWith(setting, String(value))) {
      preview.push(rule.name + " stays unchanged (outside the supported range).");
    } else if (value !== setting.value) {
      before[setting.id] = setting.value;
      next[setting.id] = value;
      preview.push(rule.name + " from " + setting.value + " to " + value + ".");
    }
  }
  const apply = async () => {
    setSaving(true);
    if (await write("Conversation limits", next, before)) choose("");
    setSaving(false);
  };
  return (
    <Row name="Conversation preset" act={<>
      <Pick name="Conversation preset" value={preset} onChange={choose}
        options={[{ value: "", label: "Choose a preset" }, "Quiet", "Balanced", "Lively", "Defaults"]} />
      {preset && <button type="button" className="btn main" disabled={saving || !Object.keys(next).length} onClick={() => void apply()}>Apply preset</button>}
    </>}>
      <span role="status">{preset ? preview.join(" ") || "Already matches this preset." : "Preview changes before applying."}</span>
    </Row>
  );
}
