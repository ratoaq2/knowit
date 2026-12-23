import argparse
import io
import json
import logging
import os
import sys
import typing
from argparse import ArgumentParser

import yaml

from knowit import (
    __url__,
    __version__,
    api,
    bugreport,
    collect,
    pathcheck,
)
from knowit.environment import format_section
from knowit.serializer import (
    get_json_encoder,
    get_yaml_dumper,
)
from knowit.utils import recurse_paths

# A program that reads a pipe or a file expects UTF-8. Before Python 3.15, Windows uses the system encoding
# there, for example cp1252. A terminal keeps its encoding (None).
# A media path may hold characters that the encoding does not have. Escape them, do not fail. stderr already
# does this.
if isinstance(sys.stdout, io.TextIOWrapper):
    encoding = None if sys.stdout.isatty() else 'utf-8'
    sys.stdout.reconfigure(encoding=encoding, errors='backslashreplace')

logging.basicConfig(stream=sys.stderr, format='%(message)s')
logging.getLogger('CONSOLE').setLevel(logging.INFO)
logging.getLogger('knowit').setLevel(logging.ERROR)

console = logging.getLogger('CONSOLE')
logger = logging.getLogger('knowit')


def emit(text: str) -> None:
    """Write data to stdout, or exit with code 1 when stdout cannot be written.

    Messages go to stderr through the loggers.
    """
    try:
        print(text, flush=True)
    except OSError as e:
        # For example, `head` closed the pipe, or the disk is full.
        logger.error('Could not write to stdout: %s', e)
        # Python flushes stdout again at exit. Send the rest to devnull, so that it shows no second error.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(1)


def build_argument_parser() -> ArgumentParser:
    """Build the argument parser."""
    opts = ArgumentParser()
    opts.add_argument(
        dest='videopath',
        help='Path to the video to introspect',
        nargs='*',
        type=str,
    )

    provider_opts = opts.add_argument_group('Providers')
    provider_opts.add_argument(
        '-p',
        '--provider',
        dest='provider',
        help='The provider to be used: mediainfo, ffmpeg, mkvmerge or enzyme.',
        type=str,
    )

    output_opts = opts.add_argument_group('Output')
    output_opts.add_argument(
        '--debug',
        action='store_true',
        dest='debug',
        help='Print information for debugging knowit and for reporting bugs.',
    )
    output_opts.add_argument(
        '--report', action='store_true', dest='report', help='Parse media and report all non-detected values'
    )
    format_opts = output_opts.add_mutually_exclusive_group()
    format_opts.add_argument('-y', '--yaml', action='store_true', dest='yaml', help='Display output in yaml format')
    format_opts.add_argument(
        '--jsonl', action='store_true', dest='jsonl', help='Display output in json lines format: one line for each file'
    )
    output_opts.add_argument(
        '-N', '--no-units', action='store_true', dest='no_units', help='Display output without units'
    )
    output_opts.add_argument(
        '-P',
        '--profile',
        dest='profile',
        help='Display values according to specified profile: code, default, human, technical',
        type=str,
    )

    conf_opts = opts.add_argument_group('Configuration')
    conf_opts.add_argument(
        '--mediainfo',
        dest='mediainfo',
        help='The location to search for MediaInfo binaries',
        type=str,
    )
    conf_opts.add_argument(
        '--ffmpeg',
        dest='ffmpeg',
        help='The location to search for ffprobe (FFmpeg) binaries',
        type=str,
    )
    conf_opts.add_argument(
        '--mkvmerge',
        dest='mkvmerge',
        help='The location to search for mkvmerge (MKVToolNix) binaries',
        type=str,
    )

    report_opts = opts.add_argument_group('Bug reporting')
    report_opts.add_argument(
        '--bug-report',
        action='store_true',
        dest='bug_report',
        help='Write a report with the environment and the raw output of every provider, to attach to an issue.',
    )
    report_opts.add_argument(
        '--bug-report-output',
        dest='bug_report_output',
        metavar='FILE',
        help='Where to write the bug report. Use - to write it to the standard output.',
        type=str,
    )
    report_opts.add_argument(
        '--no-redact',
        action='store_true',
        dest='no_redact',
        help='Do not mask titles, file names and tags in the bug report or the collected data.',
    )
    report_opts.add_argument(
        '--check-name',
        dest='check_name',
        metavar='NAME',
        help='Check whether a file name makes a provider fail. No media file is needed.',
        type=str,
    )

    collect_opts = opts.add_argument_group('Collect')
    collect_opts.add_argument(
        '--collect',
        action='store_true',
        dest='collect',
        help='Write the output of every provider for each file, to improve knowit. Use --no-redact to keep titles.',
    )
    collect_opts.add_argument(
        '-o',
        '--collect-output',
        dest='collect_output',
        metavar='FILE',
        help=f'Where to write the collected data, default {collect.DEFAULT_OUTPUT}. A run continues an existing file.',
        type=str,
    )

    collect_opts.add_argument(
        '--deep',
        action='store_true',
        dest='deep',
        help='Also read the first video frames with ffprobe, for HDR10+ and Dolby Vision data. Slower.',
    )

    information_opts = opts.add_argument_group('Information')
    information_opts.add_argument('--version', dest='version', action='store_true', help='Display knowit version.')

    return opts


def knowit(
    video_path: str | os.PathLike[str],
    options: argparse.Namespace,
    context: typing.MutableMapping[str, typing.Any],
) -> typing.Mapping[str, typing.Any]:
    """Read one file and write its metadata. The result is empty when no provider can read the file."""
    context['path'] = video_path
    if options.report:
        console.info('Parsing: %s', video_path)
    info = api.know(video_path, context)
    if info and not options.report:
        emit(dumps(info, options, context))
    return info


def _as_yaml(
    info: typing.Mapping[str, typing.Any],
    context: typing.Mapping[str, typing.Any],
) -> str:
    """Convert info to string using YAML format."""
    data = {info['path']: info} if 'path' in info else info
    return yaml.dump(
        data,
        Dumper=get_yaml_dumper(context),
        default_flow_style=False,
        allow_unicode=True,
        sort_keys=False,
    )


def _as_json(
    info: typing.Mapping[str, typing.Any],
    context: typing.Mapping[str, typing.Any],
    compact: bool = False,
) -> str:
    """Convert info to string using JSON format. The compact format has only one line."""
    return json.dumps(
        info,
        cls=get_json_encoder(context),
        indent=None if compact else 4,
        separators=(',', ':') if compact else None,
        ensure_ascii=False,
    )


def dumps(
    info: typing.Mapping[str, typing.Any],
    options: argparse.Namespace,
    context: typing.Mapping[str, typing.Any],
) -> str:
    """Convert info to string using json or yaml format."""
    if options.yaml:
        return _as_yaml(info, context)
    return _as_json(info, context, compact=options.jsonl)


#: Options that drive the CLI itself and mean nothing to a provider.
CLI_ONLY_OPTIONS = frozenset(
    {
        'videopath',
        'bug_report',
        'bug_report_output',
        'check_name',
        'collect',
        'collect_output',
        'deep',
        'jsonl',
        'no_redact',
        'report',
        'version',
        'yaml',
    }
)


def build_context(options: argparse.Namespace) -> dict[str, typing.Any]:
    """Build the context passed to the api from the command line options."""
    return {k: v for k, v in vars(options).items() if v is not None and k not in CLI_ONLY_OPTIONS}


def write_bug_report(paths: list[str], options: argparse.Namespace) -> None:
    """Build a bug report and write it where the user asked for it."""
    context = build_context(options)
    report = bugreport.build_report(paths, context, anonymize=not options.no_redact)
    content = bugreport.dump_report(report)

    destination = options.bug_report_output or bugreport.default_output_path()
    if destination == '-':
        emit(content)
        return

    try:
        with open(destination, 'w', encoding='utf-8') as stream:
            stream.write(content)
    except OSError:
        logger.exception('Could not write the bug report, printing it instead')
        emit(content)
        return

    console.info('Bug report written to %s', destination)
    if not options.no_redact:
        console.info('Titles, file names and tags were masked. Use --no-redact to keep them.')
    console.info('Please attach it to an issue at %s/issues.', __url__)


def run_collect(paths: list[str], options: argparse.Namespace) -> None:
    """Collect the output of every provider for each file, and print a summary."""
    context = build_context(options)
    output = options.collect_output or collect.DEFAULT_OUTPUT
    total = len(paths)

    def on_file(index: int, video_path: str, status: str) -> None:
        console.info('[%d/%d] %s: %s', index, total, status, video_path)

    summary = collect.run(paths, output, context, anonymize=not options.no_redact, deep=options.deep, on_file=on_file)

    console.info('')
    if summary.get('interrupted'):
        console.info('Stopped. Run the same command again to continue.')
    console.info(
        'Files: %d, captured: %d, skipped (already in the output): %d',
        summary['files'],
        summary['captured'],
        summary['skipped'],
    )
    for name, count in summary['errors'].items():
        console.info('%s failed on %d files', name, count)
    if summary['unknown']:
        console.info('Unknown values:')
        console.info(dumps(summary['unknown'], options, vars(options)))
    console.info('Written to %s', output)
    if not options.no_redact:
        console.info('Titles, file names and tags were masked. Use --no-redact to keep them.')


def run_check_name(paths: list[str], options: argparse.Namespace) -> None:
    """Check a file name and print the outcome for each provider."""
    context = build_context(options)
    result = pathcheck.check_name(options.check_name, context, paths[0] if paths else None)

    emit(f'Checking the name: {result["name"]}')
    emit(f'Using {result["sample"]}')
    emit('')

    path_info = (result['candidate'] or {}).get('path')
    if path_info:
        emit('\n'.join(format_section('path', path_info)))
        emit('')

    emit('\n'.join(format_section('result', result['verdict'])))
    emit('')
    emit('Add --bug-report-output to keep the full detail:')
    emit(f'  knowit --check-name {options.check_name!r} --bug-report-output report.yml')

    if options.bug_report_output:
        content = bugreport.dump_report(result)
        with open(options.bug_report_output, 'w', encoding='utf-8') as stream:
            stream.write(content)
        emit(f'Full result written to {options.bug_report_output}')


def main(args: list[str] | None = None) -> int:
    """Execute main function for entry point. Return the exit code."""
    argument_parser = build_argument_parser()
    args = args or sys.argv[1:]
    options = argument_parser.parse_args(args)

    if options.debug:
        logger.setLevel(logging.DEBUG)
        logging.getLogger('enzyme').setLevel(logging.INFO)
    else:
        logger.setLevel(logging.WARNING)

    paths = recurse_paths(options.videopath)

    if options.check_name:
        run_check_name(paths, options)
        return 0

    if options.collect:
        run_collect(paths, options)
        return 0

    if options.bug_report:
        write_bug_report(paths, options)
        return 0

    if options.version:
        emit(api.debug_info())
        return 0

    if not options.videopath:
        argument_parser.print_help()
        return 0

    failed = False
    for path in options.videopath:
        if not os.path.isfile(path) and not os.path.isdir(path):
            logger.error('No such file or folder: %s', path)
            failed = True

    report: typing.MutableMapping[str, str] = {}
    for i, video_path in enumerate(paths):
        context = build_context(options)
        if options.report:
            context['report'] = report
        try:
            if not knowit(video_path, options, context):
                logger.error('No provider can read %s', video_path)
                failed = True
        except api.KnowitException as e:
            logger.error(e)
            failed = True

        if options.report and i % 20 == 19 and report:
            console.info('Unknown values so far:')
            console.info(dumps(report, options, vars(options)))

    if options.report:
        if report:
            console.info('Knowit %s found unknown values:', __version__)
            emit(dumps(report, options, vars(options)))
            console.info('Please report them at %s', __url__)
        elif paths and not failed:
            console.info('Knowit %s knows everything. :-)', __version__)

    return int(failed)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
