import { useEffect, useRef, type ReactNode } from "react";
import { usePanel } from "./HelpPanel";

/** The head of a page. A new page gets the keyboard focus, so a screen reader starts at its name. */
export function Page({ name, about, children, wide }: { name: string; about?: ReactNode; children: ReactNode; wide?: boolean }) {
  const { openGuide } = usePanel();
  const head = useRef<HTMLHeadingElement>(null);
  useEffect(() => { document.title = `${name} - Living World`; }, [name]);
  return (
    <div className={wide ? "page wide" : "page"}>
      <div className="page-head">
        <h1 ref={head}>{name}</h1>
        <button type="button" className="btn only-small" onClick={openGuide}>Guide</button>
      </div>
      {about && <p className="soft">{about}</p>}
      {children}
    </div>
  );
}
