import type { ReactNode } from "react";
import { Link } from "react-router";
import type { Tone } from "../api/types";

export type RowTone = "ok" | "bad" | "soon" | "num";
type Props = { name: ReactNode; to?: string; children?: ReactNode; tone?: RowTone; act?: ReactNode; id?: string; changed?: boolean; long?: boolean };

/** A line: a name, how it is, and what you can do. `id` is what the guide points at; a plain name is enough. `long`: the name is a
 * whole sentence. `to`: the name leads there. */
export function Row({ name, to, children, tone, act, id, changed, long }: Props) {
  return (
    <div className={long ? "row long" : "row"} data-row={id ?? (typeof name === "string" ? name : undefined)}>
      <b className={changed ? "changed" : undefined}>
        {to ? <Link to={to}>{name}</Link> : name}
        {changed && <span className="hidden">, changed by you</span>}
      </b>
      <span className={tone}>{children}</span>
      {act && <div className="act">{act}</div>}
    </div>
  );
}

export const toneOf = (tone?: Tone): RowTone | undefined => (tone === "good" ? "ok" : (tone ?? undefined));
