import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

type Drafts = Map<string, string>;
const Context = createContext<{ drafts: Drafts; update: (id: string, value?: string, saved?: string) => void }>({ drafts: new Map(), update: () => {} });

export function PromptDrafts({ children }: { children: ReactNode }) {
  const [drafts, setDrafts] = useState<Drafts>(() => new Map());
  const dirty = drafts.size > 0;
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = true; };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  function update(id: string, value?: string, saved?: string) {
    setDrafts(previous => {
      if (saved !== undefined && previous.get(id) !== saved) return previous;
      const next = new Map(previous);
      if (value === undefined) next.delete(id);
      else next.set(id, value);
      return next;
    });
  }
  return <Context.Provider value={{ drafts, update }}>{children}</Context.Provider>;
}

export const useDrafts = () => useContext(Context);
