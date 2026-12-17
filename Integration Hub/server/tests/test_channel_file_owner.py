"""The channel script (MLW_Channel.psc) on a made-up game: npc/<6 digits>.json is shared by NPCs of different plugins whose
base ids end alike. A module's refresh (MLW_RefreshNpc) for someone in no talk must not take the file from the NPC who may
be in one (it would empty it); someone in the talk takes it as a join does.
Run with a Python 3.11: test_channel_file_owner.py <repo server dir>"""
import re
import sys
from pathlib import Path

SERVER = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import script_sim  # noqa: E402

SOURCE = SERVER.parent / 'Source' / 'Scripts' / 'MLW_Channel.psc'
FILE = 'MantellaLivingWorld/npc/002F99.json'
TALKER = {'base_full': '2A002F99', 'name': 'Suyeon', 'fact_saved': '90|-1|3|Saved once.'}


class Npc(script_sim.papyrus_sim.Person):
    def GetActorBase(self): return self


def refresh(file, in_talk):
    """What the file holds after a refresh for Patra (2B002F99)."""
    source = SOURCE.read_text(encoding='utf-8').replace('\r', '')
    event = re.search(r'(?ms)^Event OnRefreshNpc\(.*?^EndEvent', source)[0]
    game = script_sim.start({'MLW_Channel': script_sim.functions(SOURCE, ['ClaimFile', 'BaseId', 'Hex', 'FileId', 'NewFileId']) + event}, {})
    channel = game.MLW_Channel
    game.files.ClearAll = lambda path: game.files.copy(path).clear()

    def write(npc, base_id):  # the fields themselves are not looked at here
        channel.ClaimFile(npc, channel.DIR + 'npc/' + base_id + '.json')
        game.files.SetStringValue(FILE, 'name', npc.name)
    channel.__dict__.update(DIR='MantellaLivingWorld/', self='channel', WriteNpcChanging=write, InMantellaTalk=lambda npc: in_talk)
    game.files.disk[FILE] = dict(file)
    channel.OnRefreshNpc(Npc(game, 'Patra', 0x2B002F99))
    return dict(game.files.copy(FILE))


FAILS = []
def check(name, got, want):
    print(('PASS ' if got == want else 'FAIL ') + name + ('' if got == want else f'  -> {got}'))
    if got != want:
        FAILS.append(name)


check("in no talk: another NPC's file is left alone", refresh(TALKER, in_talk=False), TALKER)
check("in the talk: takes the file, the other one's values go", refresh(TALKER, in_talk=True), {'base_full': '2B002F99', 'name': 'Patra'})
for name, owner in (('her own file', {'base_full': '2B002F99'}), ('a file of an older version, without an owner', {})):
    check(f'in no talk: {name} is refreshed', refresh({**owner, 'rank': 1}, in_talk=False), {'base_full': '2B002F99', 'rank': 1, 'name': 'Patra'})


class Talk:
    """Two people of one kind (or of two mods, base ids ending alike) join the same talk: the channel's own join, refresh and
    leave code, with what the fields hold left out."""

    def __init__(self):
        source = SOURCE.read_text(encoding='utf-8').replace('\r', '')
        events = '\n'.join(re.search(rf'(?ms)^Event {name}\(.*?^EndEvent', source)[0] for name in ('OnRefreshNpc', 'OnNpcAdded', 'OnNpcRemoved'))
        names = ['ClaimFile', 'BaseId', 'Hex', 'FileId', 'NewFileId', 'WriteMinorFirst']
        self.here, self.full = [], []
        nothing = script_sim.papyrus_sim.Namespace(On=lambda: False, Mark=lambda *a: None, PrepareOn=lambda: True, WriteNpc=lambda *a: None)
        self.game = script_sim.start({'MLW_Channel': script_sim.functions(SOURCE, names) + events}, {}, MLW_Timing=nothing, MLW_ModFacts=nothing)
        self.channel = self.game.MLW_Channel
        self.game.files.ClearAll = lambda path: self.game.files.copy(path).clear()
        self.channel.__dict__.update(
            DIR='MantellaLivingWorld/', self='channel', joining=False, preparingNpc=None, registeredVersion=2, REGISTER_VERSION=2,
            ReadMantellaSide=lambda: None, WriteSpeakers=lambda: None,
            PreparedFresh=lambda npc: npc.prepared, InMantellaTalk=lambda npc: npc in self.here, WriteNpcChanging=self.write, WriteNpc=self.write_all)

    def write(self, npc, file_id):
        path = self.channel.DIR + 'npc/' + file_id + '.json'
        self.channel.ClaimFile(npc, path)
        self.game.files.SetIntValue(path, 'close', npc.close)
        self.game.files.Save(path)

    def write_all(self, npc, file_id):
        self.full.append(npc.name)
        self.write(npc, file_id)

    def npc(self, name, base, ref, close=0):
        npc = Npc(self.game, name, ref)
        npc.close, npc.prepared, npc.GetActorBase = close, False, lambda: script_sim.papyrus_sim.Namespace(GetFormID=lambda: base)
        return npc

    def join(self, npc):
        self.here.append(npc)
        self.channel.OnNpcAdded(npc)

    def leave(self, npc):
        self.here.remove(npc)
        self.channel.OnNpcRemoved(npc)

    def close(self, npc):
        return self.game.files.disk['MantellaLivingWorld/npc/' + self.channel.FileId(npc) + '.json']['close']


talk = Talk()
first, second = talk.npc('Whiterun Guard', 0x01A2B3, 0xAAAAA, close=1), talk.npc('Whiterun Guard', 0x01A2B3, 0xBBBBB)
talk.join(first)
talk.join(second)
check('two guards of one kind: each has their own standing', (talk.close(first), talk.close(second)), (1, 0))
check('...the second in a file of their own', (talk.channel.FileId(first), talk.channel.FileId(second)), ('01A2B3', '01A2B3-000BBBBB'))
second.close = 2
talk.channel.OnRefreshNpc(second)
check('...also after a refresh', (talk.close(first), talk.close(second)), (1, 2))
talk.leave(first)
check('...and after the first one left', (talk.channel.FileId(second), talk.close(second)), ('01A2B3-000BBBBB', 2))
talk.channel.OnRefreshNpc(first)
check('someone who left never writes over one still talking', talk.close(second), 2)
talk.leave(second)
second.prepared = True
talk.join(second)
check('alone in the next talk: the usual file, written in full although prepared (the other one had it last)',
      (talk.channel.FileId(second), talk.full[-1:], len(talk.full)), ('01A2B3', ['Whiterun Guard'], 3))

talk = Talk()
suyeon, patra = talk.npc('Suyeon', 0x2A002F99, 0x2A00AAAA, close=1), talk.npc('Patra', 0x2B002F99, 0x2B00BBBB)
talk.join(suyeon)
talk.join(patra)
check("two mods' NPCs whose base ids end alike, in one talk: each has their own", (talk.close(suyeon), talk.close(patra)), (1, 0))

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
