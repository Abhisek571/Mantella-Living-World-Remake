import { useDataProvider } from "@refinedev/core";
import type { Own } from "../../api/types";
import { usePlaythrough } from "../../layout/playthrough";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Field } from "../../shared/inputs";
import { useDraft } from "../../shared/useDraft";
import { toForm, toServer } from "./ownFields";

type Now = { now: string; told_others: string };
type Props = { name: string; path: string; own: Own };

/**
 * How an NPC is doing in the playthrough on the page (bio_evolve, kept per save). Apart from the override on purpose:
 * it changes as the player plays, and another playthrough has its own.
 */
export function RightNow({ name, path, own }: Props) {
  const playthrough = usePlaythrough();
  return (
    <Box name={`Right now in ${playthrough}`} about={`Only for ${playthrough}. It changes by itself as you play, and your other playthroughs have their own. The override does not change it.`}>
      {own.met
        ? <NowForm name={name} path={path} own={own} />
        : <p className="soft">Talk to {name} once in the game first. Then you can see and write here how they are doing, and what others say about them.</p>}
    </Box>
  );
}

function NowForm({ name, path, own }: Props) {
  const provider = useDataProvider()();
  const save = useSave();
  const saved = toForm(own);
  const { draft, change, clear, dirty } = useDraft<Now>(`${path}/now`);
  const form = { now: saved.now, told_others: saved.told_others, ...draft };
  // the server keeps the whole of what the player wrote in one file, so the override goes along unchanged
  const put = (next: Now) => provider.custom!({ url: `${path}/own`, method: "put", payload: toServer({ ...saved, ...next }) });
  const store = async () => {
    if (await save({ what: name, run: () => put(form), undo: () => put(saved) })) clear();
  };
  return (
    <form className="npc-now" onSubmit={(event) => { event.preventDefault(); void store(); }}>
      <Field
        name="How they are doing now" lines={3} hint="Tired from the road, but glad to be out of Whiterun." note="Fills in by itself after your talks. You can also write it yourself."
        value={form.now} onChange={(now) => change({ now })}
      />
      <Field
        name="What others say about them" lines={2} hint={`${name} is said to be looking for work.`} note={`NPCs who know ${name} have heard this.`}
        value={form.told_others} onChange={(told_others) => change({ told_others })}
      />
      <div className="act left">
        <button type="submit" className="btn main" disabled={!dirty}>Save</button>
        {dirty && <button type="button" className="btn" onClick={clear}>Undo my changes</button>}
      </div>
    </form>
  );
}
