import { actionName } from "../actions/choices";
import type { Setting, Switch } from "../../api/types";
import type { PageInfo } from "../page";

const IN_NAME = 5; // a word found in the name counts more than one in the explanation

const SHORT_WORD = 4;
/** "memory" also finds "memories", "voices" also finds "voice". */
const stem = (word: string): string => (word.length > SHORT_WORD ? word.replace(/(ies|y|s)$/, "") : word);

export const wordsOf = (text: string): string[] => text.toLowerCase().split(/\s+/).filter(Boolean).map(stem);

/** How well an item fits: 0 when any of the words is missing. */
export function score(words: string[], name: string, rest: string): number {
  const [inName, inRest] = [name.toLowerCase(), rest.toLowerCase()];
  let sum = 0;
  for (const word of words) {
    if (inName.includes(word)) sum += IN_NAME;
    else if (inRest.includes(word)) sum += 1;
    else return 0;
  }
  return sum;
}

function best<T>(items: T[], words: string[], text: (item: T) => [name: string, rest: string]): T[] {
  return items
    .map((item) => ({ item, points: score(words, ...text(item)) }))
    .filter(({ points }) => points > 0)
    .sort((a, b) => b.points - a.points)
    .map(({ item }) => item);
}

/** Match what people see in a dropdown or action list as well as internal names. */
function optionText(one: Setting): string {
  return (one.options ?? []).map(id => [
    id, one.option_names?.[id], one.page === "actions" ? actionName(id) : "",
  ].join(" ")).join(" ");
}

export const findSettings = (settings: Setting[], words: string[]): Setting[] =>
  best(settings, words, (one) => [one.name, `${one.group} ${one.help} ${one.id} ${one.id.replaceAll("_", " ")} ${optionText(one)}`]);

export const findSwitches = (switches: Switch[], words: string[]): Switch[] => best(switches, words, (one) => [one.name, one.help]);

const guideText = ({ guide }: PageInfo): string => [guide.head, ...guide.steps.map((step) => ("section" in step ? `${step.section} ${step.text}` : step.text))].join(" ");

const aliases: Record<string, string> = {
  companions: "stop complaining hungry tired wounds orders", people: "change voice edit NPC presets personality overrides",
  events: "talk less more often idle chattiness banter", actions: "follow lead dance brawl trade gestures",
  told: "memory budget limits", jobs: "different models tasks", deals: "borrow gold pay back loan",
};

export const findPages = (pages: PageInfo[], words: string[]): PageInfo[] => best(pages, words, (page) => [page.name, guideText(page) + " " + (aliases[page.id] ?? "")]);

