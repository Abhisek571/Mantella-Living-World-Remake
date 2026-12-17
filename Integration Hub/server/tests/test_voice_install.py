"""Offline tests for installing follower voices (voice_install.py) and their page (voice_page_ui.py).
Run with a Python 3.11: test_voice_install.py <repo server dir>"""
import json, os, sys, tempfile, types
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from living_world import lw_state, voice_clips as C, voice_install as I, voice_page_ui as P, voice_scan as S

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)[:500]) if not cond else ''))
    if not cond:
        FAILS.append(name)


class Comp:
    def __init__(self, kind, *a, **k): self.kind, self.args, self.kw, self.fns, self.wired = kind, a, k, [], []
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def __getattr__(self, event):
        def bind(fn=None, **k): self.fns.append(fn); self.wired.append(k)
        return bind
class Gr:
    def __init__(self): self.made = []
    def update(self, **k): return k
    def __getattr__(self, kind):
        def make(*a, **k):
            self.made.append(Comp(kind, *a, **k)); return self.made[-1]
        return make
    def click(self, text): return next(c for c in self.made if c.kind == 'Button' and c.args[0] == text).fns[0]


with tempfile.TemporaryDirectory() as tmp:
    d = lambda *p: os.path.join(tmp, *p)
    read = lambda p: Path(p).read_bytes()
    Path(d('a.wav')).write_bytes(b'clip one'); Path(d('b.wav')).write_bytes(b'clip two')
    xtts = d('XTTS'); os.makedirs(d('XTTS', 'speakers'))
    root = d('user', 'voice_clips')

    check('XTTS here', I.speakers_folder('http://127.0.0.1:8020', xtts, 'en') == d('XTTS', 'speakers', 'en'))
    check('localhost without http', I.speakers_folder('localhost:8020', xtts, 'de') == d('XTTS', 'speakers', 'de'))
    check('XTTS on another PC', I.speakers_folder('http://192.168.1.50:8020', xtts, 'en') is None)
    check('no XTTS folder set', I.speakers_folder('http://127.0.0.1:8020', '', 'en') is None)
    check('no settings at all', I.speakers_folder('', '', '') is None)

    speakers = d('XTTS', 'speakers', 'en')
    done = I.install('Own Voice', d('a.wav'), 'Own', False, root, speakers)
    target = d('XTTS', 'speakers', 'en', 'ownvoice', 'ownvoice.wav')
    check('installed in both places', done.ok and read(target) == read(d('user', 'voice_clips', 'ownvoice', 'ownvoice.wav')) == b'clip one', done)
    row = I.permissions(root)['ownvoice']
    check('our own clip is not counted as XTTS\'s', I.not_ours(speakers, 'ownvoice', row, root) == [])
    check('remembered, silent in scenes by default', row['allowed'] is True and row['scenes'] is False and row['mod'] == 'Own', row)
    done = I.install('OwnVoice', d('b.wav'), 'Own', True, root, speakers)
    check('our own clip can be renewed without asking', done.ok and read(target) == b'clip two', done)

    Path(target).write_bytes(b'made by hand since')
    check('a speaker changed by hand counts as XTTS\'s own', I.not_ours(speakers, 'ownvoice', I.permissions(root)['ownvoice'], root) == [target])
    check('without XTTS on this PC nothing is', I.not_ours(None, 'ownvoice', I.permissions(root)['ownvoice'], root) == [])
    check('a speaker changed by hand is not replaced', not I.install('OwnVoice', d('a.wav'), 'Own', False, root, speakers).ok and read(target) == b'made by hand since')
    check('nor removed', I.remove('OwnVoice', root).ok and read(target) == b'made by hand since' and I.permissions(root) == {})
    check('the kept clip is gone', not os.path.exists(d('user', 'voice_clips', 'ownvoice')))
    check('replaced when the player says so', I.install('OwnVoice', d('a.wav'), 'Own', False, root, speakers, replace=True).ok and read(target) == b'clip one')
    check('removed again: the player\'s own speaker is back', I.remove('OwnVoice', root).ok and read(target) == b'made by hand since' and os.listdir(os.path.dirname(target)) == ['ownvoice.wav'])
    os.remove(target); Path(os.path.dirname(target), 'take2.wav').write_bytes(b'second take'); Path(os.path.dirname(target) + '.wav').write_bytes(b'flat')
    check('other recordings under that name are asked about too', not I.install('OwnVoice', d('a.wav'), 'Own', False, root, speakers).ok)
    check('set aside when replaced', I.install('OwnVoice', d('a.wav'), 'Own', False, root, speakers, replace=True).ok and I._already_there(speakers, 'ownvoice') == [target])
    check('renewed: they stay set aside', I.install('OwnVoice', d('b.wav'), 'Own', False, root, speakers).ok and len(I.permissions(root)['ownvoice']['aside']) == 2)
    check('and back again', I.remove('OwnVoice', root).ok and sorted(read(p) for p in I._already_there(speakers, 'ownvoice')) == [b'flat', b'second take'])
    check('removing what is not there says so', not I.remove('OwnVoice', root).ok)

    # a name the player chose: lowercase without spaces, with the voice type kept, and the same clash rules
    check('a plain name can be used', I.name_problem('Raspy elf') == '' and I.name_problem('MM_Ashe-2') == '')
    check('signs that could leave the folder cannot', all(I.name_problem(n) for n in ('../evil', 'a/b', 'C:x', '', '   ', 'x' * 41)))
    done = I.install('MM_AsheVoice', d('a.wav'), 'Ashe', False, root, speakers, as_name='Raspy elf')
    raspy = d('XTTS', 'speakers', 'en', 'raspyelf', 'raspyelf.wav')
    check('installed under the chosen name', done.ok and 'Raspy elf' in done.text and read(raspy) == b'clip one', done)
    check('the voice type is kept', I.permissions(root)['raspyelf']['voice'] == 'MM_AsheVoice')
    check('found again by its voice type', I.installed_as(I.permissions(root), 'MM_AsheVoice') == 'raspyelf' and I.installed_as(I.permissions(root), 'Nobody') is None)
    other = I.install('InigoVoice', d('b.wav'), 'Inigo', False, root, speakers, as_name='raspyelf')
    check('a name holding another voice from here is refused', not other.ok and 'MM_AsheVoice' in other.text and read(raspy) == b'clip one', other)
    check('the same voice can be renewed under it', I.install('MM_AsheVoice', d('b.wav'), 'Ashe', False, root, speakers, as_name='Raspy elf').ok and read(raspy) == b'clip two')
    Path(raspy).write_bytes(b'made by hand since')
    check('a chosen name XTTS has its own voice under is asked about', not I.install('MM_AsheVoice', d('a.wav'), 'Ashe', False, root, speakers, as_name='Raspy elf').ok)
    check('and replaced only when the player says so, set aside', I.install('MM_AsheVoice', d('a.wav'), 'Ashe', False, root, speakers, True, 'Raspy elf').ok
          and os.path.isfile(raspy + I.SET_ASIDE))
    check('removed by its chosen name, their own comes back', I.remove('Raspy elf', root).ok and read(raspy) == b'made by hand since')
    os.remove(raspy)

    done = I.install('Far', d('a.wav'), 'Own', False, root, None)
    check('another PC: saved, and told what to copy', done.ok and 'copy the folder' in done.text and I.permissions(root)['far']['speaker'] == '', done)
    check('another PC: the file is the kept copy', I.installed_file(I.permissions(root)['far'], root, 'far') == d('user', 'voice_clips', 'far', 'far.wav'))
    check('this PC: the file is the one XTTS reads', I.installed_file({'speaker': target}, root, 'ownvoice') == target)
    check('a missing clip is reported', not I.install('Gone', d('none.wav'), 'Own', False, root, None).ok and 'gone' not in I.permissions(root))

    lw_state.DATA_DIR = d('state'); os.makedirs(d('state', 'npc'))
    speaking = []
    lw_state.speaking_ids = lambda: speaking
    npc = lambda i, text: Path(d('state', 'npc', i + '.json')).write_text(text)
    npc('000001', json.dumps({'int': {'scene': 0}})); npc('000002', json.dumps({'int': {'scene': 1}})); npc('000003', '{broken')
    ask = lambda voice, *ids: (speaking.__setitem__(slice(None), ids), I.voice_allowed(True, {'voice': voice}, root))[1]
    check('speaks outside a scene', ask('far', '000001') is True)
    check('silent when anyone is in a scene', ask('far', '000001', '000002') is False)
    check('an unreadable NPC file counts as a scene', ask('far', '000003') is False)
    check('an NPC without a file is not in a scene', ask('far', '000009') is True)
    check('other voices are never touched', ask('femalenord', '000002') is True)
    check('the scene box can be changed', I.set_scenes('Far', True, root).ok and ask('far', '000002') is True)
    check('but not for a voice that is not installed', not I.set_scenes('Nobody', True, root).ok)

    Path(root, I.FILE).write_text('{damaged')
    check('a damaged list stops an install and is kept', not I.install('New', d('a.wav'), 'Own', False, root, None).ok and Path(root, I.FILE).read_text() == '{damaged')
    check('a damaged list: silent in scenes', ask('far', '000002') is False and ask('far', '000001') is True)
    os.remove(os.path.join(root, I.FILE))

    # the page
    line = lambda i: S.Line('own.esp', f'q_{i:08x}_1.fuz', '')
    row = lambda i: C.Judged(line(i), f'Line {i}', 8.0, C.Verdict(True, '', 1.0))
    def fake_build(voice, texts, path):
        os.makedirs(os.path.dirname(path), exist_ok=True); Path(path).write_bytes(b'sound')
        return C.Clip(path, 24.0, (row(1), row(2), row(3)), tuple(row(i) for i in range(4, 20)), '')
    C.build, C.write_clip = fake_build, lambda lines, path: 8.0 * len(lines)
    finder = P.Finder()
    finder.voices = {v.name: v for v in (S.Voice('Pack', 'Guards', ('A', 'B', 'C', 'D'), (line(1),) * 30, 'shared'),
                                         S.Voice('AnnaVoice', 'Anna', ('Anna',), (line(1),) * 40, 'custom'))}
    gr, config = Gr(), types.SimpleNamespace(save_folder=d('user'), xtts_url='http://10.0.0.5:8020', xtts_server_path='', language='en')
    P.build(gr, config, finder, lambda: {'error': 'No Mod Organizer.'})
    boxes = [c for c in gr.made if c.kind == 'Checkbox']
    check('nothing is ticked at first', all(c.kw['value'] is False for c in boxes) and len(boxes) == 3)
    sound = [c for c in gr.made if c.kind == 'Audio']
    check('no event with sound is in the page\'s API list (Mantella\'s Gradio then shows no page at all)', all(
        k.get('show_api') is False for c in gr.made for k in c.wired if any(o in sound for o in k.get('outputs') or [])))
    check('the permission notice is on the page', any(c.kind == 'Markdown' and c.args[0] == P.NOTICE for c in gr.made))
    check('own voices come first', [v for _, v in P.choices(finder, root)] == ['AnnaVoice', 'Pack'])
    check('a missing mod folder is told', list(gr.click('Find voices')())[0][0] == 'No Mod Organizer.')
    show = next(c for c in gr.made if c.kind == 'Dropdown').fns[0]
    audio, verdict, lines, may, may_scenes, over = show('AnnaVoice')
    check('Replace it is off for every voice picked', over is False)
    check('the clip is shown with its lines and six spare ones', audio and len(lines['choices']) == 9 and len(lines['value']) == 3 and 'Good' in verdict, (verdict, lines))
    check('permission is not ticked for the player', may is False and may_scenes is False)
    install = gr.click('Install this voice')
    check('no permission, no install', 'permission' in install('AnnaVoice', False, True, False)[0] and I.permissions(root) == {})
    check('nothing picked', install(None, True, False, False)[0] == P.PICK_FIRST)
    said, listed, _ = install('AnnaVoice', True, False, False)
    check('installed from the page', 'annavoice' in I.permissions(root) and 'silent' in listed, (said, listed))
    check('the list marks it', '[installed]' in P.choices(finder, root)[0][0])
    check('picked again: the boxes show what was saved', show('AnnaVoice')[3:] == (True, False, False))
    check('after a restart an installed voice can still be picked to remove', [v for _, v in P.choices(P.Finder(), root)] == ['annavoice'])
    again = gr.click('Make the clip again')
    check('a clip from one line is short', 'Short clip' in again('AnnaVoice', [lines['choices'][0]])[1])
    check('a clip needs a line', again('AnnaVoice', [])[1] == 'Tick at least one line.')
    check('still the last good clip after that', finder.built['AnnaVoice'].clip.path)
    gr.click('Remove this voice')('AnnaVoice')
    check('removed from the page', I.permissions(root) == {})

    finder.start({'sources': lambda: [], 'folders': lambda: 1 / 0})
    import time
    for _ in range(100):
        if not finder.running: break
        time.sleep(0.02)
    check('a search that breaks ends and says why', not finder.running and 'division' in finder.error, finder.error)

print(f'\n{len(FAILS)} failure(s)')
sys.exit(1 if FAILS else 0)
