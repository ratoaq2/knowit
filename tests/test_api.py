import pathlib

import pytest

from knowit import api


@pytest.fixture(autouse=True)
def clean_api(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, 'available_providers', {})
    api._build_config.cache_clear()


def codec_name(config_path: pathlib.Path, *, force: bool = False) -> str:
    api.initialize({'config': config_path}, force=force)
    name: str = api.available_providers['mediainfo'].config.VideoCodec['X'].default
    return name


def write_config(path: pathlib.Path, name: str) -> None:
    path.write_text(
        f'knowledge: {{VideoCodec: {{X: [X]}}}}\nprofiles: {{VideoCodec: {{X: {{default: {name}}}}}}}\n',
        encoding='utf-8',
    )


def test_initialize_parses_the_config_once() -> None:
    # When
    api.initialize()
    api.initialize({})

    # Then
    assert api._build_config.cache_info().misses == 1


def test_initialize_with_force_reads_the_config_again(tmp_path: pathlib.Path) -> None:
    # Given
    config_path = tmp_path / 'config.yml'
    write_config(config_path, 'before')
    assert codec_name(config_path) == 'before'

    # When
    write_config(config_path, 'after')

    # Then
    assert codec_name(config_path, force=True) == 'after'
