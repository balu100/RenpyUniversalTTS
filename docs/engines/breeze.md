# Breeze TTS 2

Run [Breeze-TTS-2.cpp](https://github.com/HoppouAI/Breeze-TTS-2.cpp) on Windows or
Linux without Docker or Python. It reads English and Mandarin, and can clone a
voice from a WAV reference or create one from a written description.

## Start Breeze

1. Download and unpack the [Windows or Linux x64 Vulkan release](https://github.com/HoppouAI/Breeze-TTS-2.cpp/releases/tag/v0.1.7)
   (v0.1.7 or later).
2. Download [breeze-tts-2-q8_0.gguf](https://huggingface.co/HoppouAI/Breeze-TTS-2.cpp/blob/main/breeze-tts-2-q8_0.gguf)
   into the same folder as the server. No separate tokenizer download is needed
   for the prebuilt GGUF.
3. Open a terminal in that folder and run the command for your system.

Windows (PowerShell):

```powershell
.\breeze-server.exe .\breeze-tts-2-q8_0.gguf --host 127.0.0.1 --port 8080 --webui
```

Linux:

```sh
./breeze-server ./breeze-tts-2-q8_0.gguf --host 127.0.0.1 --port 8080 --webui
```

Open [the Breeze web UI](http://127.0.0.1:8080/) after the model finishes loading.
Keep the server running while you play and bound to `127.0.0.1` for local use;
it does not authenticate requests. If port 8080 is taken, choose another port
and change `openai.url` in the game config to match.

## Try Without a Reference

Use [breeze_design.json](../../configs/breeze_design.json) in the
[two-file game setup](../../README.md#set-it-up), then start the game and press
**V**. This preset does not require a saved voice.

Edit `openai.extra_body.instructions` for the default voice description, or
`voices.<speaker>.extra_body.instructions` for an individual character. Keep
the relevant `voice` or `default_voice` set to `null` to omit the API voice
field. A fixed seed does not guarantee the same voice on every line; use saved
reference voices for a consistent cast.

## Use Saved Character Voices

1. In the Breeze web UI, open **Clone**, select a reference WAV you have
   permission to use, and enter its **exact transcript**.
2. Enter a permanent name under **Save As**, such as `narrator`, and click
   **Save Voice**. The server stores it as a `.breeze` file in its voices folder.
3. Use [breeze.json](../../configs/breeze.json) instead of the design preset.
   Replace the placeholder IDs in `default_voice` and `voices` with the names
   shown in **Voice Library**. Use the plain ID, for example `narrator`, not a
   filename or an ID with a `clone:` prefix.

The game only sends the saved ID, so the server does not have to re-encode
the reference for every line. To direct delivery, add `instructions` and a
`cfg_scale` override to a character's voice entry. The preset uses `cfg_scale: 1`
for straight cloning and `2.5` for the directed example. Higher guidance can
follow instructions more closely, but is slower.
[Saved voices](https://github.com/HoppouAI/Breeze-TTS-2.cpp/blob/v0.1.7/docs/voices.md)

If upgrading an older Breeze setup, re-save its reference WAVs and transcripts
in the new web UI. Start with one of the updated presets and copy your speaker
names and instructions into it. The old server's voice IDs and settings do not
carry over as-is.

## Hardware and Quality

Vulkan supports NVIDIA, AMD and Intel GPUs. The x64 releases need AVX2. On
Linux the prebuilt release requires glibc 2.35 or later and the Vulkan build
needs a Vulkan loader (e.g. `libvulkan1` on Debian/Ubuntu). Add `--cpu` to force
CPU mode. Real-time CPU generation is not guaranteed.
[Release requirements](https://github.com/HoppouAI/Breeze-TTS-2.cpp/releases/tag/v0.1.7)

| Model variant | Approx. VRAM for TTS | When to use it |
| --- | ---: | --- |
| Q8_0 | 4 GB | Start here |
| Q6_K | 3.5 GB | A little less GPU memory |
| Q4_K | 3 GB | Limited GPU memory |
| F16 | 7 GB | Unquantized reference variant |

These are [upstream estimates](https://github.com/HoppouAI/Breeze-TTS-2.cpp/blob/v0.1.7/docs/models.md#quantizing),
not minimum GPU capacities. Leave additional VRAM for the game. Use a standard
variant first; experimental `-dd` variants can degrade on longer speech.

The original Breeze TTS 2 scored **1227 AA Provider Voice Elo** in the
[2026-12-08 snapshot](../ENGINE_COMPARISON.md#artificial-analysis-quality).
That is a base-model reference, not a separate score for a GGUF variant. The
[model license](https://huggingface.co/BreezeBlue/Breeze-TTS-2#license-and-responsible-use)
sets research and non-commercial terms for the weights and self-hosted output.

## Streaming Details

Both presets send OpenAI-compatible JSON to `/v1/audio/speech`. With
`response_format: pcm` and `stream_format: audio`, the server streams raw
24 kHz mono s16le to ffplay. No `stream: true`, WebSocket, or SSE is needed.
The mod briefly retries HTTP 409 for the current line if the server is busy.
[Server API](https://github.com/HoppouAI/Breeze-TTS-2.cpp/blob/v0.1.7/docs/server.md#openai-compatible-requests)
