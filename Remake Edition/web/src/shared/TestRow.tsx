import { useState, type ReactNode } from "react";
import { useDataProvider } from "@refinedev/core";
import { TEST_WITHIN_MS } from "../api/client";
import type { TestResult } from "../api/types";
import { Row, type RowTone } from "./Row";

type Outcome = { state: "idle" } | { state: "busy" } | { state: "over"; result: TestResult };

const LAST_TEST = "lw.test."; // + what: the last result in this browser tab, so another page with the same test shows it

function lastResult(what: string): Outcome {
  const kept = sessionStorage.getItem(LAST_TEST + what);
  return kept ? { state: "over", result: JSON.parse(kept) as TestResult } : { state: "idle" };
}

/** Asks the server to try the AI model or the voice. remember: start from the last result of this browser tab. */
export function useTest(what: "ai" | "voice", remember = false) {
  const provider = useDataProvider()();
  const [outcome, setOutcome] = useState<Outcome>(() => (remember ? lastResult(what) : { state: "idle" }));
  const run = async (): Promise<boolean> => {
    setOutcome({ state: "busy" });
    const result = await provider
      .custom!<TestResult>({ url: `test/${what}`, method: "post", payload: {}, meta: { within: TEST_WITHIN_MS } })
      .then((answer) => answer.data, (error: Error): TestResult => ({ ok: false, text: error.message, seconds: null }));
    sessionStorage.setItem(LAST_TEST + what, JSON.stringify(result));
    setOutcome({ state: "over", result });
    return result.ok;
  };
  return { outcome, run };
}

export function resultText({ ok, text, seconds }: TestResult): string {
  return ok && seconds !== null ? `${text} ${seconds.toFixed(1)} seconds` : text;
}

type Props = {
  what: "ai" | "voice"; name: string; before: ReactNode; tone?: RowTone; word?: string; more?: ReactNode;
  /** before is a name worth keeping, such as the model: the result goes after it instead of in its place */
  keep?: boolean;
  /** What to do when the test failed, after the reason the server gave */
  failed?: ReactNode;
};

/** A row with a Test button. It shows the last result of this browser tab, in the place of the state. */
export function TestRow({ what, name, before, tone, word = "Test", more, keep, failed }: Props) {
  const { outcome, run } = useTest(what, true);
  const over = outcome.state === "over" ? outcome.result : null;
  return (
    <Row
      name={name}
      tone={over ? (over.ok ? "ok" : "bad") : tone}
      act={<>
        <button type="button" className="btn" disabled={outcome.state === "busy"} aria-label={`${word}: ${name}`} onClick={() => void run()}>
          {outcome.state === "busy" ? "Testing" : word}
        </button>
        {more}
      </>}
    >
      <span role="status">{over ? <>{keep && <>{before}. </>}{resultText(over)}{!over.ok && failed && <> {failed}</>}</> : before}</span>
    </Row>
  );
}
