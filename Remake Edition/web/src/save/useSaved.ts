import { useRef, useState } from "react";
import { useSave } from "./SaveProvider";

/**
 * A value that saves as soon as it changes. The new value shows at once; if saving fails the old one comes back.
 * @param value what the server has now
 * @param what the name the player sees in "... saved"
 * @param write sends a value to the server
 */
export function useSaved<T>(value: T, what: string, write: (value: T) => Promise<unknown>) {
  const save = useSave();
  const [waiting, setWaiting] = useState<{ value: T } | null>(null);
  const latest = useRef(0);
  const shown = waiting ? waiting.value : value;

  const change = async (next: T): Promise<boolean> => {
    const mine = ++latest.current;
    setWaiting({ value: next });
    const worked = await save({ what, run: () => write(next), undo: () => write(shown) });
    if (mine === latest.current) setWaiting(null);
    return worked;
  };
  return { shown, saving: waiting !== null, change };
}
