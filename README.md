# Video Digest

**Timestamped study notes and tutorial handoffs for Codex.**

Video Digest turns YouTube tutorials and local recordings into notes you can use while you work. Follow a takeaway back to the caption or frame that supports it, check the exact wording of a menu or code example, and hand the steps to Codex when you’re ready to try them in your own project.

[Quick start](#quick-start) · [Sample digest](examples/chrome-devtools-flexbox.md) · [Usage guide](docs/usage.md)

![Video Digest workflow with caption and frame collection, evidence review, and timestamped study notes](docs/assets/video-digest-flow.svg)

## What you can do with it

- **Study a tutorial.** Get the practical steps in order, with timestamps you can jump back to and coverage notes that show where captions are missing.
- **Check what was on screen.** Review sampled frames for slides, commands, diagrams, and interface controls. When captions describe an action and a frame shows a different part of that action, each gets its own timestamp. The recap preserves that distinction.
- **Break down an edit.** Collect cut times, a storyboard, and reference frames for each shot. Enable OCR when the visible text matters and check its wording against the frame.
- **Apply what you learned.** Give a reviewed digest to Codex along with your target project. It can check what’s already in place, adapt the tutorial steps, and verify that they work in your setup.

## What the notes look like

In our test of a Chrome DevTools tutorial, the captions described how to find an affected element. The sampled frame showed the detail list. Video Digest recorded each observation at its own time.

| Time | Evidence | Study note |
| --- | --- | --- |
| `0:40.04` | Inspected frame | The CSS Overview report shows a list of elements using the border color `#DADCE0`. |
| `0:41.5`, `0:43.8` | Captions | The presenter says you can open an affected element in the Elements panel and fix the color there. |

See the [full caption-based sample](examples/chrome-devtools-flexbox.md) for a separate tutorial on debugging Flexbox.

## Quick start

Clone or download this repository using **Code**. Open its folder in Windows PowerShell with **Python 3.11 or newer** installed. The regression checks use Python 3.13. Install **Node.js** if you plan to download YouTube video for frame analysis.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Open this repository in Codex and start with a prompt like this. Add a YouTube link or a local video path on the next line.

> $video-digest Give me timestamped study notes for this tutorial. Capture the steps I can try and point out gaps in the available evidence.

To prepare evidence directly from a local recording and a timed caption file, replace these example paths with your own.

```powershell
.\.venv\Scripts\python.exe .\scripts\digest.py '.\tutorial.mp4' --captions '.\captions.json' --mode visual
```

The command prints the path to `EVIDENCE.md`. Open it for the transcript, frame index, and coverage report, or give that path to Codex for the digest. The [usage guide](docs/usage.md#collect-captions-and-frames) covers YouTube inputs, caption JSON, and precise frame timestamps.

## Choose what to collect

| Mode | What you get |
| --- | --- |
| **Transcript** | The default mode collects timestamped captions and a coverage report without downloading video. |
| **Visual** | `--mode visual` adds sampled frames and a timestamp index. Use `--at` to inspect a particular moment. |
| **Shot breakdown** | `--shot-breakdown` adds shot boundaries, a storyboard, and reference frames through the [optional shot workflow](docs/usage.md#optional-shot-breakdown). Add `--shot-ocr` when you need visible text. |
| **Speech transcription** | [Optional local Whisper and browser workflows](docs/usage.md#optional-transcription) prepare machine-generated captions when usable captions are unavailable. Choose this explicitly and verify important quotes against the audio. |

Evidence and generated notes are kept in `outputs/`, with caches in `work/`. A caption track can have gaps, and sampled frames cover selected moments. The [evidence guide](docs/usage.md#read-the-evidence-package) explains how to check both.

## Codex skills

| Skill | Use it for |
| --- | --- |
| [Video Digest](.agents/skills/video-digest/SKILL.md) | Study a recording, check claims against evidence, and write timestamped notes. |
| [Apply Tutorial](.agents/skills/apply-tutorial/SKILL.md) | Turn reviewed notes into steps for a specific project, then check the result when you ask Codex to implement them. |

For decisions or cross-project handoffs, the [evidence sheet](.agents/skills/video-digest/references/evidence-handoff.md) keeps spoken, visible, and independently checked evidence distinct.

Video Digest is a jdpappdev project released under the [MIT license](LICENSE).

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Security](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
