import { useState } from "react";
import { CharacterDetails } from "../people/CharacterDetails";
import { useDataProvider } from "@refinedev/core";
import { pathOf, TEST_WITHIN_MS } from "../../api/client";
import type { Player, PlayerPreset } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { FromNotes } from "../../shared/FromNotes";
import { Field } from "../../shared/inputs";
import { Presets, SaveAs, sameText } from "../../shared/Presets";
import { useDraft } from "../../shared/useDraft";

/** The part the player writes: a preset to start from, then their own words. */
export function Describe({ player }: { player: Player }) {
  const provider = useDataProvider()();
  const save = useSave();
  const { draft, change, clear } = useDraft<{ description: string }>("player");
  const text = draft.description ?? player.description;
  const [previous, setPrevious] = useState<string>();
  const replaceText = (description: string) => {
    if (description === text) return;
    setPrevious(text);
    change({ description });
  };
  const discard = () => {
    setPrevious(undefined);
    clear();
  };
  const changed = text !== player.description;
  const picked = player.presets.find((one) => sameText(one.text, text));
  const standard = player.presets.find((one) => one.default);
  const saved = player.presets.find((one) => sameText(one.text, player.description));

  const put = (description: string) => provider.custom!({ url: "player", method: "put", payload: { description } });
  const keep = (name: string, words: string) => provider.custom!({ url: "player/presets", method: "post", payload: { name, text: words } });
  const store = async (description: string, done?: string) => {
    if (await save({ what: "Player", done, run: () => put(description), undo: () => put(player.description) })) discard();
  };
  const remove = (one: PlayerPreset) => void save({
    what: one.name, done: `${one.name}: preset deleted`,
    run: () => provider.custom!({ url: `player/presets/${pathOf(one.id)}`, method: "delete" }), undo: () => keep(one.name, one.text),
  });
  const write = async (notes: string) => {
    const { data } = await provider.custom!<{ text: string }>({ url: "player/write", method: "post", payload: { notes }, meta: { within: TEST_WITHIN_MS } });
    replaceText(data.text);
    return "Done. The new description is in the box above. Change what you like, then press Save.";
  };

  return (
    <Box name="Your character" about="You write this part: how your character looks, talks and behaves. Every NPC reads it, from your next talk on.">
      <p className="soft">In use now: <b className="used">{inUse(player)}</b></p>
      <Presets name="Presets" items={player.presets} picked={picked?.id ?? null} inUse={saved?.id ?? null} onPick={(one) => replaceText(one.text)} />
      <p className="soft small">
        Pick a starting point or build your own. Save applies the description to future talks. Save as preset keeps a separate copy.
      </p>
      <CharacterDetails field="description" text={text} onAdd={replaceText} />
      {previous !== undefined && <button type="button" className="link" onClick={() => { change({ description: previous }); setPrevious(undefined); }}>Restore previous text</button>}
      <form onSubmit={(event) => { event.preventDefault(); void store(text); }}>
        <Field
          name="Description" lines={5} hint="A sellsword in battered armour. Says little, pays on time." value={text} onChange={(description) => change({ description })}
          note="Write in your own words. Leave out guilds, titles, deeds and relationships: the game tells NPCs those itself, as shown under What NPCs see. If you leave this empty, NPCs get the text from Mantella's menu in the game."
        />
        <div className="act left">
          <button type="submit" className="btn main" disabled={!changed}>Save</button>
          <SaveAs
            button="Save as preset" hint="Name of the preset" confirm="Save preset" disabled={!text.trim()}
            onSave={(name) => save({ what: name, done: presetSaved(name, changed), run: () => keep(name, text) })}
          />
          {changed && <><button type="button" className="btn" onClick={discard}>Discard changes</button><span className="soft">Unsaved changes</span></>}
          {!changed && standard && !sameText(standard.text, text) && (
            <button type="button" className="btn" onClick={() => void store(standard.text, `Player: back to ${standard.name}`)}>Go back to {standard.name}</button>
          )}
          {picked?.mine && <button type="button" className="btn" onClick={() => remove(picked)}>Delete this preset</button>}
        </div>
        <FromNotes
          button="Write it from my notes" hint="Breton, 30, ex-soldier, jokes when nervous, scar on the left cheek" run={write}
          note="Claude, the model that speaks for your NPCs, turns a few notes into a full description and puts it in the box above for you to read. That is one short request on your Anthropic account. Nothing is saved until you press Save."
        />
      </form>
    </Box>
  );
}

/** A new preset is not in use by itself: players took "preset saved" to mean NPCs already read it. */
export const presetSaved = (name: string, notInUse: boolean): string =>
  `${name}: preset saved${notInUse ? ". Press Save to use it" : ""}`;

function inUse({ active, presets, description }: Player): string {
  const preset = presets.find((one) => one.id === active);
  if (preset) return preset.name;
  return description ? "Your own words" : "The text from Mantella's menu in the game";
}
