import { useEffect, useId, useState, type KeyboardEvent, type ReactNode } from "react";

/** Inputs shared by all pages. Text saves when you leave the field or press Enter; Escape puts the old text back. */

export function Tick({ name, on, onChange, disabled }: { name: string; on: boolean; onChange: (on: boolean) => void; disabled?: boolean }) {
  return <input type="checkbox" aria-label={name} checked={on} disabled={disabled} onChange={(event) => onChange(event.target.checked)} />;
}

type PickProps = { name: string; value: string; options: (string | { value: string; label: string })[]; onChange: (value: string) => void };

/** A list to pick from. A value that is not in the list is shown too, so nothing looks changed that is not. */
export function Pick({ name, value, options, onChange }: PickProps) {
  const all = options.map((option) => (typeof option === "string" ? { value: option, label: option } : option));
  if (!all.some((option) => option.value === value)) all.unshift({ value, label: value || "Not chosen" });
  return (
    <select aria-label={name} value={value} onChange={(event) => onChange(event.target.value)}>
      {all.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
    </select>
  );
}

type LineProps = {
  name: string;
  value: string;
  /** Answers what is wrong with the text, or nothing. */
  check?: (text: string) => string | undefined;
  onSave: (text: string) => void;
  options?: string[];
  numeric?: boolean;
  placeholder?: string;
};

export function LineInput({ name, value, check, onSave, options, numeric, placeholder }: LineProps) {
  const [text, setText] = useState(value);
  const id = useId();
  useEffect(() => setText(value), [value]);
  const wrong = text === value ? undefined : check?.(text);

  const finish = () => {
    if (text !== value && !wrong) onSave(text);
  };
  const onKey = (event: KeyboardEvent) => {
    if (event.key === "Enter") finish();
    if (event.key === "Escape") setText(value);
  };
  return (
    <span className="line-input">
      <input
        type="text" inputMode={numeric ? "decimal" : undefined} className={numeric ? "number" : undefined}
        aria-label={name} aria-invalid={wrong ? true : undefined} aria-describedby={wrong ? `${id}-wrong` : undefined}
        list={options?.length ? `${id}-list` : undefined} placeholder={placeholder}
        value={text} onChange={(event) => setText(event.target.value)} onBlur={finish} onKeyDown={onKey}
      />
      {options && options.length > 0 && <datalist id={`${id}-list`}>{options.map((option) => <option key={option} value={option} />)}</datalist>}
      {wrong && <small id={`${id}-wrong`} className="bad" role="alert">{wrong}</small>}
    </span>
  );
}

type FieldProps = { name: string; hint?: string; value: string; lines?: number; onChange: (value: string) => void; note?: ReactNode; required?: boolean };

/** A named field in a form with its own Save button. */
export function Field({ name, hint, value, lines = 1, onChange, note, required }: FieldProps) {
  const shared = { placeholder: hint, value, required };
  return (
    <label className="field" data-row={name}>
      <b>{name}</b>
      {lines > 1
        ? <textarea rows={lines} {...shared} onChange={(event) => onChange(event.target.value)} />
        : <input type="text" {...shared} onChange={(event) => onChange(event.target.value)} />}
      {note && <small className="soft">{note}</small>}
    </label>
  );
}
