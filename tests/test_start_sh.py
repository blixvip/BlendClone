import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
START = ROOT / 'start.sh'

TOOLS = ['dirname', 'sed', 'seq', 'sleep', 'mkdir', 'nohup', 'touch', 'cat']


def _assert_start_exists():
    assert START.exists(), f'{START} is missing'


def _link_tools(bin_dir):
    bin_dir.mkdir(parents=True, exist_ok=True)
    for name in TOOLS:
        found = shutil.which(name)
        assert found, f'{name} not found on this machine'
        os.symlink(found, bin_dir / name)


def _write_exec(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('#!/bin/sh\n' + body + '\n', encoding='utf-8')
    path.chmod(0o755)


def test_start_sh_is_lf_and_valid_bash():
    _assert_start_exists()
    data = START.read_bytes()
    assert b'\r' not in data
    bash = shutil.which('bash')
    if bash is None:
        pytest.skip('bash not available')
    result = subprocess.run([bash, '-n', str(START)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_start_sh_mirrors_start_ps1_contract():
    _assert_start_exists()
    text = START.read_text(encoding='utf-8')
    assert 'PORT=4331' in text
    assert '/api/health' in text
    assert '"blendremake"' in text
    assert 'requirements.lock.txt' in text
    assert 'python3.12 -m venv .venv' in text
    assert 'logs/server.log' in text
    assert 'xdg-open' in text and 'open "$URL"' in text


def test_start_sh_second_run_only_opens_browser(tmp_path):
    _assert_start_exists()
    bash = shutil.which('bash')
    if bash is None:
        pytest.skip('bash not available')
    work = tmp_path / 'clone'
    work.mkdir()
    (work / 'start.sh').write_bytes(START.read_bytes())
    (work / 'requirements.lock.txt').write_text('', encoding='utf-8')
    _write_exec(work / '.venv' / 'bin' / 'python', 'echo "$@" >> "$PWD/python-calls.txt"')
    (work / '.venv' / '.deps-installed').write_text('', encoding='utf-8')
    stubs = tmp_path / 'stubs'
    _write_exec(stubs / 'curl', "echo '{\"app\": \"blendremake\"}'")
    opened = tmp_path / 'opened.txt'
    _write_exec(stubs / 'open', f'echo "$@" >> "{opened}"')
    _link_tools(stubs)

    result = subprocess.run([bash, str(work / 'start.sh')], capture_output=True, text=True,
                            env={'PATH': str(stubs)})
    assert result.returncode == 0, result.stderr
    assert 'http://127.0.0.1:4331' in opened.read_text(encoding='utf-8')
    assert not (work / 'python-calls.txt').exists(), 'second run must not start uvicorn'
    assert not (work / 'logs').exists()


def test_start_sh_fails_clearly_without_curl(tmp_path):
    _assert_start_exists()
    bash = shutil.which('bash')
    if bash is None:
        pytest.skip('bash not available')
    work = tmp_path / 'clone'
    work.mkdir()
    (work / 'start.sh').write_bytes(START.read_bytes())
    tools = tmp_path / 'tools'
    _link_tools(tools)
    assert not (tools / 'curl').exists()

    result = subprocess.run([bash, str(work / 'start.sh')], capture_output=True, text=True,
                            env={'PATH': str(tools)})
    assert result.returncode != 0
    assert 'curl is required' in result.stderr
