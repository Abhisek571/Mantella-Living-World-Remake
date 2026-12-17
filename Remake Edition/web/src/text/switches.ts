import type { Switch } from "../api/types";

/**
 * Plain words for Living World's own choices, and which of them Basic shows.
 * A choice that is not here keeps the words of the server and shows in Advanced.
 */
type Words = { name: string; help: string; basic?: true };

const WORDS: Record<string, Words> = {
  "group.walkups": { name: "NPCs walk up to you", help: "They start a talk themselves, for example when you wake up beside them.", basic: true },
  "group.reminders": { name: "Reminders and remarks", help: "About your clothes, the hour, hunger, wounds, what you carry, how often you talk and what you said before.", basic: true },
  "group.followers": { name: "Followers chat and complain", help: "Among themselves, and to you about waiting, your habits, food and sleep.", basic: true },
  "group.gossip": { name: "News about you travels", help: "NPCs who were not there know your deeds, your name, or that you are a vampire or werewolf.", basic: true },
  "group.grudges": { name: "NPCs hold grudges", help: "They bring up a broken promise, a theft, a blow, or last time's bad mood.", basic: true },
  "group.favour": { name: "You can lose their favour", help: "They can like you less, get jealous, or leave your party.", basic: true },
  "group.money": { name: "Debts and bounties are brought up", help: "Lenders write letters, and guards can add a bounty when a witness talks.", basic: true },
  "group.scenes": { name: "NPCs can say no or break off", help: "To a touch or a scene. Partners set the pace, and others who see it are noticed.", basic: true },
  "group.hearing": { name: "Limits on talking", help: "Guild business only in private, short answers in a fight, and strangers do not use your name.", basic: true },
  "missives.carry_count": { name: "Job givers see what you carry", help: "They know how much of the goods you have with you." },
  "missives.follower_jobs": { name: "Followers know your jobs", help: "The ones you took from a board and did not finish." },
  "followers.orders": { name: "They remember your orders", help: "What you told them to do stays until you change it.", basic: true },
  "followers.party": { name: "They know who else travels along", help: "Everyone in your party, by name." },
  "followers.history": { name: "They remember your time together", help: "How long they have travelled with you, and how they grew." },
  "followers.waited": { name: "They remember being left", help: "When you made them wait or sent them home, and for how long." },
  "followers.habits": { name: "They notice your habits", help: "What they have seen you do on the road." },
  "survival.woke_together": { name: "Waking up together", help: "Someone who slept near you mentions the night." },
  "survival.night_watch": { name: "They keep watch at night", help: "When you sleep outdoors, and they tell you so.", basic: true },
  "survival.offer_food": { name: "Strangers may offer food", help: "Only when you look hungry.", basic: true },
  "world.undress_line": { name: "NPCs notice when you wear little", help: "Only those who can see you." },
  "world.debts_real": { name: "Debts you type are real", help: "When you type a debt or a deal to an NPC in a talk in Skyrim, starting with deal:, the game shows it in a box first. Once you accept, it really counts: the gold is owed. Off: what you type stays part of the story only.", basic: true },
  "hub.basic_bios": { name: "Write a bio for new NPCs", help: "NPCs without a bio get a short one, made from their race, job and home. A bio you write yourself always counts more.", basic: true },
  "hub.bio_optimise": { name: "Shorten long bios", help: "Each is rewritten once and checked, so no name or number is lost. Costs one call per person." },
  "hub.bio_changes": { name: "A few lines on how things are now", help: "Written after a talk, as they see it. Costs one call each time." },
  "hub.action_filter": { name: "Only actions that fit the person", help: "Each person is offered only what they could really do. Also cheaper." },
  "hub.stranger_names": { name: "Strangers do not know your name", help: "Until you say it, or you are famous there.", basic: true },
  "hub.claim_check": { name: "NPCs may doubt what you claim", help: "Say you are a Thane when you are not, and someone who would know may not believe you.", basic: true },
  "hub.world_note": { name: "NPCs know your reputation", help: "Fame, bounty and deeds, where word would reach.", basic: true },
  "hub.knowledge_levels": { name: "NPCs know only what fits them", help: "A farmer, a Jarl and a thief know different things.", basic: true },
  "hub.dragonborn_secret": { name: "Keep the Dragonborn secret", help: "NPCs know there is one, but not that it is you.", basic: true },
  "hub.story_control": { name: "Events do not decide for NPCs", help: "An event you write is a fact. It cannot settle a marriage or a quest by itself." },
  "hub.custom_events_silent": { name: "Your own events are silent", help: "NPCs know of each, but nobody answers. Start one with react: and they do." },
  "hub.memory_recall": { name: "Old memories come back", help: "When they fit the talk. Nothing is deleted either way.", basic: true },
  "hub.chatter_filter": { name: "Leave out small talk", help: "Stock lines of the game never become memories." },
  "hub.memory_model_download": { name: "Find memories by meaning", help: "Downloads a small search file once, 23 MB. Off: they are found by words only." },
  "hub.follower_diary": { name: "Followers keep a diary", help: "One short memory for each day. Costs one call a day." },
  "hub.clear_mantella_voices": { name: "Clear voices", help: "Voices only get quieter with distance. Off: they also come from the left or right." },
};

export type WordedSwitch = Switch & { basic: boolean };

export function inPlainWords(one: Switch): WordedSwitch {
  const words = WORDS[one.id];
  return { ...one, name: words?.name ?? one.name, help: words?.help ?? one.help, basic: words?.basic ?? false };
}
