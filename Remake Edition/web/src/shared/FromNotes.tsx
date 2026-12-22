import { useState } from "react";
import { Field } from "./inputs";

type Props = {
  button: string;
  hint: string;
  note: string;
  /** Works without notes too. */
  optional?: boolean;
  /** Answers what to tell the player. */
  run: (notes: string) => Promise<string>;
};

/** Sends notes to the LLM once. What comes back goes into the form, where the player checks and saves it. */
export function FromNotes({ button, hint, note, optional, run }: Props) {
  const [open, setOpen] = useState(false);
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null);

  const send = async () => {
    setBusy(true);
    setResult(null);
    try {
      setResult({ ok: true, text: await run(notes) });
    } catch (error) {
      setResult({ ok: false, text: error instanceof Error ? error.message : String(error) });
    }
    setBusy(false);
  };
  if (!open) return <div className="act left" data-row={button}><button type="button" className="btn" onClick={() => setOpen(true)}>{button}</button></div>;
  return (
    <div className="unfold" data-row={button}>
      <Field name={button} lines={4} hint={hint} value={notes} onChange={setNotes} note={note} />
      {result && <p role="status" className={result.ok ? "proof" : "bad"}>{result.text}</p>}
      <div className="act left">
        <button type="button" className="btn main" disabled={busy || (!optional && !notes.trim())} onClick={() => void send()}>{busy ? "Writing" : "Write it"}</button>
        <button type="button" className="btn" onClick={() => setOpen(false)}>Close</button>
      </div>
    </div>
  );
}
