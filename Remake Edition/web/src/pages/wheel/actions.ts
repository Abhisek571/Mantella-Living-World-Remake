/**
 * What is on the wheel in the game: names, places, centre texts and grey reasons as in FillFirst, FillMore and FillOrders
 * of game/Source/Scripts/MantellaWheel.psc. The wheel only starts things: what the player wants is said in a talk,
 * and people may refuse. Every option keeps its spot.
 */

export type Whose = "Mantella" | "Living World" | "both";
export type Example = { name: string; party?: boolean };

export const EXAMPLES: Example[] = [{ name: "Lydia", party: true }, { name: "Belethor" }, { name: "Guard on the road" }, { name: "Hulda" }];

type Action = {
  name: string;
  whose: Whose;
  about: string;
  /** Two short lines at most, for the middle of the wheel. */
  short: string;
  when?: "in a talk" | "not in a talk";
};

const ACTIONS = {
  talk: { name: "Talk", whose: "Mantella", about: "Starts a talk with the person you look at.", short: "Start a talk" },
  interrupt: { name: "Interrupt", whose: "Mantella", about: "They stop and it is your turn.", short: "Stop them, your turn" },
  everyone: { name: "Tell everyone", whose: "Mantella", about: "Type something. Anyone who hears it can answer or join.", short: "Say it so all can hear" },
  approach: { name: "Approach", whose: "Mantella", about: "Someone nearby with a reason to talk walks up to you.", short: "Have someone come over", when: "not in a talk" },
  show: { name: "Show", whose: "Mantella", about: "They see what you see: one picture goes along with your next line.", short: "Show what you see", when: "in a talk" },
  party: { name: "My party", whose: "Mantella", about: "Talk with everyone in your party at once. Your party is the one in Nether's Follower Framework.", short: "Talk to your whole party" },
  ask: { name: "Ask along", whose: "Living World", about: "Ask them to travel with you. They decide, and may want to know why. Then you talk them into it, or not.", short: "Ask them to follow you" },
  deal: { name: "Make a deal", whose: "Living World", about: "Say what you want in your own words: buy, sell, borrow, pay back, settle a bounty. They decide, and you see the price before anything changes hands.", short: "Buy, borrow, pay, settle" },
  usHere: { name: "To us", whose: "Mantella", about: "Something happens in this talk.", short: "Something happens to us", when: "in a talk" },
  around: { name: "Around us", whose: "Mantella", about: "Something happens among the NPCs nearby.", short: "Something happens nearby", when: "in a talk" },
  scene: { name: "A scene", whose: "Mantella", about: "NPCs nearby act something out. You can watch or step in.", short: "Watch NPCs nearby", when: "not in a talk" },
  surprise: { name: "Surprise", whose: "Mantella", about: "Anything can happen, to anyone nearby.", short: "Anything can happen", when: "in a talk" },
  direct: { name: "Direct", whose: "both", about: "Type what happens, or what someone believes. Then choose Just this scene: you are not there and say what happens. Or Until you release it: NPCs believe what you say, not the facts of your save.", short: "Say what happens, or what they believe", when: "in a talk" },
  priv: { name: "Private", whose: "Mantella", about: "Nobody new joins this talk.", short: "Nobody else joins", when: "in a talk" },
  calm: { name: "Less chatter", whose: "Living World", about: "Remarks and reminders stop until you pick it again.", short: "Fewer remarks" },
  vanilla: { name: "Game dialogue", whose: "Mantella", about: "NPCs remember what was said in the game's own dialogue. On or off.", short: "Remember normal dialogue" },
  wait: { name: "Wait, follow", whose: "Living World", about: "They wait here, or come along again.", short: "Wait here" },
  here: { name: "Come here", whose: "Living World", about: "Everyone in your party comes to you.", short: "Call your party to you" },
  style: { name: "Fight style", whose: "Living World", about: "Blade, bow or magic. Or stay out of fights.", short: "Blade, bow, magic or no fighting" },
  plan: { name: "Fight plan", whose: "Living World", about: "Agree who does what in the next fight.", short: "Agree who does what" },
  gear: { name: "Gear", whose: "Living World", about: "See and change what they wear and carry.", short: "What they wear and carry" },
  keep: { name: "Keep safe", whose: "Living World", about: "They hold what you give them until you ask for it.", short: "Hold something for you" },
  relax: { name: "Take a rest", whose: "Living World", about: "The party sits down and rests nearby.", short: "Sit down and rest" },
  leave: { name: "Part ways", whose: "Living World", about: "They leave your party.", short: "Leave your party" },
} satisfies Record<string, Action>;

type ActionId = keyof typeof ACTIONS;
export type RingId = "More" | "Orders";

/** A second ring: eight spots, clockwise from the top right. */
const RINGS: Record<RingId, { about: string; short: string; spots: ActionId[] }> = {
  More: {
    about: "Let something happen, keep a talk private, or have it quieter", short: "Events, quiet, private",
    spots: ["usHere", "around", "surprise", "scene", "priv", "calm", "vanilla", "direct"],
  },
  Orders: {
    about: "Only for NPCs in your party. You can also just tell them", short: "Tell them what to do",
    spots: ["wait", "here", "style", "plan", "gear", "keep", "relax", "leave"],
  },
};

/** One spot, ready to draw. `no` says why it cannot be used now; `opens` is the ring behind it. */
export type Spot = { id: string; name: string; whose?: Whose; about: string; short: string; no?: string; opens?: RingId };

function actionSpot(id: ActionId, inTalk: boolean): Spot {
  const action: Action = ACTIONS[id];
  const fits = !action.when || (action.when === "in a talk") === inTalk;
  return { id, name: action.name, whose: action.whose, about: action.about, short: action.short, no: fits ? undefined : action.when === "in a talk" ? "Only during a talk" : "Not during a talk" };
}

const ringSpot = (id: RingId): Spot => ({ id, name: `${id}...`, about: RINGS[id].about, short: RINGS[id].short, opens: id });

/** The eight spots to show for this person, in this moment. */
export function spotsFor(person: Example, inTalk: boolean, ring: RingId | null): Spot[] {
  const of = (id: ActionId) => actionSpot(id, inTalk);
  if (ring) return RINGS[ring].spots.map(of);
  return [
    of(inTalk ? "interrupt" : "talk"), of("everyone"), of("approach"), of("show"),
    of("party"), person.party ? ringSpot("Orders") : of("ask"), of("deal"), ringSpot("More"),
  ];
}
