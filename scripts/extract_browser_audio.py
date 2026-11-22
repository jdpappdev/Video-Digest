"""Extract a local source's audio to mono 16 kHz PCM for browser transcription."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if not args.source.is_file():
        parser.error('Input media file does not exist.')
    try:
        import imageio_ffmpeg
    except ImportError as error:
        raise SystemExit('Install the project requirements first (imageio-ffmpeg).') from error

    args.output.parent.mkdir(parents=True, exist_ok=True)
    command = [imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-y', '-i', str(args.source),
               '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(args.output)]
    result = subprocess.run(command, check=False)
    if result.returncode or not args.output.is_file():
        raise SystemExit(f'FFmpeg audio extraction failed with exit code {result.returncode}.')
    print(f'Audio ready: {args.output} ({args.output.stat().st_size:,} bytes)')


if __name__ == '__main__':
    sys.exit(main())
