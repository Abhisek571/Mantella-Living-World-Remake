"""Every text the memory system sends to the summary model."""

# asked in the same summary call, so rating a memory costs no extra request
META_ASK = (
    "Also rate how much this will matter to them later as \"importance\" from 0 to 1 (0.1 small talk or a greeting, "
    "0.5 a useful fact or a favour, 0.8 a promise, a fight or a gift that matters, 1 something life-changing), the main "
    "\"emotion\" in one word, the \"type\" (one of experience, relationship, knowledge, trauma, joy) and up to 4 short "
    "\"tags\" (people, places, things).\n")
STRANGER_ASK = ("\n\n{names} met {player} as a stranger and never learned the name in this talk. In the memory and the "
                "feelings call {player} \"a stranger\" (or \"the stranger\"), never by name.")
HOODED_ASK = ("\n\n{names} did not recognise {player} in this talk: a hood hid their face, and they never learned the name. "
              "In the memory and the feelings call {player} \"a hooded stranger\" (or \"the hooded stranger\"), never by name.")
META_JSON = ", \"importance\": 0.5, \"emotion\": \"...\", \"type\": \"experience\", \"tags\": []"
LASTING_ASK = (
    "Under \"lasting\", keep what each of them said about who they are or settled here for good, also when they only say "
    "it for the first time and nothing changed: {{\"<their name>\": {{...}}}}, a few words each, in their own sense, with only "
    "the keys this conversation showed: \"religion\" (what they believe or worship), \"war_side\" (their side in the civil "
    "war), \"values\" (what they stand for or will not give up), \"supports\" (how they feel about a group: "
    "{{\"<group>\": \"loves|likes|neutral|dislikes|hates\"}}), \"standing\" (how they stand with {player}), "
    "\"partner\" (a partner), \"met\" (how they first met {player}), \"wrong\" (the worst wrong {player} did them), "
    "\"likes\" and \"dislikes\" (food, gifts, places, habits). Never a passing mood, a guess, or what only {player} says "
    "about them. If they showed none of this, then \"lasting\" is {{}}.\n")
SUMMARY_PROMPT = (
    "You keep the memories of {names} in {game}. Below is a conversation they just had with {player}.\n"
    "Write what they will remember, from their own point of view, in {language}: 2 to 4 sentences, facts and promises "
    "first, no dates or day numbers. Keep only what was actually said or done in this conversation; never add "
    "details nobody said (where something came from, names, reasons), and keep doubts as doubts. A line starting "
    "\"Already happened, and complete:\" is a custom event: it is true; never write that it did not happen, even if a "
    "later line says a gift menu or offer came to nothing. "
    "Then how each of them now feels about {player}, in a few words, and the mood each of them is in as the "
    "conversation ends, in a few words (for example calm, cheerful, shaken, angry).\n"
    "Also list every clear promise or debt made here: something specific that someone said they will do or owes. "
    "Write a debt as \"<who> owes <whom> <amount> gold for <what>\" (gold still to pay after a trade or a deal), with "
    "\"by\" the one who owes. \"by\" is who promised it ({player} or a name), \"due_in_days\" is the days until it is due if they said when "
    "(tomorrow is 1), otherwise null. Leave out vague talk like \"someday\" unless it is a real promise. In \"kept\", "
    "copy word for word any open promise below that this conversation shows was done.\n" + META_ASK + LASTING_ASK +
    "Answer only with JSON: {{\"memory\": \"...\", \"feelings\": {{\"<name>\": \"...\"}}, \"moods\": {{\"<name>\": \"...\"}}, "
    "\"promises\": [{{\"text\": \"...\", \"by\": \"...\", \"due_in_days\": null}}], \"kept\": [], "
    "\"lasting\": {{}}" + META_JSON + "}}\n\n"
    "Open promises: {promises}\n\n"
    "Who they are:\n{bios}")
# appended to the summary prompt (same call): which ongoing story this talk belongs to, for story arcs (arcs.py)
STORY_ASK = (
    "\n\nOngoing stories they are part of: {stories}\nIf this conversation is part of one of these stories, or clearly "
    "starts one that will go on (a courtship, a feud, a journey, a quest, a time under a spell), add to the JSON "
    "\"story\": {{\"label\": \"<that story's label word for word, or a short new one>\", \"so_far\": \"<one sentence: "
    "the whole story so far>\"}}; otherwise \"story\": null.")
PROFILE_ASK = (
    "\n\nAlso rate, from who they are, what wins each of them over, from 1 (little) to 3 (most), and add it to the JSON as "
    "\"values\": {{\"<name>\": {{\"talk\": 2, \"deeds\": 2, \"care\": 2, \"gifts\": 2, \"physical\": 2}}}}, for: {names}.")
COMPRESS_PROMPT = (
    "Below are the older memories of {name} in {game}, from their own point of view. Rewrite them as one shorter text, "
    "at most {chars} characters. Keep promises, gifts, how they met, and anything that changed how they feel; drop small "
    "talk. Keep day numbers where they are given, and never add anything new. Answer with only the text.")
# Talks among NPCs only (radiant): no player, so no feelings about them.
RADIANT_PROMPT = (
    "You keep the memories of {names} in {game}. Below is a conversation they just had among themselves.\n"
    "Write what they will remember, from their own point of view, in {language}: 2 to 4 sentences, facts and promises "
    "first, no dates or day numbers. Keep only what was actually said or done in this conversation; never add "
    "details nobody said, and keep doubts as doubts. Also the mood each of them is in as it ends, in a few words.\n" + META_ASK +
    "Answer only with JSON: {{\"memory\": \"...\", \"moods\": {{\"<name>\": \"...\"}}" + META_JSON + "}}\n\n"
    "Who they are:\n{bios}")
DIARY_PROMPT = (
    "You keep the private diary of {name} in {game}. Below are their memories of one day. Write their diary entry for "
    "that day in {language}: one or two short sentences, first person, plain, only what the memories say, no dates. "
    "Answer with only the entry.")
# what the game says changed hands (memory_trades.trade_records), worded as plain facts: an NPC says "game record" aloud
RECORD_ASK = ("\n\nWhat really changed hands in this conversation (a payment or hand-over only spoken of did not "
              "happen): {records}.")
FIRST_PERSON = (" Write {name}'s memory in the first person, as {name} (\"I\", \"me\", \"my\"), never \"{name}\", \"she\" "
                "or \"he\" for {name}.")
NO_RELATIVE = (" Never write how long ago something was (\"less than an hour ago\", \"earlier today\"): the memory keeps "
               "its own day and hour.")
