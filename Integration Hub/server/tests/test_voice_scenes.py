"""Offline tests for voice_scenes.py: a follower's own voice is silent in sex scenes unless the player allowed it there.
Run with a Python 3.11: test_voice_scenes.py <repo server dir>"""
import json, os, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from living_world import lw_state, voice_scenes as V

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)[:500]) if not cond else ''))
    if not cond:
        FAILS.append(name)


with tempfile.TemporaryDirectory() as tmp:
    d = lambda *parts: os.path.join(tmp, *parts)
    root = d('voice_clips'); os.makedirs(root)
    Path(root, V.FILE).write_text(json.dumps({'far': {'allowed': True, 'scenes': False}, 'free': {'allowed': True, 'scenes': True}}))
    lw_state.DATA_DIR = d('state'); os.makedirs(d('state', 'npc'))
    speaking = []
    lw_state.speaking_ids = lambda: speaking
    npc = lambda i, text: Path(d('state', 'npc', i + '.json')).write_text(text)
    npc('000001', json.dumps({'int': {'scene': 0}})); npc('000002', json.dumps({'int': {'scene': 1}})); npc('000003', '{broken')
    ask = lambda voice, *ids: (speaking.__setitem__(slice(None), ids), V.voice_allowed(True, {'voice': voice}, root))[1]
    check('speaks outside a scene', ask('far', '000001') is True)
    check('silent when anyone is in a scene', ask('far', '000001', '000002') is False)
    check('an unreadable NPC file counts as a scene', ask('far', '000003') is False)
    check('an NPC without a file is not in a scene', ask('far', '000009') is True)
    check('other voices are never touched', ask('femalenord', '000002') is True)
    check('a voice allowed in scenes speaks there', ask('Free', '000002') is True)
    check('a no from another extension stays a no', V.voice_allowed(False, {'voice': 'free'}, root) is False)

    Path(root, V.FILE).write_text('{damaged')
    check('a damaged list: silent in scenes, speaks outside', ask('far', '000002') is False and ask('far', '000001') is True)
    check('a damaged list is left as it is', Path(root, V.FILE).read_text() == '{damaged')
    os.remove(os.path.join(root, V.FILE))
    check('no list: every voice speaks', ask('far', '000002') is True)

print('RESULT:', 'ALL PASSED' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}')
sys.exit(1 if FAILS else 0)
