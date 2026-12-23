import json
import os
import pathlib
import subprocess
import sys
import typing

import pytest
import yaml

from knowit import api
from knowit.__main__ import main
from knowit.pathcheck import MINIMAL_MKV

VIDEO = 'tests/data/videos/test1.mkv'


def run_cli(*args: str, **env: str) -> subprocess.CompletedProcess[str]:
    """Run the CLI in a new process, because logging keeps the stream that exists at import time."""
    return subprocess.run(
        [sys.executable, '-m', 'knowit', '-p', 'enzyme', *args],
        capture_output=True,
        encoding='utf-8',
        env={**os.environ, **env},
        check=False,
    )


@pytest.fixture
def broken_video(tmp_path: pathlib.Path) -> str:
    path = tmp_path / 'broken.mkv'
    path.write_bytes(b'not a matroska file')
    return str(path)


@pytest.fixture
def unknown_values(monkeypatch: pytest.MonkeyPatch) -> dict[str, typing.Any]:
    """Make every file report the same unknown values."""
    unknown = {'video codec': {'X_NEW': 'movie.mkv'}}

    def know(video_path: str, context: dict[str, typing.Any]) -> dict[str, typing.Any]:
        context['report'].update(unknown)
        return {'path': video_path}

    monkeypatch.setattr(api, 'know', know)
    return unknown


def test_json_output_has_only_data() -> None:
    # When
    result = run_cli(VIDEO)

    # Then
    assert result.returncode == 0
    assert json.loads(result.stdout)['path'] == VIDEO
    assert result.stderr == ''


def test_yaml_output_has_only_data() -> None:
    # When
    result = run_cli('-y', VIDEO)

    # Then
    assert list(yaml.safe_load(result.stdout)) == [VIDEO]
    assert result.stderr == ''


def test_provider_error_goes_to_stderr(broken_video: str) -> None:
    # When
    result = run_cli(broken_video, VIDEO)

    # Then
    assert result.returncode == 1
    assert json.loads(result.stdout)['path'] == VIDEO
    assert 'Please report this problem at' in result.stderr
    assert broken_video in result.stderr


def test_debug_messages_go_to_stderr() -> None:
    # When
    result = run_cli('--debug', VIDEO)

    # Then
    assert json.loads(result.stdout)['path'] == VIDEO
    assert result.stderr


def test_bug_report_goes_to_stdout() -> None:
    # When
    result = run_cli('--bug-report', '--bug-report-output', '-', VIDEO)

    # Then
    assert isinstance(yaml.safe_load(result.stdout), dict)


def test_bug_report_goes_to_stdout_when_the_file_cannot_be_written(tmp_path: pathlib.Path) -> None:
    # When
    result = run_cli('--bug-report', '--bug-report-output', str(tmp_path), VIDEO)

    # Then
    assert isinstance(yaml.safe_load(result.stdout), dict)
    assert 'Could not write the bug report' in result.stderr


def test_bug_report_to_a_file_writes_nothing_to_stdout(tmp_path: pathlib.Path) -> None:
    # When
    result = run_cli('--bug-report', '--bug-report-output', str(tmp_path / 'report.yml'), VIDEO)

    # Then
    assert result.returncode == 0
    assert result.stdout == ''
    assert 'Bug report written to' in result.stderr


def test_collect_writes_nothing_to_stdout(tmp_path: pathlib.Path) -> None:
    # When
    result = run_cli('--collect', '-o', str(tmp_path / 'library.jsonl'), VIDEO)

    # Then
    assert result.returncode == 0
    assert result.stdout == ''
    assert 'Files: 1, captured: 1' in result.stderr


@pytest.mark.parametrize(
    ('args', 'expected'),
    [
        ([], 'usage:'),
        (['--version'], 'providers:'),
        (['--version', 'nothing.mkv'], 'providers:'),
        (['--check-name', 'movie.mkv'], 'enzyme: ok'),
    ],
)
def test_information_goes_to_stdout(args: list[str], expected: str) -> None:
    # When
    result = run_cli(*args)

    # Then
    assert result.returncode == 0
    assert expected in result.stdout


def test_report_writes_only_the_final_mapping_to_stdout(
    unknown_values: dict[str, typing.Any], capsys: pytest.CaptureFixture[str], tmp_path: pathlib.Path
) -> None:
    # Given
    # The main loop also shows the unknown values after each 20 files.
    for index in range(20):
        (tmp_path / f'{index}.mkv').touch()

    # When
    code = main(['--report', str(tmp_path)])

    # Then
    assert code == 0
    assert json.loads(capsys.readouterr().out) == unknown_values


def test_report_without_unknown_values_writes_nothing_to_stdout() -> None:
    # When
    result = run_cli('--report', 'tests/data/videos/test2.mkv')

    # Then
    assert result.stdout == ''
    assert 'Parsing: tests/data/videos/test2.mkv' in result.stderr
    assert 'knows everything' in result.stderr


def test_exit_code_is_0_for_a_folder_without_videos(tmp_path: pathlib.Path) -> None:
    # When
    result = run_cli(str(tmp_path))

    # Then
    assert result.returncode == 0
    assert result.stdout == ''


def test_missing_path_gives_exit_code_1() -> None:
    # When
    result = run_cli('nothing.mkv')

    # Then
    assert result.returncode == 1
    assert result.stdout == ''
    assert result.stderr == 'No such file or folder: nothing.mkv\n'


def test_missing_path_does_not_stop_the_other_files() -> None:
    # When
    result = run_cli('nothing.mkv', VIDEO)

    # Then
    assert result.returncode == 1
    assert json.loads(result.stdout)['path'] == VIDEO
    assert 'nothing.mkv' in result.stderr


def test_no_provider_gives_exit_code_1(tmp_path: pathlib.Path) -> None:
    # Given
    text_file = tmp_path / 'movie.txt'
    text_file.touch()

    # When
    result = run_cli(str(text_file))

    # Then
    assert result.returncode == 1
    assert result.stdout == ''
    assert result.stderr == f'No provider can read {text_file}\n'


def test_report_of_a_broken_file_gives_exit_code_1(broken_video: str) -> None:
    # When
    result = run_cli('--report', broken_video)

    # Then
    assert result.returncode == 1
    assert 'knows everything' not in result.stderr


def test_jsonl_writes_one_line_for_each_file(tmp_path: pathlib.Path) -> None:
    # Given
    names = {'movie.mkv', 'Amélie 日本.mkv'}
    for name in names:
        (tmp_path / name).write_bytes(MINIMAL_MKV)

    # When
    result = run_cli('--jsonl', str(tmp_path))

    # Then
    assert result.returncode == 0
    lines = result.stdout.splitlines()
    assert {pathlib.Path(json.loads(line)['path']).name for line in lines} == names
    assert len(lines) == len(names)
    assert not any('": ' in line for line in lines)


def test_jsonl_writes_the_report_on_one_line(
    unknown_values: dict[str, typing.Any], capsys: pytest.CaptureFixture[str]
) -> None:
    # When
    main(['--jsonl', '--report', VIDEO])

    # Then
    lines = capsys.readouterr().out.splitlines()
    assert [json.loads(line) for line in lines] == [unknown_values]


def test_jsonl_and_yaml_are_a_usage_error() -> None:
    # When
    result = run_cli('--jsonl', '-y', VIDEO)

    # Then
    assert result.returncode == 2
    assert 'not allowed with' in result.stderr


def test_output_to_a_pipe_is_utf8(tmp_path: pathlib.Path) -> None:
    # Given
    video = tmp_path / 'Amélie 日本 🎬.mkv'
    video.write_bytes(MINIMAL_MKV)

    # When
    # Python 3.15 uses UTF-8 by default. An older Python on Windows uses the encoding of the system.
    result = run_cli(str(video), PYTHONIOENCODING='cp1252')

    # Then
    assert json.loads(result.stdout)['path'] == str(video)


def test_output_to_a_pipe_escapes_an_invalid_file_name() -> None:
    # Given
    # On Linux, a file name that is not UTF-8 gives such a character. macOS does not permit the file.
    code = r"from knowit.__main__ import emit; emit('bad\udce9.mkv')"

    # When
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, encoding='utf-8', check=False)

    # Then
    assert result.stdout == 'bad\\udce9.mkv\n'


def test_closed_pipe_stops_the_run() -> None:
    # Given
    process = subprocess.Popen(
        [sys.executable, '-m', 'knowit', '-p', 'enzyme', '--jsonl', VIDEO, 'tests/data/videos/test2.mkv'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    assert process.stdout and process.stderr

    # When
    process.stdout.close()
    with process.stderr:
        messages = process.stderr.read().splitlines()

    # Then
    assert process.wait() == 1
    assert len(messages) == 1
    assert messages[0].startswith('Could not write to stdout')
