import { useState } from "react";
import { useDataProvider } from "@refinedev/core";
import { pathOf } from "../../api/client";
import { useAsk } from "../../api/hooks";
import type { Version, Versions as VersionsData } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Loaded } from "../../shared/Loaded";
import { SaveAs } from "../../shared/Presets";
import { Sure } from "../../shared/Sure";
import { useDraft } from "../../shared/useDraft";
import { holds, inForm, toServer, type OwnForm } from "./ownFields";

type Props = { who: string; path: string; form: OwnForm; saved: OwnForm; change: (part: Partial<OwnForm>) => void };

/** Older drafts also captured these playthrough fields. Never replay them over a newer conversation. */
function presetFields(version: Version) {
  const fields = inForm(version.fields);
  delete fields.now;
  delete fields.told_others;
  return fields;
}

/** A draft snapshot includes knowledge sliders, unlike the server's bio and background versions. */
const matches = (form: OwnForm, version: Version) => {
  const fields = presetFields(version);
  return holds(form, fields) && (fields.levels === undefined || JSON.stringify(form.levels) === JSON.stringify(fields.levels));
};

/** Only already-applied versions go to Mantella. Drafts belong to this NPC, save and browser tab. */
export function Versions({ who, path, form, saved, change }: Props) {
  const provider = useDataProvider()();
  const save = useSave();
  const versions = useAsk<VersionsData>(`${path}/versions`);
  const local = useDraft<{ items: Version[] }>(`${path}/presets`);
  const drafts = local.draft.items ?? [];
  const [selected, setSelected] = useState<string>();
  const [previous, setPrevious] = useState<Partial<OwnForm>>();
  const [error, setError] = useState("");
  const editing = JSON.stringify(form) !== JSON.stringify(saved);

  const load = (version: Version) => {
    const next = presetFields(version);
    setPrevious(Object.fromEntries(Object.entries(form).filter(([name]) => name in next)));
    setSelected(version.id);
    setError("");
    change(next);
  };
  const undo = () => {
    if (previous) change(previous);
    setPrevious(undefined);
    setSelected(undefined);
  };
  const keep = async (name: string, items: Version[]) => {
    if (items.some((item) => (editing || !drafts.includes(item)) && item.name.toLowerCase() === name.toLowerCase())) {
      setError("You already have one with that name. Pick another name.");
      return false;
    }
    setError("");
    setSelected(undefined);
    setPrevious(undefined);
    if (editing) {
      local.change({ items: [...drafts, { name, id: crypto.randomUUID(), mine: true, fields: toServer(form) }] });
      return true;
    }
    const kept = await save({
      what: name, done: `${name}: version saved`, run: () => provider.custom!({ url: `${path}/versions`, method: "post", payload: { name } }),
    });
    if (kept) setSelected(name);
    return kept;
  };

  const remove = (one: Version) => {
    if (drafts.includes(one)) {
      local.change({ items: drafts.filter(item => item.id !== one.id) });
      return;
    }
    void save({
      what: one.name, done: `${one.name}: version deleted`, run: () => provider.custom!({ url: `${path}/versions/${pathOf(one.id)}`, method: "delete" }),
    });
  };

  return (
    <Loaded of={versions} lines={1}>
      {({ items, active }) => {
        const all = [...drafts, ...items];
        // The original matches any version with an empty bio, even if its other fields differ.
        const picked = all.find(one => one.id === selected && matches(form, one)) ?? all.find(one => matches(form, one));
        const current = items.find(one => one.id === active && matches(saved, one));
        return (
          <Box name="Override preset" act={<span>In game · <b className="used">{current?.name ?? "Custom"}</b></span>}>
            <div className="presets">
              <select aria-label="Override preset" value={picked?.id ?? ""} disabled={!all.length}
                onChange={(event) => {
                  const version = all.find(item => item.id === event.target.value);
                  if (version) load(version);
                }}>
                <option value="" disabled>{all.length ? "Custom" : "No saved versions"}</option>
                {all.map(one => (
                  <option key={one.id} value={one.id}>
                    {one.mine ? one.name : "Original bio"}{drafts.includes(one) ? " (draft)" : ""}
                  </option>
                ))}
              </select>
              {previous && picked && picked.id === selected && <button type="button" className="btn" onClick={undo}>Undo preset</button>}
              <SaveAs key={String(editing)} button={editing ? "Keep as draft" : "Save as version"} hint="Name, such as Pirate" onSave={(name) => keep(name, all)} />
              {picked?.mine && <Sure key={picked.id} ask="Delete this version" yes="Yes, delete it" onYes={() => remove(picked)}>Delete {picked.name}? {who} stays as they are in your game.</Sure>}
            </div>
            {error && <p role="alert" className="bad">{error}</p>}
            <p className="soft small">{editing
              ? "Drafts keep all override fields in this tab only. To keep a permanent preset, choose Save, then Save as version."
              : `Saved versions keep the bio and background of ${who}. Voice and knowledge stay as they are. Original bio changes only the bio.`}</p>
          </Box>
        );
      }}
    </Loaded>
  );
}
