import type { ReactNode } from "react";
import { pathOf } from "../api/client";
import type { Line } from "../api/types";
import { Empty } from "./Loaded";
import { PagedRows } from "./PagedRows";
import { Row, toneOf } from "./Row";

/** A headed list of plain lines, a few at a time. The name leads to the person. */
export function Lines({ head, items, empty }: { head?: string; items: Line[]; empty: ReactNode }) {
  return (
    <>
      {head && <h2>{head}</h2>}
      {items.length === 0 && <Empty>{empty}</Empty>}
      <PagedRows items={items}>
        {(line) => (
          <Row key={line.id} name={line.name} tone={toneOf(line.tone)} to={toPerson(line.person_id)}>{capital(line.text)}</Row>
        )}
      </PagedRows>
    </>
  );
}

/** The server takes some texts out of the middle of a sentence. */
export const capital = (text: string): string => text.charAt(0).toUpperCase() + text.slice(1);

export const personPath = (id: string): string => `/people/${pathOf(id)}`;

/** The way to a person, when the server knows who it is. */
export const toPerson = (id?: string | null): string | undefined => (id ? personPath(id) : undefined);
