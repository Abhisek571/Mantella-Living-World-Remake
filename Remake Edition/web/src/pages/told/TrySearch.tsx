import { useState } from "react";
import { pathOf } from "../../api/client";
import { usePages } from "../../api/hooks";
import type { Memory, PersonSummary } from "../../api/types";
import { Box } from "../../shared/Box";
import { LineInput, Pick } from "../../shared/inputs";
import { Empty, Loaded } from "../../shared/Loaded";
import { FEW, MANY } from "../../shared/PagedRows";
import { Row } from "../../shared/Row";

/** Type a line and see which memories it would bring back. */
export function TrySearch() {
  const people = usePages<PersonSummary>("people", 1, MANY);
  const [picked, setPicked] = useState<string | null>(null);
  const [line, setLine] = useState("");
  const person = picked ?? people.data?.[0]?.id;
  return (
    <Box name="Try the memory search" about="Type a line you might say, and see which memories it would bring back.">
      <Loaded of={people} lines={2}>
        {(items) => items.length === 0
          ? <Empty>Talk to someone first. Then you can see what they remember.</Empty>
          : <>
            <Row name="Person" act={<Pick name="Person" value={person ?? ""} options={items.map(({ id, name }) => ({ value: id, label: name }))} onChange={setPicked} />} />
            <Row name="What you would say" act={<LineInput name="What you would say" value={line} placeholder="Don't I owe you money?" onSave={setLine} />}>Press Enter to search</Row>
          </>}
      </Loaded>
      {line && person && <Found person={person} line={line} />}
    </Box>
  );
}

function Found({ person, line }: { person: string; line: string }) {
  const found = usePages<Memory>(`people/${pathOf(person)}/memories`, 1, FEW, { find: line });
  return (
    <Loaded of={found}>
      {(items) => <>
        {items.length === 0 && <Empty>No memory fits that line.</Empty>}
        {items.map((one, at) => <Row key={one.id} name={at === 0 ? "Brings back" : "Then"} tone={at === 0 ? "ok" : undefined}>{one.text}</Row>)}
      </>}
    </Loaded>
  );
}
