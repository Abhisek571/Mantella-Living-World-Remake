"""Offline tests for the voice clip builder (voice_clips.py) on made-up sound; the decoder and the voice detector, which
ship with Mantella, are replaced. Run with a Python 3.11: test_voice_clips.py <repo server dir>"""
import os, struct, sys, tempfile, wave
from pathlib import Path

try:
    import numpy as np
except ImportError:  # ships with Mantella, not with a plain Python
    print('SKIP voice clip tests: numpy is not installed')
    sys.exit(0)

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from living_world import voice_clips as C, voice_scan as S

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)[:500]) if not cond else ''))
    if not cond:
        FAILS.append(name)


SIZE, RATE = 512, C.SPEECH_RATE
rng = np.random.default_rng(3)
def talk(seconds, rate=RATE, level=0.5):
    """Bursts of sound with silence between them, like speech."""
    t = np.arange(int(seconds * rate)) / rate
    return (np.sin(2 * np.pi * 180 * t) * level * (np.sin(2 * np.pi * 2 * t) > -0.3)).astype(np.float32)
def voiced(samples): return [1.0] * (len(samples) // SIZE)
def verdict(samples, windows=None): return C.judge(samples, voiced(samples) if windows is None else windows, SIZE)


check('a clean line is good', verdict(talk(5)).ok, verdict(talk(5)))
check('two seconds is too short', verdict(talk(2)).reason == 'too short')
check('thirteen seconds is too long', verdict(talk(13)).reason == 'too long')
check('a whisper-quiet file is too quiet', verdict(talk(5, level=0.05)).reason == 'too quiet')
check('a clipped line is distorted', verdict(np.clip(talk(5) * 4, -1, 1)).reason == 'distorted')
check('no voice in it', verdict(talk(5), [0.0] * 156).reason == 'no clear voice')
check('noise behind the voice', verdict(talk(5) + rng.normal(size=5 * RATE).astype(np.float32) * 0.02).reason == 'music or noise')
tone = np.sin(2 * np.pi * 330 * np.arange(5 * RATE) / RATE).astype(np.float32) * 0.03
check('music behind the voice', verdict(talk(5) + tone).reason == 'music or noise')
half = [1.0] * 50 + [0.0] * 60 + [1.0] * 46   # a pause of 1.9 s in a 5 s line
check("an actor's long pause is no fault", verdict(talk(5), half).ok, verdict(talk(5), half))
check('silence only', verdict(np.zeros(5 * RATE, np.float32)).reason == 'too quiet')

check('stage directions are no words', C.spoken_text('*sighs* (laughs)') == '' and C.spoken_text('Ah... hm.') == '')
check('words around a stage direction stay', C.spoken_text('*sighs* We should go home now.') == 'We should go home now.')

sounds = {}
C.decode = lambda data, rate: sounds[data] if rate == RATE else np.repeat(sounds[data], 3)[::2]
C.speech_windows = lambda samples: (voiced(samples), SIZE)

with tempfile.TemporaryDirectory() as tmp:
    def line(i, sound, name=None):
        key = f'sound {name or i}'.encode()
        sounds[key] = sound
        path = os.path.join(tmp, f'q_{i:08x}_1.fuz')
        Path(path).write_bytes(b'FUZE' + struct.pack('<II', 1, 0) + key)
        return S.Line('own.esp', os.path.basename(path), path)
    def voice(lines): return S.Voice('OwnVoice', 'Own', ('Anna',), tuple(lines), 'custom')
    clip_path = os.path.join(tmp, 'clips', 'ownvoice', 'ownvoice.wav')

    texts = {'own.esp': {(i, 1): 'We should go home now.' for i in range(40)}}
    texts['own.esp'][3, 1] = '*sighs*'
    texts['own.esp'][4, 1] = 'I want to fuck you now.'
    lines = [line(i, talk(5)) for i in range(8)]
    rows = C.candidates(voice(lines), texts)
    check('grunts and explicit lines are left out', len(rows) == 6 and not any(l.file.startswith(('q_00000003', 'q_00000004')) for l, _ in rows), rows)
    check('the order is the same every time', rows == C.candidates(voice(lines), texts))
    check('a line without a known subtitle is still tried', len(C.candidates(voice(lines), {})) == 8)

    steps = []
    clip = C.build(voice(lines), texts, clip_path, lambda *a: steps.append(a))
    check('enough good lines make a good clip', clip.reason == '' and len(clip.lines) == 5 and len(clip.spare) == 1, clip)
    with wave.open(clip_path) as w:
        check('24 kHz, mono, 16 bit', (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (24000, 1, 2))
        check('the length is told right', abs(w.getnframes() / 24000 - clip.seconds) < 0.01 and 20 < clip.seconds < 30, clip.seconds)
    check('progress is told', steps[-1] == (6, 8), steps)

    same = [line(i, talk(5), name='one') for i in range(10, 20)]
    clip = C.build(voice(same), {}, os.path.join(tmp, 'same.wav'))
    check('identical files count once', len(clip.lines) == 1 and clip.reason == 'not enough clean speech', clip)
    clip = C.build(voice([line(20, talk(4.5)), line(21, talk(4.4))]), {}, os.path.join(tmp, 'nine.wav'))
    check('nine seconds is not enough, the clip is still made', clip.reason == 'not enough clean speech' and os.path.isfile(clip.path), clip)
    clip = C.build(voice([line(22, talk(2)), line(23, talk(1))]), {}, os.path.join(tmp, 'none.wav'))
    check('no good line: no clip file', clip.reason == 'no clean speech found' and clip.path == '' and not os.path.exists(os.path.join(tmp, 'none.wav')), clip)
    Path(tmp, 'q_0000001e_1.fuz').write_bytes(b'broken')
    bad = S.Line('own.esp', 'q_0000001e_1.fuz', os.path.join(tmp, 'q_0000001e_1.fuz'))
    gone = S.Line('own.esp', 'q_0000001f_1.fuz', os.path.join(tmp, 'q_0000001f_1.fuz'))
    check('an unreadable or missing line is skipped', len(C.judge_lines(voice([bad, gone, lines[0]]), {})) == 1)

print(f'\n{len(FAILS)} failure(s)')
sys.exit(1 if FAILS else 0)
