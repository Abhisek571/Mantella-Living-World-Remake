import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, useLocation } from "react-router";
import type { Guide, Step } from "../text/guide";
import { HELP, type HelpId } from "../text/help";

/** The column at the right: the guide of the page, or the answer to a "?". On a small screen it opens from below. */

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
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  const close = useCallback(() => { setShown(null); setOpen(false); }, []);
  useEffect(close, [pathname, close]);

  const panel = useMemo<Panel>(() => ({
    shown, open, close,
    show: (name, body) => { setShown({ name, body }); setOpen(true); },
    openGuide: () => { setShown(null); setOpen(true); },
  }), [shown, open, close]);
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

export function HelpPanel({ guide }: { guide: Guide | undefined }) {
  const { shown, open, close } = usePanel();
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => { if (event.key === "Escape") close(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, close]);
  return (
    <aside className={open ? "help open" : "help"} aria-label="Guide">
      <button type="button" className="close only-small" aria-label="Close the guide" onClick={close}>×</button>
      <div aria-live="polite">
        {shown
          ? <><h2>{shown.name}</h2>{shown.body}<button type="button" className="link only-wide" onClick={close}>Back to the guide</button></>
          : guide && <GuideSteps guide={guide} />}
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
              : <button type="button" className="step-link" onClick={() => { close(); pointAt(step.section); }}><b>{step.section}</b>: {step.text}</button>}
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
