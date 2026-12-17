import { useState, type FormEvent } from "react";
import { useDataProvider } from "@refinedev/core";
import { Link, useNavigate } from "react-router";
import { usePages } from "../../api/hooks";
import { usePlaythrough } from "../../layout/playthrough";
import type { ModVoice, NewPerson, PersonSummary } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Field } from "../../shared/inputs";
import { FEW } from "../../shared/PagedRows";
import { Pager } from "../../shared/Pager";
import { FILTERS, npcsOf, pickOut, standingOf, type FilterId } from "./modNpcs";
import { tabPath } from "./tabs";
import { isVoice, ModClipPlayer, SearchMods, useModVoices, type ModVoicesFound } from "./ModVoice";
import { VoiceField } from "./VoiceField";

const NOBODY: Required<NewPerson> = { name: "", race: "", bio: "", voice: "" };
const SHOWN = 30;

type Picked = { name: string; voice: ModVoice };

/**
 * Sets up NPCs from the player's mods, one after the other: find them, write who they are, give them their voice.
 * byName: for any NPC, typed by name, without the search of the mods.
 */
export function AddPerson({ byName = false }: { byName?: boolean }) {
  const provider = useDataProvider()();
  const save = useSave();
  const navigate = useNavigate();
  const found = useModVoices();
  const playthrough = usePlaythrough();
  const [form, setForm] = useState(NOBODY);
  const [picked, setPicked] = useState<Picked | null>(null);
  const [added, setAdded] = useState("");
  const change = (part: Partial<NewPerson>) => setForm((old) => ({ ...old, ...part }));
  const pick = (one: Picked) => {
    setPicked(one);
    setAdded("");
    setForm({ ...NOBODY, name: one.name, voice: one.voice.own ? one.voice.id : "" }); // a shared voice is left to the game
  };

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
    setPicked(null);
    found.found.again();
  };
  const submit = (event: FormEvent) => { event.preventDefault(); void add(true); };
  const ready = !!form.name.trim() && !!form.bio.trim();

  return (
    <form onSubmit={submit} className="add-npc">
      <h2 className="person-name">{byName ? "Write a bio for any NPC" : "Set up an NPC"}</h2>
      <p className="soft">{byName
        ? `For anyone you have not talked to yet in ${playthrough}. Type their name, then write who they are. What you write is their override: it counts in every playthrough, and when you meet them in the game, they already are that person.`
        : "For followers and other NPCs from your mods, best before a new playthrough. You do not need this for anyone you have talked to: they show up here by themselves."}</p>
      {added && <p className="ok" role="status">{added} is set up. {byName ? "Type the next name below." : "Pick the next one below."}</p>}
      {!byName && (
        <Box name="1. Find them in your mods" about="Every NPC from your mods with recorded lines. Pick one and their name is filled in, and their voice if the mod gives them one of their own. An override is the bio you write for an NPC: it counts in every playthrough. Use the lists to see who still needs an override, or whose own voice still needs to be extracted and set up. Or skip this and type a name below.">
          <SearchMods {...found} />
          <ModNpcList found={found} picked={picked?.name ?? ""} onPick={pick} onOpen={(id) => void navigate(tabPath(id, "yours"))} />
        </Box>
      )}
      <Box name={byName ? "Who they are" : "2. Who they are"} about="What you write here stays for every playthrough.">
        <Field name="Name" hint={byName ? "Serana" : "Lydia"} note="Exactly as the game shows it, or the game will not find them." value={form.name} onChange={(name) => change({ name })} required />
        <KnownAlready name={form.name.trim()} />
        <Field name="Race" hint="Nord" value={form.race} onChange={(race) => change({ race })} />
        <Field
          name="Bio" lines={4} hint="A sellsword from Riften. Grumpy, loyal, hates mages." required value={form.bio} onChange={(bio) => change({ bio })}
          note="Who they are, in a few sentences: job, past and how they talk. Short on ideas? Write one line, press Add and open them, and let the AI write the rest there."
        />
      </Box>
      <Box name={byName ? "Voice" : "3. Voice"} about="How they sound. Use the voice from their mod, or pick a ready-made one.">
        {picked?.voice.own && <ModClipPlayer voice={picked.voice} found={found} name={picked.name} used={isVoice(form.voice, picked.voice)} onUse={(voice) => change({ voice })} />}
        <VoiceField value={form.voice} original="The one the game gives them" onChange={(voice) => change({ voice })} />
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

type ListProps = { found: ModVoicesFound; picked: string; onPick: (one: Picked) => void; onOpen: (id: string) => void };

/** Every NPC of the player's mods with recorded lines, in the lists a new playthrough needs. Someone already on the page opens instead. */
function ModNpcList({ found, picked, onPick, onOpen }: ListProps) {
  const [text, setText] = useState("");
  const [filter, setFilter] = useState<FilterId>("all");
  const [page, setPage] = useState(1);
  const data = found.found.data;
  if (!data?.searched || data.running) return null;
  const everyone = npcsOf(data.items);
  const npcs = pickOut(everyone, filter, text);
  const shown = npcs.slice((page - 1) * SHOWN, page * SHOWN);
  const choose = (id: FilterId) => { setFilter(id); setPage(1); };
  return (
    <div className="unfold finder">
      <div className="tabs" role="group" aria-label="Show">
        {FILTERS.map(({ id, name }) => (
          <button key={id} type="button" aria-pressed={id === filter} onClick={() => choose(id)}>{name} ({pickOut(everyone, id, "").length})</button>
        ))}
      </div>
      <input
        type="search" aria-label="Find an NPC from your mods" placeholder="Name or mod" value={text}
        onChange={(event) => { setText(event.target.value); setPage(1); }} onKeyDown={(event) => { if (event.key === "Enter") event.preventDefault(); }}
      />
      {npcs.length === 0 && <p className="soft">Nobody in this list. Pick another list above, or try a part of the name or of the mod.</p>}
      <ul>
        {shown.map((npc) => (
          <li key={`${npc.voice.id}-${npc.name}`}>
            {npc.person_id
              ? <button type="button" onClick={() => onOpen(npc.person_id!)}>{npc.name}<small>{npc.voice.mod}. {standingOf(npc)}. Already on your NPC list: opens their override</small></button>
              : <button type="button" aria-pressed={npc.name === picked} onClick={() => onPick({ name: npc.name, voice: npc.voice })}>{npc.name}<small>{npc.voice.mod}. {standingOf(npc)}</small></button>}
          </li>
        ))}
      </ul>
      <Pager page={page} size={SHOWN} total={npcs.length} onPage={setPage} />
    </div>
  );
}
