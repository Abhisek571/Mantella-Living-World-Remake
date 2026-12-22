import { Pick } from "../../shared/inputs";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { useAsk, useWorldState } from "../../api/hooks";
import type { Today as TodayData, TodayItem } from "../../api/types";
import { Page } from "../../layout/Page";
import { Box } from "../../shared/Box";
import { personPath } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { PagedRows } from "../../shared/PagedRows";
import { Row, type RowTone } from "../../shared/Row";
import { wasStarted } from "../first-start/started";
import { FIRST_START_PATH } from "../page";
import { viewPath } from "../people/views";
import { LastTalks, Party } from "./Party";
import { Ready } from "./Ready";
import { whenAndWhere } from "./whenAndWhere";
import { Bounties, Feelings, LatestNews } from "./World";

const ROWS = 8;

export function Today() {
  const state = useWorldState();
  const navigate = useNavigate();
  const noKey = state.data?.ai.key === "missing";
  const isNew = noKey && !wasStarted();
  useEffect(() => { if (isNew) void navigate(FIRST_START_PATH, { replace: true }); }, [isNew, navigate]);

  return (
    <Page name={whenAndWhere(state.data?.game)} about="Your journal, companions and recent conversations.">
      <div className="home">
        <Ready state={state} />
        <div>
          <Journal />
          <LatestNews />
        </div>
        <div className="home-side">
          <Party />
          <LastTalks />
        </div>
        <div className="home-side below">
          <Feelings />
          <Bounties />
        </div>
      </div>
    </Page>
  );
}

/** Where each kind is at home, and the name of that page. */
const PAGE_OF: Record<TodayItem["kind"], { path: string; name: string }> = {
  debt: { path: "/deals", name: "Deals" },
  wedding: { path: "/love", name: "Relationships" },
  promise: { path: "/memories", name: "Memories" },
  wish: { path: "/memories", name: "Memories" },
  news: { path: "/skyrim", name: "Rumors and lore" },
  companion: { path: "/companions", name: "Followers" },
};

const filters = ["All", "Urgent", { value: "promise", label: "Promises" }, { value: "wish", label: "Wishes" },
  { value: "debt", label: "Debts" }, { value: "companion", label: "Followers" }, { value: "wedding", label: "Weddings" }, { value: "news", label: "News" }];

const priority = (item: TodayItem) => item.late ? 2 : item.urgent ? 1 : 0;
const toneOfItem = ({ late, urgent }: TodayItem): RowTone | undefined => (late ? "bad" : urgent ? "soon" : undefined);

/** The name leads to the person, the link at the end to the page with all of its kind. */
function TodayRow({ item }: { item: TodayItem }) {
  const page = PAGE_OF[item.kind];
  const person = item.person_id ? (item.kind === "promise" ? viewPath(item.person_id, "remembers") : personPath(item.person_id)) : undefined;
  return (
    <Row name={item.who} to={person} tone={toneOfItem(item)} act={<>{priority(item) > 0 && <strong>{item.late ? "Overdue" : "Urgent"}</strong>}<Link to={page.path} aria-label={`Open ${page.name}`}>{page.name}</Link></>}>
      {item.text}
    </Row>
  );
}

function Journal() {
  const [filter, setFilter] = useState("All");
  const today = useAsk<TodayData>("today");
  const pick = <Pick name="Filter journal" value={filter} options={filters} onChange={setFilter} />;
  const matches = (item: TodayItem) => filter === "All" || (filter === "Urgent" ? priority(item) > 0 : item.kind === filter);
  return (
    <Box name="Journal" act={pick} about="Choose a name to see the NPC’s profile.">
      <Loaded of={today}>
        {({ items }) => {
          if (!items.length) return <Empty>Nothing waits for you yet. When an NPC lends you gold, you make a promise, or news spreads in the game, it shows up here.</Empty>;
          const visible = items.filter(matches).sort((a, b) => priority(b) - priority(a));
          if (!visible.length) return <Empty>No entries for this filter.</Empty>;
          return <PagedRows key={filter} items={visible} size={ROWS}>{item => <TodayRow key={item.id} item={item} />}</PagedRows>;
        }}
      </Loaded>
    </Box>
  );
}
