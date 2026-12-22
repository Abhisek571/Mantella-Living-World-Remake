import type { ComponentType } from "react";
import type { Guide } from "../text/guide";

export const SEARCH_PATH = "/search";
export const FIRST_START_PATH = "/first-start";

/** The heads in the menu at the left. Every page stands under the head of its section. */
export const SECTIONS = [
  { id: "home", name: "Home" },
  { id: "characters", name: "Characters" },
  { id: "world", name: "World" },
  { id: "ai", name: "Model and voice" },
  { id: "settings", name: "Settings" },
] as const;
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
