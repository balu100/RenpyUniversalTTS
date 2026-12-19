# Ren'Py Universal TTS

Give characters in a desktop Ren'Py game their own AI voices. The mod uses
Ren'Py's built-in self-voicing switch (**V**); a separate TTS server generates
the audio and ffplay plays it. The game itself doesn't load model weights.

## Set It Up

**First time?** Try Kokoro on CPU for a ready-made voice without using GPU
memory. The example below runs the server on the same computer as the game.
Already have a server, or don't want Docker? Skip step 1 and use the matching
[engine guide](#engines-at-a-glance) and [preset](#pick-a-preset).

1. **Start the server.** With Docker running, enter this command in a terminal.
   Wait for Kokoro to finish loading and leave the server running while you play.

   ```sh
   docker run --rm -p 127.0.0.1:8880:8880 ghcr.io/remsky/kokoro-fastapi-cpu:latest
   ```

2. **Check the player on the gaming computer.** On Windows, run
   `curl.exe --version` and `ffplay.exe -version`. If ffplay is missing, choose
   an FFmpeg build that includes it; you can also place ffplay beside the mod's
   `.rpy` file. On Debian/Ubuntu, install both with `sudo apt install curl ffmpeg`.
3. **Copy two files.** Download and unpack this repository (on GitHub:
   **Code → Download ZIP**). With the game closed, copy
   [renpy_universal_tts.rpy](renpy_universal_tts.rpy) and
   [configs/kokoro.json](configs/kokoro.json) into the game's existing `game/`
   folder. Rename the copied JSON to **`renpy_universal_tts_config.json`**.
   Back up any existing config before replacing it. The repository's root
   config selects **VibeVoice**, not Kokoro.

   ```text
   YourGame/
     game/
       renpy_universal_tts.rpy
       renpy_universal_tts_config.json
   ```

4. **Listen to a line.** Start the game, go to dialogue, and press **V**.
   With this setup an unmapped character should use Kokoro's `af_heart`.
   Press **V** again to stop. If you hear the game's system voice or nothing at
   all, start with [Troubleshooting](TROUBLESHOOTING.md) and
   `game/renpy_universal_tts_debug.log`.

For a different engine, follow its setup guide and copy **its** preset in step 3.
For a server on another computer, set the preset's full speech URL to that
server's reachable address; `127.0.0.1` on the gaming PC means the gaming PC
itself. The Docker command above only accepts connections from the same
computer. Install just one self-voicing replacement at a time.

**Compatibility:** Designed for Windows and Linux desktop games using Ren'Py 7
or 8. Android, iOS, and web builds are outside this workflow. Actual playthrough
coverage is narrower than the target: see [Compatibility](docs/COMPATIBILITY.md)
for the reported Ren'Py 7.7.3 test and the limits of later automated checks.

## Engines at a Glance

| Engine / Setup | AA Arena Elo | Reported VRAM Use | GPU to Start With Alongside a Game | Voices | [Emotion From Dialogue Alone](#emotion-and-delivery) |
| --- | --- | --- | --- | --- | --- |
| **[Breeze TTS 2 (.cpp / GGUF)](docs/engines/breeze.md)** | **1227** (base model) | **~3 GB Q4_K / ~4 GB Q8_0** (upstream estimate) | **6-8 GB** Vulkan (NVIDIA/AMD/Intel); CPU fallback | Clone or design; English/Mandarin | Not verified; use directions for a specific emotion |
| **[Kokoro 82M v1.0](docs/engines/kokoro.md)** | **1058** | **0 GB on CPU**; **~0.75 GiB** above the unloaded baseline after a short CUDA request | **CPU** to leave the GPU free | Ready-made voices | Limited; can respond to text cues |
| **[VibeVoice Realtime 0.5B](docs/engines/vibevoice.md)** | 953 (VibeVoice **1.5B** reference) | **~2 GB** (upstream CUDA wrapper estimate) | **4 GB+** NVIDIA | Ready-made voices; mainly English | Not verified |
| **[Qwen3-TTS Base 0.6B](docs/engines/qwen.md)** | 930 (hosted Qwen3 TTS reference) | **~3-4 GiB** reserved in a related server | **6-8 GB** NVIDIA; 8 GB tested upstream | Multilingual cloning | Not verified for 0.6B |
| **[Qwen3-TTS Base 1.7B](docs/engines/qwen.md)** | 930 (same hosted reference) | **~5-6 GiB** reserved in a related server | **8 GB** NVIDIA tested upstream; **12 GB** for more room | Multilingual cloning | Can respond to text cues; inconsistent |
| **[Chatterbox Original](docs/engines/chatterbox.md)** | **1022** | **~6-7 GB** reported by users | **8 GB** to start, **12 GB** for more room; CPU option | English cloning | Can respond to text cues; inconsistent |
| **[Chatterbox Turbo](docs/engines/chatterbox.md)** | 1022 (Original reference) | Lower than Original per the publisher; varies by runtime | **8 GB** planning budget for the HTTP server; CPU option | English cloning; lower compute | Not verified; sound tags are a separate feature |
| **[Chatterbox Multilingual](docs/engines/chatterbox.md)** | 1022 (Original reference) | **~3.5 GB** allocated by PyTorch for a short clone in a V3 test | **8 GB** to start, **12 GB** for more room; CPU option | Multilingual cloning | Wording can cue delivery; reference voice matters |
| **[Custom OpenAI-compatible](docs/engines/custom.md)** | Depends on the model | Depends on the server | Depends on the server | Bring your own model | Depends on the model |

[Artificial Analysis Provider Voice Arena](https://artificialanalysis.ai/text-to-speech/leaderboard/provider-voice)
snapshot: **2026-12-08**. Higher Elo means listeners preferred the speech more
often. **Reference** scores belong to the named model, not the local variant
in that row. Breeze's score is for the base model, not an individual GGUF.

VRAM figures come from different test setups, not a head-to-head benchmark.
Allocated memory is not always all the memory a server holds on the card.
The card sizes are starting points, not minimums or guarantees. If the game
and TTS share a GPU, check how much VRAM the game leaves free. With a 4 GB card,
try Kokoro on CPU or start with Breeze Q4_K if there is enough free VRAM.
For system RAM, **16 GB** is a starting point; **32 GB** gives more room for
the game and server. See [measurements, sources, and cloning scores](docs/ENGINE_COMPARISON.md).

## Pick a Preset

| Preset | Purpose |
| --- | --- |
| [kokoro.json](configs/kokoro.json) | Kokoro raw PCM |
| [kokoro_mp3.json](configs/kokoro_mp3.json) | Kokoro encoded MP3 fallback |
| [vibevoice.json](configs/vibevoice.json) | VibeVoice Realtime PCM stream |
| [qwen.json](configs/qwen.json) | Qwen registered voice IDs |
| [chatterbox_predefined_wav.json](configs/chatterbox_predefined_wav.json) | Stock Chatterbox, predefined voices and WAV streaming |
| [chatterbox_clone_wav.json](configs/chatterbox_clone_wav.json) | Stock Chatterbox, reference cloning and WAV streaming |
| [chatterbox_predefined.json](configs/chatterbox_predefined.json) | Predefined voices, legacy PCM-capable fork |
| [chatterbox_clone.json](configs/chatterbox_clone.json) | Reference cloning, legacy PCM-capable fork |
| [breeze.json](configs/breeze.json) | Breeze saved clones and optional direction |
| [breeze_design.json](configs/breeze_design.json) | Breeze voices described in text |
| [custom_openai.json](configs/custom_openai.json) | Other compatible speech APIs |

Example names and custom voice IDs are placeholders. Reference audio is not bundled.
Built-in voices do not need registration. For cloned or custom voices, prepare
them on the server as described in the engine guide. Use the WAV presets for
[stock Chatterbox](docs/engines/chatterbox.md#match-the-audio-format), not the PCM ones.

## Change Character Voices

For example, to give two characters different Kokoro voices, edit the following
fields **inside** your installed Kokoro preset. Keep its `openai`, `request`,
and other settings. Use speaker names as they appear in your game and voice IDs
your server provides. An unmatched character gets `default_voice`.

```json
{
  "default_voice": "af_heart",
  "voices": {
    "Narrator": "af_heart",
    "ExampleName1": "af_bella",
    "ExampleName2": "am_puck"
  },
  "speaker_name_mode": "on_speaker_change"
}
```

For Chatterbox references and Breeze directions, use their engine guides.
[Config Examples](CONFIG_EXAMPLES.md) explains inheritance and advanced fields.

| Value | Result |
| --- | --- |
| `on_speaker_change` | Read the name when the speaker changes |
| `always` | Read the name on every line |
| `never` | Read only the dialogue |

## Emotion and Delivery

**From dialogue alone** means the model uses cues in the words it reads,
without an extra emotion instruction or tag. It can still use the character's
preset or reference voice. For example, "We won! We actually won!" gives a
model a clue; "I can't believe it" could mean joy, anger, or grief. The mod
sends each line on its own. It does not infer a mood or send the surrounding
scene. **Not verified** means there is not enough evidence for the exact
variant in the table, not that it always sounds flat.

| Engine | What to Expect From Plain Dialogue | How to Steer the Delivery |
| --- | --- | --- |
| **Breeze TTS 2** | Plain dialogue works, but automatic emotion matching is not verified for this GGUF setup. | For a specific emotion, give it an instruction such as "Speak softly, holding back tears." Use `instructions` in the [Breeze config](docs/engines/breeze.md#use-saved-character-voices), or an inline sound cue such as `(sigh)` in the dialogue. [Vocal cues](https://github.com/HoppouAI/Breeze-TTS-2.cpp/blob/v0.1.7/README.md#vocal-events) |
| **Chatterbox Original / Multilingual** | Original showed some response to emotional wording in [utterance-only tests](https://github.com/boson-ai/emergenttts-eval-public#leaderboard). For Multilingual, [the model guide](https://docs.nvidia.com/ace-for-games/chatterbox-tts/nvigi-chatterbox-model-card.html#using-paralinguistic-tags-turbo-only) recommends wording that conveys the emotion; the reference voice also matters. | Use a reference clip with the delivery you want. `exaggeration` changes the strength of the delivery, not which emotion it expresses. [Model controls](https://github.com/resemble-ai/chatterbox#original-chatterbox-tips) |
| **Chatterbox Turbo** | There is no verified plain-dialogue emotion result for the Turbo preset. | You can choose a reference voice, but Turbo's bracketed cues, such as `[laugh]`, work at the server, **not through this mod**, which strips square brackets from dialogue. [Turbo tags](https://github.com/devnen/Chatterbox-TTS-Server#using-paralinguistic-tags-turbo) |
| **Qwen3-TTS Base (0.6B / 1.7B)** | The [1.7B Base test](https://arxiv.org/html/2611.19787) shows some text-driven expression without written directions, but it is inconsistent and can sound flat with a neutral reference. Do not assume the same result for 0.6B. | Try a reference clip with the style you want. The Base models do not expose written style instructions; Qwen's 1.7B CustomVoice and VoiceDesign are different models. [Model variants](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base#released-models-description-and-download) |
| **Kokoro** | Some response to emotional wording, but limited in the [utterance-only test](https://github.com/boson-ai/emergenttts-eval-public#leaderboard). | Choose a voice that suits the character; the preset has no dedicated emotion control. |
| **VibeVoice Realtime 0.5B** | Its [model guide](https://github.com/microsoft/VibeVoice/blob/main/docs/vibevoice-realtime-0.5b.md) does not establish automatic emotion matching from individual lines. | Choose a voice that suits the character; the preset has no dedicated emotion control. |
| **Custom OpenAI-compatible** | Depends on the model. | Use only the controls your server supports. |

Breeze is the clearest choice if you want to **describe how a character
should sound in words**. The instructions in the current config apply by
default or per character, not automatically per line.

## Playback and Compatibility

The mod pipes the server response from curl into ffplay. For a responsive game,
judge the wait from displaying a line to **hearing its first word**. A server
can generate a whole line faster than real time and still make you wait if it
sends the audio only at the end. Conversely, an early first byte doesn't tell
you when ffplay and your audio device actually start playback.
[How to compare timings](docs/DEVELOPMENT.md#benchmark-procedure).

ffplay has its own volume; the game's voice slider does not control it. Set
`tools.ffplay_volume` between `0` and `100` if needed.
New dialogue interrupts the previous line. Audio is generated again on each
request; this version does not maintain an audio cache.

Missing or invalid configs leave the game's original self-voicing handler in
place. Errors are recorded in `game/renpy_universal_tts_debug.log`.

If the server or a required tool fails before ffplay starts, the current line
can fall back to Ren'Py's built-in speech. The first failure shows a brief
notice, and the first line that falls back announces the reason. New dialogue
keeps trying the configured server and resumes normal voices when it recovers.
The mod does not replay a line if ffplay may already have started playing it.
Ren'Py's clipboard, debug, and screen reader behavior is left unchanged.

This is a desktop drop-in mod, not a guarantee for every game's custom dialogue
screens. See [Compatibility](docs/COMPATIBILITY.md) for test coverage.

## Help and Development

- [Troubleshooting](TROUBLESHOOTING.md): config, server, tool, and audio errors.
- [Config Examples](CONFIG_EXAMPLES.md): all optional settings.
- [Development](docs/DEVELOPMENT.md): config validation, server probes, and in-game checks.
