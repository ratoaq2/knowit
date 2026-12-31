import pickle
import typing

import pytest

from knowit import KnowitException, know
from knowit.config import Config
from knowit.providers.enzyme import EnzymeProvider

from . import JsonMedia, Media, assert_expected, id_func, mediafiles


@pytest.mark.parametrize('media', mediafiles.get_json_media('enzyme'), ids=id_func)
def test_enzyme_provider(enzyme: dict[str, typing.Any], media: JsonMedia, options: dict[str, typing.Any]) -> None:
    # Given
    enzyme[media.video_path] = media.input_data

    # When
    actual = know(media.video_path, options)

    # Then
    assert_expected(media.expected_data, actual, options)
    assert pickle.loads(pickle.dumps(actual)) == actual


@pytest.mark.parametrize('media', mediafiles.get_real_media('enzyme'), ids=id_func)
def test_enzyme_provider_real_media(media: Media, options: dict[str, typing.Any]) -> None:
    # Given
    options['provider'] = 'enzyme'
    options['fail_on_error'] = False

    # When
    if not media.expected_data:
        with pytest.raises(KnowitException):
            know(media.video_path, options)
    else:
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
    assert EnzymeProvider(config).accepts(path) is expected


@pytest.mark.parametrize(
    ('raw', 'aspect_ratio', 'pixel_aspect_ratio', 'resolution'),
    [
        pytest.param({'width': 1920, 'height': 1080}, '1.778', '1.0', '1080p', id='no display size'),
        pytest.param(
            {'width': 1024, 'height': 576, 'display_width': 1354}, '2.351', '1.322', '1080p', id='only a display width'
        ),
        pytest.param(
            {'width': 720, 'height': 576, 'display_width': 1047, 'display_height': 576},
            '1.818',
            '1.454',
            '576p',
            id='PAL TV',
        ),
        pytest.param(
            {'width': 1440, 'height': 1080, 'display_width': 16, 'display_height': 9, 'display_unit': 3},
            '1.778',
            '1.333',
            '1080p',
            id='display size as a ratio',
        ),
        pytest.param(
            {'width': 1920, 'height': 1080, 'display_unit': 4},
            None,
            None,
            '1080p',
            id='ffmpeg does not know the pixel aspect ratio',
        ),
        pytest.param(
            {'width': 1920, 'height': 1080, 'display_width': 1920, 'display_height': 800, 'crop': {'top': 140}},
            None,
            None,
            '1080p',
            id='cropped black bars',
        ),
        pytest.param(
            {'width': 1920, 'height': 1080, 'display_width': 1920, 'display_height': 540, 'stereo_mode': 3},
            None,
            None,
            '1080p',
            id='3D with the display size of one eye',
        ),
    ],
)
def test_aspect_ratio(
    enzyme: dict[str, typing.Any],
    options: dict[str, typing.Any],
    raw: dict[str, typing.Any],
    aspect_ratio: str | None,
    pixel_aspect_ratio: str | None,
    resolution: str,
) -> None:
    # Given
    enzyme['video.mkv'] = {'info': {}, 'video_tracks': [{'number': 1, **raw}]}

    # When
    video = know('video.mkv', options)['video'][0]

    # Then
    actual = [video.get(name) for name in ('aspect_ratio', 'pixel_aspect_ratio')]
    assert [value and str(value) for value in actual] == [aspect_ratio, pixel_aspect_ratio]
    assert video['resolution'] == resolution


def test_sampling_rate_of_he_aac_is_the_output_rate(
    enzyme: dict[str, typing.Any], options: dict[str, typing.Any]
) -> None:
    # Given
    track = {'number': 1, 'sampling_frequency': 24000.0, 'output_sampling_frequency': 48000.0}
    enzyme['video.mkv'] = {'info': {}, 'audio_tracks': [track]}

    # When
    audio = know('video.mkv', {**options, 'no_units': True})['audio'][0]

    # Then
    assert audio['sampling_rate'] == 48000
