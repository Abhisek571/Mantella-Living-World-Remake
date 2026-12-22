import { everyday } from "./Gameplay";
import { useState } from "react";
import { useSettings } from "../api/hooks";
import type { Setting } from "../api/types";
import { useMode } from "../layout/mode";
import { findSettings, wordsOf } from "../pages/search/find";
import { Empty, Loaded } from "../shared/Loaded";
import { MANY, PagedRows } from "../shared/PagedRows";
import { MantellaLink } from "./mantellaTools";
import { isChanged } from "./rules";
import { destination, sectionOf, topicOf } from "./topics";
import { Pick } from "../shared/inputs";
import { Box } from "../shared/Box";
import { SettingRow } from "./SettingRow";

/** Settings that a page already shows above its list under a plain name. Listed again they would show twice. */
export const SHOWN_ABOVE = new Set([
  ...everyday, "advanced_actions_enabled", "language", "llm_api", "model", "max_response_sentences_single", // LLM
  "tts_service", "xtts_url", "xtts_server_folder", // TTS
  "ptt_enabled", "ptt_hotkey", "stt_service", // STT
  "auto_launch_ui", // Game and hotkeys
  "inner_monologue_enabled", "personal_reflection_enabled", // Prompt context
]);
const FILTER_FROM = 6; // with fewer settings a filter box only takes room

/** Every setting of Mantella that belongs to this page, apart from those above it. Only in Advanced. */
export function AllSettings({ page }: { page: string }) {
  const { advanced } = useMode();
  const settings = useSettings(advanced);
  if (!advanced) return null;
  const directory = page === "other";
  const belongs = (one: Setting) => directory || destination(one) === page;
  const mine = settings.data?.items.filter(belongs);
  if (!directory && mine?.every((one) => SHOWN_ABOVE.has(one.id))) {
    return <Box name="Mantella settings" about={mine.length ? "Mantella's settings for this page are all shown above." : "Mantella has no settings for this page in the version you have."} />;
  }
  return (
    <Box name="Mantella settings" about="Switches and lists save immediately. Text saves on Enter or when you leave the field, unless it has a Save button. A dot marks changes from defaults.">
      <Loaded of={settings}>{({ items }) => <Groups key={page} directory={directory} settings={items.filter(belongs)} />}</Loaded>
    </Box>
  );
}

function Groups({ settings: all, directory }: { settings: Setting[]; directory: boolean }) {
  const [topic, setTopic] = useState("All topics");
  const [changed, setChanged] = useState(false);
  const categories = [...new Set(all.map(topicOf))].sort();
  const settings = all.filter(one => directory
    ? (topic === "All topics" || topicOf(one) === topic) && (!changed || isChanged(one))
    : !SHOWN_ABOVE.has(one.id));
  const groupOf = directory && topic === "All topics" ? topicOf : sectionOf;
  const [unused, setUnused] = useState(false);
  const [text, setText] = useState("");
  const inUse = (one: Setting) => one.shown && !one.hidden;
  const hidden = settings.filter((one) => !inUse(one)).length;
  const shown = unused || changed ? settings : settings.filter(inUse);
  const words = wordsOf(text);
  const groups = [...new Set(shown.map(groupOf))];
  const service = all.find(one => one.id === "tts_service")?.value;
  if (!directory && typeof service === "string" && service.trim()) {
    const active = (name: string) => name.toLowerCase().replace(/[^a-z0-9]/g, "").includes(service.toLowerCase().replace(/[^a-z0-9]/g, ""));
    groups.sort((a, b) => Number(active(b)) - Number(active(a)));
  }
  return (
    <>
      {directory && <div className="filter-bar">
        <Pick name="Settings topic" options={["All topics", ...categories]} value={topic} onChange={setTopic} />
        <label><input type="checkbox" checked={changed} onChange={event => setChanged(event.target.checked)} /> Changed from default</label>
        <span className="soft">{settings.length} settings</span>
      </div>}
      {(directory || settings.length >= FILTER_FROM) && (
        <input type="search" aria-label="Filter the settings of this page" placeholder={`Filter these ${settings.length} settings`} value={text} onChange={(event) => setText(event.target.value)} />
      )}
      {words.length > 0
        ? <Hits key={text} settings={findSettings(settings, words)} />
        : groups.map((group) => <Group key={group} name={group} settings={shown.filter((one) => groupOf(one) === group)} alone={groups.length === 1} />)}
      {!shown.length && !words.length && <Empty>No active settings match these filters.</Empty>}
      <p className="soft">Profiles, the tag editor and the live editor are on <MantellaLink>Mantella's own page</MantellaLink>.</p>
      {!changed && hidden > 0 && words.length === 0 && (
        <button type="button" className="link" aria-pressed={unused} onClick={() => setUnused(!unused)}>
          {unused ? `Show fewer: leave out ${hidden}` : `Show all: ${hidden} more, rarely needed or not in use now`}
        </button>
      )}
    </>
  );
}

const FEW_ENOUGH = 12; // a page with one group this short shows its settings right away

function Hits({ settings }: { settings: Setting[] }) {
  if (settings.length === 0) return <Empty>No setting on this page fits. The search at the left looks on every page.</Empty>;
  return <PagedRows items={settings} size={MANY}>{(setting) => <SettingRow key={setting.id} setting={setting} />}</PagedRows>;
}

function Group({ name, settings, alone }: { name: string; settings: Setting[]; alone: boolean }) {
  const [isOpen, setOpen] = useState(false);
  const rows = () => <PagedRows items={settings} size={MANY}>{(setting) => <SettingRow key={setting.id} setting={setting} />}</PagedRows>;
  if (alone && settings.length <= FEW_ENOUGH) return rows();
  return (
    <details className="group" open={isOpen} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary><h3>{name}</h3> <span className="soft">{settings.length} {settings.length === 1 ? "setting" : "settings"}</span></summary>
      {isOpen && rows()}
    </details>
  );
}
