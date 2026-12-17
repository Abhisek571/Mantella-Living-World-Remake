import { createContext, useContext, useState, type ReactNode } from "react";

/** Basic shows a few choices, Advanced everything. Kept in this browser. */
const PLACE = "lw.mode";
type Mode = { advanced: boolean; setAdvanced: (advanced: boolean) => void };
const ModeContext = createContext<Mode>({ advanced: false, setAdvanced: () => undefined });

export const useMode = (): Mode => useContext(ModeContext);

export function ModeProvider({ children }: { children: ReactNode }) {
  const [advanced, set] = useState(() => localStorage.getItem(PLACE) === "advanced");
  const setAdvanced = (next: boolean) => {
    localStorage.setItem(PLACE, next ? "advanced" : "basic");
    set(next);
  };
  return <ModeContext.Provider value={{ advanced, setAdvanced }}>{children}</ModeContext.Provider>;
}

export function ModeSwitch() {
  const { advanced, setAdvanced } = useMode();
  return (
    <div className="mode" role="group" aria-label="How much to show">
      <button type="button" aria-pressed={!advanced} onClick={() => setAdvanced(false)}>Basic</button>
      <button type="button" aria-pressed={advanced} onClick={() => setAdvanced(true)}>Advanced</button>
    </div>
  );
}
