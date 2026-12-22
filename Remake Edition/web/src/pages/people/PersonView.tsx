import { useEffect } from "react";
import { useSearchParams } from "react-router";
import { pathOf } from "../../api/client";
import { useAsk } from "../../api/hooks";
import type { Person } from "../../api/types";
import { pointAt } from "../../layout/HelpPanel";
import { Loaded } from "../../shared/Loaded";
import { About } from "./About";
import { Change } from "./Change";
import { KnowsNow } from "./KnowsNow";
import { Remembers, StartOver } from "./Remembers";
import { boxOf } from "./views";

export type ViewProps = { person: Person; path: string };

/** Everything about one NPC on one page, or the form of their override. Which one stands in the address, so a link can lead straight to it. */
export function PersonView({ id }: { id: string }) {
  const path = `people/${pathOf(id)}`;
  const person = useAsk<Person>(path);
  const [params, setParams] = useSearchParams();
  const view = params.get("tab");
  const changing = view === "yours";
  return (
    <Loaded of={person} lines={5}>
      {(data) => <>
        <div className="person-head">
          <h2 className="person-name">{data.name}</h2>
          {data.who && <span className="soft">{data.who}</span>}
          <button type="button" className={changing ? "btn" : "btn main"} onClick={() => setParams(changing ? {} : { tab: "yours" }, { replace: true })}>{changing ? "Back to profile" : "Edit NPC"}</button>
        </div>
        {changing ? <Change person={data} path={path} /> : <Sheet person={data} path={path} box={boxOf(view)} />}
      </>}
    </Loaded>
  );
}

/** Who they are, what they remember, what they know: side by side as far as there is room. box: the one to scroll to. */
function Sheet({ person, path, box }: ViewProps & { box: string | undefined }) {
  useEffect(() => { if (box) pointAt(box); }, [box]);
  return (
    <div className="sheet">
      <div><Remembers person={person} path={path} /></div>
      <div><About person={person} path={path} /></div>
      <div>
        <KnowsNow person={person} path={path} />
        <StartOver person={person} path={path} />
      </div>
    </div>
  );
}
