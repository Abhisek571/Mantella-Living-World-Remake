"""The Follower voices page: finds mod NPCs with their own recorded voice, builds a short clip of one to listen to, and
installs it for the voice service once the player says they may use it. Nothing is ticked for the player and nothing
leaves this PC."""
import os
import tempfile
import threading
import time
from typing import NamedTuple

from . import mod_facts_gen, ui_help, ui_overrides, voice_clips, voice_install, voice_scan

SPARE_SHOWN = 6
POLL_SECONDS = 0.5
NOTICE = ('Only use a voice if the voice actor and the mod author allow it. Permission for normal talking does not cover '
          'sex scenes.')
HELP = ("Reads your own installed mods on this PC and sends nothing anywhere. A voice is listed when a mod adds it, it has "
        "at least 20 recorded lines and somebody in the game uses it. Voices of children are never listed. Mods that only "
        "replace a vanilla voice (Skyrim Revoiced) are not found, because the game still calls it the vanilla voice. "
        "Only XTTS can use an installed voice; Piper and xVASynth cannot.")
PAGE_HELP = 'Give followers with a recorded voice that same voice in Mantella.'
BUTTON_TIPS = {
    'lw-b-find-voices': 'Looks through your enabled mods for NPCs with their own recorded voice. Changes nothing.',
    'lw-b-voice-again': 'Joins the ticked lines into a new clip to listen to.',
    'lw-b-voice-install': 'Gives this NPC the voice in the clip, from the next talk.',
    'lw-b-voice-remove': "Takes the voice out again; the NPC goes back to Mantella's voice for them.",
}
PICK_FIRST = 'Pick a voice first.'


class Built(NamedTuple):
    """The clip made for the voice on the page."""

    clip: voice_clips.Clip
    shown: tuple        # the judged lines on the page: the clip's, then the best spare ones


class Finder:
    """The last search and the clips made from it; one search at a time, in its own thread."""

    def __init__(self):
        self._lock = threading.Lock()
        self.running = False
        self.progress = ''
        self.error = ''
        self.voices: dict[str, voice_scan.Voice] = {}
        self.unread: list[str] = []
        self.plugins: dict[str, str] = {}
        self.built: dict[str, Built] = {}

    def start(self, where: dict) -> bool:
        with self._lock:
            if self.running:
                return False
            self.running, self.error, self.progress = True, '', ''
        threading.Thread(target=self._run, args=(where,), daemon=True, name='lw-voice-scan').start()
        return True

    def _step(self, done, total, plugin) -> None:
        self.progress = f"plugin {done} of {total} ({plugin})"

    def _run(self, where) -> None:
        try:
            sources = where['sources']()
            voices, unread = voice_scan.scan(sources, where['folders'](), self._step)
            self.plugins = {plugin.lower(): path for plugin, path, *_ in sources if path}
            self.voices, self.unread, self.built = {v.name: v for v in voices}, unread, {}
        except Exception as e:  # the thread's outer edge: shown on the page
            self.error = str(e)
        finally:
            self.running = False

    def subtitles(self, voice: voice_scan.Voice) -> dict:
        """voice_clips' texts for the plugins this voice has lines of; an unreadable plugin has none."""
        texts = {}
        for plugin in {line.plugin for line in voice.lines} & set(self.plugins):
            try:
                texts[plugin] = voice_clips.subtitles(self.plugins[plugin])
            except (OSError, ValueError, IndexError):
                continue  # its lines are judged by sound alone
        return texts


FINDER = Finder()


def clip_path(name: str) -> str:
    return os.path.join(tempfile.gettempdir(), 'living_world_voices', voice_install.clean(name) + '.wav')


def voice_label(voice: voice_scan.Voice, installed) -> str:
    who = ', '.join(voice.npcs[:3]) + ('...' if len(voice.npcs) > 3 else '')
    mark = ' [installed]' if voice_install.clean(voice.name) in installed else ''
    shared = ' (shared by several NPCs)' if voice.kind == 'shared' else ''
    return f"{who}{shared} - {voice.mod}, {len(voice.lines)} lines{mark}"


def line_label(number: int, row: voice_clips.Judged) -> str:
    return f"{number}. {row.subtitle or '(no subtitle)'} ({row.seconds:.0f} s)"


def _installed(folder: str) -> dict:
    try:
        return voice_install.permissions(folder)
    except voice_install.Damaged:
        return {}


def choices(finder: Finder, folder: str) -> list[tuple[str, str]]:
    """(label, voice type) for the list: own voices first, then the shared ones."""
    installed = _installed(folder)
    found = {voice_install.clean(name) for name in finder.voices}
    # installed before, and not searched for since (or its mod is gone): it can still be removed
    return [(voice_label(v, installed), v.name) for v in sorted(finder.voices.values(), key=lambda v: v.kind)] + [
        (f"{name} - {row.get('mod', '')} [installed]", name) for name, row in sorted(installed.items()) if name not in found]


def found_text(finder: Finder) -> str:
    own = sum(v.kind == 'custom' for v in finder.voices.values())
    text = f"Found {own} own voice(s) and {len(finder.voices) - own} shared one(s). Pick one to listen to it."
    if finder.unread:
        text += f"\n\n{len(finder.unread)} file(s) could not be read: " + '; '.join(finder.unread[:5])
    return text


def installed_text(folder: str) -> str:
    try:
        rows = voice_install.permissions(folder)
    except voice_install.Damaged as e:
        return str(e)
    if not rows:
        return 'No follower voice is installed yet.'
    return '| Installed voice | Mod | In sex scenes |\n|---|---|---|\n' + '\n'.join(
        f"| {name} | {row.get('mod', '')} | {'speaks' if row.get('scenes') is True else 'silent'} |" for name, row in sorted(rows.items()))


def verdict_text(clip: voice_clips.Clip) -> str:
    if not clip.path:
        return 'No clean speech was found for this voice.'
    good = 'Good clip' if not clip.reason else f"Short clip ({clip.reason}); the voice may sound less like them"
    return f"{good}, {clip.seconds:.0f} seconds."


def build_clip(finder: Finder, name: str) -> Built:
    if name not in finder.built:
        voice = finder.voices[name]
        clip = voice_clips.build(voice, finder.subtitles(voice), clip_path(name))
        finder.built[name] = Built(clip, clip.lines + clip.spare[:SPARE_SHOWN])
    return finder.built[name]


def rebuild_clip(finder: Finder, name: str, picked: list[str]) -> voice_clips.Clip:
    """The clip again, from the ticked lines only."""
    built = finder.built[name]
    rows = tuple(row for n, row in enumerate(built.shown, 1) if line_label(n, row) in picked)
    if not rows:
        return voice_clips.Clip('', 0.0, (), (), 'no line ticked')
    seconds = voice_clips.write_clip([row.line for row in rows], clip_path(name))
    reason = '' if seconds >= voice_clips.ENOUGH_SECONDS else 'not enough clean speech'
    clip = voice_clips.Clip(clip_path(name), seconds, rows, (), reason)
    finder.built[name] = built._replace(clip=clip)
    return clip


def build(gr, config, finder: Finder = FINDER, where_fn=ui_overrides.mod_facts_where) -> None:
    folder = voice_install.root(getattr(config, 'save_folder', None))
    gr.HTML(ui_help.heading('Follower voices', HELP, PAGE_HELP))
    gr.HTML(ui_help.button_tips(BUTTON_TIPS))
    gr.Markdown(NOTICE)
    find = gr.Button('Find voices', variant='primary', scale=0, min_width=200, elem_id='lw-b-find-voices')
    said = gr.Markdown('')
    voice = gr.Dropdown(choices=choices(finder, folder), label='Voice', value=None)
    audio = gr.Audio(label='The clip', type='filepath', interactive=False)
    verdict = gr.Markdown('')
    with gr.Accordion('Lines in the clip', open=False):
        lines = gr.CheckboxGroup(choices=[], label='Ticked lines are in the clip')
        again = gr.Button('Make the clip again', size='sm', scale=0, min_width=200, elem_id='lw-b-voice-again')
    allowed = gr.Checkbox(label='The voice actor and the mod author allow this', value=False)
    scenes = gr.Checkbox(label='They also allow it in sex scenes (otherwise this voice is silent there)', value=False)
    replace = gr.Checkbox(label='Replace it if XTTS already has a voice with this name', value=False)
    with gr.Row():
        install = gr.Button('Install this voice', variant='primary', scale=0, min_width=200, elem_id='lw-b-voice-install')
        remove = gr.Button('Remove this voice', size='sm', scale=0, min_width=180, elem_id='lw-b-voice-remove')
    done = gr.Markdown('')
    listed = gr.Markdown(installed_text(folder))

    def search():
        where = where_fn()
        if where.get('error'):
            yield where['error'], gr.update()
            return
        finder.start(where)
        while finder.running:
            yield f"Looking through {where['where']}: {finder.progress or 'starting'}...", gr.update()
            time.sleep(POLL_SECONDS)
        if finder.error:
            yield f"The search stopped: {finder.error}", gr.update()
            return
        yield found_text(finder), gr.update(choices=choices(finder, folder), value=None)

    def show(name):
        """audio, verdict, lines, the two permission boxes as they are saved (never ticked by themselves), Replace it off."""
        if name not in finder.voices:
            return None, '', gr.update(choices=[], value=[]), False, False, False
        built = build_clip(finder, name)
        labels = [line_label(n, row) for n, row in enumerate(built.shown, 1)]
        in_clip = [label for label, row in zip(labels, built.shown) if row in built.clip.lines]
        row = _installed(folder).get(voice_install.clean(name), {})
        return (built.clip.path or None, verdict_text(built.clip), gr.update(choices=labels, value=in_clip),
                row.get('allowed') is True, row.get('scenes') is True, False)

    def make_again(name, picked):
        if name not in finder.built:
            return None, PICK_FIRST
        clip = rebuild_clip(finder, name, picked or [])
        return clip.path or None, verdict_text(clip) if clip.path else 'Tick at least one line.'

    def do_install(name, may, may_scenes, over):
        if name not in finder.built or not finder.built[name].clip.path:
            return PICK_FIRST, gr.update(), gr.update()
        if not may:
            return 'Tick the permission box first. Without permission the voice is not installed.', gr.update(), gr.update()
        speakers = voice_install.speakers_folder(getattr(config, 'xtts_url', ''), getattr(config, 'xtts_server_path', ''),
                                                 getattr(config, 'language', 'en'))
        result = voice_install.install(name, finder.built[name].clip.path, finder.voices[name].mod, may_scenes, folder, speakers, over)
        return result.text, installed_text(folder), gr.update(choices=choices(finder, folder), value=name)

    def do_remove(name):
        if not name:
            return PICK_FIRST, gr.update(), gr.update()
        result = voice_install.remove(name, folder)
        return result.text, installed_text(folder), gr.update(choices=choices(finder, folder), value=name)

    find.click(search, outputs=[said, voice], api_name='lw_find_voices')
    voice.input(show, inputs=[voice], outputs=[audio, verdict, lines, allowed, scenes, replace], show_api=False)
    again.click(make_again, inputs=[voice, lines], outputs=[audio, verdict], show_api=False)
    install.click(do_install, inputs=[voice, allowed, scenes, replace], outputs=[done, listed, voice], api_name='lw_install_voice')
    remove.click(do_remove, inputs=[voice], outputs=[done, listed, voice], api_name='lw_remove_voice')
