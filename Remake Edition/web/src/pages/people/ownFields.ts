import type { Levels, Own, OwnText } from "../../api/types";
import type { Choice, ChoiceGroup } from "../../shared/PickOrType";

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

const named = (...values: string[]): Choice[] => values.map((value) => ({ value, label: value }));

/** Saved as Mantella's character list writes them (data/Skyrim/skyrim_characters.csv), so the bio matches its race words. */
export const RACES: ChoiceGroup[] = [{
  choices: [
    ...named("Nord", "Imperial", "Breton", "Redguard"),
    { value: "Altmer", label: "Altmer (High Elf)" }, { value: "Bosmer", label: "Bosmer (Wood Elf)" },
    { value: "Dunmer", label: "Dunmer (Dark Elf)" }, { value: "Orsimer", label: "Orsimer (Orc)" },
    ...named("Khajiit", "Argonian"),
  ],
}];
/** The server keeps sex in lower case (fill_all.SEXES). */
export const SEXES: ChoiceGroup[] = [{ choices: [{ value: "male", label: "Male" }, { value: "female", label: "Female" }] }];
/** "the Nine Divines" and single Divines are the words the server uses for temple members (characters.RELIGIONS). */
export const RELIGIONS: ChoiceGroup[] = [
  { name: "The Divines", choices: [{ value: "the Nine Divines", label: "All Nine Divines" }, ...named("Akatosh", "Arkay", "Dibella", "Julianos", "Kynareth", "Mara", "Stendarr", "Talos", "Zenithar")] },
  {
    name: "Daedric Princes",
    choices: named("Azura", "Boethiah", "Clavicus Vile", "Hermaeus Mora", "Hircine", "Malacath", "Mehrunes Dagon", "Mephala", "Meridia", "Molag Bal", "Namira", "Nocturnal", "Peryite", "Sanguine", "Sheogorath", "Vaermina"),
  },
];
/** The two sides are the game's faction names the server reads (characters.WAR_FACTIONS). */
export const WAR_SIDES: ChoiceGroup[] = [{ choices: named("Imperial Legion", "Stormcloaks", "Neither side") }];

export const JOBS: ChoiceGroup[] = [
  { name: "Travel and combat", choices: named("Guard", "Hunter", "Mercenary", "Scout", "Soldier") },
  { name: "Trades", choices: named("Alchemist", "Blacksmith", "Farmer", "Innkeeper", "Merchant") },
  { name: "Arts and learning", choices: named("Bard", "Healer", "Mage", "Priest", "Scholar") },
];

type TextField = "race" | "sex" | "religion" | "war_side" | "likes" | "dislikes";
/** choices: a list to pick from, with a box for anything else a mod adds. Without them, a text box. */
export const BACKGROUND: { id: TextField; name: string; hint: string; choices?: ChoiceGroup[] }[] = [
  { id: "race", name: "Race", hint: "Such as Snow Elf", choices: RACES },
  { id: "sex", name: "Sex", hint: "In your own words", choices: SEXES },
  { id: "religion", name: "Religion", hint: "Such as the Old Gods", choices: RELIGIONS },
  { id: "war_side", name: "Side in the civil war", hint: "Such as the Thalmor", choices: WAR_SIDES },
  { id: "likes", name: "Likes", hint: "Sweet rolls" },
  { id: "dislikes", name: "Dislikes", hint: "Nazeem" },
];

export const LEVEL_NAMES: Record<keyof Levels, string> = {
  village: "Their own town", hold: "The hold they live in", skyrim: "All of Skyrim", tamriel: "Lands beyond Skyrim", politics: "Jarls and the war", magic: "Magic",
  daedra: "Daedra and vampires", ancient: "Ruins, dragons, old lore", underworld: "Thieves and assassins", wilds: "Beasts and the wilds",
};
export const LEVEL_WORDS = ["", "Only rumors", "What everyone knows", "Quite a bit", "A lot", "Expert"]; // by level, 1 to 5
