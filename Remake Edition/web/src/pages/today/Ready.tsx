import { useState } from "react";
import { Link } from "react-router";
import type { Loading } from "../../api/hooks";
import type { State } from "../../api/types";
import { HelpButton } from "../../layout/HelpPanel";
import { Box } from "../../shared/Box";
import { Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { TestRow, useTest } from "../../shared/TestRow";
import { voiceServiceName } from "../voice/notes";
import { verdictOf } from "./verdict";

const MIC_IN_GAME = "pause menu, Mod Configuration, Mantella, General";
const PARTS = 4;

type Test = ReturnType<typeof useTest>;
const worked = ({ outcome }: Test): boolean | null => (outcome.state === "over" ? outcome.result.ok : null);

/** Whether NPCs can answer right now: the verdict, and one line for each part a talk needs, with the fix beside a part that does not work. */
export function Ready({ state }: { state: Loading<State> }) {
  const ai = useTest("ai", true);
  const voice = useTest("voice", true);
  // Keep a retry visible even when a successful check clears the previous failure.
  const [show, setShow] = useState<boolean | undefined>(() => worked(ai) === false || worked(voice) === false ? true : undefined);
  const data = state.data;
  const expanded = show ?? (data && (!data.game.connected || data.ai.key === "missing"));
  const testing = ai.outcome.state === "busy" || voice.outcome.state === "busy";
  const verdict = data && verdictOf(data, worked(ai), worked(voice));
  const act = data && verdict && (
    <>
      {data.game.connected && data.game.player && <span className="ready-player">Playing as {data.game.player}</span>}
      <b className={`verdict ${testing ? "num" : verdict.tone}`} role="status">{testing ? "Testing..." : verdict.text}</b>
      <button type="button" className="btn" aria-expanded={expanded} onClick={() => setShow(!expanded)}>Checks and tests</button>
    </>
  );
  return (
    <Box name="Conversation status" act={act}>
      {(!data || expanded) && (
        <Loaded of={state} lines={PARTS}>{(current) => (
          <>
            <ReadyRows state={current} aiTest={ai} voiceTest={voice} />
            <p className="soft">Trouble speaking? <Link to="/microphone">Check the microphone settings</Link>.</p>
          </>
        )}</Loaded>
      )}
    </Box>
  );
}

function ReadyRows({ state: { game, ai, voice, mic }, aiTest, voiceTest }: { state: State; aiTest: Test; voiceTest: Test }) {
  return (
    <>
      <Row name="Game" tone={game.connected ? "ok" : undefined} act={<HelpButton id="game" />}>
        {game.connected
          ? `Connected${game.player ? `, playing ${game.player}` : ""}`
          : "Not connected. Start Skyrim from your mod manager and load a save. This turns green by itself."}
      </Row>
      {ai.key === "missing"
        ? (
          <Row name="Language model (LLM)" tone="bad" act={<Link className="btn main" to="/ai">Add the API key</Link>}>
            No API key yet, so no NPC can answer.
          </Row>
        )
        : (
          <TestRow
            test={aiTest} name="Language model (LLM)" tone="num" before={ai.model} keep more={<HelpButton id="ai" />}
            failed={<>Check the key and the model on the <Link to="/ai">Language model (LLM) page</Link>.</>}
          />
        )}
      <TestRow
        test={voiceTest} name="Voices (TTS)" tone="num" before={voiceServiceName(voice.service)} keep more={<HelpButton id="voice" name="Voices (TTS)" />}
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
