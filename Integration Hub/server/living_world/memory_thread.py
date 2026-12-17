"""What was said in one of Mantella's message threads, and what that tells about a short talk."""
import re

from .memory_words import clip, spoken_words


def _message_text(message) -> str:
    """One message as its text: an NPC's words are in its sentences (get_formatted_content), not in .text."""
    return str(message.get_formatted_content() if hasattr(message, 'get_formatted_content') else getattr(message, 'text', message))


def _by_player(message) -> bool:
    return 'user' in type(message).__name__.lower()


def _talk_lines(thread) -> list[str]:
    """Each message of a Mantella thread as its text, events included (one text per message); [] when it cannot be read."""
    try:
        messages = thread.get_talk_only(include_system_generated_messages=True)
    except (TypeError, AttributeError):
        return []
    return [_message_text(m) for m in messages]


def one_line(talk: list[str], player: str, name: str = '') -> str:
    """A short talk as one memory without a summary call: the player's last words and the NPC's last reply (a greeting
    alone would lose the answer). player: the name, or HOODED for an NPC who did not recognise them."""
    theirs = [text for text in (_message_text(l).strip() for l in talk if not _by_player(l)) if text]
    # a player message carries the game's event lines in brackets before the words: they are not what the player said
    mine = [words for words in (spoken_words(_message_text(l)) for l in talk if _by_player(l)) if words]
    if not mine:
        return f"Spoke briefly with {player}: " + clip(' '.join(theirs), 240)
    reply = f" {name or 'They'} answered: \"{clip(theirs[-1], 200)}\"" if theirs else ''
    return f"Spoke briefly with {player}, who said: \"{clip(mine[-1], 160)}\"." + reply


# a short talk is still summarised for real when it holds something that matters
RELATIONSHIP_QUESTION = re.compile(r"\b(?:regret|love|between us|what we did|what happened|how many times|feel about|miss me|"
                                   r"marry|together|forgive|still want|are we)\b", re.I)


def short_but_important(texts: list[str], player_lines: list[str], flags_found: dict, recent_memories: bool) -> bool:
    """A talk too short for the usual summary that holds a flagged event (a gift, a theft line, a trade, a promise word),
    follows menu dialogue or scene memories made at its start, or where the player asked about the relationship."""
    joined = ' '.join(texts)
    return bool(flags_found or recent_memories or re.search(r"it was handed over|\bpromise|\bswear\b|finished having sex|"
                                                            r"Remembered from ordinary talk", joined, re.I)
                or any(RELATIONSHIP_QUESTION.search(l) and '?' in l for l in player_lines))


def told_name(lines, player: str) -> bool:
    """The player gave their name in these lines of theirs ("My name is Jon", "I'm Jon", "call me Jon"): the whole
    name or its first word, in any case. A hooded player who says who they are is no longer nameless to the listener."""
    words = ' '.join(str(player or '').split())
    if not words or words.lower() == 'the player':
        return False
    names = '|'.join(re.escape(n) for n in dict.fromkeys([words, words.split()[0]]))
    intro = re.compile(rf"\b(?:my name is|my name's|name's|i am|i'm|im|call me|they call me|people call me)\s+({names})\b(?!')", re.I)
    return any(intro.search(spoken_words(line)) for line in lines or [])


def _player_lines(talk) -> list[str]:
    """The player's messages of a talk as text, the event lines before the words included."""
    return [_message_text(l) for l in talk or [] if _by_player(l)]


def _thread_texts(thread) -> list[str]:
    """Every event and line of a Mantella thread as text (for talk_flags); [] when it cannot be read."""
    try:
        messages = thread.get_talk_only(include_system_generated_messages=True)
    except (TypeError, AttributeError):
        return []
    out = []
    for message in messages:
        out += [str(e) for e in getattr(message, '_UserMessage__ingame_events', None) or []]
        out.append(_message_text(message))
    return out
