import { Link } from "react-router";
import { useAsk, usePages } from "../../api/hooks";
import type { Deals, Love, News } from "../../api/types";
import { Box } from "../../shared/Box";
import { Lines } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { FEW, PagedRows } from "../../shared/PagedRows";
import { Row, toneOf } from "../../shared/Row";

/** The newest things that happened, whoever knows of them. */
export function LatestNews() {
  const news = usePages<News>("news", 1, FEW);
  return (
    <Box name="Latest news" about="What NPCs can hear about." act={<Link to="/skyrim">All news</Link>}>
      <Loaded of={news}>
        {(items) => <>
          {items.length === 0 && <Empty>No news yet. Big deeds, deaths and weddings show up here as they happen in your game.</Empty>}
          {items.map(({ id, name, text, tone, day }) => (
            <Row key={id} name={name} tone={toneOf(tone)} act={typeof day === "number" && <span className="soft">Day {day}</span>}>{text}</Row>
          ))}
        </>}
      </Loaded>
    </Box>
  );
}

/** Who likes the player and who does not. */
export function Feelings() {
  const love = useAsk<Love>("love");
  return (
    <Box name="How NPCs feel about you" act={<Link to="/love">All relationships</Link>}>
      <Loaded of={love}>{({ standing }) => <Lines items={standing} empty="Nobody has made up their mind about you yet." />}</Loaded>
    </Box>
  );
}

/** Only the holds that want gold: the rest is on Deals. */
export function Bounties() {
  const deals = useAsk<Deals>("deals");
  return (
    <Box name="Bounties" act={<Link to="/deals">All deals</Link>}>
      <Loaded of={deals} lines={1}>
        {({ bounties }) => {
          const wanted = bounties.filter(({ gold }) => gold > 0);
          if (wanted.length === 0) return <Row name="Every hold" tone="ok">No bounty</Row>;
          return <PagedRows items={wanted}>{({ hold, gold }) => <Row key={hold} name={hold} tone="bad">{gold} gold bounty</Row>}</PagedRows>;
        }}
      </Loaded>
    </Box>
  );
}
