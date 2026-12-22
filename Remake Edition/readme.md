# Mantella Living World - Remake Edition

Version {VERSION}. Use it on a new game or a save you can go back from.

Living World built into Mantella Remake 1.2 (Nexus 200816). Everything Remake does stays: group talks, NPC Events, Director Mode, the Conversation Wheel, private thoughts. Living World adds what NPCs remember, know and do.

This is not the All in One for the original Mantella 0.14. Use one of the two.

## What you get

| Part | What it adds | Needs |
|---|---|---|
| Integration Hub (always) | Memory, news, what each person knows of you, the page, the wheel | see Requirements |
| World | Trading and loans by talking, bounties settled with a guard, services, safekeeping, people who walk up to you | Address Library for SKSE Plugins |
| Relationships | Outings, how much people think of you, marriage, family ties | M.A.R.A.S for marriage, Relations Finder for family, Lover's Ledger for shared history |
| Knowledge | What people know of their trade, their town and the world | nothing more |
| Survival | People notice hunger, cold, wounds and vampirism, and help | Address Library for SKSE Plugins; Survival Mode for hunger, Survival Mode Improved for cold and tiredness |
| Quests | People use the game's own lines when you agree: quests, rooms, training, carriages | Address Library for SKSE Plugins |
| Followers | Ask anyone along, guards too; party orders, fighting styles and plans | Nether's Follower Framework |
| Missives | Job posters who know their own jobs | Missives |
| Touch | People know when you pat, poke or hug them | Awwww - Interactive Touch or I'm Glad You're Here |
| Arousal | How people feel about you, between adults only | OSL Aroused |
| OStim Expansion | Scenes adults agree to in a talk. Never with a child in the talk | OStim Standalone with at least one animation pack, OSL Aroused, Python 3 to build the scene flows |

## Requirements

- Mantella Remake 1.2, with a normal conversation working first
- SKSE, PapyrusUtil, Papyrus MessageBox - SKSE NG, powerofthree's Papyrus Extender, MCM Helper, SkyUI, UIExtensions
- A language model that supports tool calling, for trading, orders and jobs
- What the parts you pick need

## Install

1. Turn off the Living World All in One, the original Mantella and its standalone direct connection add-on if you have them.
2. Install this archive with your mod manager and pick your parts.
3. Let it win over Mantella Remake: it brings Remake's own program with Living World built in.
4. In the game, open the pause menu, Mod Configuration, Mantella, and set a key for the Conversation Wheel.

With OStim Expansion, also build the scene flows (next section).

At the first start Living World switches on Advanced Actions, private thoughts and reflections, its own actions, and some of Remake's own for talks you take part in: gestures and dances, going to a place, a fist fight, casting a spell, picking herbs. Change them whenever you like, it does that only once.

## OStim Expansion: build the scene flows

The flows are made from your own animation packs, so you build them once on your PC. This needs Python 3 from python.org, with the py launcher ticked in its installer.

1. Close the game.
2. Run Build Flows.cmd. In Mod Organizer 2 it is in this mod's folder, under tools\Mantella Living World - OStim Expansion. In Vortex, deploy first, then look in the same place inside the game's Data folder.
3. Mod Organizer 2: enable the new mod "Mantella Living World - OStim Expansion - Flows". Vortex: install Documents\Mantella Living World\Mantella Living World - OStim Expansion - Flows.zip with Install From File, enable it and deploy.
4. Run it again whenever you add or remove animation packs.

The game tells you at launch when the flows are not built.

## The page

Under Player you describe your character, from a preset or in your own words. Under NPCs, one page shows how an NPC sees you, what they remember and what they know. Choose **Edit NPC** in Basic or Advanced to load an override preset or pick a personality, job and knowledge level. You can edit the suggested values, type a custom job and fine-tune the knowledge sliders. **Save** applies the changes across playthroughs. **Save as version** keeps a named version. Drafts last only in the current browser tab.

Home shows your character and the latest test status. Open **Checks and tests** for connection details, model and voice tests, and microphone settings. Choose a name under **Last talks** to go straight to their memories.

Under **Game and hotkeys**, choose whether to open the page when Mantella starts. You can also open http://localhost:4999/living-world/ while Mantella runs. Basic includes actions, conversation limits, language, model assignments and memory presets. Select a conversation type before changing actions. Preview presets before applying them. Gameplay controls depend on the installed modules.

In Advanced, **All settings** lets you filter by topic, changed values or individual options. Use **Show all** for inactive controls. Prompt drafts survive navigation in this tab until you save, cancel or reload. Mantella’s own page stays at http://localhost:4999/ui.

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

## Notes on the parts

- Relationships: works with M.A.R.A.S 0.11.1 and 2.x. Each part runs only when its own mod is installed. For same-sex courtship, set M.A.R.A.S's MCM option Show start dialogue to genders to All.
- Relationships: type set MRB_AfterSceneTalk to 0 in the console to turn off the talk after a scene, 1 to turn it back on.
- Arousal: lists and numbers are in SKSE\Plugins\StorageUtilData\MantellaOSLA\settings.json.
- OStim Expansion: settings are in OStim's MCM, page Living World. Turn off the Yes, No or Skip box there with Ask before a scene.
- OStim Expansion: flows run only in your own two-person scenes with an opposite-sex partner. Pick a scene in OStim's menu and the flow steps back for that scene.

## Credits

- Mantella Remake by DreaminALife
- Mantella by Art from the Machine and contributors
- PapyrusUtil SE by exiledviper and meh321
- Papyrus MessageBox - SKSE NG by mrowrpurr
- MCM Helper by Parapets
- powerofthree's Papyrus Extender by powerofthree
- Address Library for SKSE Plugins by meh321
- SkyUI by the SkyUI team, UIExtensions by Expired
- M.A.R.A.S, Relations Finder and Lover's Ledger by TangyTweaks
- Nether's Follower Framework by Nether
- Missives by IronDusk33
- Awwww - Interactive Touch by TheRobloxScript123
- OSL Aroused by ozooma10
- OStim Standalone by Kannonfodder and VersuchDrei, and the authors of the animation packs

## License

GNU AGPL-3.0; the SKSE plugins of World and Survival are GPL-3.0. The program is Mantella Remake's, changed for Living World; its source is in the project's repository. Unofficial, not endorsed by the Mantella authors.

Author: itsPigeon2000
