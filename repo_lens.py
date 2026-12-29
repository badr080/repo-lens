"""Dependency-free repository hygiene checks for Python developers."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

VERSION = "0.2.0"

SKIP = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', '.cache', '.pytest_cache', '.mypy_cache', '.ruff_cache', 'dist', 'build'}


def inspect(root: Path, limit: int = 1024 * 1024, profile: str = "basic", exclude: tuple[str, ...] = ()) -> dict:
    """Return reproducible checks and large files without opening file contents."""
    if not root.is_dir():
        raise ValueError(f'Not a directory: {root}')
    if limit <= 0:
        raise ValueError('Size threshold must be positive')
    if profile not in {'basic', 'community'}:
        raise ValueError(f'Unknown profile: {profile}')
    for item in exclude:
        if not item or item in {'.', '..'} or '/' in item or '\\' in item:
            raise ValueError('Exclusions must be directory names, not paths')
    skipped = SKIP | set(exclude)
    files = []
    errors = []
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=lambda e: errors.append(str(e))):
        dirs[:] = sorted(d for d in dirs if d not in skipped and not d.endswith(".egg-info") and not (Path(directory) / d).is_symlink())
        for name in sorted(names):
            path = Path(directory) / name
            if path.is_symlink() or not path.is_file():
                continue
            try:
                files.append((path.relative_to(root).as_posix(), path.stat().st_size))
            except OSError as e:
                errors.append(str(e))
    files.sort()
    paths = {name.lower() for name, _ in files}
    top = {p for p in paths if '/' not in p}
    checks = {
        'readme': any(p == 'readme' or p.startswith('readme.') for p in top),
        'license': any(p in {'license', 'licence', 'copying'} or p.startswith(('license.', 'licence.', 'copying.')) for p in top),
        'gitignore': '.gitignore' in top,
        'tests': any(Path(p).name.startswith('test_') or Path(p).name.endswith(('_test.py', '.test.js', '.test.ts', '.spec.js', '.spec.ts', '_test.go')) or p.startswith(('tests/', 'test/', 'spec/')) for p in paths),
        'ci': any(p.startswith('.github/workflows/') and p.endswith(('.yaml', '.yml')) for p in paths) or bool(top & {'.gitlab-ci.yml', 'azure-pipelines.yml', 'jenkinsfile', '.travis.yml'}) or '.circleci/config.yml' in paths,
    }
    if profile == 'community':
        community_locations = ('', '.github/', 'docs/')
        for key, names in {
            'contributing': ('contributing',),
            'code_of_conduct': ('code_of_conduct', 'code-of-conduct'),
            'security_policy': ('security',),
        }.items():
            checks[key] = any(
                any(path == prefix + name or path.startswith(prefix + name + '.')
                    for prefix in community_locations for name in names)
                for path in paths
            )
        checks['issue_templates'] = any(p.startswith('.github/issue_template/') for p in paths) or any(
            p.startswith('.github/issue_template.') for p in paths
        )
        checks['pull_request_template'] = any(
            p.startswith(('.github/pull_request_template.', '.github/pull_request_template/'))
            or p.startswith('pull_request_template.') for p in paths
        )
    large = [{'path': name, 'bytes': size} for name, size in files if size >= limit]
    large.sort(key=lambda f: (-f['bytes'], f['path']))
    return {'checks': checks, 'file_count': len(files), 'total_bytes': sum(size for _, size in files), 'large_files': large, 'scan_errors': sorted(errors)}


def markdown(report: dict) -> str:
    """Render a review-friendly checklist without embedding raw HTML."""
    def safe(value: str) -> str:
        # Keep user-controlled paths and messages literal in Markdown.
        return ''.join(f'&#{ord(c)};' if c in '&<>|\\`*_[]#~!()' or ord(c) < 32 or ord(c) == 127 else c for c in value)

    lines = ['# Repository hygiene report', '', '## Checks', '']
    for label, found in report['checks'].items():
        lines.append(f"- [{'x' if found else ' '}] {label.replace('_', ' ')}")
    lines += ['', f"**Files:** {report['file_count']} | **Bytes:** {report['total_bytes']:,}"]
    if report['large_files']:
        lines += ['', '## Large files', '', '| Path | Bytes |', '| --- | ---: |']
        lines += [f"| {safe(file['path'])} | {file['bytes']:,} |" for file in report['large_files']]
    if report['scan_errors']:
        lines += ['', '## Scan errors', '']
        lines += [f"- {safe(error)}" for error in report['scan_errors']]
    return '\n'.join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', nargs='?', default='.', type=Path)
    parser.add_argument('--max-kib', type=int, default=1024, help='Flag files at or above this size in KiB')
    parser.add_argument('--version', action='version', version=VERSION)
    parser.add_argument('--profile', choices=('basic', 'community'), default='basic',
                        help='Include optional open-source community readiness checks')
    parser.add_argument('--exclude', action='append', default=[], metavar='DIR',
                        help='Skip directories by name (repeatable)')
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--json', action='store_true', help='Emit JSON instead of text')
    output.add_argument('--markdown', action='store_true', help='Emit a Markdown checklist')
    parser.add_argument('--strict', action='store_true', help='Exit 1 when checks are missing or large files exist')
    args = parser.parse_args(argv)
    try:
        report = inspect(args.directory, args.max_kib * 1024, args.profile, tuple(args.exclude))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, indent=2))
    elif args.markdown:
        print(markdown(report))
    else:
        print('Repository hygiene')
        for label, found in report['checks'].items():
            print(f"  {'OK' if found else 'MISSING':7} {label}")
        print(f"\n{report['file_count']} files | {report['total_bytes']:,} bytes")
        for file in report['large_files']:
            print(f"  LARGE {file['bytes']:,} bytes  {file['path']}")
        for error in report['scan_errors']:
            print(f'  SCAN ERROR {error}', file=sys.stderr)
    if report['scan_errors']:
        return 2
    return int(args.strict and (not all(report['checks'].values()) or bool(report['large_files'])))


if __name__ == '__main__':
    raise SystemExit(main())
