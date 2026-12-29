# Repo Lens

**Make an open-source repository easier to review, maintain and contribute to.**

Repo Lens is a small, dependency-free Python CLI that checks repository hygiene before publication or review. It reports missing files and conventions without reading file contents, running project code, or calling a network service.

## Install from source

Requires Python 3.10+. From a checkout:

```sh
python -m pip install .
repo-lens --version
repo-lens /path/to/project
```

You can also run it directly, without installing anything:

```sh
python repo_lens.py .
```

## Usage

```sh
# Basic repository hygiene (the default)
repo-lens .

# Open-source community readiness checklist
repo-lens . --profile community

# Machine-readable report for automation
repo-lens . --json --max-kib 512

# Review checklist in Markdown
repo-lens . --profile community --markdown > report.md

# Exclude generated or vendored directories
repo-lens . --exclude vendor --exclude generated

# Fail a CI check when selected checks are missing or large files exist
repo-lens . --strict
```

| Basic profile | Community profile (adds) |
| --- | --- |
| README, license, Git ignore | Contributing guide, code of conduct |
| Tests, CI configuration | Security policy |
| Large file review | Issue and pull request templates |

Each profile is intentionally based on file presence. A passing check is an indication that a file exists, not a guarantee of its quality. Common dependency, cache and build directories are skipped. The default size threshold is 1 MiB; change it with `--max-kib`.

### CI integration

After installing from your checkout, run `repo-lens . --strict` in a CI step. Exit codes: **0** for a completed scan (or a passing strict scan), **1** for strict mode findings, **2** for errors. Use the community profile in CI only if all of its checks are relevant to your project.

### Privacy and limitations

Repo Lens does not open repository file contents, follow symbolic links, or perform security vulnerability detection. It does not interpret `.gitignore` patterns. Large files can be legitimate; treat them as review hints. Reports include file paths; review before sharing.

## Development and community

```sh
python -m unittest discover -s tests -v
```

The existing CI workflow runs tests on Python 3.10 and 3.12. We welcome real-world feedback, bug reports and tested pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

### Roadmap

- Collect feedback from maintainers and improve detection across languages and CI systems.
- Support project-specific config files and optional check selection.
- Evaluate a published package once the project has stable packaging and external feedback.
- Maintain lightweight, readable code and backwards-compatible reports where possible.

## Project status

Early-stage open-source project, version 0.2.0. No user adoption, downloads, or dependents are claimed.

## License

MIT. See [LICENSE](LICENSE).
