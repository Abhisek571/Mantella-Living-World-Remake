import { useWorldState } from "../api/hooks";
import { useWorld } from "./world";

/** "Dova's playthrough" for a character called Dova; a name ending in s takes only the apostrophe. */
export const playthroughOf = (character: string): string => `${character}${/s$/i.test(character) ? "'" : "'s"} playthrough`;

/**
 * The playthrough the page shows, named after its character, so text about one save never reads as true for all of them.
 * "your playthrough" while the server has not said which save it is.
 */
export function usePlaythrough(): string {
  const { world } = useWorld();
  const { data } = useWorldState();
  const character = data?.worlds.find(({ id }) => id === world)?.name;
  return character ? playthroughOf(character) : "your playthrough";
}
