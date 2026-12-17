import { useState, type ReactNode } from "react";
import { call, TEST_WITHIN_MS, type ApiError } from "../../api/client";
import { usePages, useWorldState } from "../../api/hooks";
import type { TestResult, Voice } from "../../api/types";
import { Field } from "../../shared/inputs";
import { Finder } from "../../shared/Finder";
import { FEW } from "../../shared/PagedRows";
import { Row } from "../../shared/Row";

type Props = { value: string; original?: string | null; onChange: (voice: string) => void };

/** Picks a ready-made voice from the list and plays a test line in it. A server without a list gets a line to type in. */
export function VoiceField({ value, original, onChange }: Props) {
  const { data: state } = useWorldState();
  const [open, setOpen] = useState(false);
  if (!state?.can?.includes("voices")) {
    return <Field name="Voice" hint={original || "From the game"} value={value} onChange={onChange} note="Type the name of a voice. Leave it empty to keep the one from the game." />;
  }
  return (
    <>
      <Row name="Voice now" tone="num">{value || original || "The one the game gives them"}</Row>
      <HearIt voice={value || original || ""}>
        <button type="button" className="btn" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Close the list" : "Pick another voice"}</button>
        {value && <button type="button" className="btn" onClick={() => onChange("")}>Use the game's voice</button>}
      </HearIt>
      {open && <VoiceFinder current={value} onPick={(voice) => { onChange(voice); setOpen(false); }} />}
    </>
  );
}

/** Says a test line in the voice, on this PC's speakers; children: the other buttons of the voice. */
function HearIt({ voice, children }: { voice: string; children: ReactNode }) {
  const [said, setSaid] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const hear = async () => {
    setBusy(true);
    try {
      setSaid(await call<TestResult>("POST", "test/voice", { body: { voice }, within: TEST_WITHIN_MS }));
    } catch (error) {
      setSaid({ ok: false, text: (error as ApiError).message });
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <div className="act left">
        {children}
        <button type="button" className="btn" disabled={busy} onClick={() => void hear()}>{busy ? "Speaking..." : "Hear a test line"}</button>
      </div>
      <p className={said && !said.ok ? "bad small" : "soft small"} role="status">{said?.text ?? "A test line plays on your PC's speakers, with the voice service you use now."}</p>
    </>
  );
}

function VoiceFinder({ current, onPick }: { current: string; onPick: (voice: string) => void }) {
  const [text, setText] = useState("");
  const [page, setPage] = useState(1);
  const voices = usePages<Voice>("voices", page, FEW, { q: text });
  return (
    <Finder
      what="voice" text={text} onText={(next) => { setText(next); setPage(1); }} found={voices} current={current}
      page={page} size={FEW} total={voices.total} onPage={setPage} onPick={(voice) => onPick(voice.id)}
    />
  );
}

/** A follower's own recorded voice: what the voice services do with it. Living World itself copies no voice files. */
export function OwnVoiceNote() {
  return (
    <p className="soft small">
      A follower with their own recorded voice in their mod: Mantella Remake's voice services, such as Pocket TTS, can copy that voice from the game by
      themselves. XTTS cannot: put a voice file of your own in XTTS's speakers folder, then pick it with Pick another voice.
    </p>
  );
}
