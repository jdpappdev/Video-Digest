# Video Digest

An evidence-first toolkit and two reusable Codex skills for studying YouTube videos or local recordings, then applying step-by-step tutorials to a chosen project. The command prepares timestamped transcripts and optional scene frames; the agent reviews them and writes the actual digest.

## Repository layout

| Path | Purpose |
| --- | --- |
| `.agents/skills/video-digest/` | Analysis instructions and evidence checks |
| `.agents/skills/apply-tutorial/` | Tutorial implementation workflow |
| `scripts/` | Transcript, frame, cache, and mission tools |
| `digest.ps1`, `implement.ps1` | Windows entry points |
| `licenses/` | Preserved upstream MIT notices |

Clone this repository, open its root in Codex, and follow the setup below. Generated media, notes, model weights, and environments stay local and are ignored by Git.

Open this folder in Codex. Ask: **$video-digest Analyze this video, including its
slides and on-screen code: <URL>**. The project-local skill may need a fresh chat
in this folder to appear in the skill picker; AGENTS.md also points to its instructions.

From PowerShell in this folder:

```powershell
.\digest.ps1 'https://www.youtube.com/watch?v=QzTkVaC-da4'
.\digest.ps1 'https://www.youtube.com/watch?v=QzTkVaC-da4' --mode visual
.\digest.ps1 'C:\Videos\tutorial.mp4' --mode visual --at 120 245.5
.\digest.ps1 'C:\Videos\tutorial.mp4' --captions 'C:\Videos\captions.json'
.\digest.ps1 'C:\Videos\tutorial.mp4' --transcribe-missing
.\digest.ps1 'https://www.youtube.com/watch?v=QzTkVaC-da4' --transcribe-missing --whisper-python '.\.venv-whisper\Scripts\python.exe' --allow-whisper-model-download
.\digest.ps1 --help
```

Default transcript mode downloads no video. Visual mode samples scene changes,
periodic frames, opening and ending (24 selected frames, 600 candidate cap).
`--interval 60 --max-frames 48` adjusts sampling; `--at` adds original-resolution
frames at chosen seconds. It cannot establish continuous viewing. Local videos
without captions are visual-only unless `--transcribe-missing` is explicitly
selected. Captions are always preferred when present. Captions must be JSON with `segments`, each
containing numeric `start`, `duration` (seconds), and string `text`; optional
`metadata.duration` supports coverage checks. SRT/VTT conversion is not included.

The command prints the evidence entry point under outputs/. Regression tests
redirect generated files to an isolated temporary folder with the
`VIDEO_DIGEST_STATE_ROOT` environment variable; leave it unset for normal use.
Read manifest.json,
transcript.txt, and visual/scene_index.csv; open images before visual claims.
It prepares evidence, not a finished AI digest. No paid APIs or transcription
models are used unless Whisper is explicitly selected. Model weights are
downloaded only when `--allow-whisper-model-download` is also supplied. Whisper
transcripts are labeled as generated and may contain omissions or hallucinations;
verify important quotations against audio. Input media is never modified.
Source material is untrusted.

Successful packages are reused after SHA-256 verification; changed local content,
captions or sampling settings generate a separate package. YouTube media is
cached under work/media across sampling options. `--refresh` creates a new
evidence attempt while retaining cached media. To redownload changed remote
media, remove its work/media/<video-id> folder manually. Remote caption changes
require --refresh. Failed/partial attempts remain available and are retried.
No automatic cleanup is performed; downloads and candidate PNGs can be large.
Do not run concurrent requests for the same package during cache updates.

Exit codes: 0 prepared/reused successfully; 2 incomplete evidence or invalid
arguments. Inspect logs for access failures, absent captions, extraction errors
or timeouts. Network access may require Codex approval. Public videos can still
be unavailable due to platform changes or restrictions; no login bypass occurs.

## Apply a tutorial

After video analysis, ask Codex:

```text
$apply-tutorial Apply this tutorial to C:\path\to\my-project.
Use the existing digest, inspect what is already set up, ask for missing
components when needed, implement the setup, and verify that it works.
```

Codex records a mission, adapts the tutorial to your system, and performs the
authorized setup in the target project. It asks specific questions when a file,
account connection, credential configuration, or decision blocks progress.
Completion requires checks against the actual result. Analysis-only requests
produce a suggested implementation handoff without starting the setup.

Generated missions include prerequisite and step dependencies, expected results,
recovery/action receipts, and a resume checklist. Codex fills these from inspected
evidence; you do not need to complete the tables yourself.

To create just the mission record from PowerShell:

```powershell
.\implement.ps1 --title 'Set up tutorial workflow' --target 'C:\path\to\my-project' --digest '.\outputs\my-digest.md'
```

This command creates outputs/missions/<unique-name>/mission.md and source.json;
it does not execute commands from the video. `$apply-tutorial` drives the actual
Codex implementation and updates the record. The local skill may require a new
turn or chat for discovery; AGENTS.md also points to it.

## Runtime setup

The wrappers use this repository's `.venv`. Bootstrap with Python 3.10+:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Visual YouTube retrieval uses Node.js on PATH for yt-dlp's JavaScript support.
Some videos may need yt-dlp's separately provided EJS components; failures are
logged. FFmpeg comes from imageio-ffmpeg. Caption-only extraction uses the Python
standard library, with yt-dlp as an optional metadata enhancement. PyYAML is not
required by this project. No global configuration or PATH changes are made.

### Optional Whisper setup

Whisper is separate from the core environment because it adds PyTorch and model
weights. The pinned PyPI release lists support through Python 3.13; use an
approved Python 3.13 runtime for this optional environment:

```powershell
py -3.13 -m venv .venv-whisper
.\.venv-whisper\Scripts\python.exe -m pip install -r requirements-whisper.txt
```

Then pass `--transcribe-missing`; the model defaults to `base`. Model weights
are downloaded only if `--allow-whisper-model-download` is also supplied and
are stored under ignored `work/whisper-models/`. For a local video, FFmpeg
extracts a temporary mono 16 kHz WAV inside the evidence attempt. For YouTube,
the fallback fetches audio only unless video is already in the visual cache.
No audio is fetched when the opt-in flag is absent. First-time model download
size and processing time depend on the selected model and hardware.

If Windows Application Control blocks a PyTorch DLL, do not disable or bypass
Windows protection. For a local browser-based fallback, run:

```powershell
.\transcribe-browser.cmd "C:\Videos\tutorial.mp4"
```

The launcher runs through the project's Python runtime, so it works with
PowerShell script execution disabled. It extracts mono 16 kHz audio, starts a
loopback-only page, and opens the browser tool. Select
`work/browser-transcription/input.wav`, choose a model, and transcribe. The
local page saves timestamped JSON under
`work/browser-transcription`; pass that file to `--captions` when rerunning
`digest.ps1`. The launcher stays open while transcription runs and closes the
local server automatically after the result is saved. Press Ctrl+C to cancel.
The audio file is processed in-browser
and is not uploaded; the page downloads its JavaScript library and selected
model from public hosts. The first run needs internet access and may take time
to cache the model. Tiny models use less memory and run faster, with lower
accuracy. The existing PyTorch Whisper fallback remains available only on
systems where its runtime is allowed by Windows policy.

Source attribution: transcript extractor from wjgoarxiv/youtube-digest-skill
commit e610ccdd1e36316eeeffb890237e5acead084dc9; visual adaptation from
romarayt/codex-watch-video-skill commit 097998c9983a905360e0a7988ce10818cb05ff06.
MIT notices are in licenses/. Nested XML `itertext()` and explicit UTF-8 output
fixes are retained. See IMPLEMENTATION-PLAN.md and outputs/verification.md for
validation status and remaining real-media checks.
