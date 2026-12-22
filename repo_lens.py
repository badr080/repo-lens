"""Dependency-free repository hygiene checks for Python developers."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

SKIP = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', '.cache', '.pytest_cache', 'dist', 'build'}


def inspect(root: Path, limit: int = 1024 * 1024) -> dict:
    """Return reproducible checks and large files without opening file contents."""
    if not root.is_dir():
        raise ValueError(f'Not a directory: {root}')
    if limit <= 0:
        raise ValueError('Size threshold must be positive')
    files = []
    errors = []
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=lambda e: errors.append(str(e))):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not (Path(directory) / d).is_symlink())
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
        'tests': any(Path(p).name.startswith('test_') or Path(p).name.endswith('_test.py') or p.startswith(('tests/', 'test/')) for p in paths),
        'ci': any(p.startswith('.github/workflows/') and p.endswith(('.yaml', '.yml')) for p in paths) or '.gitlab-ci.yml' in top,
    }
    large = [{'path': name, 'bytes': size} for name, size in files if size >= limit]
    large.sort(key=lambda f: (-f['bytes'], f['path']))
    return {'checks': checks, 'file_count': len(files), 'total_bytes': sum(size for _, size in files), 'large_files': large, 'scan_errors': sorted(errors)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', nargs='?', default='.', type=Path)
    parser.add_argument('--max-kib', type=int, default=1024, help='Flag files at or above this size in KiB')
    parser.add_argument('--json', action='store_true', help='Emit JSON instead of text')
    parser.add_argument('--strict', action='store_true', help='Exit 1 when checks are missing or large files exist')
    args = parser.parse_args(argv)
    try:
        report = inspect(args.directory, args.max_kib * 1024)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, indent=2))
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
