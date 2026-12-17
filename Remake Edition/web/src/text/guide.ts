/** The tutorial beside each page. Every step names a section that is on the page (a heading or a row), in screen order;
 * clicking the step scrolls there. A step with `to` leads to another page instead. A test checks every section exists. */
export type Step = { section: string; text: string } | { text: string; to: string };
export type Guide = { head: string; steps: Step[] };
