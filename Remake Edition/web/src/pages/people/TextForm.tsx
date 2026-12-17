import { useState, type FormEvent } from "react";

type Props = { start?: string; name: string; hint?: string; onSave: (text: string) => void; onCancel: () => void };

/** One text with Save and Cancel, for a memory or a fact. */
export function TextForm({ start = "", name, hint, onSave, onCancel }: Props) {
  const [text, setText] = useState(start);
  const submit = (event: FormEvent) => { event.preventDefault(); onSave(text.trim()); };
  return (
    <form className="unfold" onSubmit={submit}>
      <textarea aria-label={name} placeholder={hint} rows={3} value={text} autoFocus onChange={(event) => setText(event.target.value)} />
      <div className="act left">
        <button type="submit" className="btn main" disabled={!text.trim() || text.trim() === start}>Save</button>
        <button type="button" className="btn" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
