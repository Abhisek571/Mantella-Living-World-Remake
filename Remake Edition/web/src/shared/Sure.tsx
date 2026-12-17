import { useState, type ReactNode } from "react";

type Props = { ask: string; yes: string; children: ReactNode; onYes: () => void };

/** A button for what cannot be undone here: it says what will happen and asks once more. */
export function Sure({ ask, yes, children, onYes }: Props) {
  const [sure, setSure] = useState(false);
  if (!sure) return <button type="button" className="btn" onClick={() => setSure(true)}>{ask}</button>;
  return (
    <div className="sure" role="group" aria-label={ask}>
      <span>{children}</span>
      <button type="button" className="btn main" onClick={() => { setSure(false); onYes(); }}>{yes}</button>
      <button type="button" className="btn" onClick={() => setSure(false)}>No</button>
    </div>
  );
}
