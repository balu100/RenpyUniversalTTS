# Compatibility and Test Status

## Runtime Scope

The mod uses desktop Ren'Py's self-voicing hook and external curl/ffplay processes.
It keeps Python 2.7-compatible runtime syntax for Ren'Py 7 and Python 3 syntax
compatibility for Ren'Py 8. Developer tools/tests use Python 3.9 or newer.
Android, iOS, and browser exports are outside this external-process workflow.

The same `.rpy` and JSON are used on Windows and Linux. Windows subprocess windows
are hidden; Linux uses ordinary executable names/paths. This design does not
establish that every TTS backend itself supports both operating systems.

Custom dialogue screens, accessibility hooks, renamed speakers, and existing
TTS mods can affect text/name detection. Install one replacement at a time.

## Checks in This Revision

| Check | Evidence | Limit |
| --- | --- | --- |
| Preset/config validation | Automated, runtime's own validator | Cannot verify remote voice-file existence |
| Legacy configs and profile inheritance | Automated with a Ren'Py stub | No actual engine save/load cycle |
| Rapid replacement / V off / repeated text | Automated state and cancellation tests | Not a game playthrough |
| HTTP streaming and 404 blocking | Real local HTTP + curl, synthetic PCM | Sink process records bytes instead of playing sound |
| Busy 409 retry | Real local HTTP integration | Synthetic server, not GPU cancellation timing |
| Windows process execution | Automated curl/subprocess tests | Audible quality and in-game behavior not verified |
| Linux execution | Portable arguments/code reviewed | No Linux host test in this session |
| Ren'Py 7 / 8 game execution | Historical Ren'Py 7.7.3 Windows success reported before this revision | Updated revision needs fresh game tests |
| Breeze .cpp protocol | Live Windows Q8_0 requests for a saved clone and text-designed voice; muted curl/ffplay completed | Voice-direction payload tested separately; audible quality not assessed |
| Breeze .cpp interruption | Live server and muted ffplay: rapid line replacement and self-voicing off with a Ren'Py stub | No actual keypress or in-game test |

Do not convert protocol support or stub tests into a claim that all games and
GPUs have been tested. See [Development](DEVELOPMENT.md) for manual scenarios.
See [Breeze results](ENGINE_COMPARISON.md#breeze-cpp-local-check) for the test setup.
