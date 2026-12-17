import { useDataProvider } from "@refinedev/core";
import { useNavigate } from "react-router";
import { TEST_WITHIN_MS } from "../../api/client";
import { useAsk } from "../../api/hooks";
import type { Filled, Own, Person } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { FromNotes } from "../../shared/FromNotes";
import { Field } from "../../shared/inputs";
import { Loaded } from "../../shared/Loaded";
import { Sure } from "../../shared/Sure";
import { useDraft } from "../../shared/useDraft";
import "./editor.css";
import { Background, Knowledge, Personality } from "./MoreFields";
import { TheirModVoice } from "./ModVoice";
import { inForm, isEmpty, toForm, toServer, type OwnForm } from "./ownFields";
import type { TabProps } from "./PersonView";
import { Versions } from "./Versions";
import { VoiceField } from "./VoiceField";

/** The override: who an NPC is in every playthrough, in one form. The same in Basic and Advanced. */
export function Change({ person, path, openTab }: TabProps) {
  const own = useAsk<Own>(`${path}/own`);
  return (
    <>
      <p className="soft">Your override is who {person.name} is in every playthrough: bio, voice, background, likes and knowledge. Talks never change it. Leave a field empty to keep the game's version. Nothing changes until you press Save.</p>
      <p className="soft small">How {person.name} is doing right now belongs to one playthrough only, so it is not part of the override. <button type="button" className="link" onClick={() => openTab("about")}>See it on Profile</button></p>
      <Loaded of={own} lines={5}>{(data) => <OwnEditor own={data} person={person} path={path} />}</Loaded>
    </>
  );
}

function OwnEditor({ own, person, path }: { own: Own; person: Person; path: string }) {
  const provider = useDataProvider()();
  const save = useSave();
  const saved = toForm(own);
  const navigate = useNavigate();
  const { draft, change, clear, dirty } = useDraft<OwnForm>(path);
  const form = { ...saved, ...draft };

  const put = (next: OwnForm) => provider.custom!({ url: `${path}/own`, method: "put", payload: toServer(next) });
  const remove = () => provider.custom!({ url: `${path}/own`, method: "delete" });
  const restore = async () => {
    await put(saved);
    if (isEmpty(saved) && !person.custom) await remove(); // leaves no empty file behind
  };

  const store = async () => {
    if (!dirty) return;
    const worked = await save({ what: person.name, run: () => put(form), undo: restore });
    if (worked) clear();
  };
  const removePerson = async () => {
    if (await save({ what: person.name, done: `${person.name}: removed`, run: remove })) void navigate("/people");
  };
  const toOriginal = async () => {
    if (await save({ what: person.name, done: `${person.name}: back to the original`, run: remove, undo: () => put(saved) })) clear();
  };
  const fill = async (notes: string) => {
    const { data } = await provider.custom!<Filled>({ url: `${path}/fill`, method: "post", payload: { notes }, meta: { within: TEST_WITHIN_MS } });
    const { always_true: more, ...rest } = inForm(data.fields);
    change({ ...rest, ...(more && { always_true: [form.always_true, more].filter(Boolean).join("\n") }) });
    return `Done. Read it through below, then press Save.${data.assumed ? ` Not in your notes, so the AI guessed: ${data.assumed}.` : ""}`;
  };

  return (
    <form className="npc-editor" onSubmit={(event) => { event.preventDefault(); void store(); }}>
      <Versions who={person.name} path={path} form={form} change={change} saved={saved} />
      <FromNotes
        button="Let the AI fill this in" optional={!!own.original?.bio} hint="Grumpy, hates mages, grew up in Riften. Or paste the text from a follower's mod page." run={fill}
        note="Write a few notes and the AI fills in the form below. It costs one AI request. Nothing is saved until you press Save."
      />
      <details className="group" open>
        <summary><h3>Personality</h3><span className="soft">Who they are and how they act</span></summary>
        <Biography original={own.original?.bio} bio={form.bio} onChange={(bio) => change({ bio })} />
        <Personality form={form} change={change} />
      </details>
      <section className="group open-group" data-row="Voice">
        <h3>Voice</h3>
        <p className="soft">How {person.name} sounds. Use the voice from their mod, or pick a ready-made one. Press Save to keep it.</p>
        <TheirModVoice name={person.name} value={form.voice} onUse={(voice) => change({ voice })} />
        <h4>Ready-made voice</h4>
        <VoiceField value={form.voice} original={own.original?.voice} onChange={(voice) => change({ voice })} />
      </section>
      <Background own={own} form={form} change={change} />
      <Knowledge own={own} form={form} change={change} />
      <div className="act left sticky">
        <button type="submit" className="btn main" disabled={!dirty}>Save</button>
        {dirty && <><button type="button" className="btn" onClick={clear}>Undo my changes</button><span className="soon">Not saved yet</span></>}
        {!dirty && person.custom && <Sure ask="Remove this NPC" yes="Yes, remove" onYes={() => void removePerson()}>Remove {person.name} and the bio you wrote? You cannot get it back.</Sure>}
        {!dirty && !person.custom && <button type="button" className="btn" disabled={isEmpty(saved)} onClick={() => void toOriginal()}>Back to the original</button>}
        {!dirty && !person.custom && !isEmpty(saved) && <small className="soft">Brings back the bio, voice and knowledge from the game. {person.name} keeps all memories.</small>}
      </div>
    </form>
  );
}

function Biography({ original, bio, onChange }: { original?: string | null; bio: string; onChange: (text: string) => void }) {
  return (
    <>
      <Field name="Bio" lines={5} hint={original || "A sellsword from Riften. Grumpy, loyal, hates mages."} note="A few sentences are enough: their job, their past and how they talk." value={bio} onChange={onChange} />
      {original && bio !== original && (
        bio.trim()
          ? <Sure ask="Start from the original bio" yes="Yes, replace it" onYes={() => onChange(original)}>This replaces what you wrote in Bio.</Sure>
          : <button type="button" className="link" onClick={() => onChange(original)}>Start from the original bio</button>
      )}
    </>
  );
}

