import type { ReactNode } from "react";

/** One topic in a panel of its own: what it is called, one line on what it is for, then the content. */
export function Box({ name, about, act, children }: { name: string; about?: ReactNode; act?: ReactNode; children?: ReactNode }) {
  return (
    <section className="box" data-row={name}>
      <div className="box-head">
        <h3>{name}</h3>
        {act}
        {about && <p className="soft">{about}</p>}
      </div>
      {children && <div className="box-body">{children}</div>}
    </section>
  );
}
