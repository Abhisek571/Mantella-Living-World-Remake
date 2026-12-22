import { personPath } from "../../shared/Lines";

/** What a link to an NPC can lead to besides their page from the top, with the word it has in the address. */
export type View = "yours" | "knows" | "remembers";
export const viewPath = (person: string, view: View): string => `${personPath(person)}?tab=${view}`;

/** The box on their page that a word leads to. "yours" is the form of the override instead. */
const BOX_OF: Record<string, string> = { knows: "Facts from your game", remembers: "Memories of you" };
export const boxOf = (word: string | null): string | undefined => (word ? BOX_OF[word] : undefined);
