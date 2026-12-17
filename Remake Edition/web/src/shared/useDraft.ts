import { useCallback, useState } from "react";
import { getWorld } from "../api/client";

/** Text that is not saved yet. Kept per save and for this browser tab, so switching pages or a reload does not lose it. */
export function useDraft<T extends object>(key: string) {
  const place = `lw.draft.${getWorld() ?? ""}.${key}`;
  const [draft, setDraft] = useState<Partial<T>>(() => read<T>(place));

  const change = useCallback((part: Partial<T>) => {
    setDraft((old) => {
      const next = { ...old, ...part };
      sessionStorage.setItem(place, JSON.stringify(next));
      return next;
    });
  }, [place]);
  const clear = useCallback(() => {
    sessionStorage.removeItem(place);
    setDraft({});
  }, [place]);
  return { draft, change, clear, dirty: Object.keys(draft).length > 0 };
}

function read<T>(place: string): Partial<T> {
  try {
    return JSON.parse(sessionStorage.getItem(place) ?? "{}") as Partial<T>;
  } catch {
    return {}; // a broken draft is no draft
  }
}
