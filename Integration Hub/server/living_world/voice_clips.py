"""Judges a follower's voice lines and joins the best ones into one clip a voice service can copy: 24 kHz, mono, 16 bit.

A line is good when it is 3 to 12 seconds long, a voice is heard in most of it (Silero, which ships with Mantella), it is
loud enough and not distorted, and its pauses are quiet (no music or noise behind it). Grunts, breathing, songs and
explicit lines are left out by their subtitle. Reads the player's own files; the clip stays on this PC."""
import hashlib
import io
import os
import random
import re
import wave
from typing import NamedTuple

from . import mod_facts_gen, voice_archive, voice_scan

CLIP_RATE = 24000
SPEECH_RATE = 16000                     # Silero's
MIN_SECONDS, MAX_SECONDS = 3.0, 12.0
TARGET_SECONDS, ENOUGH_SECONDS = 24.0, 15.0
GAP_SECONDS = 0.3                       # between two lines of the clip
EDGE_SECONDS = 0.1                      # silence kept before the first and after the last word
LONG_PAUSE, KEPT_PAUSE = 0.4, 0.2       # a longer pause counts as this long
# The four limits below come from 160 real lines of four followers (2026-12-13): all but a few pass, and the same lines
# with music 25 dB or noise 30 dB under the voice do not.
SPEECH_PROBABILITY = 0.3                # soft and breathy voices reach little more
MIN_SPEECH = 0.45
MIN_PEAK = 0.1
DISTORTED_LEVEL, DISTORTED_SHARE = 0.99, 0.001
MIN_QUIET_DB = 35.0                     # the quietest moments lie this far under the loud ones, unless music or noise plays
QUIET_PERCENT, LOUD_PERCENT = 5, 90     # which windows count as quiet and as loud
LEVELLED_PEAK = 0.5                     # how loud a line is made before a voice is looked for
MAX_JUDGED = 150
BYTES_PER_SECOND = (3000, 14000)        # xWMA voice lines; only used to try likely lengths first
LINE_NAME = re.compile(r'_([0-9a-f]{8})_(\d+)\.fuz$')
NOT_SPOKEN = re.compile(r'\*[^*]*\*|\([^)]*\)|\[[^\]]*\]|<[^>]*>')


class Verdict(NamedTuple):
    """Whether one voice line is good enough for a clip."""

    ok: bool
    reason: str      # '' when ok
    score: float     # higher is better


class Judged(NamedTuple):
    """A voice line with its subtitle, length and verdict."""

    line: voice_scan.Line
    subtitle: str
    seconds: float
    verdict: Verdict


class Clip(NamedTuple):
    """The sound file made of a voice's best lines."""

    path: str
    seconds: float
    lines: tuple[Judged, ...]   # the ones in the clip
    spare: tuple[Judged, ...]   # other good lines to swap in, best first
    reason: str                 # '' when the clip is good


def decode(data: bytes, rate: int):
    """The samples (numpy float32, mono, -1 to 1) of a voice file at the wanted rate."""
    import av
    import numpy
    parts = []
    with av.open(io.BytesIO(data)) as source:
        resampler = av.AudioResampler(format='flt', layout='mono', rate=rate)
        for frame in source.decode(audio=0):
            parts += [f.to_ndarray().reshape(-1) for f in resampler.resample(frame)]
        parts += [f.to_ndarray().reshape(-1) for f in resampler.resample(None)]
    if not parts:
        raise ValueError('no sound in the file')
    return numpy.concatenate(parts)


def speech_windows(samples) -> tuple[list[float], int]:
    """(how likely each window holds a voice, samples per window) of 16 kHz sound, levelled first."""
    import numpy
    from silero_vad_lite import SileroVAD
    vad = SileroVAD(SPEECH_RATE)
    size = vad.window_size_samples
    levelled = samples * (LEVELLED_PEAK / max(float(numpy.abs(samples).max()), 1e-3))
    padded = numpy.concatenate([levelled, numpy.zeros(-len(samples) % size, dtype=samples.dtype)]).astype(numpy.float32)
    return [vad.process(memoryview(numpy.ascontiguousarray(padded[i:i + size]))) for i in range(0, len(padded), size)], size


def _bad(reason: str) -> Verdict:
    return Verdict(False, reason, 0.0)


def _speech_share(speech: list[bool], window_seconds: float) -> float:
    """The share of the line that is speech, long pauses counted as KEPT_PAUSE (an actor's pause is no fault)."""
    spoken, pauses, run = 0, 0.0, 0
    for voiced in [*speech, True]:
        if voiced:
            pause = run * window_seconds
            pauses += KEPT_PAUSE if pause > LONG_PAUSE else pause
            run = 0
            spoken += 1
        else:
            run += 1
    spoken -= 1  # the closing mark
    return spoken * window_seconds / (spoken * window_seconds + pauses) if spoken else 0.0


def _quiet_db(samples, size: int) -> float:
    """How far the quietest moments lie under the loud ones: music or noise behind a voice never lets it go quiet."""
    import numpy
    count = len(samples) // size
    level = numpy.mean(numpy.square(samples[:count * size].reshape(count, size)), axis=1)
    quiet, loud = numpy.percentile(level, [QUIET_PERCENT, LOUD_PERCENT])
    return 10 * float(numpy.log10(max(float(loud), 1e-10) / max(float(quiet), 1e-10)))


def judge(samples, windows: list[float], size: int) -> Verdict:
    """Whether 16 kHz samples are a clean spoken line. windows, size: speech_windows(samples)."""
    import numpy
    seconds = len(samples) / SPEECH_RATE
    if seconds < MIN_SECONDS:
        return _bad('too short')
    if seconds > MAX_SECONDS:
        return _bad('too long')
    loud = numpy.abs(samples)
    if float(loud.max()) < MIN_PEAK:
        return _bad('too quiet')
    if float(numpy.mean(loud >= DISTORTED_LEVEL)) >= DISTORTED_SHARE:
        return _bad('distorted')
    speech = [p >= SPEECH_PROBABILITY for p in windows]
    share = _speech_share(speech, size / SPEECH_RATE)
    if share < MIN_SPEECH:
        return _bad('no clear voice')
    quiet = _quiet_db(samples, size)
    if quiet < MIN_QUIET_DB:
        return _bad('music or noise')
    return Verdict(True, '', share + min(quiet, 60.0) / 60)


def spoken_text(subtitle: str) -> str:
    """The words of a subtitle without stage directions; '' for a grunt, a breath or a song."""
    words = NOT_SPOKEN.sub(' ', subtitle)
    return ' '.join(words.split()) if len(re.findall(r"[^\W\d_]{2,}", words)) >= 3 else ''


def subtitles(plugin_path: str) -> dict:
    """{(INFO id inside its plugin, response number): text} of one plugin; empty when its text is in separate files."""
    parsed = mod_facts_gen.read_plugin(plugin_path)
    return {(info['id'] & voice_scan.LOCAL_ID, n): text for info in parsed['info'] for n, text in enumerate(info['resp'], 1)}


def _subtitle_of(line: voice_scan.Line, texts: dict) -> str | None:
    """The line's subtitle, None when unknown."""
    found = LINE_NAME.search(line.file)
    known = texts.get(line.plugin) or {}
    return known.get((int(found[1], 16) & voice_scan.LOCAL_ID, int(found[2]))) if found else None


def candidates(voice: voice_scan.Voice, texts: dict) -> list[tuple[voice_scan.Line, str]]:
    """(line, subtitle) of the lines worth judging, in a fixed mixed order, likely lengths first."""
    rows = []
    for line in voice.lines:
        text = _subtitle_of(line, texts)
        if text is not None and (not spoken_text(text) or mod_facts_gen.EXPLICIT.search(text)):
            continue
        rows.append((line, text or ''))
    random.Random(voice.name.lower()).shuffle(rows)

    def unlikely(row) -> bool:
        line = row[0]
        try:
            size = line.entry.size if line.entry else os.path.getsize(line.path)
        except OSError:  # gone since the scan: tried last, and skipped there
            return True
        return not MIN_SECONDS * BYTES_PER_SECOND[0] <= size <= MAX_SECONDS * BYTES_PER_SECOND[1]
    return sorted(rows, key=unlikely)


def judge_lines(voice: voice_scan.Voice, texts: dict, step=None) -> list[Judged]:
    """Up to MAX_JUDGED lines of a voice, judged. Identical files count once; unreadable ones are left out."""
    out, seen = [], set()
    for line, text in candidates(voice, texts):
        if len(out) >= MAX_JUDGED:
            break
        try:
            data = voice_archive.fuz_audio(voice_scan.read_line(line))
            mark = hashlib.md5(data).digest()
            if mark in seen:
                continue
            seen.add(mark)
            samples = decode(data, SPEECH_RATE)
        except (OSError, ValueError):  # av's errors are both; one unreadable line does not stop the rest
            continue
        out.append(Judged(line, text, len(samples) / SPEECH_RATE, judge(samples, *speech_windows(samples))))
        if step:
            step(len(out), min(MAX_JUDGED, len(voice.lines)))
    return out


def choose(judged: list[Judged]) -> tuple[list[Judged], list[Judged]]:
    """(lines for the clip, other good lines), best first, until TARGET_SECONDS."""
    good = sorted((j for j in judged if j.verdict.ok), key=lambda j: -j.verdict.score)
    total = 0.0
    for count, row in enumerate(good):
        if total >= TARGET_SECONDS:
            return good[:count], good[count:]
        total += row.seconds + GAP_SECONDS
    return good, []


def _trimmed(samples, rate: int):
    """samples without the silence before the first and after the last sound (EDGE_SECONDS stay)."""
    import numpy
    loud = numpy.flatnonzero(numpy.abs(samples) > 0.02)
    if not len(loud):
        return samples
    edge = int(EDGE_SECONDS * rate)
    return samples[max(0, loud[0] - edge):loud[-1] + edge]


def write_clip(lines: list[voice_scan.Line], path: str) -> float:
    """Joins the lines into one WAV at path; returns its length in seconds."""
    import numpy
    gap, parts = numpy.zeros(int(GAP_SECONDS * CLIP_RATE), dtype=numpy.float32), []
    for line in lines:
        parts += [_trimmed(decode(voice_archive.fuz_audio(voice_scan.read_line(line)), CLIP_RATE), CLIP_RATE), gap]
    samples = numpy.concatenate(parts[:-1])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(CLIP_RATE)
        out.writeframes((numpy.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
    return len(samples) / CLIP_RATE


def build(voice: voice_scan.Voice, texts: dict, path: str, step=None) -> Clip:
    """Judges the voice's lines and writes the clip. Without any good line no file is written."""
    chosen, spare = choose(judge_lines(voice, texts, step))
    if not chosen:
        return Clip('', 0.0, (), (), 'no clean speech found')
    seconds = write_clip([j.line for j in chosen], path)
    return Clip(path, seconds, tuple(chosen), tuple(spare), '' if seconds >= ENOUGH_SECONDS else 'not enough clean speech')
