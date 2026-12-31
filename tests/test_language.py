import typing

import babelfish
import pytest

from knowit.properties import Language

# Issue #219: mediainfo gave a mapping as language, and babelfish called `.split('-')` on it.
MAPPING = {'String': 'en', 'String1': 'English'}


@pytest.mark.parametrize(
    'value',
    [
        MAPPING,
        {'String': 'en', 'String1': 'English', 'String2': 'eng'},
        {},
        ['en', 'fr', 'de'],
        ['en'],
        7,
    ],
    ids=repr,
)
def test_language_handles_non_string_values(context: dict[str, typing.Any], value: typing.Any) -> None:
    # Given
    sut = Language('Language', description='audio language')

    # When
    actual = sut.extract_value({'Language': value}, context)

    # Then
    assert actual == babelfish.Language('und')


def test_language_reports_non_string_values(context: dict[str, typing.Any]) -> None:
    # Given
    sut = Language('Language', description='audio language')
    report: dict[str, typing.Any] = {}
    context['report'] = report
    context['path'] = 'video.mkv'

    # When
    sut.extract_value({'Language': MAPPING}, context)

    # Then: an unhashable value is keyed by its representation instead of by itself
    assert report == {'audio language': {repr(MAPPING): 'video.mkv'}}


@pytest.mark.parametrize(
    'value,expected',
    [
        ('en', babelfish.Language('eng')),
        ('eng', babelfish.Language('eng')),
        ('deu', babelfish.Language('deu')),
        ('ENG', babelfish.Language('eng')),
        ('fre', babelfish.Language('fra')),
        ('FRE', babelfish.Language('fra')),
        ('Ger', babelfish.Language('deu')),
        ('pt-BR', babelfish.Language('por', 'BR')),
        ('zh-Hans', babelfish.Language('zho', script='Hans')),
        ('zh-Hans-CN', babelfish.Language('zho', 'CN', 'Hans')),
        ('zh-CN-Hans', babelfish.Language('zho', 'CN', 'Hans')),
        ('English', babelfish.Language('eng')),
        ('yue', babelfish.Language('yue')),
        ('ca-valencia', babelfish.Language('cat')),
        ('en-US-x-foo', babelfish.Language('eng')),
        ('x-foo', babelfish.Language('und')),
        ('invalid', babelfish.Language('und')),
    ],
    ids=repr,
)
def test_language_still_handles_string_values(
    context: dict[str, typing.Any], value: str, expected: babelfish.Language
) -> None:
    # Given
    sut = Language('Language', description='audio language')

    # When
    actual = sut.extract_value({'Language': value}, context)

    # Then
    assert actual == expected


@pytest.mark.parametrize(
    'track,expected',
    [
        ({'language_ietf': 'pt-BR', 'language': 'por'}, babelfish.Language('por', 'BR')),
        ({'language_ietf': 'pt-BR'}, babelfish.Language('por', 'BR')),
        ({'language': 'por'}, babelfish.Language('por')),
        ({}, babelfish.Language('eng')),
    ],
    ids=repr,
)
def test_language_default_applies_only_without_a_value(
    context: dict[str, typing.Any], track: dict[str, str], expected: babelfish.Language
) -> None:
    # Given
    sut = Language('language_ietf', 'language', default='eng', description='audio language')

    # When
    actual = sut.extract_value(track, context)

    # Then
    assert actual == expected
