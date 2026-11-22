"""Native Windows visual preparation, adapted from codex-watch-video-skill.

MIT; see WATCH-LICENSE.txt. Does not transcribe audio or call a model.
"""
import argparse
import csv
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--input', type=Path)
    src.add_argument('--url')
    p.add_argument('--workdir', required=True, type=Path)
    p.add_argument('--threshold', type=float, default=0.30)
    p.add_argument('--interval', type=float, default=30)
    p.add_argument('--max-frames', type=int, default=24)
    p.add_argument('--max-candidates', type=int, default=600)
    a = p.parse_args()
    if not 0 <= a.threshold <= 1 or not math.isfinite(a.interval) or a.interval <= 0 or a.max_frames < 2 or a.max_candidates < a.max_frames:
        p.error('Use threshold 0..1, positive interval, and 2 <= max-frames <= max-candidates.')
    if a.input and not a.input.is_file():
        p.error('Input file does not exist.')
    if a.workdir.exists() and any(a.workdir.iterdir()):
        p.error('Use a fresh empty workdir; existing artifacts are never overwritten.')
    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    a.workdir.mkdir(parents=True, exist_ok=True)
    video = a.input.resolve() if a.input else None
    if a.url:
        if not a.url.startswith(('https://', 'http://')):
            p.error('URL must use HTTP or HTTPS.')
        result = run([sys.executable, '-m', 'yt_dlp', '--ignore-config', '--no-playlist',
                      '-f', 'best[height<=720][ext=mp4]/best[height<=720]',
                      '-o', str(a.workdir / 'video.%(ext)s'), '--', a.url])
        (a.workdir / 'download.log').write_text(result.stderr, encoding='utf-8')
        if result.returncode:
            raise SystemExit('Download failed; inspect local download.log. Use an authorized local video if needed.')
        files = list(a.workdir.glob('video.*'))
        if len(files) != 1:
            raise SystemExit('Expected one downloaded video.')
        video = files[0].resolve()
    probe = run([ffmpeg, '-hide_banner', '-i', str(video)])
    match = re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)', probe.stderr)
    if not match:
        raise SystemExit('Cannot determine duration; media may be unreadable.')
    h, m, s = map(float, match.groups())
    duration = h * 3600 + m * 60 + s
    frames = a.workdir / 'frames'
    selected = a.workdir / 'frames-selected'
    frames.mkdir()
    selected.mkdir()
    # Include opening plus changes and a maximum gap; showinfo follows select.
    filt = f"select='eq(n,0)+gt(scene,{a.threshold})+gte(t-prev_selected_t,{a.interval})',scale='min(1280,iw)':-2,showinfo"
    result = run([ffmpeg, '-hide_banner', '-nostdin', '-i', str(video), '-vf', filt,
                  '-fps_mode', 'vfr', '-frames:v', str(a.max_candidates), str(frames / 'frame_%06d.png')])
    (a.workdir / 'scenes.log').write_text(result.stderr, encoding='utf-8')
    if result.returncode:
        raise SystemExit('Frame extraction failed; inspect scenes.log.')
    files = sorted(frames.glob('frame_*.png'))
    times = [float(x) for x in re.findall(r'\bpts_time:([0-9.eE+-]+)', result.stderr)]
    if not files or len(times) < len(files):
        raise SystemExit('Missing frames or timestamps; do not infer alignment.')
    rows = list(zip(files, times[:len(files)]))
    # Explicit ending sample; upstream scene-only sampling can miss the ending.
    end = max(0, duration - min(0.5, duration / 2))
    ending = frames / 'ending.png'
    r = run([ffmpeg, '-hide_banner', '-nostdin', '-ss', str(end), '-i', str(video),
             '-vf', "scale='min(1280,iw)':-2,showinfo", '-frames:v', '1', str(ending)])
    if r.returncode == 0 and ending.exists():
        pts = re.search(r'\bpts_time:([0-9.eE+-]+)', r.stderr)
        if pts:
            rows.append((ending, end + float(pts.group(1))))
    rows.sort(key=lambda row: row[1])
    indices = range(len(rows)) if len(rows) <= a.max_frames else sorted({round(i * (len(rows)-1)/(a.max_frames-1)) for i in range(a.max_frames)})
    index = []
    for number, i in enumerate(indices, 1):
        source, seconds = rows[i]
        name = f'frame_{number:06d}.png'
        shutil.copy2(source, selected / name)
        index.append({'frame': name, 'seconds': round(seconds, 3)})
    with (a.workdir / 'scene_index.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['frame', 'seconds'])
        writer.writeheader()
        writer.writerows(index)
    manifest = {'duration_seconds': duration, 'candidate_count': len(files), 'selected_count': len(index),
                'candidate_cap_reached': len(files) >= a.max_candidates, 'ending_sample': ending.exists(),
                'threshold': a.threshold, 'interval': a.interval, 'transcript': 'separate; use fetch_transcript.py or supplied timed captions',
                'visual_review': 'not performed by this script'}
    (a.workdir / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(manifest))


if __name__ == '__main__':
    main()
