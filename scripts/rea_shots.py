"""Optional REA Video shot collection and explicit model-cache preparation."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

FACE = (
    'face_detection_yunet_2023mar.onnx',
    'https://github.com/opencv/opencv_zoo/raw/f12e12798e8314f7c074a6656816c048dcc95b7a/models/face_detection_yunet/face_detection_yunet_2023mar.onnx',
    '8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4',
)
OCR = (
    'en_PP-OCRv4_rec_mobile.onnx',
    'https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv4/rec/en_PP-OCRv4_rec_mobile.onnx',
    'e8770c967605983d1570cdf5352041dfb68fa0c21664f49f47b155abd3e0e318',
)
PROFILE_VERSION = 1


def checked_model(path, expected):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected


def prepare_model(directory, asset):
    name, url, expected = asset
    path = directory / name
    if checked_model(path, expected):
        return path
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(prefix=f'.{name}.', suffix='.part', dir=directory, delete=False) as target:
        partial = Path(target.name)
    try:
        with urlopen(url, timeout=45) as source, partial.open('wb') as target:
            shutil.copyfileobj(source, target)
        if not checked_model(partial, expected):
            raise ValueError(f'Checksum mismatch for {name}')
        partial.replace(path)
        return path
    finally:
        partial.unlink(missing_ok=True)


def shot_command(root, work_root, media, output, ocr):
    override = os.environ.get('VIDEO_DIGEST_REA_CLI')
    native = Path('Scripts/rea-video.exe') if os.name == 'nt' else Path('bin/rea-video')
    installed = root / '.venv-rea' / native
    cli = shutil.which(override) if override else shutil.which(str(installed)) or shutil.which('rea-video')
    if not cli:
        raise ValueError('REA Video CLI unavailable. See docs/usage.md#optional-shot-breakdown.')
    if not all(shutil.which(tool) for tool in ('ffmpeg', 'ffprobe')):
        raise ValueError('REA Video requires ffmpeg and ffprobe on PATH.')
    folder = work_root / 'rea-video'
    models = folder / 'models'
    for name, _, expected in (FACE, OCR) if ocr else (FACE,):
        if not checked_model(models / name, expected):
            flag = ' --ocr' if ocr else ''
            raise ValueError(f'Missing or invalid {name}. Run python scripts/rea_shots.py --prepare-models{flag}.')
    env = os.environ.copy()
    env.update(REA_VIDEO_HOME=str(folder / 'prefs'), REA_VIDEO_MODELS=str(models), PYTHONUTF8='1')
    command = [
        str(Path(cli).resolve()), 'decompose', str(media), '-o', str(output), '--lang', 'en',
        '--no-vlm', '--no-stems', '--no-asr', '--no-speakers', '--no-moments',
    ]
    if ocr:
        env['REA_OCR_REC_MODEL'] = str(models / OCR[0])
        command.extend(('--ocr-lang', 'en'))
    else:
        command.extend(('--no-ocr', '--no-packaging'))
    return command, env


def verified_shot_count(folder, result):
    shots = result['shots']
    if not shots or any(not re.fullmatch(r'shot_\d+', shot['id']) for shot in shots):
        raise ValueError('Missing shots or invalid shot IDs.')
    files = [folder / name for name in ('VIDEO.md', 'report.html', 'storyboard.jpg')]
    for shot in shots:
        files.extend(folder / 'shots' / f"{shot['id']}_{end}.jpg" for end in ('first', 'last'))
    if any(not path.is_file() or path.stat().st_size == 0 for path in files):
        raise ValueError('Missing report, storyboard, or first/last reference frames.')
    return len(shots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-models', action='store_true', required=True,
                        help='Download and verify the local face model explicitly')
    parser.add_argument('--ocr', action='store_true', help='Also prepare the English OCR model')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    state_root = Path(os.environ.get('VIDEO_DIGEST_STATE_ROOT', root)).resolve()
    models = state_root / 'work' / 'rea-video' / 'models'
    try:
        for asset in (FACE, OCR) if args.ocr else (FACE,):
            print(f'Verified {prepare_model(models, asset)}')
    except (OSError, ValueError) as error:
        parser.exit(2, f'Could not prepare REA Video models: {error}\n')


if __name__ == '__main__':
    main()
