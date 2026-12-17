"""First start on Mantella Remake: what is switched on, and that the player's own choices are kept."""
import sys
from types import SimpleNamespace as Fake

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else '.')
from living_world import first_setup  # noqa: E402

failures = 0


def check(name, passed):
    global failures
    failures += not passed
    print('PASS' if passed else 'FAIL', name)


def config(events, **ticked):
    actions = [Fake(identifier='mantella_mlww_trade', name='Trade'), Fake(identifier='mantella_npc_follow', name='Follow')]
    return Fake(all_actions=actions, definitions=Fake(get_int_value=lambda _: events,
                                                      get_string_list_value=lambda name: ticked[name.removeprefix('actions_')]))


allowed = lambda action, kind: kind != 'radiant'
on_group = lambda cfg, first=True, known=(): first_setup.values_for(cfg, first_setup.new_actions(cfg, list(known)), ['group', 'radiant'], allowed, first)
values = on_group(config(5, group=['Follow'], radiant=[]))
check('thoughts, reflections and actions are switched on', all(values[k] is True for k in first_setup.WANTED))
check('our actions join the ones already on', values['actions_group'] == ['Follow', 'Trade'])
check('a kind of talk an action is not made for is left alone', 'actions_radiant' not in values)
check('an action of somebody else that is off stays off', 'actions_group' not in on_group(config(5, group=['Trade'], radiant=[])))
check('more events per line than we need are kept', 'max_count_events' not in on_group(config(40, group=['Trade'], radiant=[])))
check('an action switched off later stays off', first_setup.new_actions(config(5), ['mantella_mlww_trade']) == [])
later = on_group(config(5, group=[], radiant=[]), first=False)
check('a module added later gets its actions, and nothing else is touched', later == {'actions_group': ['Trade']})
for name in ('mantella_osla_arouse', 'mantella_mae_scene_pace', 'mantella_npc_undress'):
    check(f'{name} is ours', name.startswith(first_setup.OWN_ACTIONS))
sys.exit(bool(failures))
