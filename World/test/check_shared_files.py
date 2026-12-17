"""Two NPCs of different plugins whose base ids end in the same 6 digits share one npc/<id>.json: the file belongs to the one
the Integration Hub gave it to (base_full). World's own code (MLWW_Facts.Sync, MLWW_Trade.WriteCarry) runs here on a
made-up game (the Hub's script_sim.py): it never writes the other one's file, and sends no refresh for it.
usage: py -3 test/check_shared_files.py
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checklib  # noqa: E402
from checklib import check  # noqa: E402
sys.path.insert(0, str(ROOT.parent / 'Integration Hub' / 'server' / 'tests'))
import script_sim  # noqa: E402

SCRIPTS = ROOT / 'Source' / 'Scripts'
FILE = 'MantellaLivingWorld/npc/002F99.json'
Namespace = script_sim.papyrus_sim.Namespace


class Npc(script_sim.papyrus_sim.Person):
    def GetActorBase(self): return self
    def IsUnique(self): return True
    def GetRelationshipRank(self, other): return 0


def world(file):
    sent = []
    sources = {'MLWW_Facts': script_sim.functions(SCRIPTS / 'MLWW_Facts.psc', ['Sync', 'Put', 'DayOf', 'Latest']),
               'MLWW_Trade': script_sim.functions(SCRIPTS / 'MLWW_Trade.psc', ['WriteCarry', 'Free', 'TradesFree']),
               'MLWW_Util': 'Scriptname MLWW_Util\n'}
    game = script_sim.start(sources, {}, ModEvent=Namespace(Create=lambda name: 1, PushForm=lambda handle, npc: sent.append(npc.name),
                                                            Send=lambda handle: True))
    nothing = lambda *a: ''
    game.MLWW_Facts.__dict__.update(
        Care=lambda npc, player: f'{npc.name} was saved.', Together=nothing, Customer=nothing, MLWW_Loans=Namespace(Text=nothing),
        MLWW_LoanMod=Namespace(TermsText=nothing), MLWW_DebtText=Namespace(Debts=nothing, Contracts=nothing))
    game.MLWW_Util.PlayerName = lambda: 'Kai'
    game.MLWW_Trade.__dict__.update(MAX_CARRY=5, Gold=lambda: None, Best=lambda *a: 'ring', Chest=lambda npc: None,
                                    WriteWares=nothing)
    game.files.disk[FILE] = dict(file)
    return game, sent


def run(file):
    """Patra (2B002F99): her numbers change and her pack is read, with this in the shared file."""
    game, sent = world(file)
    patra = Npc(game, 'Patra', 0x2B002F99, gold=40)
    game.MLWW_Facts.Sync(patra)
    after_sync = dict(game.files.disk[FILE])
    game.MLWW_Trade.WriteCarry(patra)
    return after_sync, game.files.disk[FILE], sent


suyeon = {'base_full': '2A002F99', 'name': 'Suyeon', 'carry_gold': 7}
after_sync, after_carry, sent = run(suyeon)
check("facts: the other NPC's file is not written", after_sync == suyeon, after_sync)
check('...and no refresh is sent, which would hand the file over', not sent, sent)
check("what she carries is not written into it either", after_carry == suyeon, after_carry)
for name, file in (('her own file', {'base_full': '2B002F99'}), ('a file of an older version, without an owner', {})):
    after_sync, after_carry, sent = run(file)
    check(f'{name}: the facts are written', after_sync.get('fact_saved') == '-1|-1|3|Patra was saved.' and sent == ['Patra'], name)
    check(f'{name}: what she carries is written', after_carry.get('carry_gold') == 40, name)
KEPT = 'Patra keeps safe for Kai: Ring'
for name, kept, unique, before, after in (
        ('a named NPC keeps something safe: in their file', KEPT, True, None, '3|-1|2|' + KEPT),
        ('an older save, with nothing kept yet: out of the file again', '', True, '9|-1|2|' + KEPT, None),
        ('a guard, whose file is shared by every guard of the kind: not in it', KEPT, False, None, None)):
    game, _ = world({'base_full': '2B002F99', **({'fact_safekeeping': before} if before else {})})
    patra = Npc(game, 'Patra', 0x2B002F99)
    patra.IsUnique = lambda: unique
    game.storage.SetStringValue(patra, 'MLWW_KeepsSafe', kept)
    game.storage.SetIntValue(patra, 'MLWW_KeepsSafeDay', 3)
    game.MLWW_Facts.Sync(patra)
    check(name, game.files.disk[FILE].get('fact_safekeeping') == after, game.files.disk[FILE])


def personal_line(hostile, unique=True, kept=''):
    """What Patra is told of the player (MLWW_Personal.Line): hostile acts first, then the sword she was given and wears."""
    nothing = lambda *a: ''
    util = Namespace(PlayerName=lambda: 'Kai', SettingOn=lambda name: True, HubSwitchOn=lambda name: False, Hub=lambda: False,
                     ThalmorClause=lambda npc: 'no friends of hers')
    source = script_sim.functions(SCRIPTS / 'MLWW_Personal.psc', ['Line', 'GiftInUse', 'GotInUse', 'When', 'WhenDay'])
    properties = dict(re.findall(r'(?m)^string Property (KEY_\w+) = "(\w+)"', (SCRIPTS / 'MLWW_Personal.psc').read_text(encoding='utf-8')))
    game = script_sim.start({'MLWW_Personal': source}, {}, MLWW_Util=util, MLWW_Loans=Namespace(Owed=lambda npc: 0), Deal=nothing, Gifts=nothing,
                            MLWW_Native=Namespace(WornStolenFrom=lambda npc: 'a Ring' if hostile else '', ChestGold=lambda npc: 500),
                            CaughtKey=lambda npc: npc, MAX_ITEMS=4, MEMORY_DAYS=30.0, WOKEN_DAYS=0.05, THALMOR_DAYS=3.0, POWER_DAYS=1.5,
                            RESTOCK_DAYS=2.0, LOW_COIN=100, **properties)
    sword = Namespace(GetName=lambda: 'Sword')
    patra = Npc(game, 'Patra', 0x2B002F99)
    patra.IsUnique, patra.IsEquipped = (lambda: unique), (lambda item: True)
    uses = {}
    game.storage.FormListCount = lambda npc, key: 1 if key == properties['KEY_GIFT_FORMS'] else 0
    game.storage.FormListGet = lambda npc, key, i: sword
    game.storage.IntListGet = lambda npc, key, i: uses.get(key, 0)
    game.storage.IntListSet = lambda npc, key, i, value: uses.__setitem__(key, value)
    if kept:
        game.storage.SetStringValue(patra, 'MLWW_KeepsSafe', kept)
    keys = [properties[key] for key in ('KEY_CAUGHT', 'KEY_WOKEN', 'KEY_STRUCK')] if hostile else []
    for key in keys:
        game.storage.SetFloatValue(patra, key, game.day)
    first = game.MLWW_Personal.Line(patra)
    for key in keys:
        game.storage.SetFloatValue(patra, key, -1.0)
    return first, game.MLWW_Personal.Line(patra)


WEARS = 'is wearing the Sword Kai gave them'
first, second = personal_line(hostile=True)
check('no room in the line for the gift she wears: told at the next talk', WEARS not in first and first.count(';') == 3 and WEARS in second, (first, second))
first, second = personal_line(hostile=False)
check('room for it: told once', WEARS in first and WEARS not in second, (first, second))
check('a guard hears what they keep safe, at every talk', all(KEPT in line for line in personal_line(False, unique=False, kept=KEPT)))
check('a named one has it in their file', not any(KEPT in line for line in personal_line(False, kept=KEPT)))
game, _ = world(dict(suyeon, close=1, trades_free=1))
patra = Npc(game, 'Patra', 0x2B002F99)
game.files.StringListCount = lambda file, key: 0
check("trading: what the other one may do is not hers", not game.MLWW_Trade.Free(patra) and not game.MLWW_Trade.TradesFree(patra))
game.storage.SetStringValue(patra, 'MLW_FileId', '002F99-2B00BBBB')
game.files.disk['MantellaLivingWorld/npc/002F99-2B00BBBB.json'] = {'base_full': '2B002F99', 'close': 1, 'trades_free': 1}
check('...but what stands in a file of her own for this talk is', game.MLWW_Trade.Free(patra) and game.MLWW_Trade.TradesFree(patra))
print(f'\n{checklib.fails} failed')
sys.exit(1 if checklib.fails else 0)
