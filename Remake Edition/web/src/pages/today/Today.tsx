import { useEffect } from "react";
import { Link, useNavigate } from "react-router";
import { useAsk, useWorldState } from "../../api/hooks";
import type { Today as TodayData, TodayItem } from "../../api/types";
import { Page } from "../../layout/Page";
import { Box } from "../../shared/Box";
import { Icon, type IconName } from "../../shared/Icon";
import { personPath } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { PagedRows } from "../../shared/PagedRows";
import { Row, type RowTone } from "../../shared/Row";
import { wasStarted } from "../first-start/started";
import { FIRST_START_PATH } from "../page";
import { tabPath } from "../people/tabs";
import { Ready } from "./Ready";
import { whenAndWhere } from "./whenAndWhere";

const ROWS = 8;

export function Today() {
  const state = useWorldState();
  const today = useAsk<TodayData>("today");
  const navigate = useNavigate();
  const noKey = state.data?.ai.key === "missing";
  const isNew = noKey && !wasStarted();
  useEffect(() => { if (isNew) void navigate(FIRST_START_PATH, { replace: true }); }, [isNew, navigate]);

  return (
    <Page name={whenAndWhere(state.data?.game)} about="Whether NPCs can answer you right now, and what is waiting for you in your game.">
      <Ready state={state} />
      <Box name="Journal" about="Debts due, promises, wishes, news and followers who need you. Click a name to open that NPC. The button opens the page with all of that kind.">
        <Loaded of={today}>
          {({ items }) => <>
            {items.length === 0 && <Empty>Nothing waits for you yet. When an NPC lends you gold, you make a promise, or news spreads in the game, it shows up here.</Empty>}
            <PagedRows items={items} size={ROWS}>{(item) => <TodayRow key={item.id} item={item} />}</PagedRows>
          </>}
        </Loaded>
      </Box>
    </Page>
  );
}

/** Where each kind is at home, and the name of that page. */
const PAGE_OF: Record<TodayItem["kind"], { path: string; name: string; icon: IconName }> = {
  debt: { path: "/deals", name: "Deals", icon: "coins" },
  wedding: { path: "/love", name: "Relationships", icon: "heart" },
  promise: { path: "/memories", name: "Memories", icon: "scroll" },
  wish: { path: "/memories", name: "Memories", icon: "star" },
  news: { path: "/skyrim", name: "Rumors and lore", icon: "speech" },
  companion: { path: "/companions", name: "Followers", icon: "followers" },
};

const toneOfItem = ({ late, urgent }: TodayItem): RowTone | undefined => (late ? "bad" : urgent ? "soon" : undefined);

/** The name leads to the person, the button to the page with all of its kind. */
function TodayRow({ item }: { item: TodayItem }) {
  const page = PAGE_OF[item.kind];
  const person = item.person_id ? (item.kind === "promise" ? tabPath(item.person_id, "remembers") : personPath(item.person_id)) : undefined;
  return (
    <Row name={<><Icon name={page.icon} />{item.who}</>} id={item.who} to={person} tone={toneOfItem(item)} act={<Link className="btn" to={page.path} aria-label={`Open ${page.name}`}>{page.name}</Link>}>
      {item.text}
    </Row>
  );
}
