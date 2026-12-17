"""Offline tests for the wits line (server/lw_knowledge/wits.py). Run: py -3.11 tests/test_wits.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'server'))
from lw_knowledge import knowledge as K, wits  # noqa: E402


def named(name):
    return next(p for p in K.profiles().values() if p['name'] == name)


class Wits(unittest.TestCase):
    def test_hand_written_wins(self):
        self.assertIn('haggling', wits.line(named('Belethor')))
        self.assertIn('the steward', wits.line(named('Adrianne Avenicci')))
        self.assertEqual(named('Adrianne Avenicci')['education'], 3)

    def test_every_hand_written_entry_is_used(self):
        by_base = {p['base_id']: p for p in K.profiles().values()}
        for base, row in wits._by_hand().items():
            self.assertEqual(wits.line(by_base[base]), row['wits'])

    def test_a_namesakes_base_id_gets_the_job_line(self):
        self.assertEqual(wits.line(dict(named('Belethor'), name='Someone')), wits.JOBS['merchant'])

    def test_a_modded_mage_by_job(self):
        self.assertIn('magic', wits.line(K.game_profile('Vela', 'ABC123', {'race': 'Breton', 'work': 'court wizard', 'minor': 0, 'home': 'Whiterun'})))

    def test_nothing_for_children_creatures_and_plain_people(self):
        for profession in ('child', 'creature', 'commoner', None, 'cultist'):
            self.assertEqual(wits.line({'name': 'X', 'profession': profession, 'education': 2}), '')
        self.assertEqual(wits.line(None), '')

    def test_short_for_everybody(self):
        for profile in K.profiles().values():
            self.assertLessEqual(len(wits.line(profile)), wits.MAX_CHARS, profile['name'])


if __name__ == '__main__':
    unittest.main()
