import { useSearchPage } from "../../shared/useSearchPage";
import { useState } from "react";
import { pathOf } from "../../api/client";
import { usePages } from "../../api/hooks";
import type { Memory, PersonSummary } from "../../api/types";
import { Box } from "../../shared/Box";
import { Empty, Loaded } from "../../shared/Loaded";
import { Pager } from "../../shared/Pager";
import { PagedRows } from "../../shared/PagedRows";
import { Pick } from "../../shared/inputs";
import { Row } from "../../shared/Row";
import { viewPath } from "../people/views";

const GROUP = 5;
const SIZE = 100;

export function Library() {
  const [open, setOpen] = useState(false);
  return <Box name="Memory library" act={<button className="btn" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Close library" : "Browse memories"}</button>}>
    {open && <Browser />}
  </Box>;
}

function Browser() {
  const { page, setPage, query, setQuery, filters } = useSearchPage();
  const [day, setDay] = useState("");
  const [status, setStatus] = useState("All");
  const people = usePages<PersonSummary>("people", page, GROUP, filters);
  return <>
    <div className="filter-bar">
      <input type="search" aria-label="Search NPCs or memories" placeholder="NPC or memory" value={query} onChange={e => setQuery(e.target.value)} />
      <input type="number" min="0" aria-label="Game day" placeholder="Game day" value={day} onChange={e => setDay(e.target.value)} />
      <Pick name="Memory visibility" value={status} options={["All", "Visible", "Forgotten"].map(value => ({ value, label: value }))} onChange={setStatus} />
    </div>
    <p className="soft">Search finds matching NPCs. Day and visibility filter the loaded memories for each NPC. Choose a name to edit memories.</p>
    <Loaded of={people}>{items => <>
      {!items.length && <Empty>No matching NPCs.</Empty>}
      {items.map(person => <Entries key={person.id} person={person} day={day} status={status} />)}
      <Pager page={page} size={GROUP} total={people.total} onPage={setPage} back="Previous NPCs" next="More NPCs" />
    </>}</Loaded>
  </>;
}

function Entries({ person, day, status }: { person: PersonSummary; day: string; status: string }) {
  const [page, setPage] = useState(1);
  const memories = usePages<Memory>(`people/${pathOf(person.id)}/memories`, page, SIZE);
  return <>
    <Row name={person.name} to={viewPath(person.id, "remembers")} />
    <Loaded of={memories}>{items => {
      const matches = items.filter(m => (!day || m.day === Number(day)) && (status === "All" || m.hidden === (status === "Forgotten")));
      return <>
        {!matches.length && <Empty>No matching memories here.</Empty>}
        <PagedRows key={day + status + page} items={matches}>{m => <Row key={m.id} name={m.day == null ? "Undated" : "Day " + m.day}>{m.hidden && "Forgotten · "}{m.text}</Row>}</PagedRows>
        <Pager page={page} size={SIZE} total={memories.total} onPage={setPage} back="Previous batch" next="Next batch" />
      </>;
    }}</Loaded>
  </>;
}
