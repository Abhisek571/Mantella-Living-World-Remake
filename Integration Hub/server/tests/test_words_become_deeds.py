"""What is said gets done (living_world/paying.py and setting_out.py): gold the player hands over by talking is really
paid, and an NPC who wants to lead the player away either sets out or lets it go.
Run with a Python 3.11: test_words_become_deeds.py <repo server dir>"""
import json
import sys
from pathlib import Path

SERVER = Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
sys.path.insert(0, str(SERVER))
import living_world  # noqa: E402
from living_world import lw_state, paying, setting_out, settings  # noqa: E402

FAILS = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  -> {detail}' if not cond else ''))
    if not cond:
        FAILS.append(name)


def talk(*lines):
    """The player's and the NPC's lines in turn, the player's first."""
    roles = ('user', 'assistant')
    return [{'role': 'system', 'content': 'x'}] + [{'role': roles[i % 2], 'content': line} for i, line in enumerate(lines)]


HULDA = {'name': 'Hulda', 'base_id': '013BA3', 'merchant': 1, 'close': 0, 'follower': 0, 'minor': 0, 'mlwq_lines': 1, 'carry_gold': 100,
         'wares': ['food|4|7|Bread', 'food|3|5|Ale']}
GERDUR = {'name': 'Gerdur', 'merchant': 0, 'close': 0, 'follower': 0, 'minor': 0}
RITA = {'name': 'Rita', 'base_id': '18A800', 'merchant': 0, 'close': 1, 'follower': 0, 'minor': 0}
EVERYTHING = {'Trade', 'UseDialogueLine', 'PlanOuting', 'Barter'}
LINES = ('Dialogue lines Hulda could say to the player now (the game\'s own; UseDialogueLine with the number carries one out, at '
         'most one per reply, only when the talk truly reaches it):\n1. Player: "Heard any rumors lately?" Hulda: "Not much."\n'
         '2. Player: "I\'d like to rent a room. (10 gold)" Hulda: "It\'s yours for a day." (service)')


def arguments(call):
    return call and (call['function']['name'], json.loads(call['function']['arguments']))


# ---- paying: is money handed over in this line?
for text, amount in (("Your price, here's the money.", None), ('Here is ten gold.', 10), ("Here's 50 gold for the sword.", 50),
                     ('Take the coins.', None), ('Here, a hundred and twenty septims.', 120), ('Here, one thousand two hundred gold.', 1200), ("Here's twenty-five gold, keep it.", 25),
                     ('I hand you 1,500 gold.', 1500), ('*gives her five gold*', 5), ('Here are the seven gold we agreed on.', 7),
                     ('Here’s a coin for you.', None)):
    check(f'handed over: {text}', paying.handed_over(text) == (True, amount), paying.handed_over(text))
for text in ('How much gold for the room?', "I'll give you ten gold if you tell me.", "Here's a gold ring for you.", 'Take the golden claw.',
             'Here is where I keep my gold.', "Here's ten gold if you keep quiet.", 'Is there gold here?', 'Good morning.', '',
             'Take me to the gold mine.', "I don't have the money.", "Here's the money?"):
    check(f'not handed over: {text}', not paying.handed_over(text)[0], paying.handed_over(text))

# ---- paying: the talk with Hulda that was "paid" by words alone
haggle = talk(f'({LINES})\nHow much for a room?', 'Ten gold a night.', 'Make it seven.', 'Seven gold, then, and not a coin less.',
              "Your price, here's the money.")
check('Hulda: the game rents the room out and takes the gold',
      arguments(paying.payment(haggle, [HULDA], EVERYTHING)) == ('UseDialogueLine', {'line': '2'}), paying.payment(haggle, [HULDA], EVERYTHING))
check('...without that line, the gold agreed on changes hands',
      arguments(paying.payment(haggle, [HULDA], {'Trade'})) == ('Trade', {'kind': 'ask_gold', 'amount': 7}))
one_row = haggle[:1] + [dict(haggle[1], content=f"({' '.join(LINES.split())}) How much for a room?")] + haggle[2:]
check('...also when the list stands in one row', arguments(paying.payment(one_row, [HULDA], EVERYTHING)) == ('UseDialogueLine', {'line': '2'}))
gone = haggle[:1] + [dict(haggle[1], content='(Hulda has no dialogue lines to use now.)\nHow much for a room?')] + haggle[2:]
check('...a list that is gone offers nothing', arguments(paying.payment(gone, [HULDA], EVERYTHING))[0] == 'Trade')
cheese = talk('Do you sell cheese?', 'Ten gold for a wheel.', 'Here you go.')
check('"Here you go" pays the price just named', arguments(paying.payment(cheese, [GERDUR], EVERYTHING)) == ('Trade', {'kind': 'ask_gold', 'amount': 10}))
check('...but not when no price was named', paying.payment(talk('Hello.', 'Hello.', 'Here you go.'), [GERDUR], EVERYTHING) is None)
two = talk('What do you ask?', 'Ten gold for the cheese, five gold for the bread.', "Here's the money.")
check('two prices: nobody guesses which', paying.payment(two, [GERDUR], EVERYTHING) is None)
check('...and the note says nothing is paid yet', 'No gold has changed hands' in paying.note(two, [GERDUR], 'Hero', EVERYTHING))
bread = talk('A bread, please.', 'Seven gold.', "Here's seven gold for the bread.")
check('a shop ware is sold, not paid for without the goods', paying.payment(bread, [HULDA], EVERYTHING) is None
      and 'offer_trade' in paying.note(bread, [HULDA], 'Hero', EVERYTHING), paying.note(bread, [HULDA], 'Hero', EVERYTHING))
thoughts = talk('Evening.', 'Evening.\n<<action next turn Gerdur>> I will ask for 40 gold.', "Here's the money.")
check("a price only thought of is no price", paying.payment(thoughts, [GERDUR], EVERYTHING) is None)
friend = dict(GERDUR, close=1)
check('a friend is asked nothing by the game, so only gold named now moves', paying.payment(cheese, [friend], EVERYTHING) is None
      and arguments(paying.payment(talk('Hi.', 'Hi.', "Here's 20 gold."), [friend], EVERYTHING)) == ('Trade', {'kind': 'ask_gold', 'amount': 20}))
check('a guard takes fines through his own actions', paying.payment(talk('Hi.', 'Pay up.', "Here's 40 gold."), [dict(GERDUR, guard=1)], EVERYTHING) is None)
check('a group: the model picks who takes it', paying.payment(cheese, [GERDUR, HULDA], EVERYTHING) is None)
check('nothing on offer: nothing done or said', paying.payment(cheese, [GERDUR], set()) is None and paying.note(two, [GERDUR], 'Hero', set()) == '')
paid = talk('Hi.', 'Ten gold.', "(Hero handed Gerdur 10 gold; it was handed over.)\nHere's the money.")
refused = talk('Hi.', 'Ten gold.', "(Nothing happened: Hero chose not to hand over the 10 gold.)\nHere's the money.")
check('once the game has answered, nothing is added', paying.note(paid, [GERDUR], 'Hero', EVERYTHING) == paying.note(refused, [GERDUR], 'Hero', EVERYTHING) == '')
check('the model that only writes the line is told no action names', paying.note(two, [GERDUR], 'Hero', EVERYTHING, can_act=False)
      == "(No gold has changed hands yet: the coins are still in Hero's purse.)")
check('no money in the line: no note', paying.note(talk('Hi.', 'Ten gold.', 'Too much.'), [GERDUR], 'Hero', EVERYTHING) == '')

# ---- setting out: Rita's plan, word for word, seven replies in a row
PLANS = ('I will take Prisoner by the hand and lead him up the stairs to a private room, telling him to bolt the door behind us.',
         'I will ask Prisoner to come upstairs with me to a quiet room, away from the crowd, so we can rest and talk properly.',
         "I will tell Prisoner quietly that I'd like to slip upstairs to a private room, just the two of us, away from the crowd.",
         "I will take Prisoner's hand and lead them toward the stairs to the private room upstairs.",
         "I will tell Prisoner that once they've recovered, I'd like to pull them away to a quiet corner and finish what we started.")
planned = lambda plan, answer='Mm.': talk('Hello.', f'Hello, you.\n<<thought Rita>> I want him.\n<<action next turn Rita>> {plan}', answer)
for plan in PLANS:
    check(f'wants to go: {plan[:60]}', setting_out.wish(planned(plan), 'Rita', 'Prisoner') == plan, setting_out.wish(planned(plan), 'Rita', 'Prisoner'))
for said in ("Let's take it upstairs, somewhere with a door.", 'Come with me.', 'Follow me, quickly!', "I'll show you the way."):
    check(f'says so: {said}', setting_out.wish(talk('Hello.', f'Well now. {said}', 'Mm.'), 'Rita', 'Prisoner') == said)
for plan in ('Offer to cook the traveler a hot Nordic meal before they set off for Dragon Bridge.', "I will ask Prisoner about his scars.",
             'I need to make the handoff quickly and get back behind the city gates.', "I will lean in and whisper that I'd love to stay."):
    check(f'stays: {plan[:50]}', setting_out.wish(planned(plan), 'Rita', 'Prisoner') == '', setting_out.wish(planned(plan), 'Rita', 'Prisoner'))
check("only the newest reply counts", setting_out.wish(planned(PLANS[0]) + [{'role': 'assistant', 'content': 'Nice weather.'}, {'role': 'user', 'content': 'Yes.'}],
                                                       'Rita', 'Prisoner') == '')

for answer in ('Lead the way.', 'After you.', "Let's go.", "I'll follow you.", 'Take me there.', '*follows her*'):
    call = setting_out.departure(planned(PLANS[0], answer), [RITA], 'Prisoner', EVERYTHING)
    check(f'goes along: {answer}', arguments(call) == ('PlanOuting', {'when': 'now', 'place': 'a private room'}), call)
check('a plain yes to a spoken invitation', arguments(setting_out.departure(talk('Hi.', 'Come with me?', 'Sure.'), [RITA], 'Prisoner', EVERYTHING)) == ('PlanOuting', {'when': 'now'}))
for answer in ('Sure.', 'Not now.', "Let's go later.", "I won't follow you.", 'Mm.', ''):
    check(f'does not go along with a mere plan: {answer!r}', setting_out.departure(planned(PLANS[0], answer), [RITA], 'Prisoner', EVERYTHING) is None)
check('without the action nobody sets out', setting_out.departure(planned(PLANS[0], 'Lead the way.'), [RITA], 'Prisoner', {'Trade'}) is None)
follower, out = dict(RITA, follower=1), dict(RITA, fact_maras_outing='4|5|3|Rita is out with Prisoner right now')
for who in (follower, out):
    check('somebody who walks along already needs no action', setting_out.departure(planned(PLANS[0], 'Lead the way.'), [who], 'Prisoner', EVERYTHING) is None
          and 'goes where Prisoner goes' in setting_out.note(planned(PLANS[0]), [who], 'Prisoner', EVERYTHING, talk=1))

note = lambda messages, talk_id=2, **more: setting_out.note(messages, [RITA], 'Prisoner', EVERYTHING, talk=talk_id, **more)
first = note(planned(PLANS[0]))
check('the model that picks actions is told which one it is', 'PlanOuting' in first and PLANS[0] in first, first)
line = note(planned(PLANS[0]), can_act=False)
check('the one that writes the line is told nobody has left', 'still where they were' in line and 'PlanOuting' not in line, line)
check('...the same for a second request of the same reply', note(planned(PLANS[0]), can_act=False) == line)
again = talk('Hello.', 'Hello.', 'Mm.', f'Well.\n<<action next turn Rita>> {PLANS[1]}', 'Mm.')
check('a second time: they let it go', 'lets' in note(again, can_act=False) and 'lets' not in line, note(again, can_act=False))
check('another talk starts afresh', 'lets' not in note(again, talk_id=3, can_act=False))
check('nobody wants to go: no note', note(talk('Hi.', 'Hi.', 'Mm.')) == '')
left = planned(PLANS[0])
left[-1]['content'] = '(Rita and Prisoner set out together now to a private room.)\nLead the way.'
check('they have left: no note', note(left) == '')

# ---- the hooks: both language models get what they need
real = {name: getattr(lw_state, name) for name in ('load_conversation', 'load_player_name')}
real_installed, real_offered = living_world._installed, dict(living_world._offered)
try:
    lw_state.load_conversation, lw_state.load_player_name = (lambda: [dict(HULDA)]), (lambda: 'Hero')
    living_world._installed = lambda: ['World', 'Relationships', 'Quests']
    tools = [{'type': 'function', 'function': {'name': name}} for name in sorted(EVERYTHING)]
    living_world._offered['names'] = set(EVERYTHING)
    calls = living_world._server_actions(tools, {'messages': haggle})
    check('hook: the payment is started by the program itself', [arguments(c) for c in calls] == [('UseDialogueLine', {'line': '2'})], calls)
    check('hook: an ordinary line starts nothing', living_world._server_actions(tools, {'messages': talk('Hello.')}) == [])
    told = living_world._action_text({'messages': talk('What do you sell?')})
    check('hook: the model that picks actions knows the wares', 'Bread 7 gold' in told, told)
    lw_state.load_conversation = lambda: [dict(RITA)]
    told = living_world._action_text({'messages': planned(PLANS[0])})
    spoken = living_world._extra_text({'messages': planned(PLANS[0]), 'can_act': False})
    check('hook: each model gets its own note', 'PlanOuting' in told and 'PlanOuting' not in spoken and 'still where they were' in spoken, (told, spoken))
    check('hook: one model for both gets the action', 'PlanOuting' in living_world._extra_text({'messages': planned(PLANS[0])}))
finally:
    for name, function in real.items():
        setattr(lw_state, name, function)
    living_world._installed = real_installed
    living_world._offered.update(real_offered)

print(f'{len(FAILS)} failed' if FAILS else 'all passed')
sys.exit(bool(FAILS))
