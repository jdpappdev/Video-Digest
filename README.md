# Video Digest

**Turn a YouTube tutorial or local recording into notes you can jump back to.**

Video Digest prepares timestamped captions, optional frame samples, and local shot breakdowns. Its Codex skills turn that evidence into study notes, then help apply a tutorial to a project when you ask.

[See a real example](examples/chrome-devtools-flexbox.md) · [Quick start](#quick-start) · [Usage guide](docs/usage.md) · [MIT license](LICENSE)

![Video Digest workflow showing caption and frame collection, evidence review, and timestamped study notes](docs/assets/video-digest-flow.svg)

## What the notes look like

This excerpt comes from a real [Chrome DevTools tutorial on CSS Flexbox](https://www.youtube.com/watch?v=J5n2aS37rpE).

| Jump to | What to try |
| --- | --- |
| [0:09](https://www.youtube.com/watch?v=J5n2aS37rpE&t=9s) | Open the Flexbox editor beside the `display: flex` declaration and try the centering controls. |
| [0:50](https://www.youtube.com/watch?v=J5n2aS37rpE&t=50s) | Click the `flex` badge to show the overlay while adjusting item spacing. |
| [2:30](https://www.youtube.com/watch?v=J5n2aS37rpE&t=150s) | Use **Layout → Flexbox** to find containers and toggle their overlays. |

The caption track covered **0:03.4–3:47.6** of a reported **3:56**. The example labels its coverage gaps and unreviewed audio and frames. [Read the full sample](examples/chrome-devtools-flexbox.md).

Visual digests distinguish what the captions describe from what an inspected frame shows. When they support different parts of a step, the notes link to each moment separately. The recap keeps the same distinction.

## Quick start

Use **Windows PowerShell** and **Python 3.10+**. Start in the folder where you keep your projects. Use **Node.js** on your PATH if you want to fetch YouTube video for visual analysis.

```powershell
git clone https://github.com/jdpappdev/Video-Digest.git
cd Video-Digest
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Open the repository folder in Codex and ask:

> Turn this tutorial into concise timestamped study notes. Explain the practical steps and show where caption coverage is incomplete: https://www.youtube.com/watch?v=J5n2aS37rpE

If Codex needs an explicit selection, start a fresh chat in this folder and choose `$video-digest`. To prepare the evidence yourself, use the Python entry point, which also works when PowerShell blocks `.ps1` files:

```powershell
.\.venv\Scripts\python.exe .\scripts\digest.py 'https://www.youtube.com/watch?v=J5n2aS37rpE'
```

The command prints the path to `EVIDENCE.md` under `outputs/`. Give that path to Codex to use the prepared captions and coverage report.

Timestamps in `transcript.txt` mark when captions start. For the end of caption coverage, use `coverage.speech.end_seconds` in `manifest.json`. A caption that starts at 10 seconds and lasts 2 seconds ends at 12 seconds. [Read the coverage guide](docs/usage.md#read-the-evidence-package).

## Choose what to collect

| Mode | What you get | When to use it |
| --- | --- | --- |
| **Transcript** | Timestamped caption segments and a coverage report. | Spoken tutorials, talks, and quick study notes. This is the default and fetches no video. |
| **Visual** | Sampled frames with timestamps, plus speech evidence when available. | Slides, diagrams, on-screen code, and software walkthroughs. Codex opens the frames it cites. |
| **Optional shot breakdown** | Cut times, storyboards, and first and last reference frames through REA Video. | Editing rhythms, examples, and shot-by-shot research. |
| **Optional transcription** | Machine-generated captions from local Whisper, or from a browser tool for a local file. | Recordings without usable captions. Setup and model downloads require an explicit choice. |

See the [usage guide](docs/usage.md) for visual mode, existing caption JSON, local transcription, and cache behavior.

## Shot breakdowns with optional OCR

Add `--shot-breakdown` when you want shot timings and reference frames. Video
Digest processes the accessible video locally and links `shot-breakdown/VIDEO.md`
from the evidence package.

**OCR is optional and off by default.** Add `--shot-ocr` to read burned-in
captions or visible labels. Use timed captions or optional speech transcription
for spoken words. Read the text in the frame at the cited timestamp, then compare
it word for word with the OCR draft. Flag differences and quote the frame's
wording. If the frame is unreadable, mark the draft unverified.

```powershell
.\.venv\Scripts\python.exe .\scripts\digest.py 'C:\Videos\tutorial.mp4' --shot-breakdown
.\.venv\Scripts\python.exe .\scripts\digest.py 'C:\Videos\tutorial.mp4' --shot-breakdown --shot-ocr
```

[Set up the optional REA Video workflow](docs/usage.md#optional-shot-breakdown).

## The two Codex skills

- [**Video Digest**](.agents/skills/video-digest/SKILL.md) turns evidence into summaries, practical steps, and timestamped notes. It reports how much material was available and which frames, if any, it actually inspected.
- [**Apply Tutorial**](.agents/skills/apply-tutorial/SKILL.md) takes a reviewed digest and a target project. When you ask to implement it, Codex checks prerequisites, adapts the steps, and records how it verified the result. [See the implementation workflow](docs/usage.md#apply-a-tutorial).

Generated evidence, media, and model files stay in local folders excluded from Git. Frame samples show selected moments and leave gaps between them. YouTube retrieval depends on the availability of public captions and media. [Coverage and troubleshooting](docs/usage.md#read-the-evidence-package).

## Project links

[Contributing](CONTRIBUTING.md) · [GitHub Actions](https://github.com/jdpappdev/Video-Digest/actions) · [Changelog](CHANGELOG.md) · [Security](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
