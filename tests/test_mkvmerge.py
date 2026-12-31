import pickle
import typing

import pytest

from knowit import know
from knowit.config import Config
from knowit.providers.mkvmerge import MkvMergeProvider

from . import JsonMedia, Media, assert_expected, id_func, mediafiles


@pytest.mark.parametrize('media', mediafiles.get_json_media('mkvmerge'), ids=id_func)
def test_mkvmerge_provider(mkvmerge: dict[str, typing.Any], media: JsonMedia, options: dict[str, typing.Any]) -> None:
    # Given
    mkvmerge[media.video_path] = media.input_data

    # When
    actual = know(media.video_path, options)

    # Then
    assert_expected(media.expected_data, actual, options)
    assert pickle.loads(pickle.dumps(actual)) == actual


@pytest.mark.parametrize('media', mediafiles.get_real_media('mkvmerge'), ids=id_func)
def test_mkvmerge_provider_real_media(media: Media, options: dict[str, typing.Any]) -> None:
    # Given
    options['provider'] = 'mkvmerge'

    # When
    actual = know(media.video_path, options)

    # Then
    assert_expected(media.expected_data, actual, options)
    assert pickle.loads(pickle.dumps(actual)) == actual


@pytest.mark.parametrize(
    ('path', 'expected'),
    [
        ('video.mkv', True),
        ('video.MKV', True),
        ('video.mk3d', True),
        ('video.webm', True),
        ('audio.mka', True),
        ('subtitle.mks', True),
        ('video.mp4', False),
    ],
)
def test_accepts(config: Config, path: str, expected: bool) -> None:
    assert MkvMergeProvider(config).accepts(path) is expected
