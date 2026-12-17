import type { State } from "../../api/types";

/** [first hour, name] of each part of a day, latest first. */
const PARTS_OF_DAY: [number, string][] = [[21, "night"], [17, "evening"], [12, "afternoon"], [5, "morning"], [0, "night"]];

/** "Day 43, evening, Whiterun", with what is known of it. "Today" when nothing is. */
export function whenAndWhere(game?: State["game"]): string {
  if (!game || game.day === null) return "Today";
  const hour = game.hour;
  const part = hour === null ? undefined : PARTS_OF_DAY.find(([from]) => hour >= from)?.[1];
  return [`Day ${game.day}`, part, game.place].filter(Boolean).join(", ");
}
