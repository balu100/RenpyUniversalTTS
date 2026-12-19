# Development

## Project Layout

```text
renpy_universal_tts.rpy          Game integration and playback
renpy_universal_tts_config.json VibeVoice example (choose a preset for another engine)
configs/                       Short engine examples
docs/engines/                  Installation and voice preparation
docs/ENGINE_COMPARISON.md      Sources, hardware, dated quality scores
tools/check_config.py          Offline config validation
tools/probe_server.py          Live speech request and timing
```

The game installation remains two files. Configuration, text/speaker handling,
request building, process lifecycle, and Ren'Py hooks are organized inside the
single script so users do not need to install an extra Python package.

## Validate a Config Without a Server

Run these commands from the **repository root** with Python 3.9 or later
(use `python3` instead of `python` if that is how it is installed):

```sh
python tools/check_config.py configs/kokoro.json
```

Pass a path to your actual game config to check your own edits instead. Expect
`Valid config` on success and a nonzero exit on failure. The checker uses the
runtime's validation rules; it cannot tell you that the server is ready, that
a voice exists, or that your device played sound.

[Compatibility](COMPATIBILITY.md) records earlier Ren'Py stub and synthetic
HTTP checks. The checkout does not include the historical test suite or the
release packaging script. Run the included offline regression tests with:

```sh
python -B -m unittest discover -s tests -v
```

These tests use generated responses or local test doubles, not a loaded TTS
model or a Ren'Py game.

## Probe a Running Server

With the matching server running, test your saved Breeze voice (replace
`your_saved_id`), or try the reference-free design preset instead:

```sh
python tools/probe_server.py configs/breeze.json --voice your_saved_id
python tools/probe_server.py configs/breeze_design.json
```

Each command sends one short sentence, does not play sound or edit the config,
and reports response timing. `--voice` applies only to OpenAI-compatible
requests; for native Chatterbox, pick the profile with `--speaker` or edit the
voice in a copy of the config.

The probe rejects known text responses and estimates duration/RTF for 16-bit
mono PCM. It does not decode audio or verify an unlabelled response. First-byte
delay is not audible onset or voice quality.

## Manual Game Checks

Check both Ren'Py 7 and 8 on Windows/Linux before claiming full compatibility:

1. Enable with V, hear the current line, then disable while audio is generating.
2. Advance once and several times rapidly, including just before response completion.
3. Repeat identical dialogue and switch speakers; check all name-reading modes.
4. Save/load/rollback; confirm no old process restarts or stale voice selection.
5. Disconnect the server, use an invalid voice, and restart it; inspect diagnostics.
6. Match each server's raw PCM or encoded stream format; check for noise/gaps.
7. Use clone and predefined profiles together and verify inherited settings.

## Benchmark Procedure

Use the same short dialogue, narration, and expressive passage per engine, and
the same clean reference recording/transcript for cloning. Save the complete
outputs and listen without knowing the engine where practical. Quality notes
should be labeled subjective; clone similarity needs its own evaluation.

Record CPU, GPU, RAM, OS, driver, exact model/checkpoint, quantization, server
revision, config, and concurrent game load. Record cold and warmed-up requests
separately. Measure first audio byte delay and audible onset separately, total
generation time, generated audio duration, peak RAM, and peak VRAM.

RTF = generation time / audio duration; below 1 means generation faster than
playback. First byte timing alone does not measure ffplay/device buffering.
For Breeze, use the probe above or the server's
[measurement guide](https://github.com/HoppouAI/Breeze-TTS-2.cpp/blob/v0.1.7/docs/performance.md#measuring).
Upstream Breeze reports audio seconds per wall-clock second (higher is faster),
the inverse of the client RTF convention used here.

## Maintain the Comparison

Use primary sources for hardware and record whether a number is a published
measurement, a target recommendation, or our own measurement. Keep unknowns
visible. Date Artificial Analysis snapshots, preserve exact model variants and
board names, and do not transfer parent-model scores to a quantized fork.
