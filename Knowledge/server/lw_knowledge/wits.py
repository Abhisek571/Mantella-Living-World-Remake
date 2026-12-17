"""What an NPC is good at and what they know little of, in one short clause for their fixed part: what they know, never
how to talk. Hand-written for well-known people (data/wits.json, by base id); for others from their job and schooling.
"" for children, animals and people with nothing special."""
from . import knowledge as K

MAX_CHARS = 110
NO_WITS = ('child', 'creature')
JOBS = {
    'merchant': 'good with prices and haggling; little magic or fighting',
    'innkeeper': 'good at reading people and gossip; little magic',
    'blacksmith': 'knows metal, arms and their worth; little magic',
    'alchemist': 'knows herbs, potions and illnesses; little of war',
    'mage': 'learned in magic; less sure of trades and everyday work',
    'court_wizard': 'learned in magic and court business; little of manual trades',
    'necromancer': 'learned in dark magic; little of honest trades',
    'scholar': 'well read; little practice with weapons or trade',
    'priest': 'knows the gods, rites and healing; little of war or trade',
    'hunter': 'knows beasts, tracks and weather; little of books or courts',
    'thief': 'good at reading marks, locks and worth; little of books',
    'soldier': 'knows drill, arms and orders; little of magic or books',
    'guard': 'knows the law and local trouble; little of magic or books',
    'mercenary': 'knows fighting and roads; little of books or courts',
    'court': 'knows law, manners and politics; little of hard work',
    'noble': 'knows courts, names and money; little of hard work',
    'miner': 'knows ore and digging; little of books or magic',
    'farmer': 'knows soil, crops and weather; little of books or magic',
    'sailor': 'knows ships, ports and weather; little of books or magic',
    'bard': 'knows songs, tales and gossip; little of real fighting',
    'beggar': 'knows the street and who is kind; little of books',
}
WELL_READ = 4


_by_hand_cache: dict = {'rows': None}


def _by_hand() -> dict:
    if _by_hand_cache['rows'] is None:
        raw = K._load_json('wits.json', {})
        _by_hand_cache['rows'] = raw if isinstance(raw, dict) else {}
    return _by_hand_cache['rows']


def line(profile: dict) -> str:
    if not isinstance(profile, dict):
        return ''
    row = _by_hand().get(str(profile.get('base_id') or '').upper())
    if isinstance(row, dict) and row.get('name') == profile.get('name') and isinstance(row.get('wits'), str):
        return row['wits']
    if profile.get('profession') in NO_WITS:
        return ''
    job = JOBS.get(K.norm_profession(profile.get('profession')), '')
    schooling = profile.get('education')
    if not job and isinstance(schooling, int) and schooling >= WELL_READ:
        return 'well read'
    return job
