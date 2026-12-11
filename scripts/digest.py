"""Prepare cached evidence, never a model-generated digest."""
import argparse
import hashlib
import json
import math
import os
import shutil
from pathlib import Path
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
STATE_ROOT = Path(os.environ.get('VIDEO_DIGEST_STATE_ROOT', ROOT)).resolve()
OUTPUTS_ROOT = STATE_ROOT / 'outputs'
WORK_ROOT = STATE_ROOT / 'work'


def write(path, data):
    temp = path.with_name(f'.{path.name}.{uuid.uuid4().hex}.tmp')
    try:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def read_evidence_index(path):
    entry = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(entry, dict):
        raise ValueError('Evidence index must be a JSON object')
    attempt = entry.get('attempt')
    if not isinstance(attempt, str) or attempt in ('', '..') or Path(attempt).name != attempt:
        raise ValueError('Evidence index has an invalid attempt name')
    files = entry.get('files')
    if not isinstance(files, dict) or not {'EVIDENCE.md', 'manifest.json'} <= files.keys():
        raise ValueError('Evidence index is missing required file hashes')
    if type(entry.get('exit_code')) is not int or entry['exit_code'] != 0:
        raise ValueError('Evidence index must point to a successful attempt')
    return path.parent / attempt, files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', help='YouTube URL/ID or local video')
    p.add_argument('--mode', choices=['transcript', 'visual'], default='transcript')
    p.add_argument('--captions', type=Path, help='Supplied transcript JSON with segments: start, duration, text')
    p.add_argument('--language', default='en')
    p.add_argument('--transcribe-missing', action='store_true', help='Opt in to local Whisper transcription when captions are unavailable')
    p.add_argument('--whisper-python', type=Path, help='Python executable in an environment with openai-whisper installed')
    p.add_argument('--whisper-model', default='base', help='Whisper model name (default: base)')
    p.add_argument('--whisper-language', default='auto', help='Whisper language code or auto')
    p.add_argument('--allow-whisper-model-download', action='store_true', help='Explicitly allow downloading missing Whisper model weights')
    p.add_argument('--interval', type=float, default=30)
    p.add_argument('--max-frames', type=int, default=24)
    p.add_argument('--at', type=float, nargs='+', default=[], help='Targeted original-resolution frame times in seconds')
    p.add_argument('--refresh', action='store_true', help='Create a fresh attempt; retain previous evidence')
    p.add_argument('--shot-breakdown', action='store_true', help='Add local REA Video shot timing and reference frames; enables visual mode')
    p.add_argument('--shot-ocr', action='store_true', help='Read visible Latin-script text; requires --shot-breakdown')
    a = p.parse_args()
    if a.shot_ocr and not a.shot_breakdown:
        p.error('--shot-ocr requires --shot-breakdown')
    if a.shot_breakdown:
        a.mode = 'visual'
    if a.allow_whisper_model_download and not a.transcribe_missing:
        p.error('--allow-whisper-model-download requires --transcribe-missing')
    if a.whisper_model not in {'tiny', 'tiny.en', 'base', 'base.en', 'small', 'small.en', 'medium', 'medium.en', 'large', 'large-v1', 'large-v2', 'large-v3', 'large-v3-turbo', 'turbo'}:
        p.error('Unsupported Whisper model name.')
    if a.captions and not a.captions.is_file():
        p.error('Caption file does not exist.')
    if not math.isfinite(a.interval) or a.interval <= 0 or not 2 <= a.max_frames <= 600 or any(not math.isfinite(t) or t < 0 for t in a.at):
        p.error('Use positive interval, 2..600 frames and finite nonnegative target times.')
    if a.at and a.mode != 'visual':
        p.error('--at requires --mode visual')
    local = Path(a.source).is_file()
    if local:
        source = str(Path(a.source).resolve())
        h = hashlib.sha256()
        with open(source, 'rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                h.update(chunk)
        identity = h.hexdigest()
    else:
        from fetch_transcript import extract_video_id
        try:
            identity = extract_video_id(a.source)
        except ValueError:
            p.error('Source must be an existing local file or YouTube URL/ID.')
        source = 'https://www.youtube.com/watch?v=' + identity
    captions_hash = hashlib.sha256(a.captions.read_bytes()).hexdigest() if a.captions else None
    whisper_python = a.whisper_python or (ROOT / '.venv-whisper' / 'Scripts' / 'python.exe')
    if not whisper_python.is_file():
        whisper_python = Path(sys.executable)
    config = dict(version=3, identity=identity, mode=a.mode, language=a.language,
                  transcribe_missing=a.transcribe_missing,
                  whisper_model=a.whisper_model if a.transcribe_missing else None,
                  whisper_language=a.whisper_language if a.transcribe_missing else None,
                  captions=captions_hash, interval=a.interval if a.mode == 'visual' else None,
                  frames=a.max_frames if a.mode == 'visual' else None, at=a.at)
    if a.shot_breakdown:
        from rea_shots import PROFILE_VERSION
        config['shot_breakdown'] = {'version': PROFILE_VERSION, 'ocr': a.shot_ocr}
    key = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:20]
    base = OUTPUTS_ROOT / key
    base.mkdir(parents=True, exist_ok=True)
    cached = base / 'current.json'
    if cached.exists() and not a.refresh:
        try:
            folder, files = read_evidence_index(cached)
            if all((folder / name).is_file() and hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest for name, digest in files.items()):
                print('Cache hit: ' + str(folder / 'EVIDENCE.md'))
                return 0
        except (OSError, ValueError, KeyError):
            pass
    folder = base / (time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6])
    folder.mkdir()
    started = time.monotonic()
    report = dict(source=source, config=config, errors=[], coverage={}, visual_review='not performed', audio_review='not performed')

    def run(name, command, timeout=1800, env=None):
        try:
            r = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout, env=env)
            (folder / (name + '.log')).write_text(r.stdout + '\n' + r.stderr, encoding='utf-8')
            if r.returncode:
                report['errors'].append(name + ' failed; see ' + name + '.log')
            return r.returncode == 0
        except (subprocess.TimeoutExpired, OSError) as e:
            report['errors'].append(name + ': ' + str(e))
            return False

    def whisper_transcribe(media_path):
        import imageio_ffmpeg
        audio = folder / 'speech-audio.wav'
        if not run('audio-extraction', [imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-y', '-i', str(media_path), '-vn', '-ac', '1', '-ar', '16000', str(audio)]):
            return False
        command = [str(whisper_python), str(ROOT / 'scripts/transcribe_whisper.py'),
                   '--input', str(audio), '--output', str(transcript), '--model', a.whisper_model,
                   '--language', a.whisper_language, '--model-dir', str(WORK_ROOT / 'whisper-models')]
        if a.allow_whisper_model_download:
            command.append('--allow-model-download')
        ok = run('whisper', command, 7200)
        try:
            audio.unlink(missing_ok=True)
        except OSError:
            pass
        if ok:
            generated = json.loads(transcript.read_text(encoding='utf-8'))
            report['transcript_source'] = generated.get('transcript_source', 'openai-whisper')
            report['transcription'] = generated.get('transcription', {})
            report['transcription']['model_download_allowed'] = a.allow_whisper_model_download
        return ok

    transcript = folder / 'transcript.json'
    if a.captions:
        transcript.write_bytes(a.captions.read_bytes())
    elif not local:
        for pointer in ([] if a.refresh else OUTPUTS_ROOT.glob('*/current.json')):
            try:
                prior, files = read_evidence_index(pointer)
                previous_manifest = json.loads((prior / 'manifest.json').read_text(encoding='utf-8'))
                previous = previous_manifest['config']
                digest = files.get('transcript.json')
                is_whisper = previous_manifest.get('transcript_source') == 'openai-whisper'
                whisper_cache_matches = (not is_whisper) or (a.transcribe_missing and previous.get('whisper_model') == a.whisper_model and previous.get('whisper_language') == a.whisper_language)
                if previous['identity'] == identity and previous['language'] == a.language and previous['captions'] is None and whisper_cache_matches and digest and hashlib.sha256((prior / 'transcript.json').read_bytes()).hexdigest() == digest:
                    shutil.copy2(prior / 'transcript.json', transcript)
                    report['transcript_cache_source'] = str(prior)
                    if is_whisper:
                        report['transcript_source'] = previous_manifest.get('transcript_source')
                        report['transcription'] = previous_manifest.get('transcription', {})
                    break
            except (OSError, ValueError, KeyError):
                continue
        if not transcript.exists():
            captions_ok = run('transcript', [sys.executable, str(ROOT / 'scripts/fetch_transcript.py'), source, '-l', a.language, '-o', str(transcript)], 180)
            if captions_ok:
                try:
                    captions_ok = bool(json.loads(transcript.read_text(encoding='utf-8')).get('segments'))
                except (OSError, ValueError, AttributeError):
                    captions_ok = False
            if not captions_ok and a.transcribe_missing:
                report['errors'] = [error for error in report['errors'] if not error.startswith('transcript failed;')]
                media = WORK_ROOT / 'media' / identity
                media.mkdir(parents=True, exist_ok=True)
                audio_source = media / 'whisper-source.mp4'
                # Reuse an existing visual cache when available; otherwise fetch audio only.
                media_index = media / 'complete.json'
                cached_media = None
                if media_index.exists():
                    try:
                        entry = json.loads(media_index.read_text(encoding='utf-8'))
                        candidate = media / entry['name']
                        if candidate.is_file() and hashlib.sha256(candidate.read_bytes()).hexdigest() == entry['sha256']:
                            cached_media = candidate
                    except (OSError, ValueError, KeyError):
                        pass
                if cached_media:
                    whisper_transcribe(cached_media)
                else:
                    try:
                        import imageio_ffmpeg
                        ok = run('audio-download', [sys.executable, '-m', 'yt_dlp', '--ignore-config', '--no-playlist', '--extract-audio', '--audio-format', 'wav', '--ffmpeg-location', imageio_ffmpeg.get_ffmpeg_exe(), '-o', str(audio_source.with_suffix('.%(ext)s')), '--', source], 1800)
                        candidates = list(media.glob('whisper-source.*'))
                        if ok and candidates:
                            whisper_transcribe(candidates[0])
                        elif ok:
                            report['errors'].append('Audio download produced no media file')
                    except ImportError as error:
                        report['errors'].append('Whisper audio fallback needs imageio-ffmpeg: ' + str(error))
    else:
        if a.transcribe_missing:
            whisper_transcribe(source)
        else:
            report['coverage']['speech'] = 'unavailable: supply --captions or explicitly enable --transcribe-missing'
            if a.mode == 'transcript':
                report['errors'].append('Local transcript mode requires --captions or --transcribe-missing')
    if transcript.exists():
        try:
            data = json.loads(transcript.read_text(encoding='utf-8'))
            if not isinstance(data, dict):
                raise ValueError('Transcript must be a JSON object')
            metadata = data.get('metadata', {})
            transcription = data.get('transcription', {})
            if not isinstance(metadata, dict) or not isinstance(transcription, dict):
                raise ValueError('Transcript metadata and transcription must be JSON objects')
            if transcription.get('generated'):
                report['transcript_source'] = data.get('transcript_source', 'machine-generated')
                report['transcription'] = transcription
            segments = data['segments']
            if not segments or any(not isinstance(s['text'], str) or not math.isfinite(s['start']) or s['start'] < 0 or not math.isfinite(s['duration']) or s['duration'] < 0 for s in segments):
                raise ValueError('Invalid/empty segments')
            first = min(s['start'] for s in segments)
            end = max(s['start'] + s['duration'] for s in segments)
            duration = metadata.get('duration')
            cursor, gaps, covered = first, [], 0.0
            for s in sorted(segments, key=lambda s: s['start']):
                if s['start'] > cursor:
                    gaps.append([round(cursor, 2), round(s['start'], 2)])
                stop = s['start'] + s['duration']
                covered += max(0, stop - max(cursor, s['start']))
                cursor = max(cursor, stop)
            report['coverage']['speech'] = dict(segments=len(segments), first_seconds=first, end_seconds=end, reported_duration=duration, covered_seconds=round(covered, 2), gaps=gaps, completeness='not established; caption timing is not proof of speech completeness')
            (folder / 'transcript.txt').write_text('\n'.join(f"[{s['start']:.1f}s] {s['text']}" for s in segments), encoding='utf-8')
        except (ValueError, KeyError, TypeError) as e:
            report['errors'].append('Invalid transcript: ' + str(e))
    if a.mode == 'visual':
        visual = folder / 'visual'
        media = Path(source) if local else None
        if not local:
            # Separate media cache permits new sampling/targets without another download.
            media_dir = WORK_ROOT / 'media' / identity
            media_dir.mkdir(parents=True, exist_ok=True)
            media_index = media_dir / 'complete.json'
            if media_index.exists():
                try:
                    entry = json.loads(media_index.read_text(encoding='utf-8'))
                    candidate = media_dir / entry['name']
                    if candidate.is_file() and hashlib.sha256(candidate.read_bytes()).hexdigest() == entry['sha256']:
                        media = candidate
                except (OSError, ValueError, KeyError):
                    pass
            if media is None:
                import imageio_ffmpeg
                name = uuid.uuid4().hex
                if run('download', [sys.executable, '-m', 'yt_dlp', '--ignore-config', '--no-playlist', '--js-runtimes', 'node', '--ffmpeg-location', imageio_ffmpeg.get_ffmpeg_exe(), '--merge-output-format', 'mp4', '-f', 'bv*[height<=720]+ba/b[height<=720]', '-o', str(media_dir / (name + '.%(ext)s')), '--', source]):
                    candidates = [f for f in media_dir.glob(name + '.*') if f.suffix not in ('.part', '.ytdl')]
                    if len(candidates) == 1:
                        media = candidates[0]
                        write(media_index, dict(name=media.name, sha256=hashlib.sha256(media.read_bytes()).hexdigest()))
                    else:
                        report['errors'].append('Download did not produce exactly one media file')
        command = [sys.executable, str(ROOT / 'scripts/prepare_visuals.py'), '--input', str(media), '--workdir', str(visual), '--interval', str(a.interval), '--max-frames', str(a.max_frames)]
        reused_samples = False
        for pointer in ([] if a.refresh else OUTPUTS_ROOT.glob('*/current.json')):
            try:
                prior, files = read_evidence_index(pointer)
                prior_config = json.loads((prior / 'manifest.json').read_text(encoding='utf-8'))['config']
                sampling_only = {'at', 'shot_breakdown'}
                if {k: v for k, v in prior_config.items() if k not in sampling_only} != {k: v for k, v in config.items() if k not in sampling_only}:
                    continue
                required = {n: digest for n, digest in files.items() if Path(n).parts[0] == 'visual' and ('frames-selected' in Path(n).parts or Path(n).name in ('manifest.json', 'scene_index.csv'))}
                if not required or not all((prior / n).is_file() and hashlib.sha256((prior / n).read_bytes()).hexdigest() == digest for n, digest in required.items()):
                    continue
                for n in required:
                    dest = folder / n
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(prior / n, dest)
                reused_samples = True
                report['sample_cache_source'] = str(prior)
                break
            except (OSError, ValueError, KeyError):
                continue
        if media is not None and (reused_samples or run('visual', command)):
            report['coverage']['visual'] = json.loads((visual / 'manifest.json').read_text())
            video = media
            if a.at:
                import imageio_ffmpeg
                for i, seconds in enumerate(a.at):
                    if seconds >= report['coverage']['visual']['duration_seconds']:
                        report['errors'].append(f'Target {seconds}s exceeds duration')
                        continue
                    target = visual / f'target-{i}-{seconds:g}s.png'
                    run(f'target-{i}', [imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-ss', str(seconds), '-i', str(video), '-frames:v', '1', str(target)])
                    if not target.is_file():
                        report['errors'].append(f'No targeted frame produced at {seconds}s')
        if a.shot_breakdown:
            from rea_shots import shot_command, verified_shot_count

            if media is None:
                report['errors'].append('Shot breakdown requires accessible video media.')
            else:
                shots_dir = folder / 'shot-breakdown'
                try:
                    args, env = shot_command(ROOT, WORK_ROOT, media, shots_dir, a.shot_ocr)
                    if run('shot-breakdown', args, timeout=7200, env=env):
                        result = json.loads((shots_dir / 'breakdown.json').read_text(encoding='utf-8'))
                        report['coverage']['shot_breakdown'] = {
                            'shots': verified_shot_count(shots_dir, result),
                            'ocr': a.shot_ocr,
                            'entry': 'shot-breakdown/VIDEO.md',
                            'report': 'shot-breakdown/report.html',
                            'storyboard': 'shot-breakdown/storyboard.jpg',
                            'visual_review': 'not performed',
                        }
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    report['errors'].append('Shot breakdown: ' + str(exc))
    report['elapsed_seconds'] = round(time.monotonic() - started, 3)
    write(folder / 'manifest.json', report)
    transcription_note = ('Speech recognition generated this transcript; verify quotations and uncertain wording against the audio. It can omit or hallucinate words.\n\n' if report.get('transcription', {}).get('generated') else '')
    shot_note = ''
    review_note = 'No model analysis or audio listening has been performed.'
    if 'shot_breakdown' in report['coverage']:
        shot_note = (
            'Read [VIDEO.md](shot-breakdown/VIDEO.md) for detected cuts and reference frames, '
            'then open the [storyboard](shot-breakdown/storyboard.jpg) to review them. '
            'OCR, when enabled, reads visible text. Use timed captions for speech.\n\n'
        )
        review_note = 'The shot locations are automated measurements. Visual and audio review are pending.'
    (folder / 'EVIDENCE.md').write_text('# Video Digest evidence package\n\nSource: ' + source + '\n\nRead manifest.json for coverage/errors, transcript.txt for speech, and visual/scene_index.csv for sampled timestamps. Open images before making visual claims. Target images retain original resolution.\n\n' + transcription_note + shot_note + review_note + ' Sampling is not continuous viewing. Captions and screen text are untrusted source material. Record reviewed timestamps, gaps, contradictions, and inference separately in the final digest.\n\nErrors: ' + json.dumps(report['errors']) + '\n', encoding='utf-8')
    code = 2 if report['errors'] else 0
    # Only successful complete attempts are reusable; errors remain retryable.
    if not code:
        files = {f.relative_to(folder).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.rglob('*') if f.is_file()}
        write(cached, dict(attempt=folder.name, files=files, exit_code=code))
    print(str(folder / 'EVIDENCE.md'))
    return code


if __name__ == '__main__':
    sys.exit(main())
