import { useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";
import { useWorldState } from "../../api/hooks";
import type { State } from "../../api/types";
import { Page } from "../../layout/Page";
import { resultText, useTest } from "../../shared/TestRow";
import { KeyForm } from "../ai/KeyRow";
import { CLAUDE } from "../ai/services";
import { setStarted } from "./started";

type StepProps = { state: State | undefined; next: (proof?: string) => void };
type Step = { name: string; text: ReactNode; done: string; View: (props: StepProps) => ReactNode };

/** Five short steps, each with something that happens. */
const STEPS: Step[] = [
  {
    name: "Add your Claude API key",
    text: <>Claude, a language model from Anthropic, writes what NPCs say. It needs an API key: a code that links this page to your Anthropic account, which pays a small amount for each answer. You can pick another Claude model later, on the <Link to="/ai">Language model (LLM)</Link> page.</>,
    done: "Claude answers.", View: GiveKey,
  },
  {
    name: "Hear a voice",
    text: "NPCs speak their answers aloud with a free voice program on this PC, called TTS (text to speech). Press Play it and Lydia says a line.",
    done: "You can pick another voice program later, on the Voices (TTS) page.", View: HearIt,
  },
  {
    name: "Speak instead of typing",
    text: "You can skip this and always type your lines. To speak them, switch the microphone on in the game: pause menu, Mod Configuration, Mantella, General. What you say is written down on this PC and sent as your line. This is called STT (speech to text).",
    done: "Typing always works too.", View: GotIt,
  },
  {
    name: "How NPCs know things",
    text: "NPCs know what is true in your save: whom you married, what you owe, who travels with you. Open an NPC on the NPCs page to see what they know. How NPCs see your character, you write on the Player page.",
    done: "NPCs go by your save.", View: GotIt,
  },
  {
    name: "Start Skyrim",
    text: "Start Skyrim from your mod manager and load a save. Then set a key for the wheel: pause menu, Mod Configuration, Mantella. To talk, look at an NPC, hold that key and pick Talk.",
    done: "Connected. That is all you need.", View: StartGame,
  },
];

export function FirstStart() {
  const { data: state } = useWorldState();
  const navigate = useNavigate();
  const [at, setAt] = useState(0);
  const [proofs, setProofs] = useState<Record<number, string>>({});
  const over = at >= STEPS.length;

  const next = (proof?: string) => {
    if (proof) setProofs((old) => ({ ...old, [at]: proof }));
    setAt(at + 1);
  };
  const leave = () => { setStarted(); void navigate("/"); };
  return (
    <Page name="First start" about="With Living World, NPCs answer you in their own words, remember what you did and talk about you. Five short steps, about five minutes, and you can talk.">
      <ol className="steps">
        {STEPS.map(({ name, text, done, View }, i) => (
          <li key={name} className={i < at ? "step done" : i === at ? "step now" : "step"} aria-current={i === at ? "step" : undefined}>
            <h2><small>{i + 1} of {STEPS.length}</small> {name}</h2>
            {i < at && <p className="proof">{proofs[i] ?? done}</p>}
            {i === at && <><p className="soft">{text}</p><View state={state} next={next} /></>}
          </li>
        ))}
      </ol>
      {over && <section className="steps">
        <h2>Personalize your game (optional)</h2>
        <p>Keep your current settings or review a preset. Longer replies and more context can increase costs.</p>
        <div className="act left">
          <Link className="btn" to="/actions" onClick={setStarted}>NPC actions</Link>
          <Link className="btn" to="/events" onClick={setStarted}>Conversation events</Link>
          <Link className="btn" to="/told" onClick={setStarted}>Memory budget</Link>
          <Link className="btn" to="/ai" onClick={setStarted}>Reply length</Link>
        </div>
      </section>}
      <div className="act left">
        {at > 0 && !over && <button type="button" className="btn" onClick={() => setAt(at - 1)}>One step back</button>}
        <button type="button" className={over ? "btn main" : "link"} onClick={leave}>{over ? "Go to Home" : "Skip the setup for now"}</button>
      </div>
    </Page>
  );
}

function GiveKey({ state, next }: StepProps) {
  const [changing, setChanging] = useState(false);
  const needsKey = state?.ai.key === "missing" || changing;
  if (needsKey) return <><KeyForm service={CLAUDE} onDone={() => setChanging(false)} /><Skip next={next} /></>;
  return (
    <>
      <p className="soft">A key is saved already. Check sends one short request to Claude and may incur a charge.</p>
      <Try what="ai" word="Check" failed="Check that you copied the whole key, or press Use another key." next={next}>
        <button type="button" className="btn" onClick={() => setChanging(true)}>Use another key</button>
      </Try>
    </>
  );
}

function HearIt({ next }: StepProps) {
  return <Try what="voice" word="Play it" failed="If Mantella just started, the voice program may still be loading: wait a minute and press Try again." next={next} />;
}

/** Runs a test. When it works the answer becomes the proof of the step. */
function Try({ what, word, failed, next, children }: { what: "ai" | "voice"; word: string; failed: string; next: StepProps["next"]; children?: ReactNode }) {
  const { outcome, run } = useTest(what);
  const result = outcome.state === "over" ? outcome.result : null;
  return (
    <>
      {result && <p role="status" className={result.ok ? "proof" : "bad"}>{resultText(result)}{!result.ok && ` ${failed}`}</p>}
      <div className="act left">
        {result?.ok
          ? <button type="button" className="btn main" onClick={() => next(resultText(result))}>Next</button>
          : <button type="button" className="btn main" disabled={outcome.state === "busy"} onClick={() => void run()}>{outcome.state === "busy" ? "Testing" : result ? "Try again" : word}</button>}
        {children}
        {!result?.ok && <button type="button" className="btn" onClick={() => next("Skipped. You can test it later on Home, under Conversation status.")}>Skip</button>}
      </div>
    </>
  );
}

const Skip = ({ next }: Pick<StepProps, "next">) => (
  <div className="act left"><button type="button" className="btn" onClick={() => next("Skipped. No NPC can answer until you add a key. Home shows where.")}>Skip</button></div>
);

function GotIt({ next }: StepProps) {
  return <div className="act left"><button type="button" className="btn main" onClick={() => next()}>Got it</button></div>;
}

function StartGame({ state, next }: StepProps) {
  if (state?.game.connected) {
    return (
      <>
        <p className="proof" role="status">Connected{state.game.player ? `: ${state.game.player}` : ""}</p>
        <div className="act left"><button type="button" className="btn main" onClick={() => next()}>Finish</button></div>
      </>
    );
  }
  return (
    <>
      <p role="status">Waiting for Skyrim. This turns green by itself.</p>
      <div className="act left"><button type="button" className="btn" onClick={() => next("Later. Home shows when the game is connected.")}>I do that later</button></div>
    </>
  );
}
