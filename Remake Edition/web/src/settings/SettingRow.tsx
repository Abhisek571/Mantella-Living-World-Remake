import { CaptureOffset, parseOffset } from "./CaptureOffset";
import { useDrafts } from "./PromptDrafts";
import { actionName } from "../pages/actions/choices";
import { useState } from "react";
import type { Setting, SettingValue } from "../api/types";
import { Ask, usePanel } from "../layout/HelpPanel";
import { LineInput, Pick, Tick } from "../shared/inputs";
import { Row } from "../shared/Row";
import { HelpText } from "./HelpText";
import { isTool, MantellaLink } from "./mantellaTools";
import { inWords, isChanged, isNumber, problemWith, valueOf } from "./rules";
import { useSettingSaver } from "./useSettingSaver";

type Control = { setting: Setting; shown: SettingValue; change: (value: SettingValue) => void };

/** One of Mantella's settings with the control that fits it. `where` names its page, for the search. */
export function SettingRow({ setting, where }: { setting: Setting; where?: string }) {
  const { drafts } = useDrafts();
  const { shown, saving, change } = useSettingSaver(setting);
  const [open, setOpen] = useState(false);
  const big = setting.type === "long" || setting.type === "many";
  const help = <Ask name={setting.name}><SettingHelp setting={setting} onBack={() => void change(setting.default)} /></Ask>;
  if (isTool(setting.id)) return <Row long name={setting.name} id={setting.id} act={<><MantellaLink className="btn">Open</MantellaLink>{help}</>}>On Mantella's own page</Row>;
  const state = where ?? (setting.shown ? undefined : "Not used with what you picked elsewhere");
  return (
    <>
      <Row long
        name={setting.name} id={setting.id} changed={isChanged(setting)}
        act={<>
          {big
            ? <button type="button" className="btn" aria-expanded={open} aria-label={`${open ? "Close" : "Change"}: ${setting.name}`} onClick={() => setOpen(!open)}>{open ? "Close" : "Change"}</button>
            : <SmallControl setting={setting} shown={shown} change={(value) => void change(value)} />}
          {help}
        </>}
      >
        {drafts.has(setting.id) ? "Unsaved draft" : state ?? (setting.type === "many" ? countOf(setting) : undefined)}
      </Row>
      {open && (setting.type === "long"
        ? <LongText setting={setting} shown={shown} saving={saving} change={change} />
        : <Many setting={setting} shown={shown} change={(value) => void change(value)} />)}
    </>
  );
}

const countOf = (setting: Setting): string => `${(setting.value as string[]).length} of ${setting.options?.length ?? 0} on`;

function SmallControl({ setting, shown, change }: Control) {
  if (setting.type === "bool") return <Tick name={setting.name} on={shown === true} onChange={change} />;
  const offsets = setting.id === "capture_offset" && parseOffset(String(shown));
  if (offsets) return <CaptureOffset values={offsets} change={change} />;
  const options = setting.options ?? [];
  const named = options.map((value) => ({ value, label: setting.option_names?.[value] ?? value }));
  if (setting.type === "choice" && !setting.free) return <Pick name={setting.name} value={String(shown)} options={named} onChange={change} />;
  return (
    <LineInput
      name={setting.name} value={String(shown)} numeric={isNumber(setting)} options={options}
      check={(text) => problemWith(setting, text)} onSave={(text) => change(valueOf(setting, text))}
    />
  );
}

const LEAST_LINES = 4;
const MOST_LINES = 18;

function LongText({ setting, shown, change, saving }: Omit<Control, "change"> & { saving: boolean; change: (text: string) => Promise<boolean> }) {
  const { drafts, update } = useDrafts();
  const text = drafts.get(setting.id) ?? String(shown);
  const setText = (value: string) => update(setting.id, value === shown ? undefined : value);
  const save = async () => { if (await change(text)) update(setting.id, undefined, text); };
  const lines = Math.min(MOST_LINES, Math.max(LEAST_LINES, text.split("\n").length + 1));
  return (
    <div className="unfold">
      <details><summary>Compare with default</summary><pre className="baseline">{String(setting.default)}</pre></details>
      <textarea disabled={saving} aria-label={setting.name} rows={lines} value={text} onChange={(event) => setText(event.target.value)} />
      <div className="act left">
        <button type="button" className="btn main" disabled={saving || text === shown} onClick={() => void save()}>Save</button>
        <button type="button" className="btn" disabled={saving || !drafts.has(setting.id)} onClick={() => update(setting.id)}>Cancel</button>
        <button type="button" className="btn" disabled={saving || text === setting.default} onClick={() => setText(String(setting.default))}>Use default</button>
      </div>
    </div>
  );
}

function Many({ setting, shown, change }: Control) {
  const picked = shown as string[];
  const toggle = (option: string, on: boolean) =>
    // kept in the order of the options, so the same choice is always the same value
    change([...new Set([...(setting.options ?? []), ...picked])].filter((one) => (one === option ? on : picked.includes(one))));
  return (
    <div className="unfold many" role="group" aria-label={setting.name}>
      {(setting.options ?? []).map((option) => (
        <label key={option}><Tick name={option} on={picked.includes(option)} onChange={(on) => toggle(option, on)} /> {setting.page === "actions" && actionName(option) !== option ? actionName(option) + " (" + option + ")" : option}</label>
      ))}
    </div>
  );
}

function SettingHelp({ setting, onBack }: { setting: Setting; onBack: () => void }) {
  const { close } = usePanel();
  const { min, max } = setting;
  const short = setting.type !== "long";
  return (
    <>
      <HelpText text={setting.help || "Mantella gives no explanation for this one."} />
      <dl>
        {isNumber(setting) && typeof min === "number" && typeof max === "number" && <><dt>Takes</dt><dd>{min} to {max}</dd></>}
        {short && <><dt>Normally</dt><dd>{inWords(setting.default)}</dd></>}
      </dl>
      {isChanged(setting) && (
        <p><button type="button" className="btn" onClick={() => { onBack(); close(); }}>Put back to normal</button></p>
      )}
    </>
  );
}
