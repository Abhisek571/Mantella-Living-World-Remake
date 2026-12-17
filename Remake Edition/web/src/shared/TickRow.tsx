import { useId, type ReactNode } from "react";

type Props = { name: string; on: boolean; onChange: (on: boolean) => void; children?: ReactNode; more?: ReactNode };

/** An on-off choice. The whole line can be clicked; the tick stands at the right, as in the other rows. */
export function TickRow({ name, on, onChange, children, more }: Props) {
  const id = useId();
  return (
    <div className="tick-row" data-row={name}>
      <label>
        <input type="checkbox" checked={on} onChange={(event) => onChange(event.target.checked)} aria-labelledby={`${id}-name`} aria-describedby={children ? `${id}-help` : undefined} />
        <b id={`${id}-name`}>{name}</b>
        <span id={`${id}-help`}>{children}</span>
      </label>
      {more}
    </div>
  );
}
