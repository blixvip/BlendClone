import zipfile
from pathlib import Path

import pytest
from app.models import Caption, Plan, Timeline, fixture_plan
from app.pipeline import Pipeline

BUNDLED_FONT = Path(__file__).resolve().parents[1] / 'app' / 'fonts' / 'LiberationSans-Bold.ttf'


def test_captioned_export_bundles_the_open_caption_font(tmp_path):
    plan=fixture_plan()
    plan.timeline=Timeline(frame_count=60)
    plan.captions=[Caption(text='Visible words',first_frame=5,end_frame=30)]
    for name in ('remake.blend','plan.json','expanded_plan.json','inventory.json'):
        (tmp_path/name).write_bytes(b'stub')
    (tmp_path/'animation.config.json').write_text('{"folder": "."}',encoding='utf-8')
    Pipeline.package(tmp_path,plan)
    with zipfile.ZipFile(tmp_path/'project.zip') as archive:
        assert archive.read('fonts/LiberationSans-Bold.ttf')==BUNDLED_FONT.read_bytes()


SCENE_FILE = Path(__file__).resolve().parents[1] / 'app' / 'blender_scene.py'


def load_caption_font_file(running_as):
    # blender_scene imports bpy at module level, so pull out only caption_font_file and run it as if it lived at running_as.
    import ast
    tree = ast.parse(SCENE_FILE.read_text(encoding='utf-8'))
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'caption_font_file')
    namespace = {'Path': Path, '__file__': str(running_as)}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(SCENE_FILE), 'exec'), namespace)
    return namespace['caption_font_file']


def test_caption_font_file_falls_back_to_the_bundled_font(tmp_path):
    folder = tmp_path / 'job'
    folder.mkdir()
    assert load_caption_font_file(SCENE_FILE)(folder) == BUNDLED_FONT


def test_caption_font_file_prefers_the_copy_in_the_job_folder(tmp_path):
    copy = tmp_path / 'fonts' / 'LiberationSans-Bold.ttf'
    copy.parent.mkdir()
    copy.write_bytes(b'stub')
    assert load_caption_font_file(SCENE_FILE)(tmp_path) == copy


def test_caption_font_file_reports_a_shipped_script_without_a_font(tmp_path):
    # rebuild.py copied somewhere without app/fonts beside it and no fonts/ in the job folder.
    shipped = tmp_path / 'rebuild.py'
    shipped.write_text('', encoding='utf-8')
    with pytest.raises(ValueError, match='Liberation Sans Bold is missing'):
        load_caption_font_file(shipped)(tmp_path / 'job')


def test_captions_are_frame_bounded_and_survive_scene_roundtrip():
    plan=fixture_plan()
    plan.timeline=Timeline(frame_count=60)
    plan.captions=[Caption(text='Visible words',first_frame=5,end_frame=30)]
    loaded=Plan.model_validate_json(plan.model_dump_json())
    assert loaded.captions[0].first_frame==5
    assert loaded.captions[0].end_frame==30


@pytest.mark.parametrize('first,end',[(0,61),(30,30),(40,30)])
def test_captions_cannot_outlive_or_reverse_the_timeline(first,end):
    plan=fixture_plan()
    plan.timeline=Timeline(frame_count=60)
    plan.captions=[Caption(text='Visible words',first_frame=first,end_frame=end)]
    with pytest.raises(ValueError,match='caption'):
        Plan.model_validate(plan.model_dump())
