import { useState, type ReactNode } from "react";

type Choice = { id: string; name: string };
type Props<T extends Choice> = {
  /** Also what the guide calls this row. */
  name: string;
  items: T[];
  picked: string | null;
  /** The one saved and played with now. A picked one is only in the form until Save. */
  inUse?: string | null;
  onPick: (item: T) => void;
  children?: ReactNode;
};

/** One button per preset. Picking one only fills the form below it. */
export function Presets<T extends Choice>({ name, items, picked, inUse, onPick, children }: Props<T>) {
  return (
    <div className="presets" role="group" aria-label={name} data-row={name}>
      {items.map((item) => (
        <button key={item.id} type="button" className={item.id === inUse ? "in-use" : undefined} aria-pressed={item.id === picked} onClick={() => onPick(item)}>{item.name}</button>
      ))}
      {children}
    </div>
  );
}

/** confirm: the words on the button that keeps it, "Keep" unless given. */
type SaveAsProps = { button: string; hint: string; disabled?: boolean; confirm?: string; onSave: (name: string) => Promise<boolean> };

/** A button that asks for a name, to keep what is in the form. */
export function SaveAs({ button, hint, disabled, confirm = "Keep", onSave }: SaveAsProps) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const close = () => { setOpen(false); setName(""); };
  const store = async () => { if (name.trim() && await onSave(name.trim())) close(); };
  if (!open) return <button type="button" className="btn" disabled={disabled} onClick={() => setOpen(true)}>{button}</button>;
  return (
    <span className="save-as">
      {/* no form of its own: it stands inside the form whose text it keeps */}
      <input
        type="text" autoFocus aria-label={`${button}: name`} placeholder={hint} value={name} onChange={(event) => setName(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Enter") { event.preventDefault(); void store(); }
          if (event.key === "Escape") close();
        }}
      />
      <button type="button" className="btn main" disabled={!name.trim()} onClick={() => void store()}>{confirm}</button>
      <button type="button" className="btn" onClick={close}>Cancel</button>
    </span>
  );
}

/** The same text, whatever the line breaks: how the server tells a preset too. */
export const sameText = (a: string, b: string): boolean => plain(a) === plain(b);
const plain = (text: string): string => text.split(/\s+/).filter(Boolean).join(" ");
