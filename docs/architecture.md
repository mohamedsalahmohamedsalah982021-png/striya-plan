# How AutoStriya is put together

A reading of `autostyria_only.py` (5,802 lines, plugin version 9.7 / package 9.7.2). This is
a static reading of the source, not a run of it, and it is written down so the next piece of
work can be planned against the real structure instead of guesses.

## Shape of the file

| Layer | What lives there |
| --- | --- |
| Bootstrap and logging | `log_event`, `log_exception`, rotating file log (2 MB, 2 backups), rate-limited warnings, level gate (`WARNING` on disk by default) |
| Safe file I/O | `_safe_read_json_with_recovery`, `_atomic_write_json` (temp file then replace), backup of valid profile files, read-only flag clearing |
| Character state | `CharacterStateManager`, `StyriaState` enum, canonical name resolution, PC1/PC2/PC3 detection per machine |
| Map awareness | `KNOWN_TOWN_REGION_IDS`, `STYRIA_REGION_IDS`, `is_in_styria_arena`, `is_in_town`, `is_in_any_town_region` |
| Time model | `EgyptTimeManager`, `_egypt_dst_active_by_date`, `shift_time_str`, `_is_time_in_window`, `schedule_time_for_active_mode`, `_SCHED_DAY_WINTER_MAP` |
| Schedule mode | `AutoParty_ScheduleMode.txt` override, `ScheduleModeLiveWatcher`, GUI buttons, label refresh |
| Striya flow | prepare, register, missed-entry check, arena recovery, completion; worker threads with a 600 s ceiling and a cooperative stop event; a packet hook and a teleported hook |
| BarSaver | `ScheduledBarSaverEngine` with hard-coded twice-daily windows, winter variants, return scroll, town check, scheduled disconnect |
| Profiles | `ProfileSwitchEngine`, `PersistentProfileStateTracker`, `TownScriptSyncEngine`, season-time rewriting of locked profiles, broadcast reload |
| Job schedule | `AutoJobScheduleEngine`, a 24-hour N/Job split with wrap-around and catch-up after a late login |
| Lamp | `GenieLampEngine`, a party-aware window that builds a temporary `.Lamp.json` from `.N.json`, assigns script tiers by party level, and enforces a return barrier before the Job switch |
| Fleet | `FleetStatusTracker`, per-character status files, switch and reload command files, staggered jitter across many accounts |
| Guards | `WarriorLureGuard`, mailbox reward queue, rune exchange engine |

## Time model

Everything is wall-clock strings, `HH:MM`, in local time.

- Base register time `00:00`; prepare is `-5` minutes, entry check `+46`, end `+65`.
- Winter mode shifts every fixed time by `-60` minutes, which is why a winter session
  registers at `23:00` and ends at `00:05` the next day.
- Egypt DST is computed by rule: last Friday of April to last Thursday of October, with the
  offset read from the system timezone when available and from the rule when it is not.
- `auto_dst` follows that rule; `summer` and `winter` force a mode regardless of the date.
- phBot condition day ids `75`-`81` are remapped in winter (`_SCHED_DAY_WINTER_MAP`), because
  a session that starts at 23:00 belongs to the previous day in phBot's condition language.

## Configuration surface

| File | Written by | Contents |
| --- | --- | --- |
| `AutoParty_ScheduleMode.txt` | schedule-mode buttons | one word: `summer`, `winter`, `auto_dst` |
| `AutoStyria_JobSchedule.json` | job schedule panel | `enabled`, `job_start_hm`, `return_n_hm`, last-fired and override keys |
| `AutoStyria_LampConfig.json` | lamp panel | `enabled`, `start_hm`, `end_hm`, `hard_cutoff_hm`, script names, radius |
| `AutoStyria/AutoStyria_<server>_<name>.json` | per-character save | plugin flags, `RegisterAt`, `styria days` per weekday |
| `AutoStyria_MainProfile.txt` | main-profile buttons | `N` or `Job` |
| `AutoStyria_SwitchCommand.json` | fleet switch | one switch command, consumed by the watcher |
| `AutoStyria_FleetStatus/` | fleet tracker | one status file per character |

## Concurrency and cross-instance coordination

- The plugin ticks from phBot's event loop roughly every two seconds and hands long work to
  worker threads, which report progress through shared flags and a stop event.
- Instances on the same machine coordinate through files, not sockets: command files are
  written atomically and consumed by a watcher, status files are refreshed on a short poll,
  and switch actions are staggered with jitter so a fleet does not act on the same second.
- Caches (schedule mode, main profile) are time-limited reads, so an external edit is picked
  up within seconds without polling the disk on every tick.

## What is separable

The scheduling layer is pure data: config files in, times out. It does not need the game, a
character, a packet or a profile file. That is why the first companion tool
([striya-plan](../README.md)) only reads those files and never touches phBot.

The parts that genuinely need the client are the game actions: inventory moves, NPC
interaction, teleports, packet handlers, profile loads. Those stay where they are until the
scheduling layer is fully covered by tests.
