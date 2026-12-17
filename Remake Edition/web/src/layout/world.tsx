import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useLocation, useNavigate } from "react-router";
import { getWorld, setWorld } from "../api/client";
import { useWorldState } from "../api/hooks";
import { useTell } from "../save/SaveProvider";

const GONE = 404;

type Shown = {
  /** The save on the page. Every call names it, so a change cannot land in another save. null = there is none yet. */
  world: string | null;
  /** Whether the server has said which save that is. Nothing of a save is shown or changed before. */
  known: boolean;
  /** Goes up with every other save. What was open then is closed, so it cannot be saved into the new one. */
  turn: number;
  pick: (id: string) => void;
};
const WorldContext = createContext<Shown | null>(null);

export function useWorld(): Shown {
  const shown = useContext(WorldContext);
  if (!shown) throw new Error("useWorld needs a WorldProvider around it");
  return shown;
}

/** Holds which save the page shows, and goes along when the player loads another one in the game. */
export function WorldProvider({ children }: { children: ReactNode }) {
  const { data, error } = useWorldState();
  const queries = useQueryClient();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const tell = useTell();
  const inGame = useRef<string | null>(null); // the newest save the server spoke of last
  const [shown, setShown] = useState<Pick<Shown, "world" | "known" | "turn">>(() => ({ world: getWorld(), known: getWorld() !== null, turn: 0 }));

  const turnTo = useCallback((id: string | null, name?: string) => {
    setWorld(id); // first, so that everything asked from here on is about this save
    setShown(({ turn }) => ({ world: id, known: id !== null, turn: turn + 1 }));
    if (pathname.startsWith("/people/")) void navigate("/people"); // the open person may not exist in the other save
    if (name) tell(`Now showing ${name}.`);
    void queries.resetQueries();
  }, [navigate, pathname, queries, tell]);

  useEffect(() => {
    if (!data) return;
    const { newest } = data;
    const before = inGame.current;
    inGame.current = newest;
    if (getWorld() === null) {
      // the first answer, or the very first save of a new player: nothing else was open
      setWorld(newest);
      setShown((old) => (old.known && old.world === newest ? old : { ...old, world: newest, known: true }));
      if (newest !== null) void queries.invalidateQueries({ predicate: ({ state }) => state.data !== data });
      return;
    }
    if (newest !== null && newest !== before && newest !== getWorld()) turnTo(newest, data.worlds.find(({ id }) => id === newest)?.name ?? newest);
  }, [data, queries, turnTo]);

  useEffect(() => {
    if (error?.statusCode === GONE && getWorld() !== null) turnTo(null); // the save was deleted: take the newest
  }, [error, turnTo]);

  const value = useMemo<Shown>(() => ({ ...shown, pick: (id) => turnTo(id) }), [shown, turnTo]);
  return <WorldContext.Provider value={value}>{children}</WorldContext.Provider>;
}
