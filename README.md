# Ren'Py Universal TTS

Read Ren'Py dialogue with a local AI voice. Press **V** to enable self-voicing;
press it again to stop. Character voices and speaker-name reading are configured
in one JSON file.

## What You Need

- A desktop Ren'Py game on Windows or Linux.
- `renpy_universal_tts.rpy` and `renpy_universal_tts_config.json` in its `game/` folder.
- **curl and ffplay** on the gaming computer. ffplay is included in FFmpeg builds.
- One running **TTS server**, on that computer or another reachable machine.

The server runs the AI model and determines the CPU/GPU and memory requirements.
The game-side script does not load model weights. Docker is needed only for the
server installation routes that use it.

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

## Set It Up

1. Follow **one engine guide** above. Start its server and wait until its model is ready.
2. Install FFmpeg, including ffplay, and curl. On Windows check `curl.exe --version`
   and `ffplay.exe -version`; ffplay can also be placed beside the `.rpy` file.
   On Debian/Ubuntu use `sudo apt install curl ffmpeg`.
3. Copy `renpy_universal_tts.rpy` into the game's `game/` folder.
4. Copy the chosen preset from `configs/` into that folder and rename it to
   **`renpy_universal_tts_config.json`**. Replace its existing config if present.
5. Edit the server URL and voice IDs as described in the engine guide. Start the
   game and press **V**.

```text
YourGame/
  game/
    renpy_universal_tts.rpy
    renpy_universal_tts_config.json
```

Install one TTS replacement script at a time. Most presets use port `8880`;
Breeze uses `8080`. Servers sharing a port cannot run simultaneously unless you
change their published ports and matching config URLs.

## Pick a Preset

| Preset | Purpose |
| --- | --- |
| [kokoro.json](configs/kokoro.json) | Kokoro raw PCM |
| [kokoro_mp3.json](configs/kokoro_mp3.json) | Kokoro encoded MP3 fallback |
| [vibevoice.json](configs/vibevoice.json) | VibeVoice Realtime PCM stream |
| [qwen.json](configs/qwen.json) | Qwen registered voice IDs |
| [chatterbox_predefined.json](configs/chatterbox_predefined.json) | Predefined files, PCM-capable server |
| [chatterbox_clone.json](configs/chatterbox_clone.json) | Reference files, PCM-capable server |
| [breeze.json](configs/breeze.json) | Breeze saved clones and optional direction |
| [breeze_design.json](configs/breeze_design.json) | Breeze voices described in text |
| [custom_openai.json](configs/custom_openai.json) | Other compatible speech APIs |

Example names and custom voice IDs are placeholders. Reference audio is not bundled.
Register your voices on the server before selecting them in a config.
For stock Chatterbox WAV streaming, see the format change in its guide.

## Change Character Voices

For OpenAI-compatible presets, an unmatched speaker uses `default_voice`:

```json
"default_voice": "af_heart",
"voices": {
  "ExampleName1": "af_bella",
  "ExampleName2": "am_puck"
}
```

Replace the example names with the displayed speaker names in your game.
For Chatterbox references and Breeze instructions, use their engine guides.
[Config Examples](CONFIG_EXAMPLES.md) explains inheritance and advanced fields.

Speaker-name reading uses:

```json
"speaker_name_mode": "on_speaker_change"
```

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

Audio streams through external ffplay. It has its own volume; the game's voice
slider does not control it. Set `tools.ffplay_volume` between `0` and `100` if needed.
New dialogue interrupts the previous line. Audio is generated again on each
request; this version does not maintain an audio cache.

Missing or invalid configs leave the game's original self-voicing handler in
place. Errors are recorded in `game/renpy_universal_tts_debug.log`.

This is a desktop drop-in mod, not a guarantee for every game's custom dialogue
screens. See [Compatibility](docs/COMPATIBILITY.md) for test coverage.

## Help and Development

- [Troubleshooting](TROUBLESHOOTING.md): config, server, tool, and audio errors.
- [Config Examples](CONFIG_EXAMPLES.md): all optional settings.
- [Development](docs/DEVELOPMENT.md): tests, release packaging, and benchmarks.
