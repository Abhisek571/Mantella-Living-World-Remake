import type { ComponentType } from "react";
import type { IconName } from "../shared/Icon";
import type { Guide } from "../text/guide";

export const SEARCH_PATH = "/search";
export const FIRST_START_PATH = "/first-start";

/** The list at the left. A section with several pages shows them as tabs above the page. */
export const SECTIONS = [
  { id: "home", name: "Home", icon: "home" },
  { id: "player", name: "Player", icon: "player" },
  { id: "npcs", name: "NPCs", icon: "npcs" },
  { id: "followers", name: "Followers", icon: "followers" },
  { id: "world", name: "World", icon: "world" },
  { id: "ai", name: "AI and voice", icon: "speech" },
  { id: "settings", name: "Settings", icon: "settings" },
] as const satisfies { id: string; name: string; icon: IconName }[];
export type SectionId = (typeof SECTIONS)[number]["id"];

/** living = what goes on in the game, setup = what you set once, advanced = only shown in Advanced. */
export type PageGroup = "living" | "setup" | "advanced";

export type PageInfo = {
  /** The name of the page in the server's answers, for example in a switch or a setting. */
  id: string;
  path: string;
  name: string;
  group: PageGroup;
  section: SectionId;
  View: ComponentType;
  guide: Guide;
};
