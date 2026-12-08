# Engine Comparison

Use original-model evaluations as a quality reference. Hardware and speed
figures describe the specific inference setup named in each row.

## Hardware and Memory

TTS memory usage is not the card size needed to run it alongside a game.
Some figures below are estimates, some reflect memory reserved by PyTorch,
and others are whole-GPU readings. The source and measurement type matter.

| Model / Setup | Published VRAM Reference | What Was Measured or Reported |
| --- | --- | --- |
| Breeze TTS 2 (.cpp / GGUF) | ~3 GB Q4_K; ~3.5 GB Q6_K; ~4 GB Q8_0; ~7 GB F16 | [Breeze .cpp estimates](https://github.com/HoppouAI/Breeze-TTS-2.cpp/blob/v0.1.7/docs/models.md#quantizing), not minimum card sizes |
| Kokoro 82M / Kokoro-FastAPI | 758 MiB reclaimed after short speech; 1656 MiB after long-form | [Upstream CUDA unload test](https://github.com/remsky/Kokoro-FastAPI/blob/master/README.md#model-unload--vram-reclaim) on RTX 4060 Ti; the CPU image uses no VRAM |
| VibeVoice Realtime 0.5B | ~2 GB | [Upstream CUDA wrapper estimate](https://github.com/marhensa/vibevoice-realtime-openai-api#features) |
| Qwen3-TTS 12Hz Base 0.6B | 3050-4066 MiB reserved | [Faster Qwen Studio streaming test](https://github.com/hangry-labs/faster-qwen3-tts-studio/blob/main/benchmarks/streaming/DECODER_CONTEXT_RESULTS.md), BF16, RTX 5070 Ti, two decoder context sizes |
| Qwen3-TTS 12Hz Base 1.7B | 4994-6094 MiB reserved | Same test. These are PyTorch reservation peaks for the local Base checkpoints, not whole-card readings or measurements of our selected fork |
| Chatterbox Original 500M | ~6-7 GB | [Community reports cited by a maintainer](https://github.com/resemble-ai/chatterbox/issues/44), not a controlled benchmark |
| Chatterbox Turbo 350M | Lower than Original per the [publisher](https://github.com/resemble-ai/chatterbox#-model-zoo) | NVIDIA's [NVIGI plugin](https://docs.nvidia.com/ace-for-games/chatterbox-tts/getting-started.html#prerequisites) reports ~2.3 GB for TTS alone; that number does not apply to the supplied HTTP server setup |
| Chatterbox Multilingual V3 | ~3.5 GB allocated by PyTorch for a short clone | [Independent RTX 5080 test](https://vram16.ullu-egg.com/en/models/chatterbox-multilingual/#benchmark-results) with the official Python inference code. Whole-GPU peaks across workloads were 5.3-6.5 GB, including ~1.6 GB for the desktop |

The [Kokoro benchmark script](https://github.com/remsky/Kokoro-FastAPI/blob/master/examples/assorted_checks/benchmarks/benchmark_model_unload.py)
samples the whole GPU with `nvidia-smi`. After the short request it reported
3.11 GiB loaded, versus 2.37 GiB with the model unloaded. The 758 MiB
difference is memory released on unload, about 0.74 GiB. The longer workload
left 3.98 GiB loaded and released about 1.62 GiB. These are differences between
settled readings, not inference peaks or minimum VRAM requirements: the
unloaded baseline still includes the host's GPU usage and CUDA context.

Both Qwen Base sizes were [benchmarked by original Faster Qwen](https://github.com/andimarafioti/faster-qwen3-tts#results)
on an [8 GB RTX 4060](https://www.nvidia.com/en-us/geforce/news/ultimate-guide-to-4060/).
That establishes a working card, not 8 GB consumed. The README's suggested
card sizes allow some room for the game but no particular game load was
tested. For Chatterbox, use the HTTP server's setup requirements rather than
the Turbo plugin footprint; its [CUDA 12.8 guide](https://github.com/devnen/Chatterbox-TTS-Server/blob/main/README_CUDA128.md#prerequisites)
recommends 8 GB or more.

For **system RAM**, start with **16 GB for the server plus a game**, or **32 GB**
for more headroom with larger games, Docker/WSL, and other applications. These
are project planning recommendations, not claimed official minima. RAM and VRAM
are separate budgets. Add the game's GPU usage to the TTS budget, or run the
server on another computer. Precision, CUDA graphs, context buffers, and cached
voices can change a fork's footprint even when its model weights are unchanged.

## Artificial Analysis Quality

Snapshot checked **2026-12-08**: all-category Provider Voice board and
English Controlled Voice board. Values include published 95% intervals.

| Underlying Model | Provider Voice Elo | Controlled Voice Elo | Quality Reference |
| --- | --- | --- | --- |
| Breeze TTS 2 | 1227 +/-12 | 1020 +/-11 | Base-model scores; not GGUF measurements |
| Kokoro 82M v1.0 | 1058 +/-10 | - | Upstream model score for Kokoro servers |
| Chatterbox Original | 1022 +/-11 | 939 +/-13 | Upstream Original-model score |
| Chatterbox Turbo / Multilingual | - | - | Original is a family reference only; see [Turbo listening tests](https://github.com/resemble-ai/chatterbox#evaluation) |
| VibeVoice Realtime 0.5B | - | - | Official WER/speaker-similarity results below |
| Qwen3-TTS 12Hz Base 0.6B / 1.7B | - | - | Official WER/speaker-similarity results below |
| VibeVoice 1.5B (reference only) | 953 +/-14 | - | Different model from Realtime 0.5B |
| Hosted Qwen3 TTS (reference only) | 930 +/-13 | - | Hosted Arena entry; not either local Base checkpoint |

Sources: [Provider Voice](https://artificialanalysis.ai/text-to-speech/leaderboard/provider-voice),
[Controlled Voice](https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice).

Elo measures listener preference. Provider Voice uses provider-offered voices;
Controlled Voice uses common cloned references. The latter is not a percentage
of speaker-identity fidelity. Boards are fitted independently: compare within
a column, not across columns. Scores change over time. Neither measures the
mod's local latency or memory. [AA methodology](https://artificialanalysis.ai/methodology/text-to-speech).

Scores describe the evaluated model, not the HTTP wrapper or a quantized
variant. Quantization, reference recordings, and sampling settings can affect
output.
A dash means no matching score is given here. A family reference is the score
of a named related model, not an estimate of the missing score. In particular,
the hosted Qwen3 TTS entry is distinct from Qwen-Audio-3.1-TTS-Plus.

## Other Original-Model Quality Results

Models without an exact AA entry still have useful published evaluations.

| Exact Model | Benchmark | Word Error Rate (Lower Is Better) | Speaker Similarity (Higher Is Better) |
| --- | --- | --- | --- |
| Qwen3-TTS-12Hz-0.6B-Base | SEED test-en | 1.32% | See separate multilingual benchmark below |
| Qwen3-TTS-12Hz-1.7B-Base | SEED test-en | 1.24% | See separate multilingual benchmark below |
| VibeVoice-Realtime-0.5B | SEED test-en | 2.05% | 0.633 |
| VibeVoice-Realtime-0.5B | LibriSpeech test-clean | 2.00% | 0.695 |

Sources: [Qwen official model-card evaluation](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base#evaluation),
[Microsoft Realtime 0.5B evaluation](https://github.com/microsoft/VibeVoice/blob/main/docs/vibevoice-realtime-0.5b.md#results).

Qwen's **separate multilingual test set, English subset**, reports speaker SIM
**0.829 for 12Hz 0.6B Base** and **0.775 for 12Hz 1.7B Base**. Those values belong
to that test, not to the SEED rows. A larger model does not win every metric.

WER measures whether spoken words match the requested text; SIM measures
speaker-embedding similarity. Neither is a naturalness/listener-preference score
or an AA Elo substitute. Results from different authors may use different
evaluation pipelines, so use them as model evidence rather than one combined
ranking. Listen to each original project's demos when selecting a voice.

## Cloning and Expression

| Setup | Prepare a Voice | Delivery Control |
| --- | --- | --- |
| Kokoro preset | Ready-made voice ID | Voice choice; additional clone-tuning is outside this preset |
| VibeVoice Realtime | Shipped preset or compatible `.pt` file | Ready-made voices; no public cloning workflow in this wrapper |
| Qwen Base | Reference audio + transcript + server `voices.json` | Reference delivery; no written style instruction for Base |
| Chatterbox | Predefined file or `reference_audio` filename | Original tuning differs from Turbo |
| Breeze clone | Save reference audio + exact transcript as a server profile | Optional per-character instructions |
| Breeze design | Describe a voice in text | Voice design and delivery instructions |

See the engine guides for language support and registration. Cloning support
alone does not establish reference fidelity. This project has not measured
comparative cloning fidelity; listen to common samples before choosing.
See [Emotion and Delivery](../README.md#emotion-and-delivery) for in-game
controls and current limits.
Breeze's locally hosted model/outputs have research and non-commercial terms
separate from the server code. [Model license](https://huggingface.co/BreezeBlue/Breeze-TTS-2#license-and-responsible-use).

## Local Speed

No comparative benchmark series is published yet. The VibeVoice wrapper advertises
about 0.5 RTF on an RTX 3060; that is an upstream result, not a mod measurement.
[Source](https://github.com/marhensa/vibevoice-realtime-openai-api#features).
Record first-audio delay, generation time, output duration, peak RAM/VRAM,
hardware, server revision, and concurrent game load. Separate cold and warm runs.
See [benchmark procedure](DEVELOPMENT.md#benchmark-procedure).

### Breeze .cpp Benchmarks

The .cpp project's v0.1.6 Vulkan tests report **1.99x real time at Q8_0** and
**2.41x at Q4_K** on a 12 GB RTX 3060 with its tensor-core limit unlocked, using
one stream at `cfg_scale: 1`. Here 2x means two seconds of audio generated per
second of wall-clock time. These are server throughput results, not in-game
latency or a promise for every Vulkan device.
[Published benchmarks](https://github.com/HoppouAI/Breeze-TTS-2.cpp/blob/v0.1.7/docs/performance.md#whats-new-in-v016)

### Breeze .cpp Local Check

On 2026-12-08, the Windows v0.1.7 server with Q8_0 and Vulkan on an RTX 4070 Ti
returned streamed 24 kHz mono PCM for both presets. A single short test line
returned its first audio bytes in about 368 ms for voice design and 422 ms for
a saved clone. These are individual requests, not averaged results, audible
onset timings, or memory measurements.

A separate muted curl/ffplay run completed with both exit codes zero. With
the real server and a Ren'Py stub, replacing lines rapidly stopped the old
playback and finished the latest line; switching self-voicing off stopped
both processes. Playback in an actual game and audible quality were not tested.
