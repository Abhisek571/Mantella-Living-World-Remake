"""Runs MLWW_Services.psc on a made-up game: blessings, tempering, recharging and what people keep safe.
Run: py -3.11 test/check_services.py"""
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'test'), str(ROOT.parent / 'Integration Hub' / 'server' / 'tests')]
import script_sim  # noqa: E402
from papyrus_sim import Person  # noqa: E402

SOURCE = (ROOT / 'Source/Scripts/MLWW_Services.psc').read_text(encoding='utf-8')
WORLD = 'Mantella Living World - World.esp'
GODS = {'Akatosh': 0x0D9883, 'Arkay': 0x071854, 'Dibella': 0x0D9881, 'Kynareth': 0x0D987F, 'Mara': 0x0D9887, 'Talos': 0x100780}
MARKARTH, WHITERUN, SMITHS, WIZARDS, PRIEST = 0x0656EA, 0x0ECC44, 0x05091D, 0x05091E, 0x013276
FAILS = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)


class Thing:
    def __init__(self, name, value=100, health=1.0, full=0.0): self.name, self.value, self.health, self.full = name, value, health, full
    def GetName(self): return self.name
    def GetGoldValue(self): return self.value
    def GetArmorRating(self): return self.rating
    rating = 20


class Npc(Person):
    def __init__(self, *args, factions=(), smithing=15, base=0x1000, job=None, **more):
        super().__init__(*args, **more); self.factions, self.smithing, self.base, self.job = factions, smithing, base, job
    def GetActorBase(self): return NS(GetFormID=lambda: self.base, GetClass=lambda: self.job)
    def IsInFaction(self, faction): return faction in self.factions
    def GetActorValue(self, name): return float(self.smithing)
    def GetParentCell(self): return 'temple'
    disabled = False
    def IsDisabled(self): return self.disabled


class Box:
    def __init__(self, game): self.items, self.game = [], game
    def GetNumItems(self): return len(self.items)
    def GetNthForm(self, i): return self.items[i]
    def Activate(self, who, default=False): self.items[:] = self.game.leaves
    def RemoveAllItems(self, to, owner, quest): self.game.returned += self.items; self.items = []


class Scene:
    def __init__(self, answer='Yes', dibella=200, gold=5000, shrines=(), disabled=()):
        self.blessed, self.leaves, self.returned, self.hud, self.hands, self.charge, self.synced = [], [], [], [], {}, 0.0, []
        forms = {number: number for number in (MARKARTH, WHITERUN, SMITHS, WIZARDS, PRIEST, 0x0A2526, 0x0C13FD, 0x103961, 0x050921)}
        forms |= {number: number for number in GODS.values()}
        forms[0x023B6C] = NS(GetStageDone=lambda stage: dibella >= stage and dibella == 200)
        forms[0x0172B6] = NS(PlaceAtMe=lambda kind, n, persist, off: Box(self))
        near = {GODS[g]: NS(IsDisabled=lambda g=g: g in disabled, GetParentCell=lambda: 'temple', TempleBlessing=NS(Cast=lambda a, b, g=g: self.blessed.append(g)))
                for g in shrines}
        purse = NS(Gold=lambda: 'gold', Move=self.pay)
        slots = {0x200: 2, 0x4: 3, 0x2: 4, 0x8: 5, 0x80: 6}
        held = lambda hand, mask: self.hands.get(slots[mask] if mask else (0 if hand == 1 else 1))
        worn = NS(GetItemHealthPercent=lambda who, hand, mask: held(hand, mask).health, GetItemMaxCharge=lambda who, hand, mask: getattr(held(hand, mask), 'full', 0.0),
                  SetItemHealthPercent=lambda who, hand, mask, value: setattr(held(hand, mask), 'health', value))
        game_script = None
        util = NS(PlayerName=lambda: 'Kai', Today=lambda: 100,
                  Result=lambda source, hud, fact: self.hud.append(hud))
        common = NS(Hud=self.hud.append, NpcFile=lambda npc: f'MantellaLivingWorld/npc/{npc.base:06X}.json', FileIsOthers=lambda npc, path: False,
                    ActionDone=lambda name: None, IsMinor=lambda npc: npc.IsChild())
        lists = {}
        class Store:
            def __init__(self, storage): self.s = storage
            def __getattr__(self, name): return getattr(self.s, name)
            def FormListAdd(self, form, key, value, again=True):
                if again or value not in lists.setdefault(key, []): lists.setdefault(key, []).append(value)
            def FormListCount(self, form, key): return len(lists.get(key, []))
            def FormListGet(self, form, key, at): return lists[key][at]
            def FormListRemoveAt(self, form, key, at): lists[key].pop(at)
            def UnsetFormValue(self, form, key): self.s.data.pop(('o', form, key.lower()), None)
        from papyrus_sim import Storage
        self.store = Store(Storage())
        facts = NS(Sync=lambda npc: self.synced.append(npc.name))
        self.game = script_sim.start({'MLWW_Services': SOURCE}, {'Skyrim.esm': forms, WORLD: {0x80C: 'box'}}, MLWW_Util=util, MLWW_Common=common, MLWW_Facts=facts, MLWW_Purse=purse,
                                     WornObject=worn, StorageUtil=self.store, UI=NS(IsMenuOpen=lambda name: True))
        started = self.game
        started.MLWW_Services.Game.FindClosestReferenceOfTypeFromRef = lambda base, npc, reach: near.get(base)
        player = started.player
        player.gold = gold
        player.GetEquippedWeapon = lambda left: self.hands.get(int(left))
        player.GetWornForm = lambda mask: self.hands.get(slots[mask])
        player.GetActorValue = lambda name: self.charge
        player.RestoreActorValue = lambda name, by: setattr(self, 'charge', self.charge + by)
        self.answer, self.lists = answer, lists

    def pay(self, giver, taker, gold): giver.gold -= gold; taker.gold += gold; return True
    def npc(self, name, **more): return Npc(self.game, name, 0x1000, **more)

    def serve(self, npc, kind, item='', god=''):
        self.game.answers = [self.answer]
        return self.game.MLWW_Services.Serve(npc, kind, item, god)


# ---------- blessings ----------
s = Scene(shrines=['Kynareth'])
check('a temple priest blesses at the shrine', 'in the name of Kynareth' in s.serve(s.npc('Danica', factions=(WHITERUN,)), 'bless') and s.blessed == ['Kynareth'])
check('free: no box, no gold', s.game.boxes == [] and s.game.player.gold == 5000)
check('a priest by class, anywhere', 'blessed' in s.serve(s.npc('Andurs', job=PRIEST), 'bless'))
check('Ahlam only lives there', 'no priest' in s.serve(s.npc('Ahlam', base=0x013BBE, job=PRIEST), 'bless'))
check('a smith is no priest, a child neither', all('no priest' in s.serve(n, 'bless') for n in (s.npc('Alvor', factions=(SMITHS,)), s.npc('Lucia', factions=(WHITERUN,), child=True))))
s = Scene(); check('away from any shrine', 'no shrine here' in s.serve(s.npc('Danica', factions=(WHITERUN,)), 'bless'))
s = Scene(shrines=['Akatosh', 'Mara', 'Talos'], disabled=['Talos'])
priest = s.npc('Rorlund', factions=(0x0C13FD,))
check('several gods: they ask, and name only working shrines', 'shrines here are of Akatosh, Mara)'.replace(')', '') in s.serve(priest, 'bless') and s.blessed == [])
check('the named god', 'Mara' in s.serve(priest, 'bless', god='Lady Mara') and s.blessed == ['Mara'])
check('a god without a shrine here', 'no shrine of Talos' in s.serve(priest, 'bless', god='Talos'))
for stage, opened in ((0, False), (60, False), (205, False), (200, True)):
    s = Scene(shrines=['Dibella'], dibella=stage)
    s.serve(s.npc('Hamal', factions=(MARKARTH,)), 'bless')
    check(f'Markarth at stage {stage}', (s.blessed == ['Dibella']) is opened)

# ---------- smiths ----------
s = Scene(); s.hands = {0: Thing('Steel Sword', 90), 3: Thing('Iron Armor', 125)}
smith = s.npc('Adrianne', factions=(SMITHS,), smithing=50)
line = s.serve(smith, 'temper', item='steel sword')
check('three tiers, price shown is the price paid', 'Exquisite' in line and s.hands[0].health == 1.3 and 'for 68 gold' in s.game.boxes[-1][0] and s.game.player.gold == 4932 and smith.gold == 68, (line, s.game.boxes, s.game.player.gold))
check('already as good as they can', 'already as good' in s.serve(smith, 'temper', item='steel sword') and s.game.player.gold == 4932)
check('worn armour by name', 'Iron Armor' in s.serve(smith, 'temper', item='armor') and s.hands[3].health == 1.3)
check('not worn, not held', 'does not wear or hold' in s.serve(smith, 'temper', item='glass bow'))
s = Scene(answer='No'); s.hands = {0: Thing('Steel Sword', 90)}
check('No: nothing done, nothing paid', 'did not want' in s.serve(s.npc('A', factions=(SMITHS,), smithing=50), 'temper') and s.hands[0].health == 1.0 and s.game.player.gold == 5000)
s = Scene(gold=10); s.hands = {0: Thing('Steel Sword', 90)}
check('too poor: no box', 'has only 10' in s.serve(s.npc('A', factions=(SMITHS,), smithing=50), 'temper') and s.game.boxes == [])
robe = Thing('Fine Clothes'); robe.rating = 0; s = Scene(); s.hands = {3: robe}
check('clothes: refused, nothing paid', 'clothing' in s.serve(s.npc('A', factions=(SMITHS,), smithing=50), 'temper', item='clothes') and s.game.player.gold == 5000)
check('tiers by skill', [s.game.MLWW_Services.TierOf(s.npc('A', smithing=n)) for n in (5, 14, 30, 31, 99, 200)] == [0, 1, 1, 2, 6, 6])
check('not a smith', 'no smith' in s.serve(s.npc('Danica', factions=(WHITERUN,)), 'temper'))

# ---------- recharging ----------
s = Scene(); s.hands = {0: Thing('Sword of Frost', 500, full=1000.0)}; s.charge = 200.0
wizard = s.npc('Farengar', factions=(WIZARDS,))
check('refilled, by what was missing', 'refilled' in s.serve(wizard, 'recharge') and s.charge == 1000.0 and s.game.player.gold == 5000 - 96)
check('full already', 'fully charged' in s.serve(wizard, 'recharge'))
s.hands = {0: Thing('Iron Sword')}; check('no enchantment', 'no enchanted weapon' in s.serve(wizard, 'recharge'))
s.hands = {0: Thing('Iron Sword'), 1: Thing('Dagger of Fire', full=500.0)}; s.charge = 0.0
check('the left hand', 'Dagger of Fire' in s.serve(wizard, 'recharge'))

# ---------- kept safe ----------
s = Scene(); lydia = s.npc('Lydia', base=0xA2C94)
s.leaves = [Thing('Dragonbane'), Thing('Letter')]
line = s.game.MLWW_Services.KeepSafe(lydia)
fact = lambda: s.store.GetStringValue(lydia, 'MLWW_KeepsSafe')
check('they know what they keep, and their file is written', 'Dragonbane, Letter' in line and fact() == 'Lydia keeps safe for Kai: Dragonbane, Letter'
      and s.store.GetIntValue(lydia, 'MLWW_KeepsSafeDay') == 100 and s.synced == ['Lydia'], (fact(), s.synced))
first = s.lists['MLWW_SafeBoxes'][0]
s.leaves = [first.items[0]]; s.game.MLWW_Services.KeepSafe(lydia)
check('the same box, the very same sword', s.lists['MLWW_SafeBoxes'] == [first] and first.items[0].name == 'Dragonbane')
s.game.MLWW_Services.GameLoaded(); check('alive: nothing moves', s.returned == [])
lydia.dead = True; s.game.MLWW_Services.GameLoaded()
check('she died: it comes back', [t.name for t in s.returned] == ['Dragonbane'] and not fact() and s.synced[-1] == 'Lydia' and s.lists['MLWW_SafeBoxes'] == [] and 'Lydia' in s.hud[-1])
s.leaves = []; mjoll = s.npc('Mjoll', base=0x1); check('nothing left there', 'left nothing' in s.game.MLWW_Services.KeepSafe(mjoll))
s.leaves = [Thing('Ring')]; s.game.MLWW_Services.KeepSafe(mjoll); s.store.SetFormValue(s.lists['MLWW_SafeBoxes'][0], 'MLWW_SafeKeeper', None); s.game.MLWW_Services.GameLoaded()
check('her mod is gone: it comes back', s.returned[-1].name == 'Ring' and 'someone who is gone' in s.hud[-1])
s.game.MLWW_Services.KeepSafe(mjoll); mjoll.disabled = True; s.game.MLWW_Services.GameLoaded()
check('taken out of the world by a quest: it comes back', len(s.returned) == 3 and 'Mjoll' in s.hud[-1], s.hud)
check('not a child', 'child' in s.game.MLWW_Services.KeepSafe(s.npc('Lucia', child=True)))

# ---------- who is offered it ----------
s = Scene(); service = s.game.MLWW_Services
for npc in (s.npc('Danica', factions=(WHITERUN,), base=1), s.npc('Alvor', factions=(SMITHS,), base=2), s.npc('Farengar', factions=(WIZARDS,), base=3), s.npc('Belethor', base=4)):
    service.OnNpcAdded(npc)
files = s.game.files.disk
check('offered to priests, smiths and wizards only', [files.get(f'MantellaLivingWorld/npc/{n:06X}.json', {}).get('service', 0) for n in (1, 2, 3, 4)] == [1, 1, 1, 0])
action = json.loads((ROOT / 'SKSE/Plugins/MantellaSoftware/data/actions/mantella_mlww_service.json').read_text(encoding='utf-8'))
check('the action file is gated and lists what the script does', action['lw_gate'] == 'service=1' and all(f'asKind == "{k}"' in SOURCE for k in action['parameters']['kind']['enum']))

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
