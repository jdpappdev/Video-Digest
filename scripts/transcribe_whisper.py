"""Optional OpenAI Whisper adapter. Model downloads require an explicit flag."""
import argparse
import importlib.metadata
import json
import math
import os
from pathlib import Path
import shutil
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--model', default='base')
    parser.add_argument('--language', default='auto')
    parser.add_argument('--model-dir', required=True, type=Path)
    parser.add_argument('--allow-model-download', action='store_true')
    args = parser.parse_args()
    if args.model not in {'tiny', 'tiny.en', 'base', 'base.en', 'small', 'small.en', 'medium', 'medium.en', 'large', 'large-v1', 'large-v2', 'large-v3', 'large-v3-turbo', 'turbo'}:
        parser.error('Unsupported Whisper model name.')
    if not args.input.is_file():
        parser.error('Audio input does not exist.')

    try:
        import imageio_ffmpeg
    except ImportError as error:
        raise SystemExit(
            'The bundled FFmpeg dependency is not installed in this Python environment. '
            'See README.md for the optional .venv-whisper setup.'
        ) from error
    try:
        import whisper
    except ImportError as error:
        raise SystemExit(
            'Whisper is not installed in this Python environment. '
            'See README.md for the optional .venv-whisper setup.'
        ) from error
    except OSError as error:
        if '4551' in str(error):
            raise SystemExit(
                'Windows Application Control blocked a PyTorch DLL (WinError 4551). '
                'Keep protection enabled and use an environment approved by your administrator.'
            ) from error
        raise

    # Whisper invokes `ffmpeg` by command name. Expose the isolated wheel's
    # binary to this process only; do not alter the machine-wide PATH.
    ffmpeg_alias_dir = args.model_dir.parent / 'whisper-bin'
    ffmpeg_alias_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg_alias = ffmpeg_alias_dir / 'ffmpeg.exe'
    bundled_ffmpeg = Path(imageio_ffmpeg.get_ffmpeg_exe())
    if not ffmpeg_alias.is_file() or ffmpeg_alias.stat().st_size != bundled_ffmpeg.stat().st_size:
        shutil.copy2(bundled_ffmpeg, ffmpeg_alias)
    os.environ['PATH'] = str(ffmpeg_alias_dir) + os.pathsep + os.environ.get('PATH', '')

    args.model_dir.mkdir(parents=True, exist_ok=True)
    checkpoint = args.model_dir / f'{args.model}.pt'
    if not checkpoint.is_file() and not args.allow_model_download:
        raise SystemExit(
            f'Whisper model {args.model!r} is not present at {checkpoint}. '
            'Review the model size, then rerun with '
            '--allow-whisper-model-download to download it explicitly.'
        )

    model_ref = str(checkpoint) if checkpoint.is_file() else args.model
    model = whisper.load_model(model_ref, download_root=str(args.model_dir))
    language = None if args.language.lower() == 'auto' else args.language
    result = model.transcribe(
        str(args.input), language=language, verbose=False,
        fp16=str(model.device).startswith('cuda'),
    )

    segments = []
    for item in result.get('segments', []):
        start, end = float(item['start']), float(item['end'])
        text = str(item.get('text', '')).strip()
        if not (math.isfinite(start) and math.isfinite(end) and start >= 0 and end >= start):
            raise SystemExit('Whisper returned invalid segment timestamps.')
        if text:
            segments.append({
                'start': round(start, 3),
                'duration': round(end - start, 3),
                'text': text,
            })
    if not segments:
        raise SystemExit('Whisper returned no transcript segments.')

    try:
        version = importlib.metadata.version('openai-whisper')
    except importlib.metadata.PackageNotFoundError:
        version = 'unknown'
    output = {
        'transcript_source': 'openai-whisper',
        'transcription': {
            'model': args.model,
            'package_version': version,
            'language': result.get('language'),
            'generated': True,
        },
        'metadata': {'language': result.get('language')},
        'segments': segments,
        'total_segments': len(segments),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + '.tmp')
    temporary.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(args.output)
    print(f"Whisper transcription complete: {len(segments)} segments; language={result.get('language') or 'unknown'}")


if __name__ == '__main__':
    sys.exit(main())
