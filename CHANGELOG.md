# Changelog

The notes for older versions are in the [GitHub releases](https://github.com/ratoaq2/knowit/releases).

## Unreleased

- The enzyme provider now gives `aspect_ratio` and `pixel_aspect_ratio` for a video, and `sampling_rate` and
  `bit_depth` for audio.
- The mkvmerge and enzyme providers now read `.mk3d` and `.webm` files. The enzyme provider now also reads `.mka`
  and `.mks` files. When knowit has only enzyme, a damaged file of these types now raises `KnowitException`, as a
  `.mkv` file does. Before, `know()` returned `{}`.
- Fix: with enzyme, `resolution` now uses the display size. Before, a video of 1024x576 that a player shows as
  1354x576 was `576p`, not `1080p`.
- Fix: with all providers, `resolution` is no longer one step too high for SD video with TV pixel aspect ratios
  (16:11 and 40:33) or for a height such as 1088. Before, a 720x576 video with 16:11 pixels was `720p`, not `576p`.
- Fix: an uppercase 3-letter language code, such as `FRE` or `GER`, is no longer `und`.

## 0.9.1

- knowit now works with babelfish 0.7 and enzyme 0.6. babelfish 0.6.1 and enzyme 0.5.2 still work.
  knowit now needs trakit 0.7.2 or newer.
- With enzyme 0.6, the enzyme provider gives the region and the script of a language, for example `pt-BR`.
- Fix: a language such as `zh-Hans-CN` is no longer `und` with babelfish 0.6.
- Fix: a language that has only a 3-letter ISO 639-3 code, such as `yue`, is no longer `und`.
- Fix: a language tag that babelfish cannot read, such as `ca-valencia`, now gives its language, not `und`.

## 0.9.0

- **Breaking**: the `knowit` command now writes only data to stdout. Messages, progress, and errors go to
  stderr. Thus `knowit movie.mkv | jq .video` and `knowit -y movie.mkv > movie.yml` work. The lines
  `For: <path>` and `Knowit <version> found:` are gone. A script that reads the `For:` line must use the
  `path` value of the data. The Python API does not change.
- **Breaking**: the `knowit` command now exits with code 1 when a path does not exist, or when knowit cannot
  read a file. It writes a message to stderr, not the help or `{}`, and continues with the other files. Before,
  the exit code was 0. A script that reads a folder with some bad files now sees code 1. `--collect`,
  `--bug-report`, and `--check-name` still give 0.
- For a folder with no videos, knowit writes nothing. Before, it showed the help.
- `--version` always shows the version, also when you give a path.
- New `--jsonl` option. It writes one JSON object on one line for each file.
- The output to a pipe or a file is now always UTF-8. Before, it used the system encoding on Windows with
  Python 3.14 or older, and a name such as `Amélie.mkv` was wrong in `jq`.
- knowit now stops when the reader closes the pipe, for example `knowit --jsonl /medias | head -1`. Before, it
  continued to read all the files. It writes a message to stderr and exits with code 1.
- New types `MediaMetadata`, `VideoTrack`, `AudioTrack`, and `SubtitleTrack` for the result of `know()`. Use them
  with `typing.cast`. The signature of `know()` does not change.
- `know()` is faster when one program reads many files. It now parses the configuration one time, not for each file.
  To read a changed config file again, call `initialize(context, force=True)`.

## 0.8.2

- The mediainfo provider works again with pymediainfo 8.0. It failed to load with the error
  `_get_library_paths() takes 0 positional arguments but 1 was given`. knowit now uses only the public
  pymediainfo API, so a new pymediainfo release is less likely to break it.

## 0.8.1

- The ffmpeg provider no longer fails on a file with a ratio that has a zero denominator, for example a
  single-frame image track with the frame rate `1/0`. knowit reports the value as invalid and describes
  the rest of the file.
- The Docker image now uses Python 3.15.

## 0.8.0

- knowit has a logo and a new tagline: "Know your media". The README is clearer for new users, and the new
  [usage details](docs/usage.md) page gives all the options, the profiles, and the Python API.
- knowit now supports Python 3.15. Python 3.10 is not supported anymore.

## 0.7.1

- The Docker image now installs the `pint` extra. The values show with units, for example `31.76 MB`.
- New `--collect` mode. It writes the output of every provider for each file of a media library, to help
  improve knowit. Titles are masked. A stopped scan continues where it stopped. `--deep` also reads the
  HDR10+ and Dolby Vision data of the first video frames with ffprobe.
- A redacted `--bug-report` now keeps the technical ffprobe tags, such as the track language. Before, it
  masked them with the titles.
- A redacted `--bug-report` now masks the mediainfo encoder version, for example `x265 - 3.3+4-group`.
  A custom encoder build can put the name of a release group in it.
- A redacted `--bug-report` now masks the Matroska segment and track uids, and the encoding, tagging, and
  file dates. Before, they could identify the file.
- A redacted `--bug-report` now masks the enzyme track names and chapter names. Before, a title in these
  names stayed readable.
- A redacted `--bug-report` now masks the path in the error messages of the backends, and the folder of
  the last file of a Blu-ray playlist (mediainfo `FolderName_Last`).
- A redacted `--bug-report` now masks the non-ascii letters and digits, for example a title in Cyrillic or
  Japanese. Before, they stayed readable in the titles and in the path.
- mediainfo now gives the video codec, the audio codec, and the subtitle format of MP4, MPEG-TS, and
  Blu-ray files. Before, they were empty for codec ids such as `hev1`, `mp4a-40-2`, and `36`.
- New HDR formats `HDR10+` and `HDR Vivid` (mediainfo). New audio codec `DTS:X` (mediainfo and ffmpeg),
  also for IMAX Enhanced audio. ffmpeg now gives Dolby Atmos and the DTS-HD MA profile.
- ffmpeg now gives the video bit depth of HEVC files, for example `10 bit`. Before, it was empty.
- mkvmerge now gives the track name, the subtitle format, and the hearing impaired flag of subtitles.
  Before, they were empty. Thus the guesses from the track name, such as `pt-BR` or SDH, also work now.
- enzyme now gives the subtitle format, for example `SUBRIP` or `PGS`. Before, it was empty.
- enzyme now gives `en` for a track without a language element. This is the Matroska default. Before, the
  language was empty.
- New `commentary` property for audio and subtitle tracks. It comes from the commentary flag (ffmpeg,
  mkvmerge) or from the track name (all providers).

- When ffprobe, mediainfo, or mkvmerge fails, the error now shows the message of the backend, not only the
  exit status. ([#44](https://github.com/ratoaq2/knowit/issues/44))
- A language value that is not a string no longer stops the analysis of the file. knowit reports it and
  uses `und`. ([#219](https://github.com/ratoaq2/knowit/issues/219))
- When mediainfo cannot open a file, knowit now raises a provider error with a clear message. If the name
  is not ascii and the locale is not UTF-8, the message tells you to set `LANG=C.UTF-8`.
  ([#200](https://github.com/ratoaq2/knowit/issues/200))
