import { useState } from "react";
import { useDataProvider } from "@refinedev/core";
import { usePages } from "../../api/hooks";
import type { Memory } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Empty, Loaded } from "../../shared/Loaded";
import { Meter } from "../../shared/Meter";
import { FEW } from "../../shared/PagedRows";
import { Pager } from "../../shared/Pager";
import { Sure } from "../../shared/Sure";
import { AddText } from "./AddText";
import { shorten } from "./KnowsNow";
import type { TabProps } from "./PersonView";
import { TextForm } from "./TextForm";

export function Remembers({ person, path }: TabProps) {
  const [page, setPage] = useState(1);
  const memories = usePages<Memory>(`${path}/memories`, page, FEW);
  const provider = useDataProvider()();
  const save = useSave();
  const wipe = () => void save({
    what: person.name, done: `${person.name} forgot you. The old file is in the folder living_world_memory_removed.`,
    run: () => provider.custom!({ url: `${path}/memories`, method: "delete" }),
  });
  return (
    <>
      <Box name="Memories of you" about={`After each talk, ${person.name} writes down what happened, as they saw it. They think back to these the next time you talk. Forget hides a memory, and you can bring it back.`}>
      <Loaded of={memories} lines={FEW}>
        {(items) => <>
          {items.length === 0 && <Empty>Nothing yet. Talk with {person.name} in the game, and the first memory shows up here when the talk ends.</Empty>}
          {items.map((memory) => <MemoryLine key={memory.id} memory={memory} name={person.name} resource={`${path}/memories`} />)}
          <Pager page={page} size={FEW} total={memories.total} onPage={setPage} back="Newer" next="Older" />
        </>}
      </Loaded>
      <AddText
        resource={`${path}/memories`} what="Memory" button="Add a memory" name={`What ${person.name} remembers`}
        hint="Dova gave me a silver ring to keep safe." onAdded={() => setPage(1)}
      />
      <Meter what="Sent with each answer" used={memories.extra.used} room={memories.extra.room} full={`${person.name}'s memory is nearly full. The oldest and weakest memories are left out first.`} />
      </Box>
      {memories.total > 0 && (
        <Box name="Start over" about={`${person.name} forgets every talk you had, as if you just met.`}>
          <Sure ask="Make them forget everything" yes="Yes, forget everything" onYes={wipe}>Forget all {memories.total}? A copy is kept in a backup folder, but this page cannot bring them back.</Sure>
        </Box>
      )}
    </>
  );
}

function MemoryLine({ memory, name, resource }: { memory: Memory; name: string; resource: string }) {
  const provider = useDataProvider()();
  const save = useSave();
  const [editing, setEditing] = useState(false);
  let id = memory.id; // a new text gives a memory a new id, and Undo needs that one
  const write = async (variables: Partial<Memory>) => {
    const answer = await provider.update<Memory>({ resource, id, variables });
    id = answer.data.id ?? id;
  };

  const change = async (text: string) => {
    const worked = await save({ what: "Memory", run: () => write({ text }), undo: () => write({ text: memory.text }) });
    if (worked) setEditing(false);
  };
  const hide = (hidden: boolean) => void save({
    what: "Memory", done: hidden ? `${name} forgot this` : `${name} remembers this again`,
    run: () => write({ hidden }), undo: () => write({ hidden: !hidden }),
  });

  if (editing) return <TextForm start={memory.text} name="Memory" onSave={(text) => void change(text)} onCancel={() => setEditing(false)} />;
  const short = shorten(memory.text);
  return (
    <div className={memory.hidden ? "memory hidden-one" : "memory"}>
      <span>
        {memory.text}
        <small>{[typeof memory.day === "number" && `Day ${memory.day}`, memory.source, memory.hidden && "Forgotten"].filter(Boolean).join(", ")}</small>
      </span>
      <button type="button" className="btn" aria-label={`Edit: ${short}`} onClick={() => setEditing(true)}>Edit</button>
      <button type="button" className="btn" aria-label={`${memory.hidden ? "Remember again" : "Forget"}: ${short}`} onClick={() => hide(!memory.hidden)}>{memory.hidden ? "Remember again" : "Forget"}</button>
    </div>
  );
}
