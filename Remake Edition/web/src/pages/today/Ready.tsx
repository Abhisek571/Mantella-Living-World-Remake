import { Link } from "react-router";
import type { Loading } from "../../api/hooks";
import type { State } from "../../api/types";
import { HelpButton } from "../../layout/HelpPanel";
import { Box } from "../../shared/Box";
import { Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { TestRow } from "../../shared/TestRow";
import { voiceServiceName } from "../voice/notes";

const MIC_IN_GAME = "pause menu, Mod Configuration, Mantella, General";
const PARTS = 4;

/** Whether NPCs can answer right now: one line for each part a talk needs, with the fix beside a part that does not work. */
export function Ready({ state }: { state: Loading<State> }) {
  return (
    <Box name="Ready to talk" about="What a talk needs, one line each. Green works. Press Test to try the AI model or the voices once.">
      <Loaded of={state} lines={PARTS}>{(data) => <ReadyRows state={data} />}</Loaded>
      <p className="soft">
        An NPC does not answer, or you hear nothing? Press Test on that line. The microphone does not hear you?{" "}
        <Link to="/microphone">Go down the list on the Microphone (STT) page</Link>.
      </p>
    </Box>
  );
}

function ReadyRows({ state: { game, ai, voice, mic } }: { state: State }) {
  return (
    <>
      <Row name="Game" tone={game.connected ? "ok" : undefined} act={<HelpButton id="game" />}>
        {game.connected
          ? `Connected${game.player ? `, playing ${game.player}` : ""}`
          : "Not connected. Start Skyrim from your mod manager and load a save. This turns green by itself."}
      </Row>
      {ai.key === "missing"
        ? (
          <Row name="AI model (LLM)" tone="bad" act={<Link className="btn main" to="/ai">Add the API key</Link>}>
            No API key yet, so no NPC can answer.
          </Row>
        )
        : (
          <TestRow
            what="ai" name="AI model (LLM)" tone="num" before={ai.model} keep more={<HelpButton id="ai" />}
            failed={<>Check the key and the model on the <Link to="/ai">AI model (LLM) page</Link>.</>}
          />
        )}
      <TestRow
        what="voice" name="Voices (TTS)" tone="num" before={voiceServiceName(voice.service)} keep more={<HelpButton id="voice" name="Voices (TTS)" />}
        failed={<>If Mantella just started, the voice program may still be loading: wait a minute and test again. Otherwise check it on the <Link to="/voice">Voices (TTS) page</Link>.</>}
      />
      <Row name="Microphone (STT)" tone={mic.on ? "ok" : undefined} act={<HelpButton id="mic" />}>{micText(mic.on)}</Row>
    </>
  );
}

/** Off is not a problem: the player types. */
function micText(on: boolean | null): string {
  if (on === null) return "Shown after your first talk in the game.";
  if (on) return "On: you speak your lines.";
  return `Off: you type your lines. To speak, switch it on in the game: ${MIC_IN_GAME}.`;
}
