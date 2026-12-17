"""Offline tests for how the page turns the game's facts into sentences for the player (web/words.py) and reads debts,
agreements and plans out of them. Run with a Python 3.11: test_web_words.py <repo server dir>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / 'tests'))
import web_sample
web_sample.need_web()
web_sample.packages()
from living_world.web import companions, deals, people, words

FAILS = []
def check(name, got, want):
    ok = got == want
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  -> {got!r}, not {want!r}'))
    if not ok:
        FAILS.append(name)


# --- "You" in a fact is the person it was written for -------------------------------------------------------------------
for text, want in [
    ('You joined Dova\'s party today.', 'Lydia joined your party today.'),
    ('You have not slept for two nights.', 'Lydia has not slept for two nights.'),
    ('You are hungry. Your feet hurt.', 'Lydia is hungry. Their feet hurt.'),
    ('Dova told you to wait in Riften.', 'You told them to wait in Riften.'),
    ('Dova is soaked from the rain.', 'You are soaked from the rain.'),
    ("Lydia keeps Dova's silver ring", 'Lydia keeps your silver ring'),
    ('Dovahkiin is a word of the dragons.', 'Dovahkiin is a word of the dragons.'),
]:
    check(f'for the player: {text}', words.to_player(text, 'Dova', 'Lydia'), want)
check('a line that speaks to nobody', words.to_player('Ysolda owes Dova 100 gold', 'Dova'), 'Ysolda owes you 100 gold')
check('a name with signs in it', words.to_player('Dova (II) owes Ysolda 5 gold', 'Dova (II)'), 'You owe Ysolda 5 gold')
check('empty text', words.to_player('', 'Dova', 'Lydia'), '')

# --- loans and the ledger --------------------------------------------------------------------------------------------------
check('a loan of the player', deals._loan('Dova has a debt to them for a horse, 1250 gold unpaid, to be repaid within 1 days', 'Belethor', 'Dova'),
      {'text': 'You owe Belethor 1,250 gold for a horse', 'state': 'Due in 1 day', 'late': False, 'yours': True})
check('a late loan to them', deals._loan('They have a debt to Dova, 50 gold unpaid; the repayment day has passed', 'Ysolda', 'Dova'),
      {'text': 'Ysolda owes you 50 gold', 'state': 'Overdue', 'late': True, 'yours': False})
check('no loan', deals._loan('They are rich.', 'Ysolda', 'Dova'), None)
check('a ledger line, late', deals._owed('Ysolda owes Dova 100 gold for silk, 2 days late', 'Dova'),
      {'text': 'Ysolda owes you 100 gold for silk', 'state': '2 days late', 'late': True, 'yours': False})
check('a ledger line without a day', deals._owed('Dova owes Alvor 10 gold', 'Dova'),
      {'text': 'You owe Alvor 10 gold', 'state': 'No day was agreed', 'late': False, 'yours': True})
check('a paid debt is no debt', deals._owed('Dova paid Alvor back 10 gold', 'Dova'), None)

# --- the plan for a fight -------------------------------------------------------------------------------------------------
check('a plan', companions.plan_part({'battle_plan': '42.5|0|Draw them out (Lydia: stays close to the player)'}),
      (42.5, 'stays close to the player', 'Draw them out'))
check('a plan that is over', companions.plan_part({'battle_plan': '42.5|43.0|Draw them out (Lydia: stays close)'}), None)
check('no plan', companions.plan_part({}), None)
check('a broken plan', companions.plan_part({'battle_plan': 'soon||Draw them out (Lydia: stays close)'}), None)

# --- a child, or someone the game has not called an adult, is never a lover ----------------------------------------------
check('an adult who loves you', people.standing({'rank': 4, 'minor': 0}), ('Your lover', 'good'))
check('a child of the same rank', people.standing({'rank': 4, 'minor': 1}), ('', None))
check('not known to be an adult', people.standing({'rank': 4}), ('', None))
check('a child can be a friend', people.standing({'rank': 1, 'minor': 1})[0], 'A friend')

sys.exit(1 if FAILS else 0)
