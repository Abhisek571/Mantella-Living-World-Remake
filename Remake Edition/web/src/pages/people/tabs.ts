import { personPath } from "../../shared/Lines";

/** The tabs of a person, with the word each has in the address. */
export const TAB_NAMES = { about: "Profile", knows: "What they know", remembers: "Memories", yours: "Override" };
export type TabId = keyof typeof TAB_NAMES;

export const tabOf = (word: string | null): TabId => (word !== null && word in TAB_NAMES ? (word as TabId) : "about");
export const tabPath = (person: string, tab: TabId): string => `${personPath(person)}?tab=${tab}`;
