import { useSearchPage } from "../../shared/useSearchPage";
import { useState } from "react";
import { useDataProvider } from "@refinedev/core";
import { usePages } from "../../api/hooks";
import type { Lore } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Field } from "../../shared/inputs";
import { Empty, Loaded } from "../../shared/Loaded";
import { FEW } from "../../shared/PagedRows";
import { Pager } from "../../shared/Pager";
import { Row } from "../../shared/Row";

type LoreText = { text: string; who: string };

/** What the player added to the world: a fact, and who knows it. */
export function LoreList() {
  const { page, setPage, query, setQuery, filters } = useSearchPage();
  const [editing, setEditing] = useState<string | null>(null); // an id, or "new"
  const lore = usePages<Lore>("lore", page, FEW, filters);
  const provider = useDataProvider()();
  const save = useSave();
  const close = () => setEditing(null);

  const add = async (next: LoreText) => {
    if (await save({ what: "Your fact", run: () => provider.create({ resource: "lore", variables: next }) })) close();
  };
  const change = async (one: Lore, next: LoreText) => {
    const write = ({ text, who }: LoreText) => provider.update({ resource: "lore", id: one.id, variables: { text, who } });
    if (await save({ what: "Your fact", run: () => write(next), undo: () => write(one) })) close();
  };
  const remove = (one: Lore) => void save({
    what: "Your fact", done: "Your fact: removed",
    run: () => provider.deleteOne({ resource: "lore", id: one.id }),
    undo: () => provider.create({ resource: "lore", variables: { text: one.text, who: one.who } }),
  });

  return (
    <Box name="Your own lore" about="Facts that are true in your Skyrim but not in the game files, and who knows them. NPCs who know a fact talk about it as true.">
      <input type="search" aria-label="Search facts or audiences" placeholder="Search facts or audiences" disabled={editing !== null} value={query} onChange={e => setQuery(e.target.value)} />
      <Loaded of={lore}>
        {(items) => <>
          {items.length === 0 && editing !== "new" && (query ? <Empty>No matching facts.</Empty> : <Empty>No lore of your own yet. Press Add a fact, write what is true, such as “The mill's saw broke”, and say who knows it.</Empty>)}
          {items.map((one) => editing === one.id
            ? <LoreForm key={one.id} start={one} onSave={(next) => void change(one, next)} onCancel={close} />
            : (
              <Row long key={one.id} id={one.id} name={one.text} act={<>
                <button type="button" className="btn" disabled={editing !== null} aria-label={`Change: ${one.text}`} onClick={() => setEditing(one.id)}>Change</button>
                <button type="button" className="btn" disabled={editing !== null} aria-label={`Remove: ${one.text}`} onClick={() => remove(one)}>Remove</button>
              </>}>Known to: {one.who || "everyone"}</Row>
            ))}
          {editing === null && <Pager page={page} size={FEW} total={lore.total} onPage={setPage} />}
        </>}
      </Loaded>
      {editing === "new"
        ? <LoreForm start={{ text: "", who: "" }} onSave={(next) => void add(next)} onCancel={close} />
        : <div className="act left"><button type="button" className="btn" disabled={editing !== null} onClick={() => setEditing("new")}>Add a fact</button></div>}
    </Box>
  );
}

function LoreForm({ start, onSave, onCancel }: { start: LoreText; onSave: (next: LoreText) => void; onCancel: () => void }) {
  const [text, setText] = useState(start.text);
  const [who, setWho] = useState(start.who);
  return (
    <form className="unfold" onSubmit={(event) => { event.preventDefault(); onSave({ text: text.trim(), who: who.trim() }); }}>
      <Field name="What is true" hint="The mill's saw broke." value={text} lines={2} onChange={setText} required />
      <Field name="Who knows it" hint="Riverwood" value={who} onChange={setWho} note="Write a town such as Riverwood, a hold such as The Rift, everyone, or followers. Left empty, everyone knows it." />
      <div className="act left">
        <button type="submit" className="btn main" disabled={!text.trim()}>Save</button>
        <button type="button" className="btn" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
