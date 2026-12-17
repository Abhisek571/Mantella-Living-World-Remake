"""The AI services the page offers, and where a settings group of a newer Mantella lands."""
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the server folder, as the test runner starts elsewhere
from living_world.web import settings_api

CLAUDE = settings_api.CLAUDE


def fake_services(names):
    module = types.ModuleType('src.llm.llm_services')
    module.SERVICE_SETTINGS = ('llm_api', 'summary_llm_api')
    module.llm_services = SimpleNamespace(options=lambda: list(names))
    return module


def setting(identifier, value, options=()):
    return SimpleNamespace(identifier=identifier, value=value, options=list(options))


class Services(unittest.TestCase):
    def run_with(self, names, one):
        saved = sys.modules.get('src.llm.llm_services')
        sys.modules['src.llm.llm_services'] = fake_services(names)
        try:
            return settings_api._options(one)
        finally:
            if saved is None:
                del sys.modules['src.llm.llm_services']
            else:
                sys.modules['src.llm.llm_services'] = saved

    def test_only_claude_is_offered(self):
        self.assertEqual(self.run_with(['OpenRouter', 'OpenAI', CLAUDE], setting('llm_api', CLAUDE)), [CLAUDE])

    def test_the_service_set_now_stays_visible(self):
        self.assertEqual(self.run_with(['OpenRouter', CLAUDE], setting('summary_llm_api', 'OpenRouter')), [CLAUDE, 'OpenRouter'])

    def test_without_living_worlds_claude_mantellas_list_stays(self):
        self.assertEqual(self.run_with(['OpenRouter', 'OpenAI'], setting('llm_api', 'OpenRouter')), ['OpenRouter', 'OpenAI'])

    def test_other_choices_are_untouched(self):
        self.assertEqual(self.run_with([CLAUDE], setting('tts_service', 'XTTS', ['XTTS', 'Piper'])), ['XTTS', 'Piper'])


class Groups(unittest.TestCase):
    def test_known_groups(self):
        self.assertEqual(settings_api.page_of('Shout', 'Shout Range'), 'events')
        self.assertEqual(settings_api.page_of('Language', 'Language'), 'language')
        self.assertEqual(settings_api.page_of('Hidden', 'Bio LLM Service'), 'other')

    def test_memory_settings_of_mixed_groups_are_prompt_context(self):
        self.assertEqual(settings_api.page_of('Other', 'Summary length'), 'told')

    def test_a_new_group_goes_to_other_and_is_logged_once(self):
        with self.assertLogs(settings_api.logger, 'WARNING') as said:
            self.assertEqual(settings_api.page_of('Brand New Group', 'X'), 'other')
            self.assertEqual(settings_api.page_of('Brand New Group', 'Y'), 'other')
        self.assertEqual(len(said.records), 1)


class Folders(unittest.TestCase):
    def test_a_folder_setting_says_whether_the_folder_is_there(self):
        here = str(Path(__file__).resolve().parent)
        self.assertIs(settings_api.folder_found('path', here), True)
        self.assertIs(settings_api.folder_found('path', str(Path(here) / 'no such folder')), False)

    def test_an_empty_folder_setting_and_other_settings_say_nothing(self):
        self.assertIsNone(settings_api.folder_found('path', ''))
        self.assertIsNone(settings_api.folder_found('text', 'C:/Games'))


if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1])  # the test runner passes the server folder, which is not a test name
