import { Link } from "react-router";
import { useAsk, usePages } from "../../api/hooks";
import type { Companions, PersonSummary } from "../../api/types";
import { Box } from "../../shared/Box";
import { toPerson } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { FEW, PagedRows } from "../../shared/PagedRows";
import { Row } from "../../shared/Row";
import { stateWords, troublesOf } from "../companions/words";
import { viewPath } from "../people/views";

/** The followers in short: what is wrong with each, else where they are. */
export function Party() {
  const party = useAsk<Companions>("companions");
  return (
    <Box name="Your followers" act={<Link to="/companions">All about followers</Link>}>
      <Loaded of={party}>
        {({ items }) => <>
          {items.length === 0 && <Empty>Nobody travels with you right now.</Empty>}
          <PagedRows items={items}>
            {(member) => {
              const troubles = troublesOf(member);
              return <Row key={member.id || member.name} name={member.name} to={toPerson(member.id)} tone={troubles.length > 0 ? "soon" : undefined}>{troubles.join(". ") || stateWords(member.state)}</Row>;
            }}
          </PagedRows>
        </>}
      </Loaded>
    </Box>
  );
}

/** The NPCs you talked to last. */
export function LastTalks() {
  const people = usePages<PersonSummary>("people", 1, FEW);
  return (
    <Box name="Last talks" act={<Link to="/people">All NPCs</Link>}>
      <Loaded of={people}>
        {(items) => <>
          {items.length === 0 && <Empty>You have not talked to anyone yet.</Empty>}
          {items.map(({ id, name, who, last_day }) => (
            <Row key={id} name={name} to={viewPath(id, "remembers")} act={last_day !== null && <span className="soft">Day {last_day}</span>}>{who}</Row>
          ))}
        </>}
      </Loaded>
    </Box>
  );
}
