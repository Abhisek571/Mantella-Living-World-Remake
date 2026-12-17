import { useState } from "react";
import { useDataProvider } from "@refinedev/core";
import { pathOf } from "../../api/client";
import { useAsk, usePages } from "../../api/hooks";
import type { Knower, Listing, News, You } from "../../api/types";
import { Page } from "../../layout/Page";
import { useSave } from "../../save/SaveProvider";
import { Switches } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { Pick } from "../../shared/inputs";
import { Lines, toPerson } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { FEW, PagedRows } from "../../shared/PagedRows";
import { Pager } from "../../shared/Pager";
import { Row, toneOf } from "../../shared/Row";
import { TellRow } from "../../shared/TellRow";
import { LoreList } from "./LoreList";

export function Skyrim() {
  const [page, setPage] = useState(1);
  const news = usePages<News>("news", page, FEW);
  const you = useAsk<You>("you");
  return (
    <Page name="Rumors and lore" about="What has happened in your game, who has heard of it, and what people know of you. NPCs only talk about news that has reached them.">
      <Box name="News" about="Deeds, deaths and weddings, newest on top. News spreads over a few days in the game: first to family and friends, then the town, then the hold.">
        <Loaded of={news}>
          {(items) => <>
            {items.length === 0 && <Empty>No news yet. Big deeds, deaths and weddings show up here as they happen in your game.</Empty>}
            {items.map((one) => <NewsRow key={one.id} news={one} />)}
            <Pager page={page} size={FEW} total={news.total} onPage={setPage} back="Newer" next="Older" />
          </>}
        </Loaded>
      </Box>
      {news.data && news.data.length > 0 && <WhoKnows news={news.data} />}
      <Box name="Reputation per hold" about="How well known you are in each hold. NPCs there talk to you with this in mind.">
        <Loaded of={you}>{({ places }) => <Lines items={places ?? []} empty="Nobody has heard of you yet. Deeds that become news make you known." />}</Loaded>
      </Box>
      <LoreList />
      <Switches page="skyrim" head="Settings" />
    </Page>
  );
}

function NewsRow({ news }: { news: News }) {
  const provider = useDataProvider()();
  const save = useSave();
  const [sure, setSure] = useState(false);
  const stop = () => void save({
    what: news.name, done: `${news.name}: stopped. Nobody new hears of it.`,
    run: () => provider.custom!({ url: `news/${pathOf(news.id)}/retract`, method: "post", payload: {} }),
  });
  return (
    <Row long name={news.name} id={news.id} tone={toneOf(news.tone)} act={news.can_retract && (
      sure
        ? <><button type="button" className="btn main" onClick={stop}>Yes, stop it</button><button type="button" className="btn" onClick={() => setSure(false)}>No</button></>
        : <button type="button" className="btn" aria-label={`Stop this news: ${news.name}`} onClick={() => setSure(true)}>Stop this news</button>
    )}>
      {sure ? "Stop it spreading? Nobody new hears of it. Those who know it already keep knowing it. This cannot be undone." : [typeof news.day === "number" && `Day ${news.day}`, news.text].filter(Boolean).join(". ")}
    </Row>
  );
}

/** Pick something that happened and see who would know. */
function WhoKnows({ news }: { news: News[] }) {
  const [wanted, setWanted] = useState(news[0]!.id);
  const picked = news.some((one) => one.id === wanted) ? wanted : news[0]!.id; // the page of news may have changed
  const who = useAsk<Listing<Knower>>(`news/${pathOf(picked)}/who`);
  return (
    <Box name="Would they know?" about="Pick a piece of news to see which NPCs you talked to have heard of it. Press Tell them and that NPC knows it from now on; Make them forget it takes it away again.">
      <Pick name="News" value={picked} options={news.map(({ id, name }) => ({ value: id, label: name }))} onChange={setWanted} />
      <Loaded of={who}>
        {({ items }) => <>
          {items.length === 0 && <Empty>None of the NPCs you talked to has heard of it yet.</Empty>}
          <PagedRows items={items}>{(one) => <TellRow key={one.id} name={one.name} to={toPerson(one.person_id)} text={one.text} knows={one.knows} news={picked} person={one.person_id} who={one.name} />}</PagedRows>
        </>}
      </Loaded>
    </Box>
  );
}
