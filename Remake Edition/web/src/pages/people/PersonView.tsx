import type { ComponentType } from "react";
import { useSearchParams } from "react-router";
import { pathOf } from "../../api/client";
import { useAsk } from "../../api/hooks";
import type { Person } from "../../api/types";
import { Icon, roleIcon } from "../../shared/Icon";
import { Loaded } from "../../shared/Loaded";
import { About } from "./About";
import { Change } from "./Change";
import { KnowsNow } from "./KnowsNow";
import { Remembers } from "./Remembers";
import { TAB_NAMES, tabOf, type TabId } from "./tabs";

export type TabProps = { person: Person; path: string; openTab: (tab: TabId) => void };

const VIEWS: Record<TabId, ComponentType<TabProps>> = { about: About, knows: KnowsNow, remembers: Remembers, yours: Change };
const IDS = Object.keys(VIEWS) as TabId[];

/** The open tab stands in the address, so a link can lead straight to it. */
export function PersonView({ id }: { id: string }) {
  const path = `people/${pathOf(id)}`;
  const person = useAsk<Person>(path);
  const [params, setParams] = useSearchParams();
  const tab = tabOf(params.get("tab"));
  const openTab = (next: TabId) => setParams({ tab: next }, { replace: true });
  const View = VIEWS[tab];
  return (
    <Loaded of={person} lines={5}>
      {(data) => <>
        <h2 className="person-name"><Icon name={roleIcon(data.who)} />{data.name}</h2>
        {data.who && <p className="soft person-who">{data.who}</p>}
        <div className="tabs" role="group" aria-label={`About ${data.name}`}>
          {IDS.map((one) => <button key={one} type="button" aria-pressed={one === tab} onClick={() => openTab(one)}>{TAB_NAMES[one]}</button>)}
        </div>
        <View person={data} path={path} openTab={openTab} />
      </>}
    </Loaded>
  );
}
