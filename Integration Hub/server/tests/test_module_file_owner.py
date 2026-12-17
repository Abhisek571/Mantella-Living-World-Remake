"""Every module writes what it knows about an NPC into npc/<6 digits>.json, which NPCs of different plugins share when their
base ids end alike. The modules' own writers run here on a made-up game: none writes into a file that the Integration Hub gave
to somebody else, and one with a file of their own for this talk (MLW_FileId: two guards of one kind) gets it there.
World's own: World/test/check_shared_files.py. Run with a Python 3.11: test_module_file_owner.py <repo server dir>"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import script_sim  # noqa: E402

SHARED = 'MantellaLivingWorld/npc/002F99.json'
OWN = 'MantellaLivingWorld/npc/002F99-2B00BBBB.json'
SUYEON = {'base_full': '2A002F99', 'name': 'Suyeon'}
Namespace = script_sim.papyrus_sim.Namespace
nothing = lambda *args: None


class Npc(script_sim.papyrus_sim.Person):
    """Patra, of another plugin than Suyeon."""
    def GetActorBase(self): return Namespace(GetFormID=lambda: 0x2B002F99, IsUnique=lambda: True, GetSex=lambda: 1)
    def GetRelationshipRank(self, other): return 2


def source(module, script, names, event=''):
    path = ROOT / module / 'Source' / 'Scripts' / f'{script}.psc'
    text = path.read_text(encoding='utf-8').replace('\r', '')
    return (script_sim.functions(path, names) + (re.search(rf'(?ms)^Event {event}\(.*?^EndEvent', text)[0] if event else '')).replace(') Global\n', ') global\n')


def missives():
    game = script_sim.start({'MLWM_Jobs': source('Missives', 'MLWM_Jobs', [], 'OnNpcAdded')}, {})
    game.MLWM_Jobs.__dict__.update(DIR='MantellaLivingWorld/npc/', MissivesLoaded=lambda: True, JobsOf=lambda npc: 'Iron ore.',
                                   MarkableJob=lambda npc: None)
    return game, game.MLWM_Jobs.OnNpcAdded


def quests():
    native = Namespace(RefreshLines=lambda npc: 2, FactCount=lambda npc: 1)
    event = Namespace(Create=lambda name: 0)
    game = script_sim.start({'MLWQ_Main': source('Quests', 'MLWQ_Main', ['Refresh'])}, {}, MLWQ_Native=native, ModEvent=event)
    game.MLWQ_Main.__dict__.update(MLWQ_On=script_sim.Global(1), DeclinedList=lambda npc: '', LINES_CHANGED='')
    return game, game.MLWQ_Main.Refresh


def survival():
    job = Namespace(WriteFacts=lambda npc, path, *rest: game.files.SetStringValue(path, 'fact_surv_hungry', 'x') or game.files.Save(path))
    sources = {'MLWS_Facts': source('Survival', 'MLWS_Facts', ['Write']).replace('\n', '\nint vampireKeyword = 0\n', 1), 'MLWS_Util': 'Scriptname MLWS_Util\n'}
    game = script_sim.start(sources, {})
    game.player.HasKeyword = lambda keyword: False
    game.MLWS_Util.IsParty = lambda npc: False
    game.MLWS_Facts.__dict__.update(ClearStaged=nothing, SurvivalOn=lambda: True, Commit=nothing)
    for name in re.findall(r'(\w+)\.WriteFacts\(', sources['MLWS_Facts']):
        setattr(game.MLWS_Facts, name, job)
    return game, game.MLWS_Facts.Write


def affection():
    put = lambda npc, path: game.files.SetIntValue(path, 'affection', 1)
    sources = {'MAE_Affection': source('OStim Expansion', 'MAE_Affection', [], 'OnNpcAdded')}
    game = script_sim.start(sources, {}, MAE_Together=Namespace(WriteFact=nothing), RegisterForModEvent=nothing)
    game.MAE_Affection.__dict__.update(SweepScenes=nothing, LockFile=nothing, WriteFact=put, SetScene=nothing,
                                       Positions=Namespace(WriteFavourites=nothing), SceneThread=lambda npc: -1, Log=nothing, KindsFor=lambda npc: '')
    return game, game.MAE_Affection.OnNpcAdded


def relationships(script, names, **members):
    game = script_sim.start({script: source('Relationships', script, names)}, {})
    part = getattr(game, script)
    part.__dict__.update(members)
    return game, getattr(part, names[0])


WRITERS = {
    'Missives, the board jobs': missives, 'Quests, the dialogue lines': quests, 'Survival, the facts': survival, 'OStim Expansion, affection': affection,
    'Relationships, standing': lambda: relationships('MRB_Standing', ['WriteStanding'], CanMove=lambda npc, way: True, DeedsFact=lambda npc: '', FACT_STANDING='fact_s'),
    'Relationships, adopted children': lambda: relationships('MRB_Family', ['WriteAdoptedFact'], AdoptedFact=lambda npc: 'x', FACT_ADOPTED='fact_a'),
    'Relationships, outings': lambda: relationships('MRB_Dates', ['WriteFact'], FACT='fact_o'),
}


def run(make, file_id=''):
    """The files after this writer wrote about Patra, while Suyeon has the shared one."""
    game, write = make()
    game.files.disk[SHARED] = dict(SUYEON)
    patra = Npc(game, 'Patra', 0x2B00BBBB)
    if file_id:
        game.storage.SetStringValue(patra, 'MLW_FileId', file_id)
    write(patra, 'x') if write.__name__ == 'WriteFact' else write(patra)
    return game.files.disk


fails = 0
for name, make in WRITERS.items():
    apart = run(make)
    own = run(make, '002F99-2B00BBBB')
    for what, good, seen in (("somebody else's file is left alone", apart == {SHARED: SUYEON}, apart),
                             ('with a file of their own it goes there', own.get(SHARED) == SUYEON and bool(own.get(OWN)), own)):
        print(('PASS ' if good else 'FAIL ') + f'{name}: {what}' + ('' if good else f'  -> {seen}'))
        fails += not good
print(f'\n{fails} failed')
sys.exit(1 if fails else 0)
