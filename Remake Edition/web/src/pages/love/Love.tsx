import { useAsk } from "../../api/hooks";
import type { Love as LoveData } from "../../api/types";
import { Page } from "../../layout/Page";
import { Switches } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { Lines } from "../../shared/Lines";
import { Loaded } from "../../shared/Loaded";
import { ModuleNote } from "../companions/modules";

export function Love() {
  const love = useAsk<LoveData>("love");
  return (
    <Page name="Relationships" about="Who you are with, who you are courting, and how much each NPC likes you. All of it is read from your game, so the AI cannot make any of it up. Click a name to open that NPC.">
      <Loaded of={love}>
        {({ partners, outings, family, standing }) => <>
          <Box name="Marriage and engagement" about="Your spouse, fiancé or partner, and what is planned, such as a wedding.">
            <Lines items={partners} empty="You are not with anyone. Spend time with someone you like and tell them so in a talk. To propose, ask them in a talk: the game shows a box and changes nothing until you say Yes." />
            <ModuleNote explain id="relationships" name="Relationships" does="Marriage, engagement, courtship and family" />
          </Box>
          <Box name="Courtship" about="Outings you agreed on with someone, such as a walk or a dinner.">
            <Lines items={outings} empty="Nothing planned. Ask someone in a talk, for example: “Walk with me by the river tonight?”" />
          </Box>
          {family && family.length > 0 && (
            <Box name="Family" about="Children you adopted.">
              <Lines items={family} empty="" />
            </Box>
          )}
          <Box name="How NPCs feel about you" about="How much each NPC likes you, as the game counts it, from enemy to friend. Jealousy is not listed here: a jealous NPC tells you in a talk.">
            <Lines items={standing} empty="Nobody has made up their mind about you yet. It changes with what you do for them and say to them." />
          </Box>
        </>}
      </Loaded>
      <Switches page="love" head="Settings" />
    </Page>
  );
}
