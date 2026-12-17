import { AiModel } from "./ai/AiModel";
import { Companions } from "./companions/Companions";
import { Deals } from "./deals/Deals";
import { Game } from "./game/Game";
import { ModelsPerJob } from "./jobs/ModelsPerJob";
import { Love } from "./love/Love";
import { mantellaPage } from "./mantella/MantellaPage";
import { Memories } from "./memories/Memories";
import { Microphone } from "./microphone/Microphone";
import type { Guide } from "../text/guide";
import { FIRST_START_PATH, SEARCH_PATH, type PageInfo } from "./page";
import { Parts } from "./parts/Parts";
import { People } from "./people/People";
import { Skyrim } from "./skyrim/Skyrim";
import { Today } from "./today/Today";
import { Told } from "./told/Told";
import { VoicePage } from "./voice/VoicePage";
import { You } from "./you/You";

/** Every page with the tutorial that stands beside it. Inside a section they are shown in this order. */
export const PAGES: PageInfo[] = [
  {
    id: "today", path: "/", name: "Home", group: "living", section: "home", View: Today,
    guide: {
      head: "What is going on in your save",
      steps: [
        { section: "Ready to talk", text: "Game, AI model, voices and microphone, one line each. Green works; a red line says how to fix it. Press Test to try one." },
        { section: "Journal", text: "Debts due, promises, news and wishes. Click a name for that NPC, the button for its page." },
        { text: "New here? Walk through the first start.", to: FIRST_START_PATH },
      ],
    },
  },
  {
    id: "people", path: "/people", name: "NPCs", group: "living", section: "npcs", View: People,
    guide: {
      head: "How this page works",
      steps: [
        { section: "Set up an NPC", text: "Before a new playthrough: find followers from your mods, write who they are and give them the voice from their mod, one after the other." },
        { section: "Write a bio for any NPC", text: "For someone you have not met yet, such as Serana: type their name and write who they are. It counts in every playthrough." },
        { section: "Search NPCs", text: "Finds every NPC in Mantella's list of characters, also those you never talked to. A word from a memory works too." },
        { section: "Bio", text: "Who this NPC is in every playthrough. Press Open the override to change it, or how they sound under Voice." },
        { section: "Your relationship", text: "What they think of you. It changes with what you do and say in the game." },
        { section: "For all NPCs", text: "Choices that count for every NPC, not only the one you picked." },
      ],
    },
  },
  {
    id: "love", path: "/love", name: "Relationships", group: "living", section: "world", View: Love,
    guide: {
      head: "Who you are with, and who likes you",
      steps: [
        { section: "Marriage and engagement", text: "Your partner and wedding plans, from the game and M.A.R.A.S. Propose in a talk; the game asks Yes or No first." },
        { section: "Courtship", text: "Outings you agreed on, for example \"Walk with me by the river tonight?\"" },
        { section: "How NPCs feel about you", text: "How much each NPC likes you, as the game counts it." },
        { section: "Settings", text: "Whether NPCs can like you less or get jealous, and whether they can say no." },
      ],
    },
  },
  {
    id: "deals", path: "/deals", name: "Deals", group: "living", section: "world", View: Deals,
    guide: {
      head: "Gold, goods and the law",
      steps: [
        { section: "Debts", text: "Who owes gold to whom, and by when. You make a debt in a talk in Skyrim, not here." },
        { section: "Bounties", text: "Your bounty in each hold. Clear it by talking to a guard there." },
        { section: "Jobs", text: "Work you agreed to do, and jobs from notice boards." },
        { section: "Safekeeping", text: "Items an NPC holds for you." },
        { section: "Settings", text: "Whether debts come up in talks, and whether typed debts are real." },
      ],
    },
  },
  {
    id: "skyrim", path: "/skyrim", name: "Rumors and lore", group: "living", section: "world", View: Skyrim,
    guide: {
      head: "Who has heard what",
      steps: [
        { section: "News", text: "What happened. News spreads from family to town to hold over days." },
        { section: "Would they know?", text: "Pick a piece of news to see who knows it. You can tell them, or make them forget it." },
        { section: "Reputation per hold", text: "How well known you are in each hold." },
        { section: "Your own lore", text: "Add your own facts and choose who knows them." },
      ],
    },
  },
  {
    id: "memories", path: "/memories", name: "Memories", group: "living", section: "world", View: Memories,
    guide: {
      head: "What NPCs keep from your talks",
      steps: [
        { section: "Moments", text: "Big moments, saved by themselves or marked during a talk." },
        { section: "Promises", text: "Checked against the game, so a kept promise counts." },
        { section: "Wishes", text: "Take an NPC where they wish to go and it becomes a moment." },
        { section: "Start over", text: "Make every NPC in the playthrough you are looking at forget you. Your other playthroughs keep theirs. The files are moved to a backup folder, not deleted." },
      ],
    },
  },
  {
    id: "companions", path: "/companions", name: "Followers", group: "living", section: "followers", View: Companions,
    guide: {
      head: "Your party",
      steps: [
        { section: "Your followers", text: "Who travels with you, who waits, how they are, and the orders you gave." },
        { section: "Battle plan", text: "Who does what in the next fight. Gone when the fight ends." },
        { section: "Give orders", text: "What to say in a talk, and which mods orders, hunger and wounds need." },
        { section: "Party behaviour", text: "What followers notice, remember and talk about." },
      ],
    },
  },
  {
    id: "you", path: "/you", name: "Player", group: "living", section: "player", View: You,
    guide: {
      head: "Who you are to NPCs",
      steps: [
        { section: "Presets", text: "Before a new playthrough, pick one to start from. It fills the text below and is used once you press Save." },
        { section: "Description", text: "How your character looks and behaves, in your own words. Save as preset keeps them to use again." },
        { section: "What NPCs see", text: "Read from your save: your fame and bounty in each hold, your deeds, and what NPCs can see on you." },
        { section: "How NPCs react to you", text: "Whether strangers know your name, offer food, or doubt what you claim." },
      ],
    },
  },
  {
    id: "game", path: "/game", name: "Game and hotkeys", group: "setup", section: "settings", View: Game,
    guide: {
      head: "Connect the game and learn the keys",
      steps: [
        { section: "Game", text: "Green once you start Skyrim from your mod manager and load a save." },
        { section: "Hotkeys", text: "Set a key for Open Conversation Wheel in the game. That is the one you need." },
        { section: "A key does nothing?", text: "The usual reasons, most common first." },
        { section: "Stop something NPCs do", text: "Switch off NPCs who walk up or keep reminding you, or find where the rest is." },
        { section: "Action wheel", text: "Try the wheel here. Nothing reaches the game." },
      ],
    },
  },
  {
    id: "ai", path: "/ai", name: "AI model (LLM)", group: "setup", section: "ai", View: AiModel,
    guide: {
      head: "Set up the AI that writes what NPCs say",
      steps: [
        { section: "API key", text: "Press Add, make a key at platform.claude.com, paste it and press Save." },
        { section: "Model", text: "Sonnet suits most players. Haiku if answers are slow or cost too much." },
        { section: "Answer length", text: "Fewer sentences: cheaper, and NPCs finish sooner." },
        { section: "Test", text: "Press Test. An answer means it works; red text says what to fix." },
        { section: "Speed and cost", text: "Still slow or dear? These pages change it too." },
      ],
    },
  },
  {
    id: "voice", path: "/voice", name: "Voices (TTS)", group: "setup", section: "ai", View: VoicePage,
    guide: {
      head: "Give NPCs a voice",
      steps: [
        { section: "Voice service", text: "Pocket TTS for most PCs. XTTS sounds best but wants an NVIDIA graphics card. Piper for a weak PC." },
        { section: "Test", text: "Press Test and listen. Red text says why it failed and what to do." },
        { section: "No sound?", text: "Find the line that fits what you hear." },
      ],
    },
  },
  {
    id: "microphone", path: "/microphone", name: "Microphone (STT)", group: "setup", section: "ai", View: Microphone,
    guide: {
      head: "Speak instead of typing",
      steps: [
        { section: "On or off", text: "Switched in the game's Mantella menu. This shows what it is now." },
        { section: "Push-to-talk", text: "Tick it if your room is noisy: it only listens while you hold the key." },
        { section: "Speech recognition", text: "Moonshine for English, Whisper for other languages." },
        { section: "It does not hear you?", text: "The usual reasons, most common first." },
      ],
    },
  },
  {
    id: "parts", path: "/parts", name: "Living World parts", group: "setup", section: "settings", View: Parts,
    guide: {
      head: "What each part adds",
      steps: [
        { section: "Parts you have", text: "Red means a mod it needs was not found. Install that mod and start the game again. To add or remove a part, install Living World again and change your picks." },
        { section: "Annoyances", text: "The switches of the Annoyances page in Mod Configuration. Untick a kind of NPC behaviour you do not want." },
      ],
    },
  },
  {
    id: "jobs", path: "/jobs", name: "Model per task", group: "advanced", section: "ai", View: ModelsPerJob,
    guide: {
      head: "A different Claude model per task",
      steps: [
        { section: "Main model", text: "Every task uses it until you change the task." },
        { section: "Conversation summary", text: "Runs once when a talk ends. Haiku is fine here and saves money." },
      ],
    },
  },
  {
    id: "told", path: "/told", name: "Prompt context", group: "advanced", section: "ai", View: Told,
    guide: {
      head: "What goes into each prompt",
      steps: [
        { section: "Source priority", text: "When two sources disagree, the higher one wins." },
        { section: "Token budget", text: "How much context each NPC gets. More gives deeper answers, but is slower and costs more." },
        { section: "Inner monologue and reflections", text: "Written by the AI model after talks. Each is an extra request." },
        { section: "Try the memory search", text: "See which memories a line would bring up." },
      ],
    },
  },
  {
    id: "events", path: "/events", name: "Events and groups", group: "advanced", section: "settings",
    View: mantellaPage("events", "Events and groups", "What happens without you starting it: NPCs who talk among themselves or come up to you, group talks, shouting so everyone nearby hears, Director Mode, and whether NPCs remember the game's normal dialogue. The switches for NPCs who walk up to you and for reminders are on Game and hotkeys.", false),
    guide: { head: "What happens without you asking", steps: [{ section: "Mantella settings", text: "Open a group to see its settings. Press ? to read what one does." }] },
  },
  {
    id: "actions", path: "/actions", name: "Actions", group: "advanced", section: "settings",
    View: mantellaPage("actions", "Actions", "What NPCs may really do in the game during a talk, such as follow you, attack or trade. The AI model picks an action when it fits what was said. Untick one and no NPC does it any more."),
    guide: { head: "What NPCs can do", steps: [{ section: "Mantella settings", text: "A ticked action is one the AI model may pick. Untick what you never want to happen." }] },
  },
  {
    id: "vision", path: "/vision", name: "Vision", group: "advanced", section: "ai",
    View: mantellaPage("vision", "Vision", "Vision lets NPCs see your game: a screenshot goes to the AI model with your line, so they can talk about what is in front of you. Each screenshot makes that answer slower and dearer."),
    guide: { head: "Screenshots", steps: [{ section: "Mantella settings", text: "Show sends one screenshot when you press it. Vision on sends one with every answer, which costs more." }] },
  },
  {
    id: "prompts", path: "/prompts", name: "Prompts", group: "advanced", section: "ai",
    View: mantellaPage("prompts", "Prompts", "The prompts are the instructions the AI model gets before every answer, such as \"stay in character\". Change one only if you know what you want different: each can be put back."),
    guide: { head: "Prompt texts", steps: [{ section: "Mantella settings", text: "Each one can be put back: press ? beside it." }] },
  },
  {
    id: "language", path: "/language", name: "Language", group: "advanced", section: "ai",
    View: mantellaPage("language", "Language", "The language NPCs answer in, and the one the microphone listens for."),
    guide: { head: "Language", steps: [{ section: "Mantella settings", text: "Language of the answers and of the speech to text." }] },
  },
  {
    id: "other", path: "/other", name: "Other", group: "advanced", section: "settings",
    View: mantellaPage("other", "Other", "Mantella's log files, how it starts, and every setting that fits nowhere else. Most players never need this page."),
    guide: { head: "Everything else", steps: [{ section: "Mantella settings", text: "Logs, start options and rarely needed settings." }] },
  },
];

/** The guides of the two pages that are not in the list at the left. */
export const OTHER_GUIDES: Record<string, Guide> = {
  [SEARCH_PATH]: { head: "What it finds", steps: [{ section: "NPCs", text: "A name, or a word from a memory: troll." }, { section: "Settings", text: "A setting or a tab: grudges, voice. Press Esc to go back." }] },
  [FIRST_START_PATH]: { head: "What you need", steps: [{ text: "About five minutes, an Anthropic API key from platform.claude.com, and Skyrim started from your mod manager.", to: "/ai" }] },
};
