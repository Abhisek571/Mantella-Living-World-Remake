import { useEffect, type ReactNode } from "react";
import { usePanel } from "./HelpPanel";

/** The head of a page, then its content. Panels in a "cols" stand side by side where there is room. */
export function Page({ name, about, children }: { name: string; about?: ReactNode; children: ReactNode }) {
  const { open, openGuide, close } = usePanel();
  useEffect(() => { document.title = `${name} - Living World`; }, [name]);
  return (
    <div className="page">
      <header className="page-head">
        <div className="page-name">
          <h1>{name}</h1>
          <button type="button" className="btn" aria-expanded={open} onClick={open ? close : openGuide}>{open ? "Close the guide" : "How this page works"}</button>
        </div>
        {about && <p className="soft">{about}</p>}
      </header>
      <div className="page-body">{children}</div>
    </div>
  );
}
