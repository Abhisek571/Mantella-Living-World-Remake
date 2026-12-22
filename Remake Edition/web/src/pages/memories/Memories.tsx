import { Library } from "./Library";
import { Gameplay } from "../../settings/Gameplay";
import { useAsk } from "../../api/hooks";
import type { Moment, Moments, Pledge } from "../../api/types";
import { Page } from "../../layout/Page";
import { Switches } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { Lines, toPerson } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { PagedRows } from "../../shared/PagedRows";
import { Row } from "../../shared/Row";
import { viewPath } from "../people/views";
import { StartOver } from "./StartOver";

export function Memories() {
  const moments = useAsk<Moments>("moments");
  return (
    <Page name="Memories" about="The big things NPCs keep from your talks: moments, promises and wishes. To read everything one NPC remembers, click their name. The search at the left finds any memory by a word.">
      <Library />
      <Loaded of={moments} lines={5}>
        {({ moments: big, promises, wishes }) => <div className="cols">
          <div>
            <Box name="Moments" about="Things nobody forgets, such as a rescue, a gift or a wedding. They are saved by themselves after a talk.">
              {big.length === 0 && <Empty>No moments yet. Do something together that matters, and the NPC keeps it as a moment after the talk.</Empty>}
              <PagedRows items={big}>{(moment) => <MomentRow key={moment.id} moment={moment} />}</PagedRows>
            </Box>
            <Box name="Wishes" about="Places NPCs told you they would like to see. Take them there and it becomes a moment.">
              <Lines items={wishes} empty="Nobody told you a wish yet. Ask someone in a talk what they would like to see." />
            </Box>
        </div>
        <div>
          <Box name="Promises" about="What you promised NPCs, and what they promised you. The game checks them, so a kept promise counts as kept.">
            {promises.length === 0 && <Empty>Nobody promised anything yet. A promise made in a talk shows up here.</Empty>}
            <PagedRows items={promises}>{(promise) => <PromiseRow key={promise.id} promise={promise} />}</PagedRows>
          </Box>
          <Rest />
        </div>
        </div>}
      </Loaded>
      {moments.error && <Rest />}
    <div className="danger-area"><StartOver /></div>
    </Page>
  );
}

/** What does not need the moments, so it stays when they cannot be read. */
const Rest = () => <>
  <Gameplay group="NPC knowledge" />
  <Switches page="memories" />
</>;

const MomentRow = ({ moment }: { moment: Moment }) => (
  <Row name={moment.name} to={moment.person_id ? viewPath(moment.person_id, "remembers") : undefined}>
    {typeof moment.day === "number" ? `Day ${moment.day}. ${moment.text}` : moment.text}
  </Row>
);

const PromiseRow = ({ promise }: { promise: Pledge }) => (
  <Row name={promise.name} tone={promise.kept ? "ok" : promise.kept === false || promise.late ? "bad" : undefined} to={toPerson(promise.person_id)}>
    {promise.text}. {stateOf(promise)}
  </Row>
);

function stateOf({ kept, late }: Pledge): string {
  if (kept !== null) return kept ? "Kept" : "Broken";
  return late ? "Late" : "Still open";
}
