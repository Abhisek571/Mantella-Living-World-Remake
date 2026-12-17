"""A made-up save for the page: people, memories, facts, debts, news, companions and love, written as the game and the
Hub write them. Used by the test_web_*.py tests and by Remake Edition/tools/dev_page.py.

make(folder) points the Hub and the Knowledge part at files in that folder only, so nothing of the player's is read or
written, and returns the folder of the saves. Both packages must be importable."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PROGRAM = Path('mod', 'SKSE', 'Plugins', 'MantellaSoftware')  # Mantella's own folder, as deep as in the game: it looks for key files in mod too
WORLD, OLDER = 'Dova7', 'Prisoner2'
TODAY = 42  # the game's count; Mantella's day is one more
PARTS = ('Followers', 'Relationships', 'World', 'Missives', 'Survival', 'Touch', 'Quests', 'Arousal', 'OStim Expansion')
PEOPLE = [  # name, voice, race, sex, base id, reference id, bio
    ('Lydia', 'FemaleEvenToned', 'Nord', 'Female', '0A2C8E', '0A2C94', 'Lydia is a housecarl sworn to the Thane of Whiterun. She is loyal, dry and tired of carrying things.'),
    ('Faendal', 'MaleEvenToned', 'Wood Elf', 'Male', '01347C', '01347D', 'Faendal is a Bosmer archer who works at the Riverwood mill.'),
    ('Camilla Valerius', 'FemaleCondescending', 'Imperial', 'Female', '01347A', '01347B', 'Camilla helps her brother Lucan run the Riverwood Trader.'),
    ('Belethor', 'MaleSlyCynical', 'Breton', 'Male', '013BA1', '01A67E', 'Belethor runs a general goods store in Whiterun and would sell his own sister.'),
    ('Ysolda', 'FemaleNord', 'Nord', 'Female', '013BAB', '01A69A', 'Ysolda dreams of trading with the Khajiit caravans.'),
    ('Hulda', 'FemaleSultry', 'Nord', 'Female', '013BA3', '01A670', 'Hulda runs the Bannered Mare in Whiterun.'),
    ('Alvor', 'MaleNord', 'Nord', 'Male', '013475', '013476', 'Alvor is the blacksmith of Riverwood.'),
    ('Lucan Valerius', 'MaleCondescending', 'Imperial', 'Male', '013479', '013480', 'Lucan owns the Riverwood Trader.'),
    ('Adrianne Avenicci', 'FemaleEvenToned', 'Imperial', 'Female', '013BB9', '01A67D', "Adrianne is the smith of Warmaiden's in Whiterun."),
    ('Nazeem', 'MaleCondescending', 'Redguard', 'Male', '013BBF', '01A6A2', 'Nazeem owns Chillfurrow Farm and lets everyone know it.'),
    ('Sigrid', 'FemaleCommoner', 'Nord', 'Female', '013477', '013478', "Sigrid is Alvor's wife."),
    ('Farengar Secret-Fire', 'MaleCondescending', 'Nord', 'Male', '013BBB', '01A67F', "Farengar is the court wizard of Dragonsreach."),
]


def _json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')


def _npc(channel: Path, name: str, home: str, hold: str, ints=None, strings=None, facts=None) -> None:
    row = next(p for p in PEOPLE if p[0] == name)
    told = {key: f'{TODAY}|-1|{priority}|{text}' for key, (priority, text) in (facts or {}).items()}
    _json(channel / 'npc' / f'{row[4]}.json', {
        'int': {'minor': 0, 'maras_on': 1, **(ints or {})},
        'string': {'name': name, 'race': row[2], 'sex': row[3].lower(), 'ref_id': '00' + row[5], 'home': home, 'home_town': 'Whiterun' if home == 'Breezehome' else home, 'hold': hold,
                   'location': 'The Bannered Mare', 'player': 'Dova', **(strings or {}), **told}})


def _game_files(channel: Path) -> None:
    plan = 'Draw them out and shoot from the rocks'
    _npc(channel, 'Lydia', 'Breezehome', 'Whiterun', {'follower': 1, 'nff': 1, 'close': 1, 'rank': 3},
         {'battle_plan': f'{TODAY + 0.5}|0|{plan} (Lydia: stays close to the player)', 'work': 'housecarl'},
         {'fact_mlwf_orders': (5, 'You were told to stay close and not to take anything.'), 'fact_mlwf_together': (5, 'You have travelled with Dova for 12 days.'),
          'fact_safekeeping': (5, 'Lydia keeps safe for Dova: a silver ring, 3 healing potions')})
    _npc(channel, 'Faendal', 'Riverwood', 'Whiterun', {'follower': 1, 'nff': 1, 'close': 1, 'rank': 2},
         {'battle_plan': f'{TODAY + 0.5}|0|{plan} (Faendal: shoots from afar)', 'work': 'hunter'},
         {'fact_surv_self_tired': (6, 'You have not slept for two nights.'), 'fact_mlwf_together': (5, 'You have travelled with Dova for 4 days.')})
    _npc(channel, 'Camilla Valerius', 'Riverwood', 'Whiterun', {'close': 1, 'maras': 2, 'rank': 3}, {'maras_status': 'engaged', 'work': 'merchant'},
         {'fact_maras_wedding_plan': (7, 'The wedding of Dova and Camilla Valerius is in 4 days, in Riften'),
          'fact_maras_outing': (6, 'You agreed to walk by the river with Dova tonight')})
    _npc(channel, 'Belethor', 'Whiterun', 'Whiterun', {'merchant': 1, 'rank': 0}, {'work': 'merchant'},
         {'fact_loan': (6, 'Dova has a debt to them for a horse, 250 gold unpaid, to be repaid within 3 days'),
          'fact_debts': (6, 'Dova owes Belethor 1,250 gold for a house key (200 is paid), due in 6 days')})
    _npc(channel, 'Ysolda', 'Whiterun', 'Whiterun', {'rank': 1}, {'work': 'merchant'}, {'fact_debts': (6, 'Ysolda owes Dova 100 gold, 2 days late')})
    _npc(channel, 'Hulda', 'Whiterun', 'Whiterun', {'rank': 1}, {'work': 'innkeeper'}, {'fact_surv_player_wet': (4, 'Dova is soaked from the rain.')})
    _npc(channel, 'Alvor', 'Riverwood', 'Whiterun', {'rank': 1}, {'work': 'blacksmith', 'job': 'Alvor wants 10 iron ore and pays 150 gold'})
    _npc(channel, 'Adrianne Avenicci', 'Whiterun', 'Whiterun', {}, {'work': 'blacksmith'},
         {'fact_contracts': (6, 'Agreed: Dova does a job for Adrianne Avenicci for 60 gold: bring 5 iron ore; due in 2 days')})
    _npc(channel, 'Nazeem', 'Whiterun', 'Whiterun', {'rank': -1}, {'work': 'farmer'})
    _npc(channel, 'Lucan Valerius', 'Riverwood', 'Whiterun', {'rank': -1}, {'work': 'merchant'})
    _json(channel / 'conversation.json', {'int': {'day': TODAY, 'talk_open': 0, 'talk_seq': 9}, 'string': {'player': 'Dova', 'talk_id': '9'},
                                          'stringList': {'speakers': ['0A2C8E']}})
    _json(channel / 'here.json', {'int': {'hour': 19, 'inn': 1, 'outdoors': 0}, 'string': {'weather': 'rain'}})
    _json(channel / 'world.json', {'player': 'Dova', 'day': TODAY + 0.79, 'loading': 0, 'hold': 'Whiterun', 'location': 'Whiterun', 'thane': ['Whiterun'],
                                   'guilds': {'companions': 1}, 'fame': {'Whiterun': 8, 'Rift': 2, 'Falkreath': 1}, 'bounty': {'Whiterun': 80, 'Reach': 0},
                                   'events': [{'id': 'mq104', 'text': 'Dova killed a dragon at the Western Watchtower', 'day': 12}]})


def _memories(memory, keeps, conversations: str) -> None:
    store = memory.MemoryStore(conversations, WORLD)

    def entry(day, text, flags=(), source='talk', **more):
        return {'day': day, 'hour': 12 + day % 9, 'text': text, 'witnesses': ['Dova'], 'flags': list(flags), 'source': source, 'talk': str(day), **more}

    def save(name, entries, facts=(), wishes=()):
        ref = next(p[5] for p in PEOPLE if p[0] == name)
        found = dict(memory.empty(), recent=entries, talks=len(entries), facts=[
            {'text': text, 'by': by, 'day': day, 'due_day': due, 'status': status} for text, by, day, due, status in facts])
        keeps.add(found, [{'kind': 'wish', 'text': text, 'place': place} for text, place in wishes], 40)
        store.save(name, ref, found)
    road = ['We shared bread on the road to Ivarstead.', 'Dova asked me about the war, and I said what my father said.', 'We waited out the rain under a pine.',
            'Dova bought me new gauntlets in Whiterun.', 'A wolf pack followed us and we stood back to back.', 'We argued about the shortest way to Riften.']
    save('Lydia', [entry(10 + n, road[n % len(road)]) for n in range(27)] + [
        entry(38, 'A frost troll nearly killed me on the steps to High Hrothgar, and Dova pulled me back from the edge.', ['rescue', 'moment'], importance=9),
        entry(41, 'We drank in the Bannered Mare and Dova told me about Helgen.')],
        [('wake Dova before dawn', 'Lydia', 40, 41, 'kept'), ('sharpen the steel sword', 'Lydia', 41, 44, 'open')], [('to see the sea at Solitude', 'Solitude')])
    save('Faendal', [entry(30, 'Dova told me about Camilla, and it hurt.'), entry(42, 'We hunted elk above Riverwood.', ['bond'])], wishes=[('to hunt in the Rift', 'The Rift')])
    save('Camilla Valerius', [entry(25, 'Dova brought back the golden claw, and Lucan laughed for the first time in weeks.', ['moment'], importance=8),
                              entry(39, 'Dova asked me to marry them, and I said yes.', ['moment'], importance=10)], [('walk by the river', 'Dova', 42, 43, 'open')])
    save('Belethor', [entry(36, 'Dova bought a horse from me and still owes me 250 gold.')])
    save('Ysolda', [entry(20, 'Dova asked me about the caravans.')], [('bring a mammoth tusk', 'Dova', 20, 41, 'open')])
    save('Hulda', [entry(41, 'Dova paid for two beds and asked about work.')])


def _news(worldlog, memory, conversations: str) -> None:
    store, person = memory.MemoryStore(conversations, WORLD), worldlog.person
    lydia, hulda, belethor = (person(p[0], p[4], p[5]) for p in (PEOPLE[0], PEOPLE[5], PEOPLE[3]))
    tower = {'location': 'Valtheim Towers', 'town': '', 'hold': 'Whiterun'}
    worldlog.log_event(store, 'fight', 'Dova and Lydia cleared the bandits out of Valtheim Towers', 'The bandits at Valtheim Towers are dead', TODAY - 1.2,
                       tower, [worldlog.player_person('Dova'), lydia], [lydia], size='big', known=[hulda, belethor], how_known='rumour')
    worldlog.log_event(store, 'crime', 'Dova robbed Nazeem at the market', 'Someone robbed Nazeem', TODAY - 2.5,
                       {'location': 'Whiterun', 'town': 'Whiterun', 'hold': 'Whiterun'}, [worldlog.player_person('Dova')], [])
    worldlog.log_event(store, 'engagement', 'Dova and Camilla Valerius are engaged', 'Camilla Valerius is engaged', TODAY - 4,
                       {'location': 'Riverwood', 'town': 'Riverwood', 'hold': 'Whiterun'}, [worldlog.player_person('Dova')], [hulda], size='big')


def _program(folder: Path) -> None:
    """The parts as Mantella's own folder has them: their action and rule files, found by name."""
    for part in PARTS:
        source = REPO / part / 'SKSE' / 'Plugins' / 'MantellaSoftware' / 'data'
        for kind in ('actions', 'prompt_rules'):
            if (source / kind).is_dir():
                shutil.copytree(source / kind, folder / 'data' / kind, dirs_exist_ok=True)
    (folder / 'extensions' / 'lw_knowledge').mkdir(parents=True, exist_ok=True)
    for part, version in (('All in One', '2.0.0'), ('Integration Hub', '2.0.0')):
        _json(folder / 'data' / 'living_world' / 'versions' / f"{part.replace(' ', '_').lower()}.json", {'module': part, 'version': version, 'nexus_id': 1})


def make(folder) -> str:
    """Writes the made-up save under folder, sets the Hub's paths to it and makes it the working folder's program data."""
    from living_world import awareness, characters, embed, lw_state, memory, keeps, npc_page_ui, settings, ui_overrides, worldlog
    from lw_knowledge import hookup, world_knowledge
    folder = Path(folder)
    user, channel, program = folder / 'user' / 'data' / 'Skyrim', folder / 'channel', folder / PROGRAM
    for path in (user / 'conversations' / WORLD, user / 'conversations' / OLDER, channel / 'npc', program):
        path.mkdir(parents=True, exist_ok=True)
    _program(program)
    os.chdir(program)
    embed.use(None)
    lw_state.DATA_DIR, characters.PATH, awareness.PATH = str(channel), str(user / 'living_world_characters.json'), str(user / 'living_world_awareness.json')
    settings.PATH = str(folder / 'settings.json')
    table = user / 'people.csv'
    table.write_text('name,voice_model,bio,race,gender,base_id,ref_id\n' + ''.join(f'{n},{v},"{b}",{r},{s},{base},{ref}\n' for n, v, r, s, base, ref, b in PEOPLE),
                     encoding='utf-8')
    npc_page_ui.CSV, npc_page_ui.OVERRIDES, npc_page_ui.PRESETS = str(table), str(user / 'character_overrides'), str(user / 'presets.json')
    ui_overrides.DEFAULT_BACKUPS = str(folder / 'removed')
    (user / 'character_overrides').mkdir(exist_ok=True)
    hookup.CHANNEL_DIR = str(channel)
    world_knowledge.PACKS_DIR, world_knowledge.STATE_FILE = str(program / 'data/living_world/knowledge_packs'), str(program / 'data/living_world/packs.json')
    _game_files(channel)
    conversations = str(user / 'conversations')
    _memories(memory, keeps, conversations)
    _news(worldlog, memory, conversations)
    other = memory.MemoryStore(conversations, OLDER)
    other.save('Ralof', '02BFA0', dict(memory.empty(), recent=[{'day': 1, 'hour': 9, 'text': 'We ran from the dragon at Helgen.', 'witnesses': ['Prisoner']}]))
    os.utime(os.path.join(conversations, OLDER), (1_600_000_000, 1_600_000_000))
    for path in Path(conversations, OLDER).rglob('*'):
        os.utime(path, (1_600_000_000, 1_600_000_000))
    return conversations


def tree(folder) -> dict:
    """{path: (size, time)} of every file, to see whether a call changed anything."""
    return {str(p.relative_to(folder)): (p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(Path(folder).rglob('*')) if p.is_file()}


def need_web() -> None:
    """Goes on only with the web server packages Mantella Remake ships. Without them here, the test runs itself again with
    build/page-venv (see Remake Edition/tools/dev_page.py), or says that it was left out."""
    try:
        import fastapi.testclient  # noqa: F401 - only whether it is there
    except (ImportError, RuntimeError):  # RuntimeError: fastapi is there, httpx is not
        python = REPO / 'build' / 'page-venv' / 'Scripts' / 'python.exe'
        if python.is_file() and Path(sys.executable).resolve() != python.resolve():
            sys.exit(subprocess.run([str(python), *sys.argv], check=False).returncode)
        print('SKIPPED: this test needs fastapi and httpx')
        sys.exit(0)


def packages() -> None:
    """Makes both packages importable from this repository."""
    for path in (REPO / 'Integration Hub' / 'server', REPO / 'Knowledge' / 'server'):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
