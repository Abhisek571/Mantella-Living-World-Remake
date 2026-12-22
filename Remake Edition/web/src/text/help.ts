/** The "?" texts: the same four answers for everything. */
export type HelpText = { name: string; does: string; example: string; off: string; who: string };

export const HELP = {
  ai: { name: "Language model (LLM)", does: "Writes what NPCs say. A faster model answers sooner and costs less; a stronger one writes richer answers.", example: "Ask Lydia about the dragon and this model makes up her answer.", off: "Nobody answers.", who: "Everyone" },
  length: { name: "Sentences per answer", does: "The most sentences in one answer. Mantella calls it Max sentences per response.", example: "At 4, Lydia keeps it short.", off: "The model decides.", who: "Players who find answers too long" },
  voice: { name: "Voice service (TTS)", does: "Speaks the answers aloud. Every choice is free and runs on a PC, not on the internet.", example: "Lydia sounds like Lydia, copied from the game's own lines.", off: "You only get subtitles.", who: "Everyone who wants sound" },
  mic: { name: "Microphone (STT)", does: "Writes down what you say, and sends it as your line.", example: "Hold the talk key and say \"follow me\".", off: "You type instead.", who: "Anyone who prefers talking" },
  game: { name: "Game", does: "The link between Skyrim and this page.", example: "It turns green when you load a save.", off: "Nothing here reaches the game.", who: "Everyone" },
  facts: { name: "Game facts", does: "What is true in your save, told privately to one NPC.", example: "Belethor knows you owe him 250 gold, because the game counted it.", off: "That person does not know it.", who: "Everyone. It works by itself" },
  thoughts: { name: "Inner monologue", does: "After a talk, the NPC writes down what they really think.", example: "Belethor was polite but does not trust you.", off: "NPCs still think before each answer.", who: "Players who like deep characters" },
  reflections: { name: "Reflections", does: "Now and then, an NPC looks back on many talks at once.", example: "\"Dova keeps every promise. I was wrong about him.\"", off: "They only have their memories.", who: "Long games with the same NPCs" },
  ownvoice: { name: "Copy the game's voices", does: "Copies a voice from your own game files.", example: "A modded follower sounds like in her mod.", off: "They use a voice of the same kind.", who: "Players with modded followers" },
  bio: { name: "Bio", does: "A few lines about the NPC, part of their override: it counts in every playthrough. The game tells the rest.", example: "\"Hates boats since Dawnstar.\"", off: "What the game says is enough.", who: "Some" },
  wheel: { name: "Wheel", does: "Everything you can do with the NPC you look at.", example: "Look at a guard, hold the key, pick Ask along. The guard may say no.", off: "You use separate keys, or just talk.", who: "Everyone" },
  command: { name: "Until you release it", does: "An NPC believes and does what you say, whatever the facts are.", example: "\"You are my sister.\"", off: "NPCs go by what is true in your save.", who: "Players who like to direct" },
  search: { name: "Memory search", does: "Finds old memories that fit what you just said.", example: "\"Don't I owe you money?\" brings back the 200 gold in Riften.", off: "Only the newest memories are told.", who: "Everyone. It works by itself" },
  room: { name: "Token budget", does: "The most that goes along with every answer.", example: "At 1,500, a close friend gets about 1,100 words: what is true in your game, and what they remember of you.", off: "It cannot be off, only small.", who: "Players who want cheaper or deeper answers" },
} satisfies Record<string, HelpText>;

export type HelpId = keyof typeof HELP;
