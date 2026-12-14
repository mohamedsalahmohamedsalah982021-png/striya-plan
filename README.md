# striya-plan

Offline schedule preview and configuration checks for the **AutoStriya** phBot plugin.

`striya-plan` reads the config files the plugin already writes, checks them for mistakes and
risky overlaps, and prints the coming days as a timeline in Cairo time. It never starts the
game, never loads the plugin, never sends a packet and never writes to the config directory.

## What it does

Two things, both read-only:

1. **`validate`** reads the config directory, the profile files and the scripts those profiles
   point at, and reports errors (the plugin would misbehave), warnings (legal but risky) and
   notes. It exits `1` when it finds an error, so a script can gate on it.
2. **`preview`** prints a day-by-day timeline of what the plugin would actually run: the Striya
   prepare / register / entry check / session end phases, the N to Job profile switch, the lamp
   window and the hard-coded BarSaver windows, all in Cairo wall-clock time, with the winter
   one-hour shift and the Egypt DST change applied.

There is a third small command, `profiles`, which lists the profile files on disk and the
scripts each one references. It reports, it never edits.

## Why this exists

AutoStriya's timing rules are not obvious from the GUI:

- everything shifts one hour earlier in winter mode, and the winter Striya session crosses
  midnight (`23:00` register, `00:05` end);
- "no day checked" does not mean "never": the plugin falls back to Friday/Saturday in
  winter and Saturday/Sunday in summer;
- the Job window and the BarSaver windows can quietly land inside the Striya block;
- Egypt's DST rule (last Friday of April to last Thursday of October) changes all of it
  twice a year.

Reading that off the code at 2 a.m. is how mistakes happen. `striya-plan` answers the two
questions that matter before you touch anything: **is this configuration consistent**, and
**what will actually run this week**.

## Install

```bash
python -m pip install -e .
striya-plan --version
```

Python 3.10 or newer, no dependencies. `striya-plan --version` prints `striya-plan 0.2.0`.

## The two commands

Both examples below run against the synthetic tree in `examples/botroot`, so you can copy them
as they are from a clone of this repo. Point `--config` at your own `phBot/config` (and
`--bot-root` at the folder above it) for real use.

### validate

```bash
striya-plan validate --config examples/botroot/config --bot-root examples/botroot
```

Real output:

```
info    JOB003  job schedule: N runs 17:00-22:00 (5h), Job runs 22:00-17:00 (19h)

0 error(s), 0 warning(s), 1 note(s)
```

Add a reference to a script that is not on disk and the same command says so, without
touching anything:

```
warning PROF004  TestServer_SampleJob.Job.json: script 'Missing-Area.txt' is referenced but not found
info    JOB003  job schedule: N runs 17:00-22:00 (5h), Job runs 22:00-17:00 (19h)

0 error(s), 1 warning(s), 1 note(s)
```

Other output formats:

```bash
striya-plan validate --config ~/phBot/config --bot-root ~/phBot --format json
striya-plan validate --config ~/phBot/config --bot-root ~/phBot --format md --out report.md
```

### preview

```bash
striya-plan preview --config examples/botroot/config --from 2026-12-18 --days 2
```

Real output (trimmed to the end of the first day, the second day repeats it):

```
AutoStriya schedule preview
All times are Cairo wall-clock time.

Fri 18 Dec 2026
  00:48  BarSaver  return window 00:48-00:53
  00:52  BarSaver  logout window 00:52-00:59
  07:58  BarSaver  return window 07:58-08:05
  08:03  BarSaver  logout window 08:03-08:15
  17:00  Job       back to N profile
  18:00  Lamp      lamp window opens
  19:00  Lamp      lamp window closes
  21:30  Lamp      hard cutoff
  22:00  Job       switch to Job profile
  22:55  Striya    prepare (winter)  [2 characters: TestServer/SampleJob, TestServer/SampleN]
  23:00  Striya    register (winter)  [2 characters: TestServer/SampleJob, TestServer/SampleN]
  23:46  Striya    entry check  [2 characters: TestServer/SampleJob, TestServer/SampleN]
Sat 19 Dec 2026
  00:05  Striya    session end  [2 characters: TestServer/SampleJob, TestServer/SampleN]
```

`--days` defaults to 7 and `--from` to today. `--format md` and `--format json` work here too,
and `--out` writes to a file instead of stdout.

## What it reads

| File | Purpose |
| --- | --- |
| `AutoParty_ScheduleMode.txt` | `summer`, `winter` or `auto_dst` override |
| `AutoStyria_JobSchedule.json` | N/Job split: `enabled`, `job_start_hm`, `return_n_hm` |
| `AutoStyria_LampConfig.json` | lamp window and hard cutoff |
| `AutoStyria/AutoStyria_<server>_<name>.json` | per-character Striya settings and weekdays |

A missing file is not an error: the plugin falls back to its own defaults, so `striya-plan`
does too and reports what it found.

## What validate checks on disk

When the bot root is known (the parent of `--config` unless `--bot-root` says otherwise),
`validate` also reads the profile files and the scripts they point at:

| Code | Severity | Meaning |
| --- | --- | --- |
| `PROF001` | warning | no `<Server>_<Char>.N.json` profile for a configured character |
| `PROF002` | warning | the Job schedule is enabled but there is no `.Job.json` / `.J.json` |
| `PROF003` | error | a profile file cannot be read as JSON |
| `PROF004` | warning | a script referenced inside a profile is not on disk |
| `PROF005` | warning | a referenced script exists but is empty |
| `PROF006` | info | a town script is missing (`Jangan_N.txt`, `Jangan_Job.txt`, `Town/Jangan.txt`) |
| `PROF007` | info | a lamp script is missing |

Scripts are looked up in the bot root, `Scripts/` and `Town/`, case-insensitively, because
Windows does not care about case and neither should the check.

## Condition builder

`striya_plan.conditions` builds the condition blocks phBot stores, so the weekday mapping and
the winter shift are written once instead of re-derived every season:

```python
from striya_plan.conditions import styria_conditions, to_json

print(to_json(styria_conditions("winter", (4, 5))))   # Friday and Saturday
```

What it encodes:

- weekdays are `if: 75..81` with `op: 2`: Monday is 75, Sunday is 81;
- in winter the anchor moves one day earlier, so Friday (79) is written as 78 and Monday
  wraps to 81;
- every time shifts by `-60` in winter, so prepare is `22:55` instead of `23:55`.

`tests/golden/styria_summer.json` and `tests/golden/styria_winter.json` hold the expected
output, and the test compares the builder against them byte for byte.

## What it deliberately does not do

- It does not run the plugin, the game client or phBot, and it contains no packet, game or
  automation code of any kind. It only reads files.
- It does not write, move or repair any config file, profile or script. Every run is read-only.
- It does not decide your schedule. It reports conflicts; you choose.
- It does not load a profile, start a character or act on a broken one. It reports what is
  missing; the fix is yours.
- It does not talk to a server, a game client or the network at all.

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest        # 96 tests
python -m ruff check src tests
```

The example tree under `examples/botroot` is synthetic: fake characters, no real names, and
every script a profile references is present, so `validate` runs clean on it. The tests build
their own broken trees in temporary directories when they need a defect to check.

## Licence

MIT. See [LICENSE](LICENSE).
