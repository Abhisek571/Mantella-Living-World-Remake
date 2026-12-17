import { useWorldState } from "../../api/hooks";
import type { PartState } from "../../api/types";

/** The state of a Living World module, as the Living World parts page shows it. A module the server does not list is not installed. */
export function useModuleState(id: string): PartState | undefined {
  const { data } = useWorldState();
  if (!data) return undefined;
  return data.parts.find((part) => part.id === id)?.state ?? "missing";
}

export const useModuleOn = (id: string): boolean => useModuleState(id) === "on";

const STATE_WORDS: Record<PartState, string> = {
  on: "It is on.",
  off: "It is installed but off, because a mod it needs is missing.",
  missing: "It is not installed.",
};

/** explain: say what a module is; once a page is enough. */
type Props = { id: string; name: string; does: string; needs?: string; explain?: boolean };

/** One line on which Living World module (a part of Living World you install in your mod manager) fills a part of the page. */
export function ModuleNote({ id, name, does, needs, explain = false }: Props) {
  const state = useModuleState(id);
  if (!state) return null;
  return (
    <p className={state === "on" ? "soft small module-note" : "soon small module-note"} data-module={id}>
      {does} come from the Living World {name} module{explain ? ", a part of Living World you install in your mod manager" : ""}{needs ? `. It needs ${needs}` : ""}. {STATE_WORDS[state]}
    </p>
  );
}
