import { useAsk } from "../../api/hooks";
import type { Player, You as YouData } from "../../api/types";
import { Page } from "../../layout/Page";
import { Switches } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { Lines } from "../../shared/Lines";
import { Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { Describe } from "./Describe";

export function You() {
  const player = useAsk<Player>("player");
  const you = useAsk<YouData>("you");
  return (
    <Page name="Player" about="How NPCs see your character. You write how your character looks and behaves. The game adds what you have done.">
      <div className="cols">
        <div>
          <Loaded of={player} lines={5}>{(data) => <Describe player={data} />}</Loaded>
        </div>
        <div>
          <Box name="What NPCs see" about="The game fills this in from your save while you play. You cannot change it here: it changes with what you do in Skyrim.">
            <Loaded of={you}>{(data) => <Seen you={data} />}</Loaded>
          </Box>
          <Switches page="you" head="How NPCs react to you" />
        </div>
      </div>
    </Page>
  );
}

/** What the game tells NPCs about the player: their name, what is known and seen, and their name in each hold. */
function Seen({ you }: { you: YouData }) {
  return (
    <>
      {you.name && <Row name="Your name">{you.name}</Row>}
      <h4>What NPCs know and can see</h4>
      <Lines items={you.items} empty="Nothing yet. Start Skyrim from your mod manager and load a save. Your deeds, what NPCs say about you, and what they can see on you, such as a hood or wounds, show up here as you play." />
      <h4>Fame and bounty in each hold</h4>
      <Lines items={you.places} empty="Nothing yet. How well known you are, your bounty and your Thane titles in each hold show up here once Living World has read them from your save." />
    </>
  );
}
