# Repo Lens

A small, dependency-free Python command-line tool that helps maintainers check a repository's basic hygiene before publishing or reviewing it. It reports missing documentation, license, Git ignore rules, test files, CI configuration, and unusually large files.

## Quick start

Requires Python 3.10 or later. No packages to install.

```sh
python repo_lens.py /path/to/project
python repo_lens.py . --max-kib 512 --json
python repo_lens.py . --strict
```

The default size cutoff is 1 MiB. The JSON flag produces a machine-readable report. Strict mode returns exit code 1 if any basic check fails or large files are present. Scan errors and invalid usage return 2. A normal completed scan returns 0.

## Scope and limitations

Checks identify file presence, not quality, legal suitability, security, or whether tests or CI actually pass. The scanner does not open file contents or follow symlinks. It skips common dependency, build, and cache directories, but does not interpret `.gitignore` rules. Large files can be legitimate; treat them as review hints, not errors. Reports include file paths, so review before sharing.

## Development

```sh
python -m unittest discover -s tests -v
```

A GitHub Actions workflow runs the tests on Python 3.10 and 3.12. Contributions are welcome, including additional repository conventions and better scan reporting. Please include tests for behavioral changes.

## Status

Early-stage project. No adoption or download numbers are claimed.

## License

MIT.
