import { useState, type FormEvent } from "react";
import { useDataProvider } from "@refinedev/core";
import { Link, useNavigate } from "react-router";
import { usePages } from "../../api/hooks";
import { usePlaythrough } from "../../layout/playthrough";
import type { ModNpc, NewPerson, PersonSummary } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Field } from "../../shared/inputs";
import { FEW } from "../../shared/PagedRows";
import { PickOrType } from "../../shared/PickOrType";
import { ModNpcList, SearchMods, useModNpcs } from "./ModNpcList";
import { RACES } from "./ownFields";
import { viewPath } from "./views";
import { OwnVoiceNote, VoiceField } from "./VoiceField";

const NOBODY: Required<NewPerson> = { name: "", race: "", bio: "", voice: "", base_id: "" };

/** Sets up NPCs before the player meets them, one after the other: their name, who they are and their voice. */
export function AddPerson() {
  const provider = useDataProvider()();
  const save = useSave();
  const navigate = useNavigate();
  const playthrough = usePlaythrough();
  const found = useModNpcs();
  const [form, setForm] = useState(NOBODY);
  const [picked, setPicked] = useState<ModNpc | null>(null);
  const [added, setAdded] = useState("");
  const change = (part: Partial<NewPerson>) => setForm((old) => ({ ...old, ...part }));
  // name, race and id stay as the mod has them, so the override is found for this NPC; a saved override comes back to change
  const pick = (npc: ModNpc) => {
    setPicked(npc);
    setAdded("");
    setForm({ name: npc.name, race: npc.race, base_id: npc.base_id, bio: npc.bio ?? "", voice: npc.voice ?? "" });
  };
  const typeInstead = () => { setPicked(null); setForm(NOBODY); };

  const add = async (next: boolean) => {
    let id: string | undefined;
    const { base_id, ...typed } = form; // an id only for an NPC picked from the mods
    const run = async () => { id = (await provider.create<PersonSummary>({ resource: "people", variables: base_id ? form : typed })).data.id; };
    if (!(await save({ what: form.name, done: `${form.name}: added`, run }))) return;
    if (!next) {
      void navigate(id ? viewPath(id, "yours") : "/people");
      return;
    }
    setAdded(form.name);
    setForm(NOBODY);
    setPicked(null);
    found.found.again();
  };
  const submit = (event: FormEvent) => { event.preventDefault(); void add(true); };
  const ready = !!form.name.trim() && !!form.bio.trim();

  return (
    <form onSubmit={submit} className="add-npc">
      <h2 className="person-name">Set up an NPC</h2>
      <p className="soft">{`For followers and other NPCs from your mods, or anyone you have not talked to yet in ${playthrough}, such as Serana. Best before a new playthrough. What you write is their override: it counts in every playthrough, and when you meet them in the game, they already are that person.`}</p>
      {added && <p className="ok" role="status">{added} is set up. Pick or type the next one below.</p>}
      <Box name="1. Find them in your mods" about="Every NPC your mods add, such as a custom follower. Pick one and their name and race are filled in below. An override is the bio you write for an NPC: use the lists to see who still needs one. Not listed? Type the name below instead.">
        <SearchMods {...found} />
        <ModNpcList found={found} picked={picked?.key ?? ""} onPick={pick} onOpen={(id) => void navigate(viewPath(id, "yours"))} />
      </Box>
      <Box name="2. Who they are" about="What you write here stays for every playthrough.">
        {picked ? (
          <div className="picked" role="status">
            <p><b>{picked.name}</b>, {picked.race_label || "race unknown"}, from {picked.mod} ({picked.plugin}).{picked.shared_name && " Only this NPC is set up, not others with the same name."}{picked.override && " They already have an override: what you change here replaces it."}</p>
            <button type="button" className="btn" onClick={typeInstead}>Type a name instead</button>
          </div>
        ) : (
          <>
            <Field name="Name" hint="Serana" note="Exactly as the game shows it, or the game will not find them." value={form.name} onChange={(name) => change({ name })} required />
            <KnownAlready name={form.name.trim()} />
            <div className="field" data-row="Race">
              <b>Race</b>
              <PickOrType name="Race" hint="Such as Snow Elf" empty="Not sure: leave it to the game" groups={RACES} value={form.race} onChange={(race) => change({ race })} />
            </div>
          </>
        )}
        <Field
          name="Bio" lines={4} hint="A sellsword from Riften. Grumpy, loyal, hates mages." required value={form.bio} onChange={(bio) => change({ bio })}
          note="Who they are, in a few sentences: job, past and how they talk. Short on ideas? Write one line, press Add and open them, and let the model write the rest there."
        />
      </Box>
      <Box name="3. Voice" about="How they sound. Leave it and they keep the voice the game gives them, or pick a ready-made one.">
        <VoiceField value={form.voice} original="The one the game gives them" onChange={(voice) => change({ voice })} />
        <OwnVoiceNote />
      </Box>
      <div className="act left">
        <button type="submit" className="btn main" disabled={!ready}>{picked?.override ? "Save and do the next one" : "Add and do the next one"}</button>
        {!picked?.shared_name && <button type="button" className="btn" disabled={!ready} onClick={() => void add(false)}>Add and open them</button>}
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
      The game already knows {known.name}. <Link to={viewPath(known.id, "yours")}>Open the page of {known.name}</Link> and write the bio there, under Override.
    </p>
  );
}
