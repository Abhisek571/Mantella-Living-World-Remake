import type { Levels, Own, OwnText } from "../../api/types";

/** The player's own version as it stands in the form. "Always true" has one thing on each line. */
export type OwnForm = Omit<OwnText, "always_true"> & { always_true: string };

const EMPTY: OwnForm = {
  bio: "", values: "", always_true: "", voice: "", race: "", sex: "", age: "", role: "", religion: "", war_side: "",
  likes: "", dislikes: "", levels_like: "", levels: null, now: "", told_others: "", talks_may_change: true,
};
/** Belongs to one save and is also written after talks, so it is no version of the player's. */
const OF_THIS_SAVE = ["now", "told_others"];

/** Fields from the server as the form holds them, only those that are there. */
export function inForm({ always_true, ...fields }: Partial<OwnText>): Partial<OwnForm> {
  const known = Object.fromEntries(Object.entries(fields).filter(([name, value]) => name in EMPTY && value !== undefined));
  return { ...known, ...(always_true && { always_true: always_true.join("\n") }) };
}

export const toForm = (own: Own): OwnForm => ({ ...EMPTY, ...inForm(own) });

export function toServer(form: OwnForm): OwnText {
  return { ...form, always_true: form.always_true.split("\n").map((line) => line.trim()).filter(Boolean) };
}

/** True when the player wrote nothing, so there is nothing to put back. */
export const isEmpty = (form: OwnForm): boolean =>
  Object.entries(form).every(([name, value]) => OF_THIS_SAVE.includes(name) || value === EMPTY[name as keyof OwnForm]);

/** Whether the form already holds all of these. */
export const holds = (form: OwnForm, fields: Partial<OwnForm>): boolean =>
  Object.entries(fields).every(([name, value]) => String(form[name as keyof OwnForm] ?? "").trim() === String(value ?? "").trim());

type TextField = "race" | "sex" | "role" | "religion" | "war_side" | "likes" | "dislikes";
export const BACKGROUND: { id: TextField; name: string; hint: string }[] = [
  { id: "race", name: "Race", hint: "From the game" },
  { id: "sex", name: "Sex", hint: "From the game" },
  { id: "role", name: "Job", hint: "From the game" },
  { id: "religion", name: "Religion", hint: "From the game" },
  { id: "war_side", name: "Side in the civil war", hint: "From the game" },
  { id: "likes", name: "Likes", hint: "Sweet rolls" },
  { id: "dislikes", name: "Dislikes", hint: "Nazeem" },
];

export const LEVEL_NAMES: Record<keyof Levels, string> = {
  village: "Their own town", hold: "The hold they live in", skyrim: "All of Skyrim", tamriel: "Lands beyond Skyrim", politics: "Jarls and the war", magic: "Magic",
  daedra: "Daedra and vampires", ancient: "Ruins, dragons, old lore", underworld: "Thieves and assassins", wilds: "Beasts and the wilds",
};
export const LEVEL_WORDS = ["", "Only rumors", "What everyone knows", "Quite a bit", "A lot", "Expert"]; // by level, 1 to 5
