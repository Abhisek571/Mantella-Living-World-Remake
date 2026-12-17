"""A quoted word inside a spoken sentence stays part of it (seen live: 'And how much is "a little"?' was spoken as
"a little" and the rest of the reply was lost), and speech marks around whole sentences still mark speech.
usage: py -3.11 test_quoted_words.py"""
import ast
import re
import sys
from enum import Enum
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

SOURCE = Path(__file__).resolve().parent.parent / 'program' / 'src' / 'llm' / 'output' / 'narration_parser.py'
CASES = {  # what the AI wrote: what is spoken
    'Right, which barrow? And how much is "a little"? I don\'t haul steel for lint.':
        ['Right, which barrow?', 'And how much is "a little"?', "I don't haul steel for lint."],
    '"A little"? That\'s all?': ['A little?', "That's all?"],
    'They call it "the old way". I call it theft. (shrugs) Go.': ['They call it "the old way".', 'I call it theft.', 'Go.'],
    '(points at the "inn" sign) Over there.': ['Over there.'],
    '*smiles* "Wait for me? You are late." *She nods.* "And you?"': ['Wait for me?', 'You are late.', 'And you?'],
    '"Hello there," she says. "Come in."': ['Hello there,', 'Come in.'],
    'She turns and says, "Come in." He nods.': ['Come in.'],
}


class Text(Enum):
    UNMARKED, MARKED_SPEECH, MARKED_NARRATION = range(3)


class Cut:
    """Stands in for Remake's SentenceContent."""
    def __init__(self, who, text, kind, _=False):
        self.text, self.kind = text, kind


class Kind(Enum):
    SPEECH, NARRATION, THOUGHT = range(3)


def load():
    """The parser, with stand-ins for the parts of Remake's program it uses."""
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    tree.body = [node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom))]
    space = {'re': re, 'Callable': Callable, 'MarkedTextStateEnum': Text, 'SentenceTypeEnum': Kind, 'output_parser': object,
             'sentence_generation_settings': object, 'SentenceContent': Cut}
    exec(compile(tree, str(SOURCE), 'exec'), space)
    return space['narration_parser']


def spoken(parser, reply):
    """The sentences spoken, when the reply arrives in pieces that end at each mark, as from Remake's accumulator."""
    state = SimpleNamespace(current_text_state=Text.UNMARKED, sentence_type=Kind.SPEECH, unmarked_text=Kind.SPEECH, current_speaker=None)
    out, waiting = [], ''
    for piece in re.findall(r'.*?[.?!"*()]+|.+$', reply):
        waiting += piece
        while waiting:
            cut, waiting = parser.cut_sentence(waiting, state)
            if cut is None:
                end = re.match(r'.*?[.?!]+', waiting)
                if not end:
                    break
                cut, waiting = Cut(None, end.group(), state.sentence_type), waiting[end.end():]
            out.append(cut)
    out.append(Cut(None, waiting, state.sentence_type))
    return [cut.text.strip() for cut in out if cut.kind is Kind.SPEECH and cut.text.strip()]


def main():
    fails = 0
    for reply, wanted in CASES.items():
        heard = spoken(load()(['*', '(', '['], ['*', ')', ']'], ['"'], ['"']), reply)
        print(('PASS ' if heard == wanted else 'FAIL ') + reply + ('' if heard == wanted else f': {heard}'))
        fails += heard != wanted
    print(f'{fails} failed')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
