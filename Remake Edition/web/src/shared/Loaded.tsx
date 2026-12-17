import type { ReactNode } from "react";
import { isClosed, type Loading } from "../api/hooks";

type Props<T> = { of: Loading<T>; children: (data: T) => ReactNode; lines?: number };

/** Shows the data once it is there, and until then that it is coming, or what went wrong. */
export function Loaded<T>({ of, children, lines = 3 }: Props<T>) {
  if (of.data !== undefined) return <>{children(of.data)}</>;
  if (of.error) return <Failed of={of} />;
  return (
    <div className="waiting" role="status">
      <span className="hidden">Loading</span>
      {Array.from({ length: lines }, (_, line) => <i key={line} />)}
    </div>
  );
}

function Failed<T>({ of }: { of: Loading<T> }) {
  // The bar at the top of the page already says that Mantella is closed
  if (isClosed(of.error)) return <p className="soft">This shows up when Mantella runs.</p>;
  return (
    <div className="failed" role="alert">
      <p>{of.error?.message}</p>
      <button type="button" className="btn" onClick={of.again}>Try again</button>
    </div>
  );
}

/** Nothing there yet, and how something gets there. */
export const Empty = ({ children }: { children: ReactNode }) => <p className="empty">{children}</p>;
