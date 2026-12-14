# Changelog

## [0.2.0] - 2026-12-14

### Added

- Profile and script checks in `validate`: missing `.N.json` / `.Job.json` profiles, unreadable
  profiles, scripts referenced but absent or empty, missing town and lamp scripts.
- `profiles` command: lists every profile file, its kind, whether it parses, and the scripts
  it references.
- `striya_plan.conditions`: a builder for phBot condition blocks, with the `75..81` weekday
  mapping, the winter `-60` shift and the Monday wrap encoded once.
- Golden-file tests for the summer and winter condition output.

## [0.1.0] - 2026-12-14

### Added

- `validate` command: config checks with error / warning / note severities and exit code 1
  on errors.
- `preview` command: day-by-day timeline in Cairo wall-clock time, including the Egypt DST
  change and the winter one-hour shift.
- Readers for the plugin's four config surfaces, tolerant of missing files and falling back
  to the plugin's own defaults.
- Mode-dependent weekday fallback, matching the plugin: Friday/Saturday in winter,
  Saturday/Sunday in summer when no day is checked.
- 73 tests, ruff linting, and a GitHub Actions workflow running both.
