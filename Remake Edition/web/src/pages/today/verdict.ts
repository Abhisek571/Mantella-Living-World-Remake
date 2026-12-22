import type { State } from "../../api/types";
import type { RowTone } from "../../shared/Row";

/** How a test ended: true worked, false failed, null not tried. */
type Tried = boolean | null;

/** Report the latest checks in this tab without treating an untested service as working. */
export function verdictOf({ game, ai }: State, aiWorks: Tried, voiceWorks: Tried): { text: string; tone: RowTone } {
  if (ai.key === "missing") return { text: "Not ready: add an API key", tone: "bad" };
  if (aiWorks === false) return { text: "Not ready: the language model does not answer", tone: "bad" };
  if (!game.connected) return { text: "Not ready: start Skyrim", tone: "soon" };
  if (aiWorks === null) {
    if (voiceWorks === false) return { text: "Voice failed, model untested", tone: "soon" };
    return { text: voiceWorks ? "Voice passed, model untested" : "Model and voice untested", tone: "num" };
  }
  if (voiceWorks === null) return { text: "Model passed, voice untested", tone: "num" };
  if (voiceWorks === false) return { text: "NPCs can answer, but without a voice", tone: "soon" };
  return { text: "Model and voice passed their last tests", tone: "ok" };
}
