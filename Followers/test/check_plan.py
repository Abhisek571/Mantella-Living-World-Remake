"""Runs MLWF_Plan.psc on a made-up game: each follower's part in a fight plan, and their own orders back afterwards.
Run: py -3.11 test/check_plan.py"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'Integration Hub' / 'server' / 'tests'))
import script_sim  # noqa: E402

SOURCE = (ROOT / 'Source/Scripts/MLWF_Plan.psc').read_text(encoding='utf-8') \
    .replace('Actor Property PlayerRef Auto\n', '').replace('MLWF_Main Property Main Auto\n', '').replace('Actor[] planned', 'Actor[] planned = None')
fails = 0


def check(name, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f': {detail}'))
    fails += not ok


class Follower(script_sim.papyrus_sim.Person):
    def __init__(self, *args, **more):
        super().__init__(*args, **more); self.ranks, self.style, self.assist, self.slot, self.member = {'role': 0}, 'own', 1.0, NS(origCS=None), True
    aggression = 1.0
    def GetActorValue(self, name): return self.aggression if name == 'Aggression' else self.assist
    def SetActorValue(self, name, value): setattr(self, 'aggression' if name == 'Aggression' else 'assist', float(value))
    def GetFactionRank(self, faction): return self.ranks.get(faction, -2)


class Nff:
    varScript = NS(nwsFF_NCRangeFac='range', nwsFF_RoleFac='role', nwsFF_CSFac='style')
    def SearchAlias(self, who, kind): return who.slot if who.member else None
    def SetFollowerRole(self, who, role): who.ranks['role'] = role
    def SetCombatST(self, slot, who, option, rank):  # as NFF 2.8 does it, its slip included: a second style hides the first
        if option == 1:
            slot.origCS = who.style; who.ranks['style'] = rank; who.style = f'style {rank}'
        else:
            who.ranks.pop('style', None); who.style = slot.origCS or who.style


class Main:
    ORDER_PASSIVE, ORDER_DISTANCE, ORDER_STYLE, ORDER_ROLE, SCAN_RADIUS = 4, 9, 10, 11, 4096.0
    def __init__(self, scene): self.s, self.nff = scene, Nff()
    def Controller(self): return self.nff
    def ResolveSources(self, speaker, talk, handle): return script_sim.Array(self.s.who + [None])
    def InParty(self, nff, who): return who.member
    def PartyMembers(self, nff): return []
    def IsEnemy(self, other, members): return True
    def Tell(self, hud, event): self.s.told.append(event)
    def FactsFor(self, nff, who): pass
    def Behave(self, nff, who, passive, aggression=1, assistance=2): who.aggression, who.assist = (0.0, 0.0) if passive else (aggression, assistance)
    def FollowDistance(self, nff, who, word): who.ranks['range'] = {'near': 1, 'normal': 0, 'far': 2}[word]
    def Order(self, code, who, option=''):
        if code == self.ORDER_PASSIVE: self.Behave(self.nff, who, True)
        elif code == self.ORDER_DISTANCE: self.FollowDistance(self.nff, who, option)
        elif code == self.ORDER_ROLE and 'weak' not in who.name: self.nff.SetFollowerRole(who, {'healer': 1, 'tank': 2}[option])
        elif code == self.ORDER_STYLE: self.nff.SetCombatST(who.slot, who, 1, {'melee': 0, 'ranged': 3, 'magic': 6}[option])


class Scene:
    def __init__(self):
        self.who, self.told, self.arguments, self.enemies, self.fighting = [], [], {}, 0, False
        self.main = Main(self)
        player = NS(IsInCombat=lambda: self.fighting, GetDisplayName=lambda: 'Kai')
        self.game = script_sim.start({'MLWF_Plan': SOURCE}, {}, Main=self.main, PlayerRef=player, SKSE_HTTP=NS(getString=lambda handle, key, default='': self.arguments.get(key, default)),
                                     MLWF_Common=NS(FileIsOthers=lambda who, path: False, NpcFile=lambda who: f'npc/{who.name}.json'),
                                     PO3_SKSEFunctions=NS(FindAllReferencesOfFormType=lambda *a: script_sim.Array(['bandit'] * self.enemies)))
        self.plan = self.game.MLWF_Plan
        self.game.day = 100.5

    def follower(self, name): return Follower(self.game, name, 0x100 + len(name))
    def agree(self, part, *who, text='Draw them to the bridge'):
        self.who, self.arguments = list(who), {'role': part, 'plan': text}
        self.plan.OnPlan(who[0], None, 1)

    def fight(self, enemies):
        self.fighting, self.enemies = True, enemies; self.plan.OnUpdate()
        self.fighting = False; self.plan.OnUpdate()

    def file(self, who): return self.game.files.disk.get(f'npc/{who.name}.json', {})


s = Scene(); lydia, marcurio = s.follower('Lydia'), s.follower('Marcurio')
s.agree('tank', lydia); s.agree('ranged', marcurio)
check('two followers, two parts', lydia.ranks['role'] == 2 and marcurio.ranks['style'] == 3)
check('they know the plan until tomorrow', s.file(lydia)['fact_mlwf_plan'].startswith('100|101|3|The plan for the next fight') and 'Lydia: draws the enemies' in s.file(lydia)['fact_mlwf_plan'], s.file(lydia))
s.fight(2); check('a small fight does not end it', lydia.ranks['role'] == 2)
s.game.day = 100.6; s.fight(4)
check('after the big one everyone is as before', lydia.ranks['role'] == 0 and 'style' not in marcurio.ranks and marcurio.style == 'own')
check('the file keeps the plan with its end, for the account', s.file(lydia)['battle_plan'] == '100.500000|100.600000|Draw them to the bridge (Lydia: draws the enemies)' and not s.file(lydia).get('fact_mlwf_plan'), s.file(lydia))

s = Scene(); archer = s.follower('Aela'); s.main.nff.SetCombatST(archer.slot, archer, 1, 4)
s.agree('melee', archer); s.agree('magic', archer); s.fight(3)
check('a style given before, also after a changed mind', archer.ranks['style'] == 4 and archer.style == 'style 4' and archer.slot.origCS == 'own', (archer.ranks, archer.style, archer.slot.origCS))
s = Scene(); lydia = s.follower('Lydia'); s.agree('stay_out', lydia); check('stays out', lydia.assist == 0.0)
s.game.day += 0.4; s.plan.OnUpdate(); check('10 hours: still', lydia.assist == 0.0)
s.game.day += 0.2; s.plan.OnUpdate(); check('no fight in 12 hours: over, as they were before', (lydia.aggression, lydia.assist) == (1, 1), lydia.assist)
s = Scene(); jenassa = s.follower('Jenassa'); jenassa.aggression = 2.0; s.agree('stay_out', jenassa); jenassa.member = False; s.fight(5)
check('sent away during the plan: not left passive', (jenassa.aggression, jenassa.assist) == (2.0, 1.0))
s = Scene(); lydia = s.follower('Lydia'); s.agree('stay_close', lydia); lydia.ranks['range'] = 2; s.fight(5)
check('an order the player gave since stays', lydia.ranks['range'] == 2)
s = Scene(); gone = s.follower('Gone'); s.agree('tank', gone); gone.member = False; s.fight(5)
check('someone who left is let be', gone.ranks['role'] == 2 and not gone.name in str(s.game.storage.data.get(('s', gone, 'mlwf_planpart'))))
s = Scene(); weak = s.follower('weak'); weak.ranks['role'] = 1; s.agree('tank', weak); s.fight(5)
check('a part they could not take changes nothing', weak.ranks['role'] == 1)
s = Scene(); lydia = s.follower('Lydia'); s.fighting = True; s.agree('tank', lydia)
check('too late in a fight', lydia.ranks['role'] == 0 and 'already begun' in s.told[-1])
s = Scene(); lydia = s.follower('Lydia'); s.agree('dance', lydia); check('no such part', 'not told which part' in s.told[-1] and not s.file(lydia))
action = json.loads((ROOT / 'SKSE/Plugins/MantellaSoftware/data/actions/mantella_mlw_plan.json').read_text(encoding='utf-8'))
check('the action lists what the script knows', all(f'"{part}"' in SOURCE for part in action['parameters']['role']['enum']) and action['lw_gate'] == 'nff=1')
print('RESULT: ' + ('ALL PASS' if not fails else f'{fails} FAILED'))
sys.exit(1 if fails else 0)
