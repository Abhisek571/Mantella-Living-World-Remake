import type { Companion } from "../../api/types";

const STATE_WORDS: Record<string, string> = {
  "With you": "Travels with you",
  "Waiting for you": "Waiting where you left them",
};
export const stateWords = (state: string): string => STATE_WORDS[state] ?? state;

/** What is wrong with a follower. Older servers send only `note`; there a hungry or hurt follower is marked `bad`. */
export const troublesOf = ({ needs, note, bad }: Companion): string[] => needs ?? (bad && note ? [note] : []);
