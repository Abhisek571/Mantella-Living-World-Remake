import { Fragment, useState } from "react";

export type Choice = { value: string; label: string };
export type ChoiceGroup = { name?: string; choices: Choice[] };

type Props = {
  name: string;
  value: string;
  /** What the empty value means, such as "Let the game decide". */
  empty: string;
  groups: ChoiceGroup[];
  onChange: (value: string) => void;
  hint?: string;
};

const OTHER = "__other__"; // marks "Other, type it in..." in the list; no race, god or side is called that

/**
 * A list of the known values, plus "Other..." that opens a box to type one, for values that mods add.
 * A saved value that differs from a known one only in capitals counts as that one, so nothing looks changed.
 */
export function PickOrType({ name, value, empty, groups, onChange, hint }: Props) {
  const all = groups.flatMap((group) => group.choices);
  const known = all.find((choice) => choice.value.toLowerCase() === value.trim().toLowerCase());
  // what the box last sent: a value changed from outside (Undo, a cleared form) closes the box again
  const [typed, setTyped] = useState<string | null>(null);
  const typing = typed !== null && typed === value;
  const own = typing || (!!value.trim() && !known);

  const type = (text: string) => { setTyped(text); onChange(text); };
  const pick = (picked: string) => (picked === OTHER ? type("") : onChange(picked));
  return (
    <span className="pick-or-type">
      <select aria-label={name} value={own ? OTHER : known?.value ?? ""} onChange={(event) => pick(event.target.value)}>
        <option value="">{empty}</option>
        {groups.map((group, index) => group.name
          ? <optgroup key={group.name} label={group.name}>{group.choices.map(toOption)}</optgroup>
          : <Fragment key={index}>{group.choices.map(toOption)}</Fragment>)}
        <option value={OTHER}>Other, type it in...</option>
      </select>
      {own && (
        <input type="text" aria-label={`${name}, in your own words`} placeholder={hint} autoFocus={typing} value={value} onChange={(event) => type(event.target.value)} />
      )}
    </span>
  );
}

const toOption = (choice: Choice) => <option key={choice.value} value={choice.value}>{choice.label}</option>;

