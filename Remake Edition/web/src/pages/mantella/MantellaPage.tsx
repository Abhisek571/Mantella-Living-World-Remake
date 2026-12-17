import type { ReactNode } from "react";
import { useMode } from "../../layout/mode";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { Switches } from "../../settings/Switches";

/** A page of Mantella's own settings, with Living World's switches for it first. `switches` false: another page already shows them. */
export function mantellaPage(id: string, name: string, about: string, switches = true) {
  const View = () => <Page name={name} about={about}>{switches && <Switches page={id} head="Living World settings" />}<AllSettings page={id} /></Page>;
  View.displayName = `MantellaPage(${id})`;
  return View;
}

/** Around every page of Advanced, for someone who comes there by a link or the search. */
export function OnlyAdvanced({ name, children }: { name: string; children: ReactNode }) {
  const { advanced, setAdvanced } = useMode();
  if (advanced) return children;
  return (
    <Page name={name} about="This page is part of Advanced.">
      <button type="button" className="btn main" onClick={() => setAdvanced(true)}>Switch to Advanced</button>
    </Page>
  );
}
