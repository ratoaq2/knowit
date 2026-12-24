import typing

import pytest

from knowit import AudioTrack, KnowitException, MediaMetadata, SubtitleTrack, VideoTrack, know
from knowit.api import _provider_map, loaded_providers
from knowit.config import Config
from tests import JsonMedia, Media, id_func, mediafiles

TRACK_TYPES: dict[str, type] = {
    'general': MediaMetadata,
    'video': VideoTrack,
    'audio': AudioTrack,
    'subtitle': SubtitleTrack,
}

#: Keys of the general track that come from the provider code, not from the mapping.
GENERAL_KEYS = {'path', 'container', 'size', 'video', 'audio', 'subtitle', 'provider'}


def public_keys(config: Config, track_type: str) -> set[str]:
    """Return the keys that the providers can give for a track type."""
    keys = set(GENERAL_KEYS) if track_type == 'general' else set()
    for provider_cls in _provider_map.values():
        provider = provider_cls(config, None)
        properties = provider.mapping[track_type]
        rules = provider.rules.get(track_type, {})
        # A property is None when a rule gives the value.
        keys.update(name for name, prop in properties.items() if not (prop and prop.private))
        keys.update(name for name, rule in rules.items() if not rule.private)
    return keys


def check_values(values: typing.Mapping[str, typing.Any], result_type: type) -> None:
    """Check that each value has the type that the result type gives."""
    hints = typing.get_type_hints(result_type)
    for key, value in values.items():
        hint = hints[key]
        if hint is typing.Any:
            continue
        if key in ('video', 'audio', 'subtitle'):
            for track in value:
                check_values(track, TRACK_TYPES[key])
            continue
        expected = dict if key == 'provider' else hint
        assert isinstance(value, expected), f'{result_type.__name__}.{key}: {value!r} is not {hint}'


@pytest.mark.parametrize('track_type', TRACK_TYPES)
def test_result_types_have_the_keys_of_the_providers(config: Config, track_type: str) -> None:
    # Then
    assert set(TRACK_TYPES[track_type].__annotations__) == public_keys(config, track_type)


@pytest.mark.parametrize('provider', _provider_map)
@pytest.mark.parametrize('media', mediafiles.get_real_media(''), ids=id_func)
def test_values_of_real_media_have_the_declared_type(media: Media, provider: str) -> None:
    # Given
    if not loaded_providers()[provider]:
        pytest.skip(f'{provider} is not installed')

    # When
    try:
        actual = know(media.video_path, {'provider': provider})
    except KnowitException:
        if provider != 'enzyme':
            raise
        pytest.skip('enzyme cannot read this file')

    # Then
    assert actual
    check_values(actual, MediaMetadata)


@pytest.mark.parametrize(
    'media', [media for provider in _provider_map for media in mediafiles.get_json_media(provider)], ids=id_func
)
def test_values_of_provider_data_have_the_declared_type(
    request: pytest.FixtureRequest, media: JsonMedia, options: dict[str, typing.Any]
) -> None:
    # Given
    request.getfixturevalue(media.provider_name)[media.video_path] = media.input_data

    # When
    actual = know(media.video_path, options)

    # Then
    check_values(actual, MediaMetadata)
