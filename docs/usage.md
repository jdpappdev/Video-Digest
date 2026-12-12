# Video Digest usage guide

[Back to README](../README.md)

Use [the quick start](../README.md#quick-start) to create the project's `.venv`. The PowerShell wrappers and the Python entry points below use that environment. The core requirements include `yt-dlp` and `imageio-ffmpeg`. When downloading YouTube video, put Node.js on PATH for `yt-dlp`'s JavaScript support. Source restrictions and changes can still make a video unavailable.

## Collect captions and frames

You can pass a YouTube watch, share, embed, Shorts, or live video link, or paste the 11-character video ID.

From the repository root:

```powershell
# Captions from a public YouTube video
.\.venv\Scripts\python.exe .\scripts\digest.py 'https://www.youtube.com/watch?v=J5n2aS37rpE'

# Captions and sampled scene frames
.\.venv\Scripts\python.exe .\scripts\digest.py 'https://www.youtube.com/watch?v=J5n2aS37rpE' --mode visual

# Local video with targeted frames at 120 and 245.5 seconds
.\.venv\Scripts\python.exe .\scripts\digest.py 'C:\Videos\tutorial.mp4' --mode visual --at 120 245.5

# Local video with an existing captions file
.\.venv\Scripts\python.exe .\scripts\digest.py 'C:\Videos\tutorial.mp4' --captions 'C:\Videos\captions.json'
```

`.\digest.ps1` accepts the same arguments. Use `--help` for the complete list.

Default transcript mode retrieves captions without downloading video. Visual mode samples scene changes, periodic frames, and the opening and ending. It defaults to 24 selected frames and caps candidate extraction at 600. Use `--interval 60 --max-frames 48` to change sampling, or `--at` to request frames at exact seconds. A visual run with a local file can still produce frames when speech is unavailable.

A supplied caption file uses JSON with a `segments` array. Each segment has numeric `start` and `duration` values in seconds and a string `text`. An optional `metadata.duration` helps check coverage. Convert SRT or VTT separately before passing captions to the tool.

## Read the evidence package

| File | What it contains |
| --- | --- |
| `EVIDENCE.md` | The starting point for reviewing the attempt. |
| `manifest.json` | Source, settings, errors, and coverage information. |
| `transcript.txt` and `transcript.json` | Readable captions and the underlying segment data when speech is available. |
| `visual/scene_index.csv` | Frame timestamps and file paths after successful visual preparation. |

Use `coverage.speech.first_seconds` and `coverage.speech.end_seconds` in the
manifest to report the caption range. Compare it with the reported video duration
and account for gaps. Each bracketed timestamp in `transcript.txt` marks a cue
start. In `transcript.json`, add each cue's `start` and `duration` to recover its
end, then use the latest end for coverage. If you have only cue starts and no
recorded endpoint, leave the coverage end unknown.

Open the relevant images before citing visual details. Distinguish speech, visual
observations, and inferences. The caption span describes track timing. Speech
accuracy and completeness need separate evidence.

The command returns `0` for a prepared or reused package, or `2` when evidence is incomplete or arguments are invalid. Check the attempt logs for missing captions, access failures, or timeouts. Public media can fail to load. Use a public source you can access, supply captions you already have, or describe the evidence gap.

### Cache and local files

Successful evidence packages are reused after an integrity check. Changed inputs and sampling settings can produce new packages. `--refresh` starts a new evidence attempt and retains downloaded media. To refetch remote media, remove the corresponding `work/media/<video-id>` cache folder first. Old attempts are retained, including partial ones.

Leave `VIDEO_DIGEST_STATE_ROOT` unset for ordinary use. Regression checks use it to point generated files at isolated temporary storage. Avoid simultaneous writes for the same source and options. Keep recordings, evidence, browser cookies, and model caches out of repository commits.

## Optional shot breakdown

[REA Video](https://github.com/JuneYaooo/rea-video) provides cut times, a
storyboard, and first and last frames per shot. Install it separately if you
need shot-level evidence. Put both `ffmpeg` and `ffprobe` on PATH.

From the Video Digest repository root, use Python 3.13 for the separate
REA Video environment. Then prepare the face detector explicitly.

```powershell
py -3.13 -m venv .venv-rea
.\.venv-rea\Scripts\python.exe -m pip install "rea-video @ git+https://github.com/JuneYaooo/rea-video.git@79840bd201216ffa040a9ac93d4eaf1a0cda0266"
.\.venv\Scripts\python.exe .\scripts\rea_shots.py --prepare-models
.\.venv\Scripts\python.exe .\scripts\digest.py 'C:\Videos\tutorial.mp4' --shot-breakdown
```

If you already have the pinned CLI on PATH, it can be reused. You can also set
`VIDEO_DIGEST_REA_CLI` to its executable path. Shot collection runs locally
without a vision API. `--shot-breakdown` enables visual mode and uses the same
video as the frame sampler, including cached media for accessible YouTube sources.
Open `shot-breakdown/VIDEO.md`, `report.html`, and `storyboard.jpg` in the
shot package, then review the frames before relying on inferred production labels.

### Enable OCR only when you need visible text

The default shot run leaves OCR off. If you need Latin-script text from a
frame, install the OCR extra in the REA Video environment, prepare the OCR
model, and explicitly opt in to OCR for that run.

```powershell
.\.venv-rea\Scripts\python.exe -m pip install "rea-video[ocr] @ git+https://github.com/JuneYaooo/rea-video.git@79840bd201216ffa040a9ac93d4eaf1a0cda0266"
.\.venv\Scripts\python.exe .\scripts\rea_shots.py --prepare-models --ocr
.\.venv\Scripts\python.exe .\scripts\digest.py 'C:\Videos\tutorial.mp4' --shot-breakdown --shot-ocr
```

Model preparation downloads the selected files and checks their hashes under
`work/rea-video/models/`. Digest runs use those cached models. If an OCR pass
finds subtitle lines, its draft SRT appears at
`shot-breakdown/packaging/subtitles.srt`. Read the wording directly from the
matching frame, then compare it with the OCR draft. For a mismatch, record the
timestamp, draft text, and verified frame wording. If the text is unreadable,
try a sharper targeted frame or mark the wording unverified and omit the exact
quote. Preserve approved captions and keep visible text separate from speech.

## Optional transcription

Try supplied or retrievable captions first. Opt in to transcription when speech matters and those captions are unavailable. Machine-generated captions may omit or mishear speech. Check important quotes against the audio.

### Local Whisper

Use an approved Python 3.13 installation to set up the separate Whisper environment. The main environment remains responsible for preparing evidence.

```powershell
py -3.13 -m venv .venv-whisper
.\.venv-whisper\Scripts\python.exe -m pip install -r requirements-whisper.txt

.\.venv\Scripts\python.exe .\scripts\digest.py 'C:\Videos\tutorial.mp4' --transcribe-missing --whisper-python '.\.venv-whisper\Scripts\python.exe'
```

The default model is `base`. If its weights are missing and you choose to download them, add `--allow-whisper-model-download`. Weights are stored under `work/whisper-models/`. For a YouTube source, the transcription fallback fetches audio when needed if usable video is absent from the cache. Keep your Windows protections in place if the native runtime cannot start.

### Local recording in the browser

```powershell
.\transcribe-browser.cmd 'C:\Videos\tutorial.mp4'
```

The launcher prepares a mono WAV and opens a local browser page. Select `work/browser-transcription/input.wav`, choose a model, and start transcription. The browser fetches its JavaScript library and selected model from public hosts. Audio is processed in the browser. The page saves the result locally as JSON. Use that file with `--captions`. Press Ctrl+C to cancel the local server if needed.

## Apply a tutorial

First review the digest, including any missing or unclear steps. Then ask Codex to apply it to your chosen project:

```text
$apply-tutorial Apply this tutorial to C:\path\to\my-project.
Use the existing digest. Check what is already set up, adapt the steps to
this project, and verify that the outcome works.
```

Codex inspects the target, identifies prerequisites or decisions, and records progress and completion checks. If you only need the mission record, run:

```powershell
.\.venv\Scripts\python.exe .\scripts\mission.py --title 'Set up tutorial workflow' --target 'C:\path\to\my-project' --digest '.\outputs\my-digest.md'
```

The command scaffolds `mission.md` and `source.json` under `outputs/missions/`. Implementation starts when you ask Codex to apply the tutorial. Captions, on-screen commands, and linked resources are source material. Review and adapt them to the target before using them.

## Repository layout

| Path | Purpose |
| --- | --- |
| `.agents/skills/video-digest/` | Transcript and frame analysis guidance. |
| `.agents/skills/apply-tutorial/` | Implementation and verification workflow. |
| `scripts/` | Evidence preparation, optional transcription, and mission scaffolding. |
| `examples/` | Curated examples based on public source material. |
| `licenses/` | Preserved upstream notices. |

See the [third-party notices](../THIRD_PARTY_NOTICES.md) for attribution. The caption extractor retains the nested XML text and UTF-8 handling fixes.
