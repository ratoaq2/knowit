"""Types for the result of know().

Use them with a cast: ``info = typing.cast(MediaMetadata, know('movie.mkv'))``.
Every key is optional, because each provider gives a different set of keys.
A value is ``typing.Any`` when its type changes: a quantity is a pint quantity or a plain
number, and some properties give one value or a list.
"""

import typing
from datetime import timedelta
from decimal import Decimal

import babelfish


class VideoTrack(typing.TypedDict, total=False):
    """Properties of a video track."""

    id: int
    name: str
    language: babelfish.Language
    duration: timedelta
    size: typing.Any
    width: typing.Any
    height: typing.Any
    scan_type: str
    aspect_ratio: Decimal
    pixel_aspect_ratio: Decimal
    resolution: str
    frame_rate: typing.Any
    bit_rate: typing.Any
    bit_depth: typing.Any
    codec: str
    profile: str
    profile_level: str
    profile_tier: str
    encoder: str
    hdr_format: typing.Any
    media_type: str
    forced: bool
    default: bool
    enabled: bool


class AudioTrack(typing.TypedDict, total=False):
    """Properties of an audio track."""

    id: int
    name: str
    language: babelfish.Language
    duration: timedelta
    size: typing.Any
    codec: typing.Any
    profile: typing.Any
    channels_count: typing.Any
    channels: str | Decimal
    bit_depth: typing.Any
    bit_rate: typing.Any
    bit_rate_mode: typing.Any
    sampling_rate: typing.Any
    compression: typing.Any
    commentary: bool
    forced: bool
    default: bool
    enabled: bool


class SubtitleTrack(typing.TypedDict, total=False):
    """Properties of a subtitle track."""

    id: int
    name: str
    language: babelfish.Language
    hearing_impaired: bool
    closed_caption: bool
    format: str
    commentary: bool
    forced: bool
    default: bool
    enabled: bool


class MediaMetadata(typing.TypedDict, total=False):
    """Properties of a media file, and its tracks."""

    title: str
    path: str
    duration: timedelta
    size: typing.Any
    bit_rate: typing.Any
    container: str
    video: list[VideoTrack]
    audio: list[AudioTrack]
    subtitle: list[SubtitleTrack]
    provider: typing.Mapping[str, typing.Any]
