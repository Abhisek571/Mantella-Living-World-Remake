"""Each NPC's memory from their own point of view, replacing Mantella's summary files when the Hub is installed.

This module only gathers what the rest of the package uses; each job has its own module:
  memory_store     a memory's shape, its files, archive and lock
  memory_talk      the end of a talk saved into each witness's memory
  memory_dialogue  long normal-menu dialogue made into a memory (memory_chatter: what of it is worth keeping)
  memory_recall    what goes into the prompt (memory_facts: the definite facts; memory_mood: mood and feeling)
  memory_promises  promises and debts (memory_trades: what the game's trade lines say)
  memory_flags     memories that matter: gifts, quarrels, the first meeting
  memory_older     the oldest memories folded into one shorter text
  memory_hidden    memories forgotten, brought back or rewritten
  memory_outside   memories from outside a talk: news, rumours, things told
  memory_timeline  memories of talks the loaded save never had
  memory_diary     the follower diary
  memory_prompts, memory_reply, memory_thread, memory_words   the summary call, its reply, and the text in between

Dates come from the game clock, never from the model. Talks under MIN_SUMMARY_MESSAGES lines get one line without a model
call. The summary itself goes through Mantella's own summary call, so it uses the player's chosen summary model.

Each memory also says how they know it (source: seen, told by someone, a rumour, their own thought), which talk of the
save's timeline made it (timeline.py: memories made after the loaded save are set aside) and the story arc it belongs to
(arcs.py). The same summary call gives each NPC's mood as the talk ends; mood_line() carries it into the next talk and
lets it fade over a few game days."""
from . import archive, lw_state, timeline
from .memory_chatter import chatter_path, COMPACTED, _dialogue_source, filter_chatter, _flat_dialogue, vanilla_dialogue
from .memory_dialogue import (
    compact_dialogue, _compact_later, compacted_sources, TALK_END_WAIT_SECONDS, wait_compactions)
from .memory_diary import diary_due, write_diary
from .memory_facts import FACT_TOKENS, facts_text, is_player_talk, _player_talks
from .memory_flags import (
    ALWAYS_CAP, apply_talk_flags, cap_flagged, first_contact, KEEP_FLAGS, settle_between, talk_flags, thin_flag)
from .memory_hidden import add_rewrite, hide_matching, list_hidden, mark_spell, REWRITE_KEYS, _strip_names, unhide
from .memory_mood import _feeling, mood_line, mood_text, _set_feeling
from .memory_older import compress_after, _fold_and_save, fold_old, MAX_RECENT
from .memory_outside import add_memory, deliver_shares
from .memory_promises import (
    add_debt, add_promises, LAPSE_DAYS, lapse_old_promises, _link_promises, MAX_FACTS, MAX_OPEN, open_promises,
    set_debt_status, settle_by_trade, WITHDRAWN)
from .memory_prompts import (
    FIRST_PERSON, HOODED_ASK, LASTING_ASK, NO_RELATIVE, RADIANT_PROMPT, RECORD_ASK, SUMMARY_PROMPT)
from .memory_recall import (
    connection_line, HARD_CAP_TOKENS, HERE_TAG, long_known_bonus, memory_text, MIN_GROUP_FACT_TOKENS, recall,
    recall_query, render)
from .memory_reply import (
    _ask_summary, LASTING_SLOTS, parse_lasting, parse_meta, parse_moods, parse_story, parse_summary, _summary_data,
    SUMMARY_TRIES)
from .memory_store import (
    CHANNELS, clean, clean_profile, EARLIER_CHARS, empty, entry_text, file_name, _int, MAX_ENTRY_CHARS, MAX_FACT_CHARS,
    MAX_FEELING_CHARS, MemoryStore, _read_text, safe_part, _UNSAFE)
from .memory_talk import add_profile, MIN_SUMMARY_MESSAGES, save_lasting, _save_talk, SHORT_IMPORTANCE, summarize
from .memory_thread import one_line, _player_lines, short_but_important, told_name
from .memory_timeline import list_other_timeline, _peek
from .memory_trades import mark_refused, refused_goods, REFUSED_NOTE
from .memory_words import (
    _ago, clip, day_hour, for_minor, header, HOODED, _line, mask_player, MASK_WORDS, MINOR_NEUTRAL, minor_unsafe, _norm,
    sourced, spoken_words, STRANGER, strip_relative, time_group, tokens)

MANTELLA_DAY = timeline.MANTELLA_DAY  # Mantella dates its talks, and so these memories, this many days ahead of the game side's days
