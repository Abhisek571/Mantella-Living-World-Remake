import { useState } from "react";
import { useDataProvider } from "@refinedev/core";
import { pathOf } from "../../api/client";
import { useAsk } from "../../api/hooks";
import type { Version, Versions as VersionsData } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Loaded } from "../../shared/Loaded";
import { Presets, SaveAs } from "../../shared/Presets";
import { Sure } from "../../shared/Sure";
import { useDraft } from "../../shared/useDraft";
import { holds, inForm, toServer, type OwnForm } from "./ownFields";

type Props = { who: string; path: string; form: OwnForm; saved: OwnForm; change: (part: Partial<OwnForm>) => void };

/** A draft snapshot includes knowledge sliders, unlike the server's bio and background versions. */
const matches = (form: OwnForm, version: Version) => {
  const fields = inForm(version.fields);
  return holds(form, fields) && (fields.levels === undefined || JSON.stringify(form.levels) === JSON.stringify(fields.levels));
};

/** Only already-applied versions go to Mantella. Drafts belong to this NPC, save and browser tab. */
export function Versions({ who, path, form, saved, change }: Props) {
  const provider = useDataProvider()();
  const save = useSave();
  const versions = useAsk<VersionsData>(`${path}/versions`);
  const local = useDraft<{ items: Version[] }>(`${path}/presets`);
  const drafts = local.draft.items ?? [];
  const [error, setError] = useState("");
  const editing = JSON.stringify(form) !== JSON.stringify(saved);

  const keep = async (name: string, items: Version[]) => {
    if (items.some((item) => item.name.toLowerCase() === name.toLowerCase())) {
      setError("You already have one with that name. Pick another name.");
      return false;
    }
    setError("");
    if (editing) {
      local.change({ items: [...drafts, { name, id: crypto.randomUUID(), mine: true, fields: toServer(form) }] });
      return true;
    }
    return save({
      what: name, done: `${name}: version saved`, run: () => provider.custom!({ url: `${path}/versions`, method: "post", payload: { name } }),
    });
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
        const picked = all.find(one => matches(form, one));
        const current = items.find(one => one.id === active && matches(saved, one));
        const choices = all.map(one => drafts.includes(one) ? { ...one, name: one.name + " (draft)" } : one);
        return (
          <Box name="Versions" about={`Keep more than one ${who}, such as a pirate and a priest. Pick one to fill in the form below, then press Save to play with it.`}>
            <p className="soft">In your game now: <b className="used">{current?.name ?? "Your own changes"}</b></p>
            <Presets name="Version" items={choices} picked={picked?.id ?? null} inUse={current?.id ?? null} onPick={(one) => change(inForm(one.fields))}>
              <SaveAs key={String(editing)} button={editing ? "Keep as draft" : "Save as version"} hint="Name, such as Pirate" onSave={(name) => keep(name, all)} />
              {picked?.mine && <Sure key={picked.id} ask="Delete this version" yes="Yes, delete it" onYes={() => remove(picked)}>Delete {picked.name}? {who} stays as they are in your game.</Sure>}
            </Presets>
            {error && <p role="alert" className="bad">{error}</p>}
            <p className="soft small">{editing
              ? "A draft is gone when you close this browser tab. To keep it for good, press Save at the bottom, then Save as version."
              : `Save as version keeps ${who} as they are now, so you can come back to this later.`}</p>
          </Box>
        );
      }}
    </Loaded>
  );
}
