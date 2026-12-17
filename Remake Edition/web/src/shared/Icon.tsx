/** Line drawings, 24 by 24, drawn for this page. The first block stands in the menu, the second for what an NPC does, the third for the journal. */
const LINES = {
  home: "M3 11 12 4l9 7M5 10v10h5v-6h4v6h5V10",
  player: "M5 21v-9a7 7 0 0 1 14 0v9l-5-3v-5h-4v5ZM5 11 2 5M19 11l3-6",
  npcs: "M15 20v-2a6 6 0 0 0-12 0v2M13 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M16 4a4 4 0 0 1 0 8m1 2q4 1 4 6",
  followers: "M12 3 4 6v5q0 7 8 10 8-3 8-10V6ZM12 3v18M4 11h16",
  world: "m2 19 8-14 8 14ZM7.5 9.5 10 12l2.5-2.5M15 14l3-5 5 10h-5",
  speech: "M3 5h18v11H11l-5 4v-4H3ZM7 9h10M7 12h6",
  settings: "M4 7h9m5 0h2M4 17h3m5 0h8M18 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM12 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0Z",

  sword: "M20 4 9 15M20 4l-1 5-8 8M20 4l-5 1-8 8M5 12l7 7M8.5 15.5 4 20",
  shield: "M12 3 5 5v6q0 6 7 10 7-4 7-10V5ZM12 8v7M9 11h6",
  coins: "M14 9a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM14.5 10.5a5 5 0 1 1-4 5M9 7v4",
  tankard: "M6 8h10v12H6ZM16 11h3v6h-3M9 11v6m4-6v6M6 8q-2-4 2-4 1-2 4-1 4-1 4 5",
  hammer: "M4 5h11l3 3v3H4ZM9 11v10h4V11",
  magic: "M12 21q-6-2-6-7 0-4 4-7 0 3 2 4 2-4 1-8 6 4 5 11 0 5-6 7ZM12 21q-2-2 0-5 2 3 0 5",
  crown: "M4 18 3 7l5 5 4-8 4 8 5-5-1 11ZM4 21h16",
  lute: "M13 11a5 5 0 1 1-7 7 5 5 0 0 1 7-7ZM12.5 11.5 20 4m-2 0 2 2M9.5 15h.1",
  bow: "M6 3q14 4 12 18M6 3l12 18M3 21 15 9m0 0h-4m4 0v4",
  wheat: "M12 21V7M12 7q-3-2 0-5 3 3 0 5ZM12 12q-4 0-5-4 5 0 5 4Zm0 0q4 0 5-4-5 0-5 4ZM12 17q-4 0-5-4 5 0 5 4Zm0 0q4 0 5-4-5 0-5 4Z",
  sun: "M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2",
  dagger: "M12 2 9 13h6ZM6 13h12M12 13v8M10 21h4",
  claw: "M5 4q1 9-1 16M11 3q1 10-1 18M17 4q1 9-1 16",

  heart: "M12 20 4 12C0 7 8 2 12 8c4-6 12-1 8 4Z",
  scroll: "M6 4h12v13a3 3 0 0 1-3 3H6a3 3 0 0 0 3-3V4M6 4a2 2 0 0 0-2 2v2h5M12 8h3m-3 4h3",
  star: "m12 3 2 7 7 2-7 2-2 7-2-7-7-2 7-2Z",

  person: "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM5 21v-2a7 7 0 0 1 14 0v2",
};
export type IconName = keyof typeof LINES;

/** Only ever beside a word, so a screen reader skips it. */
export function Icon({ name }: { name: IconName }) {
  return <svg className="icon" aria-hidden="true" viewBox="0 0 24 24"><path d={LINES[name]} /></svg>;
}

/** The first that fits decides. Read from the words the list shows under a name, such as "Innkeeper, Whiterun". */
const ROLES: [RegExp, IconName][] = [
  [/\bguard|captain/i, "shield"],
  [/\bjarl|steward|\bthane of|noble|\bking\b|queen|chief|advis/i, "crown"],
  [/housecarl|soldier|warrior|mercenar|sellsword|companion|legion|stormcloak|bandit|fighter/i, "sword"],
  [/innkeep|tavern|\binn\b|\bcook|brew|bartend/i, "tankard"],
  [/smith|\bmine\b|miner/i, "hammer"],
  [/wizard|\bmage|college|alchem|apothec|necro|sorcer|witch|warlock|enchant/i, "magic"],
  [/priest|temple|healer|vigilant|\bmonk|greybeard/i, "sun"],
  [/\bbard|skald|minstrel/i, "lute"],
  [/merchant|\bshop|trader|\bfence|caravan|seller|\bstore|vendor|clerk/i, "coins"],
  [/\bhunt|ranger|archer|fisher|bosmer|wood elf/i, "bow"],
  [/thief|assassin|burglar|\bspy\b|pickpocket/i, "dagger"],
  [/\bfarm|lumber|\bmill|servant|labou?rer|\bstable/i, "wheat"],
  [/khajiit|argonian/i, "claw"],
];

export const roleIcon = (who: string | null): IconName => ROLES.find(([words]) => words.test(who ?? ""))?.[1] ?? "person";
