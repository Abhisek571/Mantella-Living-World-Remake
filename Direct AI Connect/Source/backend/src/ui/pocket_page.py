# Part of Mantella - Direct AI Connect (not in stock Mantella). Distributed under AGPL-3.0-or-later; see
# SOURCE-AND-LICENSES.txt.
"""The Pocket TTS box on the Text-to-Speech tab: set it up, hear its voices, and let NPCs keep their own voice."""
import os

import requests

from src.tts import pocket_program, pocket_tts

SET_UP, HEAR, SAVE = 'Set up Pocket TTS', 'Hear it', 'Save token'
ABOUT = 'Free voices that run on your own processor. Downloads about 400 MB from Kyutai, the makers, once.'
NEXT = 'Pocket TTS is set up. Now pick it as TTS Service above. The first start takes a few minutes: it fetches the voices.'
CLONE_STEPS = """Kyutai asks for a free Hugging Face account before its program may copy a voice:
1. Accept the terms on [Kyutai's page](https://huggingface.co/kyutai/pocket-tts).
2. Make a read token on [your tokens page](https://huggingface.co/settings/tokens).
3. Paste it here.

Then install the voices on the Follower voices page of the Living World tab."""
PERMISSION = "Kyutai's terms only allow copying a voice with that person's permission."
CLONING = {
    'ok': 'The token works. Installed follower voices are copied now, a few seconds each.',
    'no_token': 'Paste your token first. Without one, NPCs use the ready-made voices.',
    'bad_token': 'Hugging Face does not know this token. Make a new one and paste it again.',
    'terms': "The token works, but Kyutai's terms are not accepted yet. Open Kyutai's page, accept them, then save again.",
    'unknown': 'Hugging Face did not answer. The token is saved; try again later.',
}
SAMPLE = 'Keep your sword close, friend. The road to Whiterun is not safe.'
SAMPLE_FILE = 'sample.wav'


def status(program, folder: str) -> str:
    if not pocket_program.program_path(folder):
        return 'Not set up yet.'
    state = program.state()
    return {'off': 'Set up, not running. It starts when you pick it as TTS Service.',
            'starting': 'Starting. The first time takes a few minutes: it fetches the voices.',
            'ready': 'Running and ready.'}.get(state, state[:1].upper() + state[1:])


def build(gr, config) -> None:
    user_folder, folder = config.save_folder, pocket_program.home(config.save_folder)

    def set_up():
        try:
            pocket_program.install(folder)
        except pocket_program.SetupError as e:
            return str(e)
        pocket_tts.start(user_folder, config.language)
        return NEXT

    def save(token):
        pocket_program.save_token(folder, token)
        state = pocket_program.cloning_state(pocket_program.read_token(folder), config.language)
        if state == 'ok':
            pocket_tts.copy_voices(user_folder, config.language)
        return '', CLONING[state]

    def hear(voice):
        program = pocket_tts.shared(user_folder)[0]
        if not program.ready():
            return None, status(program, folder)
        path = os.path.join(folder, SAMPLE_FILE)
        try:
            pocket_tts.write_wav(path, pocket_tts.speak(SAMPLE, voice))
        except (requests.RequestException, pocket_tts.TTSServiceFailure, OSError) as e:
            return None, str(e)
        return path, ''

    with gr.Accordion('Pocket TTS', open=False):
        gr.Markdown(ABOUT)
        said = gr.Markdown(lambda: status(pocket_tts.shared(user_folder)[0], folder))  # read again each time the page opens
        # show_api=False: an event with sound in the API list stops this Gradio from showing the page at all
        gr.Button(SET_UP).click(set_up, outputs=[said], show_api=False)
        with gr.Row():
            voice = gr.Dropdown(sorted(pocket_tts.MEN + pocket_tts.WOMEN), value=pocket_tts.WOMEN[0], label='Ready-made voice')
            listen = gr.Button(HEAR)
        sound = gr.Audio(label='Sample', interactive=False)
        listen.click(hear, inputs=[voice], outputs=[sound, said], show_api=False)
        gr.Markdown(PERMISSION)
        with gr.Accordion('Want NPCs to sound like themselves?', open=False):
            gr.Markdown(CLONE_STEPS)
            token = gr.Textbox(label='Hugging Face token', type='password')
            answer = gr.Markdown('')
            gr.Button(SAVE).click(save, inputs=[token], outputs=[token, answer], show_api=False)
