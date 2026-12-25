import pytest

from app.anatomy import BUILDERS, expand_assets
from app.models import Plan


def plan_with(*objects):
    return Plan.model_validate({
        'title': 'Asset ids', 'summary': '', 'limitations': [],
        'materials': [{'id': 'grey', 'color': '#808080'}],
        'shots': [{'name': 'one', 'start': 0, 'end': 1, 'description': '', 'camera': {}, 'lights': [{'location': [0, 0, 5]}],
                   'objects': list(objects)}],
    })


def asset(id, kind='skin_section'):
    return {'id': id, 'kind': 'asset', 'asset': kind}


@pytest.mark.parametrize('kind', sorted(BUILDERS))
@pytest.mark.parametrize('length', [1, 41, 49, 60])
def test_long_asset_ids_keep_every_child_distinct(kind, length):
    parent = ('skin_cutaway_with_embedded_splinter_cross_section' + '_' + 'x' * 60)[:length]
    names = [child.id for child in BUILDERS[kind](7)]
    objects = expand_assets(plan_with(asset(parent, kind))).shots[0].objects
    children = objects[1:]
    assert objects[0].id == parent
    assert len({child.id for child in children}) == len(names)
    assert all(child.parent == parent for child in children)
    assert all(child.id.endswith('_' + name) for child, name in zip(children, names, strict=True))


def test_short_asset_ids_are_prefixed_in_full():
    names = [child.id for child in BUILDERS['finger'](7)]
    children = expand_assets(plan_with(asset('tip', 'finger'))).shots[0].objects[1:]
    assert [child.id for child in children] == ['tip_' + name for name in names]


def test_assets_that_trim_to_the_same_prefix_do_not_collide():
    objects = expand_assets(plan_with(asset('a' * 59 + '1'), asset('a' * 59 + '2'))).shots[0].objects
    assert len({obj.id for obj in objects}) == len(objects)


def test_child_does_not_take_the_id_of_a_planned_object():
    name = BUILDERS['splinter'](7)[0].id
    taken = {'id': 'wood_' + name, 'kind': 'cube'}
    objects = expand_assets(plan_with(asset('wood', 'splinter'), taken)).shots[0].objects
    assert len({obj.id for obj in objects}) == len(objects)
    assert objects[-1].id == taken['id'] and objects[-1].kind == 'cube'
