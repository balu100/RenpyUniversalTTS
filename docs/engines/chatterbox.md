# Chatterbox

Pick the model in your server: Original, Multilingual, or Turbo. The model
variants differ in controls and language support; AA's Original Chatterbox score
does not establish Turbo quality. See [Engine Comparison](../ENGINE_COMPARISON.md).
For Original Chatterbox, a maintainer on the original project's tracker cites
local community reports around 6-7 GB VRAM; 8 GB is a practical starting budget.
[Original-project memory discussion](https://github.com/resemble-ai/chatterbox/issues/44).

## Start a Server

For the current upstream server:

```sh
git clone https://github.com/devnen/Chatterbox-TTS-Server
cd Chatterbox-TTS-Server
docker compose up -d --build
```

This is its default NVIDIA route. CPU users instead run
`docker compose -f docker-compose-cpu.yml up -d --build`. Other GPU generations
and AMD use their own Compose files.
[Hardware-specific installation](https://github.com/devnen/Chatterbox-TTS-Server#using-docker-compose-recommended).

The stock presets use `http://127.0.0.1:8004/tts`, the default from the
upstream Compose setup. If you publish another port or run the server on
another computer, change `chatterbox.url` to match.

## Match the Audio Format

Stock native `/tts` streams **WAV**, so start with one of the `_wav.json`
presets below. The mod infers encoded playback from `output_format: "wav"`.
If migrating an older config to stock Chatterbox, also remove any explicit
`audio.raw_pcm: true` or change it to `false` so ffplay decodes the WAV header
correctly. Older server builds without streaming can use WAV with
`stream: false`.
[Upstream streaming behavior](https://github.com/devnen/Chatterbox-TTS-Server#-v200-highlights-new).

The original [predefined PCM preset](../../configs/chatterbox_predefined.json)
and [clone PCM preset](../../configs/chatterbox_clone.json) still target a
**PCM-capable fork** on port `8880`. Keep using them if that is your setup.

## Predefined and Cloned Voices

For stock Chatterbox, use
[chatterbox_predefined_wav.json](../../configs/chatterbox_predefined_wav.json)
for predefined voices, or
[chatterbox_clone_wav.json](../../configs/chatterbox_clone_wav.json) for cloning.
Rename the chosen file to `game/renpy_universal_tts_config.json`.

Predefined filenames must exist in the server's `voices/` directory. Clone
filenames must exist in its **`reference_audio/` directory**, not the game folder.
The mod sends a filename and does not upload a recording.

```json
"profiles": {
  "ExampleName1": {
    "voice_mode": "clone",
    "reference_audio_filename": "example_reference.wav"
  },
  "ExampleName2": {
    "voice_mode": "predefined",
    "predefined_voice_id": "Emily.wav"
  }
}
```

Every profile inherits all `default_profile` values. A speaker overrides only
the fields it supplies; switching modes removes the other mode's filename from
the API request. The stock presets use filenames from upstream's sample
voices and reference recordings. The old PCM presets use different examples;
replace those names with files present in your own server folders.

Turbo does not implement all Original tuning controls. Remove unsupported
`temperature`, `exaggeration`, `cfg_weight`, or `speed_factor` fields if the
selected server/model rejects them; consult that server's `/docs`.
Turbo's inline vocal cues such as `[laugh]` work in the server UI or with a
direct API request. This mod removes square brackets from game dialogue before
sending it, so they do not work as Turbo tags in-game.
Keep `split_text: true` and `chunk_size: 50` as the project's established split
settings, then tune against your server's schema and units.

Return to [game installation](../../README.md#set-it-up).
