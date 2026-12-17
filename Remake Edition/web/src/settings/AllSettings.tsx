import { useState } from "react";
import { useSettings } from "../api/hooks";
import type { Setting } from "../api/types";
import { useMode } from "../layout/mode";
import { findSettings, wordsOf } from "../pages/search/find";
import { Empty, Loaded } from "../shared/Loaded";
import { MANY, PagedRows } from "../shared/PagedRows";
import { MantellaLink } from "./mantellaTools";
import { headOf } from "./rules";
import { SettingRow } from "./SettingRow";

/** Settings that a page already shows above its list under a plain name. Listed again they would show twice. */
export const SHOWN_ABOVE = new Set([
  "llm_api", "model", "max_response_sentences_single", // LLM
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
  return (
    <section>
      <h2>Mantella settings</h2>
      <Loaded of={settings}>{({ items }) => <Groups settings={items.filter((one) => one.page === page)} />}</Loaded>
    </section>
  );
}

function Groups({ settings: all }: { settings: Setting[] }) {
  const settings = all.filter((one) => !SHOWN_ABOVE.has(one.id));
  const [unused, setUnused] = useState(false);
  const [text, setText] = useState("");
  const inUse = (one: Setting) => one.shown && !one.hidden;
  const hidden = settings.filter((one) => !inUse(one)).length;
  const shown = unused ? settings : settings.filter(inUse);
  const words = wordsOf(text);
  const groups = [...new Set(shown.map(headOf))];
  if (settings.length === 0) {
    return <Empty>{all.length ? "Mantella's settings for this page are all shown above." : "Mantella has no settings for this page in the version you have."}</Empty>;
  }
  return (
    <>
      <p className="soft">Press ? to read what one does. A dot marks what you changed.</p>
      {settings.length >= FILTER_FROM && (
        <input type="search" aria-label="Filter the settings of this page" placeholder={`Filter these ${settings.length} settings`} value={text} onChange={(event) => setText(event.target.value)} />
      )}
      {words.length > 0
        ? <Hits key={text} settings={findSettings(settings, words)} />
        : groups.map((group) => <Group key={group} name={group} settings={shown.filter((one) => headOf(one) === group)} alone={groups.length === 1} />)}
      <p className="soft">Profiles, the tag editor and the live editor are on <MantellaLink>Mantella's own page</MantellaLink>.</p>
      {hidden > 0 && words.length === 0 && (
        <button type="button" className="link" aria-pressed={unused} onClick={() => setUnused(!unused)}>
          {unused ? `Show fewer: leave out ${hidden}` : `Show all: ${hidden} more, rarely needed or not in use now`}
        </button>
      )}
    </>
  );
}

const FEW_ENOUGH = 12; // a longer group stays closed until the player opens it

function Hits({ settings }: { settings: Setting[] }) {
  if (settings.length === 0) return <Empty>No setting on this page fits. The search at the left looks on every page.</Empty>;
  return <PagedRows items={settings} size={MANY}>{(setting) => <SettingRow key={setting.id} setting={setting} />}</PagedRows>;
}

function Group({ name, settings, alone }: { name: string; settings: Setting[]; alone: boolean }) {
  const [isOpen, setOpen] = useState(alone && settings.length <= FEW_ENOUGH);
  return (
    <details className="group" open={isOpen} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary><h3>{name}</h3> <span className="soft">{settings.length} {settings.length === 1 ? "setting" : "settings"}</span></summary>
      {isOpen && <PagedRows items={settings} size={MANY}>{(setting) => <SettingRow key={setting.id} setting={setting} />}</PagedRows>}
    </details>
  );
}
