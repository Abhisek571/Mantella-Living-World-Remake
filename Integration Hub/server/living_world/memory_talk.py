"""The end of a talk: the conversation saved into each witness's memory."""
import json
import logging
import re
from dataclasses import dataclass, field, replace

from . import archive, arcs, earshot_memory, keeps, lw_state, timeline
from .memory_chatter import COMPACTED, vanilla_dialogue
from .memory_dialogue import (
    COMPACT_CHARS, MAX_DIALOGUE_CHARS, TALK_END_WAIT_SECONDS, compacted_sources, compactions_running, wait_compactions)
from .memory_diary import diary_due, write_diary
from .memory_facts import _player_talks
from .memory_flags import apply_talk_flags, first_contact, settle_between, talk_flags, thin_flag
from .memory_mood import _set_feeling, record_mood
from .memory_older import _fold_and_save, compress_after
from .memory_outside import deliver_shares
from .memory_promises import _link_promises, open_promises, settle_by_trade
from .memory_prompts import (
    FIRST_PERSON, HOODED_ASK, NO_RELATIVE, PROFILE_ASK, RADIANT_PROMPT, RECORD_ASK, STORY_ASK, STRANGER_ASK,
    SUMMARY_PROMPT)
from .memory_reply import _ask_summary, _summary_data, parse_lasting, parse_meta, parse_moods, parse_story, parse_summary
from .memory_store import MAX_ENTRY_CHARS, MemoryStore, clean_profile, file_name
from .memory_thread import _message_text, _player_lines, _talk_lines, _thread_texts, one_line, short_but_important, told_name
from .memory_timeline import _peek, _settle_timeline, _stamp_pending
from .memory_trades import mark_refused, records_text, refused_goods, trade_records, with_record
from .memory_words import HOODED, MASK_WORDS, STRANGER, clip, day_hour, for_minor, mask_player, minor_unsafe, strip_relative

# menu_dialogue and characters are imported inside the functions that need them: both import memory.py, which imports this

logger = logging.getLogger('Mantella')

MIN_SUMMARY_MESSAGES = 5
SHORT_IMPORTANCE = 0.2  # a talk too short for a summary is mostly small talk
MAX_PLACE_CHARS = 120
# what a child keeps of a group memory with adult wording, next to its own cleaned text
CHILD_ENTRY_KEYS = ('day', 'hour', 'witnesses', 'importance', 'radiant', 'reload', 'place', 'weather')


@dataclass
class _TalkEnd:
    """One talk being saved: what the 'summarize' hook was given (ctx), and what every group of its NPCs shares."""
    ctx: dict
    store: MemoryStore
    player: str
    day: int
    hour: int
    branch: timeline.Branch | None  # the save's talk counter, or None (older game side)
    threads: dict = field(default_factory=dict)  # name -> Mantella's summary parameters (messages, characters)
    wanted: dict = field(default_factory=dict)  # name -> character, for everyone whose memory gets this talk
    saved: dict[str, str] = field(default_factory=dict)  # name -> the memory text saved for them (for ShareConversation)
    written: set[str] = field(default_factory=set)  # the names whose file has this talk now

    @property
    def summaries(self):
        return self.ctx.get('summaries')

    @property
    def radiant(self) -> bool:
        """A talk among NPCs only."""
        return bool(self.ctx.get('is_radiant'))

    @property
    def reload(self) -> bool:
        """A trim mid-talk: the same talk goes on."""
        return bool(self.ctx.get('is_reload'))

    @property
    def stamp(self) -> dict:
        """What a memory made now carries of the save's timeline."""
        return self.branch.stamp() if self.branch is not None else {}

    def answer(self, question: str, npc) -> bool:
        """The caller's yes or no about one NPC (ctx is_minor, diary_for, unrecognised, nameless); no when it gave none.
        unrecognised: the game said they did not know who the player was in this talk (a hood). nameless: they never
        learned the player's name (npc_block.nameless)."""
        check = self.ctx.get(question)
        return bool(check(npc)) if check else False


@dataclass
class _Group:
    """NPCs of the talk who share one of Mantella's threads, and so one summary."""
    names: list[str]
    messages: object  # the thread itself
    lines: list  # the thread's spoken lines
    texts: list[str]  # its every event and line as text (_thread_texts)
    who: str  # who the player is to them (_player_known_as)

    @property
    def listed(self) -> str:
        return ', '.join(self.names)


@dataclass
class _GroupSummary:
    """What is kept of a talk for one group of NPCs: a line made here, or what the summary reply held."""
    text: str
    reply: str = ''
    feelings: dict = field(default_factory=dict)
    story: dict = field(default_factory=dict)
    records: list = field(default_factory=list)  # what really changed hands (memory_trades.trade_records)
    menu: dict = field(default_factory=dict)  # name -> (line, rating) of the menu dialogue this talk showed
    kept: list = field(default_factory=list)  # small things said between them (keeps.py)...
    between: str = ''  # ...and a quarrel or making up
    talk_kept: bool = False  # the caller saves the talk itself later


def add_profile(memory: dict, reply: str, name: str) -> None:
    """The profile is rated once, from the bio, in the summary call that was happening anyway."""
    if memory.get('profile'):
        return
    values = _summary_data(reply).get('values')
    if isinstance(values, dict):
        memory['profile'] = clean_profile(values.get(name, values))


def save_lasting(name: str, npc, reply: str, ctx: dict, store=None) -> list[str]:
    """What this talk changed for good about one NPC (the summary's "lasting" part) into this save's talk rows of their
    character sheet (characters.apply_lasting; store: the talk's memory store, whose folder keeps them), with the game's
    live values from their npc state (ctx npc_for(npc), when the caller has it). Returns the changed slots. Nothing for
    a talk among NPCs, a mid-talk reload summary, a reply without it, or no store."""
    if not reply or store is None or ctx.get('is_radiant') or ctx.get('is_reload'):  # only the end-of-talk summary writes the sheet
        return []
    updates = parse_lasting(_summary_data(reply), [name]).get(name)
    if not updates:
        return []
    if ctx.get('mask_word'):  # they never knew the name: it stays out of their sheet too
        updates = {slot: mask_player(value, ctx.get('player') or '', ctx['mask_word']) if isinstance(value, str) else value
                   for slot, value in updates.items()}
    from . import characters
    state = ctx['npc_for'](npc) if callable(ctx.get('npc_for')) else {}
    state = state if isinstance(state, dict) else {}
    race = str(state.get('race') or getattr(npc, 'race', '') or '')  # the speaker's race, as the Characters page keys it
    live = characters.live_values(state, ctx.get('player') or 'the player')
    changed = characters.apply_lasting(name, race, updates, live, store)
    if changed:
        logger.log(23, f"Living World: this talk changed {name}'s character sheet: {', '.join(changed)}")
    return changed


def summarize(ctx: dict, store: MemoryStore) -> bool:
    """The 'summarize' hook: saves this conversation into each witness's memory. Always handles the save. ctx failed, when
    the caller gives that list, gets the names this talk was not saved for: the summary request failed (no reply after
    every try), or nothing could be written (a locked file). The caller keeps the talk for them and saves it later."""
    from . import menu_dialogue
    summaries = ctx['summaries']
    threads = summaries.get_threads_for_summarization(ctx['messages'], ctx['npcs_in_conversation'])
    wanted = {c.name: c for c in ctx['npcs_to_summarize']}
    threads = {name: p for name, p in threads.items() if name in wanted}
    threads = earshot_memory.as_heard(threads)  # a whisper or a line out of earshot stays out of who did not hear it
    player = ctx['npcs_in_conversation'].get_player_name() or 'the player'
    day, hour = day_hour(ctx.get('end_timestamp'))
    talk = _TalkEnd(ctx, store, player, day, hour, timeline.current(store, ctx.get('end_timestamp')), threads, wanted)
    if compactions_running() and not talk.reload and not talk.radiant:
        wait_compactions(TALK_END_WAIT_SECONDS)  # once per talk end; what is still running then, the talk takes
    # read before the groups run: saving a witness's menu memory drops her menu lines (finish_menu), and the mark with them
    intimate = {name.lower() for name in wanted if menu_dialogue.intimate(file_name(name))}
    for group in summaries.group_shared_threads(threads):
        try:
            _summarize_group(talk, group)
        except Exception as e:  # one group's failure must not cost the other groups their memories
            logger.warning(f"Living World: the talk of {', '.join(group)} could not be saved ({e}); the others are kept")
            _not_saved(ctx, [name for name in group if name not in talk.written])
    if not talk.reload and not ctx.get('departed'):  # (else the thread goes on being used)
        _leave_out_menu_lines(ctx, player)
    if not talk.reload:
        deliver_shares(store, ctx.get('pending_shares'), talk.saved, day, hour, ctx.get('share_adult'), intimate)
    return True


def _not_saved(ctx: dict, names) -> None:
    """Notes the names this talk is not saved for, once each, when the caller keeps the talk for them (ctx failed)."""
    if isinstance(ctx.get('failed'), list):
        ctx['failed'].extend(name for name in names if name not in ctx['failed'])


def _leave_out_menu_lines(ctx: dict, player: str) -> None:
    """A talk kept for later (ctx failed) must not hold the menu lines its NPC spoke during it when they also wait for the
    next talk (menu_dialogue marks them used only with the lines from before the talk, which were not saved either): she
    would remember them twice. Their events become the short note of menu_dialogue.replace_events. Never raises."""
    from . import menu_dialogue
    plain = lambda text: re.sub(r'[^a-z0-9]+', ' ', str(text).lower()).strip()
    try:
        for name in ctx.get('failed') or []:
            entry = menu_dialogue._talk_pending.get(file_name(name))
            shown_until = (entry or {}).get('delivered') or 0
            if not entry or shown_until <= entry['upto']:
                continue
            waiting = menu_dialogue.pending(lw_state._read(menu_dialogue.FILE), entry['base'], entry['upto'], player)
            lines = [plain(l['line']) for l in waiting if l['time'] <= shown_until and len(plain(l['line'])) > 8]
            for index in range(len(ctx['messages'])):
                events = getattr(ctx['messages'][index], '_UserMessage__ingame_events', None)
                for at, event in enumerate(events if isinstance(events, list) else []):
                    if any(line in plain(event) for line in lines):
                        events[at] = f"{COMPACTED} {name} and {player} talked in the game's own dialogue; {name}'s memories hold what was said."
    except Exception as e:  # Mantella's messages and the game's file are not ours: the talk is kept as it is
        logger.warning(f"Living World: menu dialogue could not be taken out of the talk kept for later ({e})")


def _summarize_group(talk: _TalkEnd, names: list[str]) -> None:
    """summarize for one group of NPCs who share a thread. Menu dialogue this talk showed for them (menu_dialogue.prepare)
    is made into a separate memory of each in the same request; a talk with no line at all, a trim mid-talk, a talk among
    NPCs or a summary that fails leaves those lines for the next talk."""
    from . import menu_dialogue
    messages = talk.threads[names[0]].messages
    lines = messages.get_talk_only()
    group = _Group(names, messages, lines, _thread_texts(messages), _player_known_as(talk, names, lines))
    found = _summary_of(talk, group)
    for name, (line, meta) in found.menu.items():  # saved first: her earliest memory of the player is how they met
        if _save_menu(talk, name, menu_dialogue.menu_entry(name, line, meta, talk.player)):
            menu_dialogue.finish_menu(talk.store, name)
    if not found.text:
        return
    found.text = with_record(strip_relative(found.text), found.records, talk.player)
    if group.who in MASK_WORDS:  # they never knew the name: it stays out of this memory and their feeling
        word = MASK_WORDS[group.who]
        found.text = mask_player(found.text, talk.player, word)
        found.feelings = {name: mask_player(feeling, talk.player, word) for name, feeling in found.feelings.items()}
    entry = _group_entry(talk, group, found)
    talk.saved.update({name: found.text for name in names})
    for name in names:
        _save_witness(talk, group, name, entry, found)


def _player_known_as(talk: _TalkEnd, names: list[str], lines) -> str:
    """Who the player is in this group's memory: the name, unless nobody here knew it (a group where some did keeps it:
    they may say it aloud), then HOODED or STRANGER."""
    hooded = {name for name in names if talk.answer('unrecognised', talk.wanted[name])}
    strangers = {name for name in names if name not in hooded and talk.answer('nameless', talk.wanted[name])}
    if (hooded or strangers) and told_name(_player_lines(lines), talk.player):
        return talk.player  # they said their name in this talk: the memory keeps it
    if hooded and len(hooded) == len(names):
        return HOODED
    return STRANGER if strangers and len(strangers) == len(names) else talk.player


def _summary_of(talk: _TalkEnd, group: _Group) -> _GroupSummary:
    """This group's talk as one text: a line made here for a short one, else the summary model's. The text is '' when
    there is nothing to keep."""
    from . import menu_dialogue
    messages = group.messages
    with_player = bool(group.lines) and not talk.radiant and not talk.reload  # only such a talk saves its normal-menu lines
    taken = vanilla_dialogue(messages, talk.player, skip=None) if with_player else ()
    earlier = vanilla_dialogue(messages, talk.player, talk.store, talk.day, talk.ctx.get('chatter_filter', True),
                               compacted_sources(talk.store, taken))
    menu_names = menu_dialogue.pending_names(group.names) if with_player else []
    if not earlier and not menu_names and not any(_message_text(line).strip() for line in group.lines):
        return _GroupSummary('')  # nobody spoke (the language model never answered): a summary of nothing would count as failed
    in_passing = f"Talked with {group.who} in passing: " + ' '.join(earlier)
    if not talk.radiant and len(' '.join(earlier)) < COMPACT_CHARS:
        if len(group.lines) < 2 and not menu_names:
            return _GroupSummary(in_passing if earlier else '')
        if len(messages) < MIN_SUMMARY_MESSAGES and not _short_but_important(talk, group):
            text = one_line(group.lines, group.who, group.names[0] if len(group.names) == 1 else '')
            return _GroupSummary(f"{in_passing} Then: {text}" if earlier else text)
    return _ask_group(talk, group, earlier, menu_names)


def _short_but_important(talk: _TalkEnd, group: _Group) -> bool:
    """short_but_important for this group's thread. Menu dialogue this talk showed (made into a memory by its summary), or
    a scene that became a memory at its start, for someone in the group counts too."""
    from . import menu_dialogue
    menu_made = any(name in menu_dialogue._talk_pending or name in menu_dialogue._talk_scenes for name in group.names)
    return short_but_important(group.texts, _player_lines(group.lines), talk_flags(group.texts, group.names[0], talk.player), menu_made)


def _group_prompt(talk: _TalkEnd, group: _Group, menu_names: list[str]) -> str:
    """The summary prompt for this group: the rules, then one part for each thing asked in the same call."""
    from . import menu_dialogue
    store, player, wanted = talk.store, talk.player, talk.wanted
    known = sorted({p for name in group.names for p in open_promises(_peek(store, name, wanted[name].ref_id), talk.branch)})
    prompt = (RADIANT_PROMPT if talk.radiant else SUMMARY_PROMPT).format(
        names=group.listed, game='Skyrim', player=player, promises=json.dumps(known, ensure_ascii=False),
        language=talk.ctx.get('language', 'English'),
        bios='\n'.join(f"{c.name}: {getattr(c, 'bio', '')}" for c in talk.threads[group.names[0]].characters))
    # a child is never rated on what wins them over
    unrated = [name for name in group.names if not _peek(store, name, wanted[name].ref_id).get('profile')
               and not talk.answer('is_minor', wanted[name])]
    if unrated and not talk.radiant:
        prompt += PROFILE_ASK.format(names=', '.join(unrated))
    if group.who == HOODED:
        prompt += HOODED_ASK.format(names=group.listed, player=player)
    elif group.who == STRANGER:
        prompt += STRANGER_ASK.format(names=group.listed, player=player)
    if len(group.names) == 1 and not talk.radiant:
        prompt += FIRST_PERSON.format(name=group.names[0])
    prompt += NO_RELATIVE
    stories = arcs.prompt_list(store, [(name, wanted[name].ref_id) for name in group.names])
    prompt += STORY_ASK.format(stories=json.dumps(stories, ensure_ascii=False) if stories else 'none yet')
    if menu_names:  # shown at the talk's start, made into each NPC's own memory here (one request for all)
        prompt += menu_dialogue.MENU_ASK.format(names=', '.join(menu_names), player=player)
    if not talk.radiant and group.who == player:
        prompt += keeps.ASK.format(names=' | '.join(group.names), player=player)
    return prompt


def _ask_group(talk: _TalkEnd, group: _Group, earlier: list[str], menu_names: list[str]) -> _GroupSummary:
    """The summary model's account of this group's talk. A call that fails notes the group in ctx failed: the caller keeps
    the talk and tries again later."""
    from . import menu_dialogue
    player = talk.player
    prompt = _group_prompt(talk, group, menu_names)
    said = group.messages.transform_to_dict_representation(group.lines)
    if earlier:
        vanilla = 'Earlier, in the normal dialogue menu:\n' + '\n'.join(earlier)[-MAX_DIALOGUE_CHARS:]
        said = vanilla + '\n\nThen this conversation:\n' + said if said else vanilla
    if menu_names:
        said = menu_dialogue.summary_text(menu_names, player) + '\n\nThen this conversation:\n' + said
    records = trade_records(_talk_lines(group.messages), group.names, player)
    said = mark_refused(said) + (RECORD_ASK.format(records=records_text(records, player)) if records else '')
    reply = _ask_summary(talk.summaries, said, prompt, f"the talk of {group.listed}")
    text, feelings = parse_summary(reply, group.names)
    found = _GroupSummary(text, reply, feelings, parse_story(reply), records)
    if not reply:
        _not_saved(talk.ctx, group.names)
        found.talk_kept = isinstance(talk.ctx.get('failed'), list) and bool(_player_lines(group.lines))
    if menu_names:
        found.menu = menu_dialogue.parse_menu(reply, menu_names)
    if group.who == player and not talk.radiant:
        data = _summary_data(reply)
        found.kept, found.between = keeps.read(data, said, list(group.names)), keeps.between(data)
    if not text and earlier:  # handed over only once: keep the words if the model gave nothing back
        found.text = f"Talked with {group.who} in passing: " + clip(' '.join(earlier), MAX_ENTRY_CHARS)
    return found


def _group_entry(talk: _TalkEnd, group: _Group, found: _GroupSummary) -> dict:
    """The memory entry every witness of this group gets; of a group talk the text is stored once (save_shared)."""
    ctx = talk.ctx
    entry = {'day': talk.day, 'hour': talk.hour, 'text': found.text, 'witnesses': list(group.names)}
    if len(group.names) > 1:
        entry = {'day': talk.day, 'hour': talk.hour, 'shared': talk.store.save_shared(entry), 'witnesses': list(group.names)}
    if ctx.get('weather') and not talk.radiant:
        entry['weather'] = ctx['weather']  # rain or snow, for moments.py
    if isinstance(ctx.get('place'), str) and ctx['place'].strip():
        entry['place'] = ' '.join(ctx['place'].split())[:MAX_PLACE_CHARS]  # where the talk was: recalled more readily there
    if group.who == STRANGER:
        entry['nameless'] = True  # a talk where they did not learn the name: never tells them it later (npc_block.nameless)
    entry.update(parse_meta(found.reply) if found.reply else {'importance': SHORT_IMPORTANCE})
    entry.update(found.story)
    if talk.radiant:
        entry['radiant'] = True  # among NPCs only: not a talk with the player
    if talk.reload or found.talk_kept:
        # saved by a trim mid-talk: the same talk goes on; or only the menu dialogue before a talk that is saved later
        entry['reload'] = True
    return entry


def _save_witness(talk: _TalkEnd, group: _Group, name: str, entry: dict, found: _GroupSummary) -> None:
    """Saves this talk for one NPC of the group (_save_talk). Their file failing must not cost the others this talk."""
    npc = talk.wanted[name]
    if talk.answer('is_minor', npc) and minor_unsafe(found.text, found.feelings.get(name), found.story.get('arc_label'),
                                                     found.story.get('arc_summary')):
        # a child keeps no adult wording: an own entry (never the shared one) with those sentences taken out, and
        # nothing else from the summary (no promises, feeling or story from that talk)
        entry = {k: v for k, v in entry.items() if k in CHILD_ENTRY_KEYS}
        entry['text'] = for_minor(found.text)
        found = replace(found, reply='', feelings={}, kept=[], between='')
        talk.saved[name] = entry['text']
        logger.log(23, f"Living World: adult wording left out of {name}'s memory of this talk (a child)")
    try:
        later = []  # the model calls left for after the lock: a new talk with them reads their file meanwhile
        with talk.store.lock(name, npc.ref_id):
            _save_talk(talk, group, name, entry, found, later)
        talk.written.add(name)
        for call in later:
            call()
    except Exception as e:  # their file was not written (the last thing in _save_talk that can fail)
        logger.warning(f"Living World: this talk could not be saved for {name} ({e}); the others are kept")
        _not_saved(talk.ctx, [name])


def _save_menu(talk: _TalkEnd, name: str, entry: dict | None) -> bool:
    """Her memory of the menu dialogue this talk showed, saved on its own (menu_dialogue.menu_entry); True once it is in
    her file (also when it already was). Never raises."""
    if not entry:
        return False
    store, ref_id = talk.store, talk.wanted[name].ref_id
    later = []  # a long 'earlier' is shortened by the model after the lock is let go (compress_after)
    try:
        with store.lock(name, ref_id):
            memory = store.load(name, ref_id)
            if any(e.get('dialogue') == entry['dialogue'] for e in memory['recent']):
                return True
            added = dict(entry, **talk.stamp)
            if first_contact(memory):
                archive.add_flag(added, 'first_meeting')  # the earliest memory of the player is how they met
            memory['recent'].append(added)
            _fold_and_save(store, name, ref_id, memory, talk.summaries, talk.branch, compress_later=later)
            written = memory['long_term'].get('earlier', '')
        compress_after(store, name, ref_id, talk.summaries, later, written)
        return True
    except Exception as e:  # whatever it was, the menu lines stay for the next talk
        logger.warning(f"Living World: the menu dialogue memory of {name} could not be saved ({e}); kept for the next talk")
        return False


def _witness_entry(talk: _TalkEnd, npc, entry: dict) -> dict:
    """One witness's own copy of the group's entry, with what only they carry."""
    added = dict(entry)
    if 'shared' in added and not isinstance(added.get('text'), str):
        added['text'] = talk.store.shared_text(added['shared'])  # as load() gives it, so a gift note or merge count has a base
    added.update(talk.stamp)
    if talk.ctx.get('command_for'):
        tag = talk.ctx['command_for'](npc)  # an absolute command in force for them: this talk was under it (command.py)
        if tag:
            added['command'] = tag
    if talk.answer('unrecognised', npc):
        added['unrecognised'] = True  # a talk with a hooded stranger: never counts toward knowing the player
    return added


def _flag_talk(talk: _TalkEnd, name: str, memory: dict, added: dict, texts: list[str]) -> None:
    """The flags this talk with the player earned (talk_flags), before it goes into the list."""
    if talk.radiant:
        return
    purse_for = talk.ctx.get('purse_for')
    purse = purse_for(talk.wanted[name]) if callable(purse_for) else None
    known_before = any(e.get('unrecognised') for e in memory['recent'])
    apply_talk_flags(memory, added, talk_flags(texts, name, talk.player, purse), talk.day,
                     recognised=known_before and not added.get('unrecognised'))
    if not talk.reload and first_contact(memory):
        archive.add_flag(added, 'first_meeting')  # their first talk with the player: how they met


def _save_talk(talk: _TalkEnd, group: _Group, name: str, entry: dict, found: _GroupSummary, later: list) -> None:
    """One witness's part of summarize, with their memory file's lock held. Raises when nothing was written (a locked file;
    saving over one that cannot be read would replace it with this one talk); never once the memory is in the file. The
    model calls that follow (the diary, a long 'earlier' made shorter) go into later, for the caller to make without the
    lock; neither raises."""
    ctx, store, day, branch, stamp = talk.ctx, talk.store, talk.day, talk.branch, talk.stamp
    npc, reply, feeling = talk.wanted[name], found.reply, found.feelings.get(name, '')
    memory = store.load(name, npc.ref_id)
    added = _witness_entry(talk, npc, entry)
    if stamp:
        _stamp_pending(store, name, npc.ref_id, memory, branch)
    _flag_talk(talk, name, memory, added, group.texts)
    memory['recent'].append(added)
    if not talk.radiant and not added.get('reload'):  # a trim mid-talk is not a new talk
        memory['talks'] = max(memory.get('talks', 0), _player_talks(memory) - 1) + 1
    if reply and not talk.radiant:
        _link_promises(added, memory, reply, day, stamp, branch, refused_goods(group.texts))
        if not talk.answer('is_minor', npc):
            add_profile(memory, reply, name)
    own_keeps = [row for row in found.kept if row['who'] == name]
    if own_keeps:
        keeps.add(memory, own_keeps, day, stamp, branch)
    settle_between(memory, added, found.between, day, branch)
    if not talk.radiant:  # gold or goods really handed over keep a promise that named them
        for text in settle_by_trade(memory, group.texts, name, talk.player, day, stamp, branch):
            logger.log(23, f"Living World: a trade in this talk kept a promise of {name}'s: {text}")
    thin_flag(memory, 'gift', keep_last=2, total_key='gift_gold', branch=branch)
    if feeling:
        _set_feeling(memory, feeling, day, stamp)
    record_mood(memory, parse_moods(reply, group.names).get(name, ''), feeling, day, added.get('hour', -1), added.get('importance'), stamp)
    if stamp:
        _settle_timeline(store, name, npc.ref_id, memory, branch)
    diary = diary_due(store, name, npc.ref_id, memory, day, stamp, branch) if talk.answer('diary_for', npc) else None
    to_shorten = []
    _fold_and_save(store, name, npc.ref_id, memory, talk.summaries, branch, compress_later=to_shorten)
    cut = memory['long_term'].get('earlier', '')
    if diary:
        later.append(lambda: write_diary(store, name, npc.ref_id, diary, talk.summaries, ctx.get('language', 'English'), stamp))
    if to_shorten:
        later.append(lambda: compress_after(store, name, npc.ref_id, talk.summaries, to_shorten, cut))
    try:  # the memory is saved: a character sheet that cannot be written must not undo that
        save_lasting(name, npc, reply, dict(ctx, player=talk.player, mask_word=MASK_WORDS.get(group.who)), store)
    except Exception as e:  # characters.py and the game's state, read and written there
        logger.warning(f"Living World: what this talk changed for good about {name} could not be kept ({e})")
