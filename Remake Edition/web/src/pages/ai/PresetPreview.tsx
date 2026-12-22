import { useState } from "react";
import { Pick } from "../../shared/inputs";
import { Row } from "../../shared/Row";

export type Plan<T> = { label: string; next: T; changes: string[] };
type Props<T> = { name: string; plans: Plan<T>[]; note: string; apply: (next: T) => Promise<boolean> };

/** Only Apply writes the preview. The caller saves one batch with a matching undo. */
export function PresetPreview<T>({ name, plans, note, apply }: Props<T>) {
  const [label, choose] = useState("");
  const [busy, setBusy] = useState(false);
  const picked = plans.find(plan => plan.label === label);
  const save = async () => {
    if (!picked || busy) return;
    setBusy(true);
    try {
      if (await apply(picked.next)) choose("");
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <Row name={name} act={<Pick name={name} value={picked?.label ?? ""}
        options={[{ value: "", label: "Preview a preset" }, ...plans.map(plan => plan.label)]} onChange={choose} />}>
        {note}
      </Row>
      {picked && <div className="unfold" aria-live="polite">
        {picked.changes.length ? <>
          {picked.changes.map(text => <p key={text}>{text}</p>)}
          <div className="act left">
            <button type="button" className="btn main" disabled={busy} onClick={() => void save()}>Apply preset</button>
            <button type="button" className="btn" disabled={busy} onClick={() => choose("")}>Cancel</button>
          </div>
        </> : <p>Already matches these settings.</p>}
      </div>}
    </>
  );
}
