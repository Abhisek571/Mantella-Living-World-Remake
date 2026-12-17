# Mantella Living World - Remake Edition

Version {VERSION}. Use it on a new game or a save you can go back from.

Living World built into Mantella Remake 1.2 (Nexus 200816). Everything Remake does stays: group talks, NPC Events, Director Mode, the Conversation Wheel, private thoughts. Living World adds what NPCs remember, know and do.

This is not the All in One for the original Mantella 0.14. Use one of the two.

## What you get

| Part | What it adds | Needs |
|---|---|---|
| Integration Hub (always) | Memory, news, what each person knows of you, the page, the wheel | see Requirements |
| World | Trading and loans by talking, bounties settled with a guard, services, safekeeping, people who walk up to you | Address Library for SKSE Plugins |
| Relationships | Outings, how much people think of you, marriage, family ties | M.A.R.A.S for marriage, Relations Finder for family |
| Knowledge | What people know of their trade, their town and the world | nothing more |
| Survival | People notice hunger, cold, wounds and vampirism, and help | Address Library; Survival Mode and Survival Mode Improved |
| Quests | People use the game's own lines when you agree: quests, rooms, training, carriages | Address Library for SKSE Plugins |
| Followers | Ask anyone along, guards too; party orders, fighting styles and plans | Nether's Follower Framework |
| Missives | Job posters who know their own jobs | Missives |
| Touch | People know when you pat, poke or hug them | Awwww - Interactive Touch or I'm Glad You're Here |
| Arousal | How people feel about you, between adults only | OSL Aroused |
| OStim Expansion | Scenes adults agree to in a talk. Never with a child in the talk | OStim Standalone |

## Requirements

- Mantella Remake 1.2, with a normal conversation working first
- SKSE, PapyrusUtil, Papyrus MessageBox - SKSE NG, powerofthree's Papyrus Extender, MCM Helper, SkyUI, UIExtensions
- An AI model that supports tool calling, for trading, orders and jobs
- What the parts you pick need

## Install

1. Turn off the Living World All in One, the original Mantella and Direct AI Connect if you have them.
2. Install this archive with your mod manager and pick your parts.
3. Let it win over Mantella Remake: it brings Remake's own program with Living World built in.
4. In the game, open the pause menu, Mod Configuration, Mantella, and set a key for the Conversation Wheel.

At the first start Living World switches on Advanced Actions, private thoughts and reflections, and its own actions. Change them whenever you like, it does that only once.

## The page

Under Player you describe your character, from a preset or in your own words. Under NPCs, every NPC has an Edit tab with the bio, voice, background and knowledge, and you can keep several versions of someone.

It opens by itself when Mantella starts, in place of Mantella's own page (Auto Launch UI, under Advanced, Other). You can also open http://localhost:4999/living-world/ while Mantella runs. Basic shows what is going on in your game and a few choices. Advanced shows every Mantella setting, also the ones Mantella keeps off its own page under Show all. Mantella's own page stays at http://localhost:4999/ui.

## Claude from Anthropic

The Living World page offers only Claude (Anthropic), for every task: dialogue, summaries, actions and the rest. Make a key at platform.claude.com and paste it under LLM. It is saved in ANTHROPIC_SECRET_KEY.txt in Mantella's folder.

Requests go straight to Anthropic. What stays the same from line to line, such as who someone is, what they remember and what was said before, is kept in Anthropic's cache and costs a fraction of the price. Mantella's window shows after each reply how many tokens came from the cache. Claude takes no temperature or top_p: they are left out.

## The wheel

Hold your wheel key, point at an option, click. The middle says in a few words what it does. A grey option says why it is not possible now.

## Type or speak

Dual Input gives you one key to type and one to speak, in the same talk. It is off until you switch it on: Mod Configuration, Mantella, General, Dual Input. There you also pick the keys: Open Text Prompt (H) and Speak Your Line (V).

- When it is your turn, press either key. You can switch with every line.
- Pressed the speak key but want to type? Press the text key before you say anything.
- The microphone is open only after the speak key, for one line. It closes after 20 seconds of silence.
- With nobody talking, either key says something to whoever is around.
- Speaking needs speech-to-text set up on Mantella's own page. Without it, typing still works.

## Good to know

- Memories from the original Mantella are not taken over.
- English only.
- After a talk its memories are saved first. A new talk started within those seconds waits for that.
- With an always open microphone, people answer a touch or a command together with your next line.

## License

GNU AGPL-3.0; the SKSE plugins of World and Survival are GPL-3.0. The program is Mantella Remake's, changed for Living World; its source is in the project's repository. Unofficial, not endorsed by the Mantella authors.

Author: itsPigeon2000
