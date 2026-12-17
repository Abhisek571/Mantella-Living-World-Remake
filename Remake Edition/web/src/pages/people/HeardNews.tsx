import { useState } from "react";
import { usePages } from "../../api/hooks";
import type { Heard, Person } from "../../api/types";
import { Box } from "../../shared/Box";
import { Empty, Loaded } from "../../shared/Loaded";
import { FEW } from "../../shared/PagedRows";
import { Pager } from "../../shared/Pager";
import { TellRow } from "../../shared/TellRow";

/** What has reached this NPC. The player can tell them, or make them forget it. */
export function HeardNews({ person, path }: { person: Person; path: string }) {
  const [page, setPage] = useState(1);
  const news = usePages<Heard>(`${path}/news`, page, FEW);
  return (
    <Box name="News" about={`Things that happened in Skyrim, and whether word has reached ${person.name}. You can decide it yourself.`}>
      <Loaded of={news}>
        {(items) => <>
          {items.length === 0 && <Empty>No news yet. Big deeds, deaths and weddings show up here as they happen in your game.</Empty>}
          {items.map((one) => <TellRow key={one.id} long name={one.name} text={one.text} knows={one.knows} news={one.id} person={person.id} who={person.name} />)}
          <Pager page={page} size={FEW} total={news.total} onPage={setPage} back="Newer" next="Older" />
        </>}
      </Loaded>
    </Box>
  );
}
