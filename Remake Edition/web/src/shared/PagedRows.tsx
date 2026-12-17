import { useState, type ReactNode } from "react";
import { Pager } from "./Pager";

export const FEW = 5;
export const MANY = 20;

/** A list that is already here, shown a few at a time. */
export function PagedRows<T>({ items, size = FEW, children }: { items: T[]; size?: number; children: (item: T) => ReactNode }) {
  const [wanted, setWanted] = useState(1);
  const page = Math.min(wanted, Math.max(1, Math.ceil(items.length / size))); // the list may have become shorter
  return (
    <>
      {items.slice((page - 1) * size, page * size).map(children)}
      <Pager page={page} size={size} total={items.length} onPage={setWanted} />
    </>
  );
}
