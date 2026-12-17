import { useState, type FormEvent } from "react";
import { useDataProvider } from "@refinedev/core";
import { Link, useNavigate } from "react-router";
import { usePages } from "../../api/hooks";
import { usePlaythrough } from "../../layout/playthrough";
import type { NewPerson, PersonSummary } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Field } from "../../shared/inputs";
import { FEW } from "../../shared/PagedRows";
import { PickOrType } from "../../shared/PickOrType";
import { RACES } from "./ownFields";
import { tabPath } from "./tabs";
import { OwnVoiceNote, VoiceField } from "./VoiceField";

const NOBODY: Required<NewPerson> = { name: "", race: "", bio: "", voice: "" };

/** Sets up NPCs before the player meets them, one after the other: their name, who they are and their voice. */
export function AddPerson() {
  const provider = useDataProvider()();
  const save = useSave();
  const navigate = useNavigate();
  const playthrough = usePlaythrough();
  const [form, setForm] = useState(NOBODY);
  const [added, setAdded] = useState("");
  const change = (part: Partial<NewPerson>) => setForm((old) => ({ ...old, ...part }));

  const add = async (next: boolean) => {
    let id: string | undefined;
    const run = async () => { id = (await provider.create<PersonSummary>({ resource: "people", variables: form })).data.id; };
    if (!(await save({ what: form.name, done: `${form.name}: added`, run }))) return;
    if (!next) {
      void navigate(id ? tabPath(id, "yours") : "/people");
      return;
    }
    setAdded(form.name);
    setForm(NOBODY);
  };
  const submit = (event: FormEvent) => { event.preventDefault(); void add(true); };
  const ready = !!form.name.trim() && !!form.bio.trim();

  return (
    <form onSubmit={submit} className="add-npc">
      <h2 className="person-name">Set up an NPC</h2>
      <p className="soft">{`For followers and other NPCs from your mods, or anyone you have not talked to yet in ${playthrough}, such as Serana. Best before a new playthrough. What you write is their override: it counts in every playthrough, and when you meet them in the game, they already are that person.`}</p>
      {added && <p className="ok" role="status">{added} is set up. Type the next name below.</p>}
      <Box name="Who they are" about="What you write here stays for every playthrough.">
        <Field name="Name" hint="Serana" note="Exactly as the game shows it, or the game will not find them." value={form.name} onChange={(name) => change({ name })} required />
        <KnownAlready name={form.name.trim()} />
        <div className="field" data-row="Race">
          <b>Race</b>
          <PickOrType name="Race" hint="Such as Snow Elf" empty="Not sure: leave it to the game" groups={RACES} value={form.race} onChange={(race) => change({ race })} />
        </div>
        <Field
          name="Bio" lines={4} hint="A sellsword from Riften. Grumpy, loyal, hates mages." required value={form.bio} onChange={(bio) => change({ bio })}
          note="Who they are, in a few sentences: job, past and how they talk. Short on ideas? Write one line, press Add and open them, and let the AI write the rest there."
        />
      </Box>
      <Box name="Voice" about="How they sound. Leave it and they keep the voice the game gives them, or pick a ready-made one.">
        <VoiceField value={form.voice} original="The one the game gives them" onChange={(voice) => change({ voice })} />
        <OwnVoiceNote />
      </Box>
      <div className="act left">
        <button type="submit" className="btn main" disabled={!ready}>Add and do the next one</button>
        <button type="button" className="btn" disabled={!ready} onClick={() => void add(false)}>Add and open them</button>
        <button type="button" className="btn" onClick={() => void navigate("/people")}>Cancel</button>
      </div>
    </form>
  );
}

/** Someone Mantella already knows has a page of their own, where their bio is written: a new entry would be refused. */
function KnownAlready({ name }: { name: string }) {
  const found = usePages<PersonSummary>("people", 1, FEW, { q: name }, name.length > 1);
  const known = found.data?.find((one) => one.name.toLowerCase() === name.toLowerCase());
  if (!known) return null;
  return (
    <p className="flag" role="status">
      The game already knows {known.name}. <Link to={tabPath(known.id, "yours")}>Open the page of {known.name}</Link> and write the bio there, under Override.
    </p>
  );
}
