import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { getWorld } from "../api/client";
import { SaveNotes } from "./SaveNotes";

/** One change. `undo` writes the old value back; leave it out when there is no way back. */
export type Change = { what: string; run: () => Promise<unknown>; undo?: () => Promise<unknown>; done?: string };

export type Note = { id: number; state: "saving" | "done" | "failed"; text: string; undo?: () => void; retry?: () => void };

const DONE_STAYS_MS = 9_000;

type Save = (change: Change) => Promise<boolean>;
const SaveContext = createContext<Save | null>(null);
const TellContext = createContext<((text: string) => void) | null>(null);

/** Saves a change and tells the player how it went. Answers whether it worked. */
export function useSave(): Save {
  const save = useContext(SaveContext);
  if (!save) throw new Error("useSave needs a SaveProvider around it");
  return save;
}

/** Shows one line that is not about a change. */
export function useTell(): (text: string) => void {
  const tell = useContext(TellContext);
  if (!tell) throw new Error("useTell needs a SaveProvider around it");
  return tell;
}

const OTHER_SAVE = "It belongs to another character than the one shown now.";
const messageOf = (error: unknown): string => (error instanceof Error ? error.message : String(error));

export function SaveProvider({ children }: { children: ReactNode }) {
  const queries = useQueryClient();
  const [notes, setNotes] = useState<Note[]>([]);
  const queue = useRef<Promise<unknown>>(Promise.resolve()); // one after the other, so the last click wins
  const nextId = useRef(1);

  const close = useCallback((id: number) => setNotes((all) => all.filter((note) => note.id !== id)), []);

  const tell = useCallback((text: string) => {
    const id = nextId.current++;
    setNotes((all) => [...all.filter((note) => note.state === "failed"), { id, state: "done", text }]);
  }, []);

  // `world` is the save the change was made in: Undo, Try again and a change that had to wait may not write into another one
  const saveIn = useCallback(
    (change: Change, world: string | null): Promise<boolean> => {
      const id = nextId.current++;
      const show = (note: Omit<Note, "id">) =>
        // a failure stays until the player deals with it, everything older makes room
        setNotes((all) => [...all.filter((old) => old.state === "failed" && old.id !== id), { id, ...note }]);

      const work = async (): Promise<boolean> => {
        show({ state: "saving", text: `${change.what}: saving` });
        try {
          if (world !== null && world !== getWorld()) throw new Error(OTHER_SAVE);
          await change.run();
        } catch (error) {
          show({ state: "failed", text: `${change.what}: not saved. ${messageOf(error)}`, retry: () => { close(id); void saveIn(change, world); } });
          return false;
        }
        await queries.invalidateQueries();
        const { undo } = change;
        show({
          state: "done",
          text: change.done ?? `${change.what}: saved`,
          undo: undo && (() => { close(id); void saveIn({ what: change.what, run: undo, done: `${change.what}: put back` }, world); }),
        });
        return true;
      };
      const result = queue.current.then(work);
      queue.current = result;
      return result;
    },
    [close, queries],
  );
  const save = useCallback<Save>((change) => saveIn(change, getWorld()), [saveIn]);

  useEffect(() => {
    const done = notes.find((note) => note.state === "done");
    if (!done) return;
    const timer = setTimeout(() => close(done.id), DONE_STAYS_MS);
    return () => clearTimeout(timer);
  }, [notes, close]);

  return (
    <SaveContext.Provider value={save}>
      <TellContext.Provider value={tell}>{children}</TellContext.Provider>
      {useMemo(() => <SaveNotes notes={notes} close={close} />, [notes, close])}
    </SaveContext.Provider>
  );
}
