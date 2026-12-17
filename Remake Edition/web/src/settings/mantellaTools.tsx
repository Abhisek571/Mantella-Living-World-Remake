import type { ReactNode } from "react";

/** Mantella's own page. It keeps the tools that are more than a setting. */
const MANTELLA_PAGE = "/ui";

/** Buttons and editors that Mantella stores among its settings. A value typed here would do nothing. */
const TOOLS = new Set([
  "reload_character_data", "save_summary_now", "save_inner_thoughts_now", "save_personal_reflection_now", "real_world_timestamp",
  "profile_selected_service", "profile_selected_model", "profile_parameters", "example_profile_json",
]);

export const isTool = (id: string): boolean => TOOLS.has(id);

export const MantellaLink = ({ children, className }: { children: ReactNode; className?: string }) => (
  <a className={className} href={MANTELLA_PAGE} target="_blank" rel="noreferrer">{children}</a>
);
