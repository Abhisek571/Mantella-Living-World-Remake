import { SettingRow } from "../../settings/SettingRow";
import { useState } from "react";
import { useSettings } from "../../api/hooks";
import type { Setting } from "../../api/types";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { useSettingSaver } from "../../settings/useSettingSaver";
import { Box } from "../../shared/Box";
import { Pick } from "../../shared/inputs";
import { Empty, Loaded } from "../../shared/Loaded";
import { actionGroup, actionName, ADDITIONS } from "./choices";
import "./actions.css";

const CONTEXTS = [
  { value: "actions_one_on_one", label: "One-on-one and NPC approaches" },
  { value: "actions_group", label: "Group conversations" },
  { value: "actions_shout", label: "Shouting" },
];

export function Actions() {
  const settings = useSettings();
  return (
    <Page name="Actions" about="Choose what NPCs may do during a conversation. The game and the NPC still decide when an action can happen.">
      <Box name="Allowed actions" about="Each conversation type has its own list. Use Advanced for more global controls, NPC events and Director Mode.">
        <Loaded of={settings}>{({ items }) => <>
          {items.filter(s => s.id === "advanced_actions_enabled" && s.shown && !s.hidden).map(setting => <SettingRow key={setting.id} setting={setting} />)}
          <ActionLists items={items} />
        </>}</Loaded>
      </Box>
      <AllSettings page="actions" />
    </Page>
  );
}

function ActionLists({ items }: { items: Setting[] }) {
  const [context, setContext] = useState("");
  const [search, setSearch] = useState("");
  const lists = items.filter(s => s.page === "actions" && s.type === "many" && s.shown && !s.hidden && s.options?.length && Array.isArray(s.value));
  const contexts = CONTEXTS.filter(c => lists.some(s => s.id === c.value));
  const current = lists.find(s => s.id === context) ?? lists.find(s => s.id === contexts[0]?.value);
  if (!current) return <Empty>No conversation action lists are available from Mantella.</Empty>;
  return (
    <>
      <div className="action-tools">
        <label>Conversation type<Pick name="Conversation type" value={current.id} options={contexts} onChange={setContext} /></label>
        <label>Search actions<input type="search" value={search} placeholder="Try dance, follow or LeadTo" onChange={event => setSearch(event.target.value)} /></label>
      </div>
      {items.some(s => s.id === "advanced_actions_enabled" && s.value === false) &&
        <p className="soon">Advanced Actions is off. Gestures, travel and spells need it and a compatible model.</p>}
      <ActionList key={current.id} setting={current} query={search.trim().toLowerCase()} />
    </>
  );
}

function ActionList({ setting, query }: { setting: Setting; query: string }) {
  const { shown, saving, change } = useSettingSaver(setting);
  const on = shown as string[];
  const options = setting.options ?? [];
  const groups = new Map<string, string[]>();
  for (const id of options) {
    const group = actionGroup(id);
    const terms = [id, actionName(id), group, setting.option_names?.[id]].join(" ").toLowerCase();
    if (!query.split(/\s+/).every(word => terms.includes(word))) continue;
    if (!groups.has(group)) groups.set(group, []);
    groups.get(group)!.push(id);
  }
  return (
    <>
      <ActionPreset setting={setting} on={on} apply={change} saving={saving} />
      <p className="soft small">Checkboxes save immediately. {on.length} enabled in this conversation type.</p>
      {!groups.size && <Empty>No matching actions. Try a different conversation type or a shorter word.</Empty>}
      {Array.from(groups, ([group, ids]) => (
        <fieldset className="action-options" key={group} disabled={saving}>
          <legend>{group}</legend>
          {ids.map(id => (
            <label key={id} title={setting.option_help?.[id] ?? id}>
              <input type="checkbox" checked={on.includes(id)}
                onChange={e => void change(e.target.checked ? [...on, id] : on.filter(item => item !== id))} />
              {setting.option_names?.[id] || actionName(id)}
            </label>
          ))}
        </fieldset>
      ))}
    </>
  );
}

function ActionPreset({ setting, on, apply, saving }: {
  setting: Setting; on: string[]; apply: (next: string[]) => Promise<boolean>; saving: boolean;
}) {
  const [preset, choose] = useState("");
  const available = (name: string) => ADDITIONS[name]!.filter(id => setting.options?.includes(id));
  const choices = Object.keys(ADDITIONS).filter(name => available(name).length);
  const defaults = Array.isArray(setting.default) ? setting.default : null;
  const target = defaults && preset === "Defaults" ? defaults : [...new Set([...on, ...(preset ? available(preset) : [])])];
  const added = target.filter(id => !on.includes(id));
  const removed = on.filter(id => !target.includes(id));
  const changed = added.length + removed.length > 0;
  return (
    <div className="action-tools">
      <label>Action preset
        <Pick name="Action preset" value={preset} onChange={choose}
          options={[{ value: "", label: "Choose a preset" }, ...choices, ...(defaults ? ["Defaults"] : [])]} />
      </label>
      {preset && <>
        <span role="status" aria-label="Preset preview">
          {added.length > 0 && <span>Enable {added.map(actionName).join(", ")}. </span>}
          {removed.length > 0 && <span>Disable {removed.map(actionName).join(", ")}.</span>}
          {!changed && "Already matches this preset."}
        </span>
        <button type="button" className="btn main" disabled={saving || !changed}
          onClick={async () => { if (await apply(target)) choose(""); }}>Apply preset</button>
      </>}
    </div>
  );
}
