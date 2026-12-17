import { useDataProvider } from "@refinedev/core";
import { useAsk } from "../../api/hooks";
import type { AllMemories } from "../../api/types";
import { usePlaythrough } from "../../layout/playthrough";
import { useSave } from "../../save/SaveProvider";
import { Box } from "../../shared/Box";
import { Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { Sure } from "../../shared/Sure";

const BACKUPS = "living_world_memory_removed"; // the server's backup folder, in Mantella's data folder
const count = (number: number, one: string, many: string): string => `${number.toLocaleString("en")} ${number === 1 ? one : many}`;

/** Wipes what every NPC of this save remembers. The server keeps the files in a backup folder. */
export function StartOver() {
  const provider = useDataProvider()();
  const save = useSave();
  const all = useAsk<AllMemories>("memories/all");
  const name = usePlaythrough();
  const wipe = () => void save({
    what: "Memories", done: `Every NPC forgot you. The old files are in the folder ${BACKUPS}.`,
    run: () => provider.custom!({ url: "memories/all", method: "delete" }),
  });
  return (
    <Box name="Start over" about={`Makes every NPC in ${name} forget you, to begin fresh with this character. Lost: everything they remember, how they feel about you, and Mantella's summaries of your past talks. Your other playthroughs and your Skyrim save files are not changed.`}>
      <Loaded of={all} lines={1}>
        {({ npcs, memories }) => (
          <Row name={`All memories in ${name}`} act={npcs > 0 && (
            <Sure ask="Make every NPC forget" yes="Yes, wipe them" onYes={wipe}>
              {count(npcs, "NPC", "NPCs")} in {name} forget {count(memories, "memory", "memories")}. The files move to the folder {BACKUPS} in Mantella's data folder; only copying them back by hand undoes it.
            </Sure>
          )}>
            {npcs ? `${count(memories, "memory", "memories")} of ${count(npcs, "NPC", "NPCs")}` : "Nobody remembers you yet"}
          </Row>
        )}
      </Loaded>
    </Box>
  );
}
