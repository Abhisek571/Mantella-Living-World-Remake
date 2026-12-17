import { useState } from "react";
import { NavLink, useNavigate, useParams, useSearchParams } from "react-router";
import { usePages } from "../../api/hooks";
import type { PersonSummary } from "../../api/types";
import { Page } from "../../layout/Page";
import { usePlaythrough } from "../../layout/playthrough";
import { Switches } from "../../settings/Switches";
import { Icon, roleIcon } from "../../shared/Icon";
import { personPath } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { MANY } from "../../shared/PagedRows";
import { Pager } from "../../shared/Pager";
import { AddPerson } from "./AddPerson";
import "./editor.css";
import { PersonView } from "./PersonView";

const NEW = "new";
const BY_NAME = `${NEW}?by=name`; // the same form, without the search of the player's mods
const npcs = (count: number): string => `${count} ${count === 1 ? "NPC" : "NPCs"}`;

/** The list at the left, one person at the right. On a phone: first the list, then the person. */
export function People({ adding = false }: { adding?: boolean }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const byName = adding && params.get("by") === "name";
  const [page, setPage] = useState(1);
  const [wanted, setWanted] = useState("");
  const query = wanted.trim();
  const people = usePages<PersonSummary>("people", page, MANY, query ? { q: query } : {});
  const look = (text: string) => { setWanted(text); setPage(1); };
  const first = people.data?.[0];
  const open = adding ? null : (id ?? first?.id ?? null);
  const playthrough = usePlaythrough();

  return (
    <Page name="NPCs" about={`Everyone you have talked to in ${playthrough}, newest on top. Your other playthroughs have their own list. Pick someone to see what they remember, or to change who they are and how they sound.`}>
      <div className={id || adding ? "two picked" : "two"}>
        <nav aria-label="NPCs">
          <button type="button" className="btn main set-up" data-row="Set up an NPC" aria-pressed={adding && !byName} onClick={() => void navigate(`/people/${NEW}`)}>Set up NPCs from your mods</button>
          <button type="button" className="btn set-up" data-row="Write a bio for any NPC" aria-pressed={byName} onClick={() => void navigate(`/people/${BY_NAME}`)}>Write a bio for any NPC</button>
          <div data-row="Search NPCs">
            <input type="search" className="find" placeholder="Name or memory" aria-label="Search NPCs by name, memory or fact"
              value={wanted} onChange={(event) => look(event.target.value)} />
          </div>
          <Loaded of={people} lines={6}>
            {(items) => items.map((one) => (
              <NavLink key={one.id} to={personPath(one.id)} className={one.id === open ? "here" : undefined}>
                <Icon name={roleIcon(one.who)} />
                <span>{one.name}<small>{[one.companion && "Follower", one.who].filter(Boolean).join(". ") || "You talked once"}</small></span>
              </NavLink>
            ))}
          </Loaded>
          <Pager page={page} size={MANY} total={people.total} onPage={setPage} back="Newer" next="Older" />
          {query
            ? <p className="soft small">{npcs(people.total)} found for "{query}".</p>
            : people.total > 0 && <p className="soft small">{npcs(people.total)} so far. Your latest talk is on top.</p>}
        </nav>
        <div className="person">
          {(id || adding) && <button type="button" className="link only-phone" onClick={() => void navigate("/people")}>All NPCs</button>}
          {adding && <AddPerson key={String(byName)} byName={byName} />}
          {open && <PersonView key={open} id={open} />}
          {!open && !adding && people.data && <Empty>{query ? "Nobody found. Try a part of the name, or a word from a memory, such as troll." : `You have not talked to anyone in ${playthrough} yet. In the game, look at an NPC, hold the wheel key and pick Talk, and they show up here. To write who someone is before you meet them, such as Serana, press Write a bio for any NPC. For followers from your mods, with their own voice, press Set up NPCs from your mods.`}</Empty>}
        </div>
      </div>
      <Switches page="people" head="For all NPCs" />
    </Page>
  );
}

export const AddPersonPage = () => <People adding />;
