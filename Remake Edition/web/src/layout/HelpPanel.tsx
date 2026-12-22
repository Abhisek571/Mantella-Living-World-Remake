import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, useLocation } from "react-router";
import type { Guide, Step } from "../text/guide";
import { HELP, type HelpId } from "../text/help";

const PLACE = "lw.guide"; // whether the guide is open, kept in this browser
const SMALL = 1080; // up to this width it covers the page, as in styles.css

type Shown = { name: string; body: ReactNode } | null;
type Panel = { shown: Shown; open: boolean; show: (name: string, body: ReactNode) => void; openGuide: () => void; close: () => void };
const PanelContext = createContext<Panel | null>(null);

export function usePanel(): Panel {
  const panel = useContext(PanelContext);
  if (!panel) throw new Error("usePanel needs a PanelProvider around it");
  return panel;
}

export function PanelProvider({ children }: { children: ReactNode }) {
  const [shown, setShown] = useState<Shown>(null);
  const [guide, setGuide] = useState(() => localStorage.getItem(PLACE) === "open");
  const { pathname } = useLocation();
  const turnGuide = useCallback((next: boolean) => {
    localStorage.setItem(PLACE, next ? "open" : "closed");
    setShown(null);
    setGuide(next);
  }, []);
  // another page has another guide, and the answer to a "?" belongs to the page you left
  useEffect(() => { setShown(null); if (window.innerWidth <= SMALL) setGuide(false); }, [pathname]);

  const panel = useMemo<Panel>(() => ({
    shown, open: guide || shown !== null,
    close: () => turnGuide(false),
    show: (name, body) => setShown({ name, body }),
    openGuide: () => turnGuide(true),
  }), [shown, guide, turnGuide]);
  return <PanelContext.Provider value={panel}>{children}</PanelContext.Provider>;
}

/** The round "?" button. */
export function Ask({ name, children }: { name: string; children: ReactNode }) {
  const { show } = usePanel();
  return <button type="button" className="q" aria-label={`What is ${name}?`} onClick={() => show(name, children)}>?</button>;
}

/** The "?" of a row. `name` is the row's own name, when it is not the name of the help text. */
export function HelpButton({ id, name }: { id: HelpId; name?: string }) {
  const help = HELP[id];
  return (
    <Ask name={name ?? help.name}>
      <dl>
        <dt>What it does</dt><dd>{help.does}</dd>
        <dt>Example</dt><dd>{help.example}</dd>
        <dt>When it is off</dt><dd>{help.off}</dd>
        <dt>Who needs it</dt><dd>{help.who}</dd>
      </dl>
    </Ask>
  );
}

/** The guide of the page, or the answer to a "?". It opens beside the page, on a small screen from below, and stays until you close it. */
export function HelpPanel({ guide }: { guide: Guide | undefined }) {
  const { shown, open, close, openGuide } = usePanel();
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => { if (event.key === "Escape") close(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, close]);
  // the empty panel stays on the page: a screen reader only reads out what appears in a part it already knows
  return (
    <aside className={open ? "help" : "hidden"} aria-label="Guide">
      {open && <button type="button" className="close" aria-label="Close the guide" onClick={close}>×</button>}
      <div aria-live="polite">
        {open && (shown
          ? <><h2>{shown.name}</h2>{shown.body}{guide && <button type="button" className="link" onClick={openGuide}>How this page works</button>}</>
          : guide && <GuideSteps guide={guide} />)}
      </div>
    </aside>
  );
}

function GuideSteps({ guide }: { guide: Guide }) {
  const { close } = usePanel();
  return (
    <>
      <h2>{guide.head}</h2>
      <ol>
        {guide.steps.map((step) => (
          <li key={stepKey(step)}>
            {"to" in step
              ? <Link className="step-link" to={step.to}>{step.text}</Link>
              : <button type="button" className="step-link" onClick={() => { if (window.innerWidth <= SMALL) close(); pointAt(step.section); }}><b>{step.section}</b>: {step.text}</button>}
          </li>
        ))}
      </ol>
      <p className="soft small">Click a step to see that part of the page.</p>
    </>
  );
}

const stepKey = (step: Step): string => ("to" in step ? step.to : step.section) + step.text;

/** The section or row of the page with this name: a row's name, or the text of a heading. */
export function findSection(name: string, inside: ParentNode = document): HTMLElement | undefined {
  const rows = [...inside.querySelectorAll<HTMLElement>("main [data-row]")].find((one) => one.dataset.row === name);
  return rows ?? [...inside.querySelectorAll<HTMLElement>("main h2, main h3")].find((one) => one.textContent?.trim() === name);
}

/** Scrolls to the section with this name and marks it for a moment. */
export function pointAt(name: string): void {
  const row = findSection(name);
  if (!row) return;
  row.scrollIntoView({ block: "center" });
  row.classList.remove("flash");
  void row.offsetWidth; // lets the same mark play again
  row.classList.add("flash");
}
