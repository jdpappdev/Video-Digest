"""Focused regressions; integration inputs stay in work/."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fetch_transcript import _parse_transcript_xml, extract_video_id, fetch_metadata_from_page

ROOT = Path(__file__).resolve().parents[1]


def isolated_state():
    temp = tempfile.TemporaryDirectory(prefix='video-digest-test-')
    state = Path(temp.name)
    fixtures = state / 'fixtures'
    fixtures.mkdir()
    env = os.environ.copy()
    env['VIDEO_DIGEST_STATE_ROOT'] = str(state)
    return temp, state, fixtures, env


class RegressionTests(unittest.TestCase):
    def test_youtube_video_id_formats(self):
        video_id = 'J5n2aS37rpE'
        for source in (
            video_id,
            f'www.youtube.com/watch?t=12&v={video_id}',
            f'https://m.youtube.com/watch?v={video_id}#t=30',
            f'https://youtu.be/{video_id}?si=share',
            f'https://www.youtube.com/v/{video_id}',
            f'https://www.youtube.com/embed/{video_id}',
            f'https://www.youtube-nocookie.com/embed/{video_id}',
            f'https://www.youtube.com/shorts/{video_id}?si=share',
            f'https://www.youtube.com/live/{video_id}?si=share',
        ):
            with self.subTest(source=source):
                self.assertEqual(extract_video_id(source), video_id)

        for source in (
            f'https://example.com/watch?v={video_id}',
            f'https://www.youtube.com.example.com/shorts/{video_id}',
            f'https://www.youtube.com/watch?v={video_id}x',
            f'https://www.youtube.com/shorts/{video_id}x',
            f'https://www.youtube.com/shorts/{video_id}/extra',
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                extract_video_id(source)

    def test_youtube_share_links_reuse_caption_evidence(self):
        temp, _, fixtures, env = isolated_state()
        self.addCleanup(temp.cleanup)
        captions = fixtures / 'captions.json'
        captions.write_text(json.dumps({
            'segments': [{'start': 0, 'duration': 1, 'text': 'supplied captions'}],
        }), encoding='utf-8')
        video_id = 'J5n2aS37rpE'
        command = [sys.executable, str(ROOT / 'scripts/digest.py'), '--captions', str(captions)]
        first = subprocess.run(command + [f'https://www.youtube.com/shorts/{video_id}'],
                               capture_output=True, text=True, check=True, env=env)
        evidence = Path(first.stdout.strip())
        manifest = json.loads((evidence.parent / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['source'], f'https://www.youtube.com/watch?v={video_id}')
        second = subprocess.run(command + [f'https://www.youtube.com/live/{video_id}'],
                                capture_output=True, text=True, check=True, env=env)
        self.assertEqual(second.stdout.strip(), f'Cache hit: {evidence}')

    def test_nested_and_legacy_captions(self):
        for xml in ('<timedtext><body><p t="1000" d="2000"><s>café </s><s>世界</s></p></body></timedtext>',
                    '<transcript><text start="1" dur="2">café <b>世界</b></text></transcript>'):
            self.assertEqual(_parse_transcript_xml(xml), [dict(start=1.0, duration=2.0, text='café 世界')])

    def test_date(self):
        self.assertEqual(fetch_metadata_from_page('"uploadDate":"2026-01-02T12:00:00Z"')['upload_date'], '20260102')
        self.assertIsNone(fetch_metadata_from_page('"uploadDate":"unknown"')['upload_date'])

    def test_unicode_cache_and_corruption(self):
        temp, state, fixtures, env = isolated_state()
        try:
            source = fixtures / 'source.mp4'
            source.write_bytes(b'identity only; transcript mode never decodes video')
            captions = fixtures / 'captions.json'
            captions.write_text(json.dumps(dict(segments=[dict(start=1, duration=2, text='café 世界')]), ensure_ascii=False), encoding='utf-8')
            cmd = [sys.executable, str(ROOT / 'scripts/digest.py'), str(source), '--captions', str(captions)]
            first = subprocess.run(cmd + ['--refresh'], capture_output=True, text=True, check=True, env=env)
            entry = Path(first.stdout.strip())
            self.assertIn('café 世界', (entry.parent / 'transcript.txt').read_text(encoding='utf-8'))
            second = subprocess.run(cmd, capture_output=True, text=True, check=True, env=env)
            self.assertIn('Cache hit:', second.stdout)
            (entry.parent / 'transcript.txt').write_text('corrupted', encoding='utf-8')
            third = subprocess.run(cmd, capture_output=True, text=True, check=True, env=env)
            self.assertNotIn('Cache hit:', third.stdout)
            self.assertNotEqual(first.stdout, third.stdout)
            self.assertTrue(entry.is_relative_to(state))
        finally:
            temp.cleanup()

    def test_invalid_source(self):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/digest.py'), 'missing.mp4'], capture_output=True)
        self.assertEqual(r.returncode, 2)

    def test_invalid_cache_index_rebuilds_evidence(self):
        temp, _, fixtures, env = isolated_state()
        self.addCleanup(temp.cleanup)
        source = fixtures / 'source.mp4'
        source.write_bytes(b'identity only; transcript mode never decodes video')
        captions = fixtures / 'captions.json'
        captions.write_text(json.dumps({
            'segments': [{'start': 0, 'duration': 1, 'text': 'supplied captions'}],
        }), encoding='utf-8')
        command = [sys.executable, str(ROOT / 'scripts/digest.py'), str(source), '--captions', str(captions)]
        first = subprocess.run(command, capture_output=True, text=True, check=True, env=env)
        original = Path(first.stdout.strip())
        pointer = original.parent.parent / 'current.json'
        valid = json.loads(pointer.read_text(encoding='utf-8'))
        for invalid in (
            [],
            {**valid, 'attempt': 123},
            {**valid, 'files': ['EVIDENCE.md']},
            {**valid, 'exit_code': '0'},
        ):
            with self.subTest(invalid=invalid):
                pointer.write_text(json.dumps(invalid), encoding='utf-8')
                result = subprocess.run(command, capture_output=True, text=True, env=env)
                self.assertEqual(result.returncode, 0, result.stderr)
                rebuilt = Path(result.stdout.strip())
                self.assertTrue(rebuilt.is_file())
                self.assertNotEqual(rebuilt, original)
                self.assertTrue(original.is_file())
                self.assertEqual(json.loads(pointer.read_text(encoding='utf-8'))['attempt'], rebuilt.parent.name)
                reused = subprocess.run(command, capture_output=True, text=True, check=True, env=env)
                self.assertEqual(reused.stdout.strip(), f'Cache hit: {rebuilt}')

    def test_malformed_caption_objects_leave_diagnostic_evidence(self):
        temp, state, fixtures, env = isolated_state()
        self.addCleanup(temp.cleanup)
        source = fixtures / 'source.mp4'
        source.write_bytes(b'identity only; transcript mode never decodes video')
        captions = fixtures / 'captions.json'
        segment = {'start': 0, 'duration': 1, 'text': 'valid segment'}
        cases = (
            ([], 'Transcript must be a JSON object'),
            ({'segments': [segment], 'metadata': []}, 'metadata and transcription must be JSON objects'),
            ({'segments': [segment], 'transcription': None}, 'metadata and transcription must be JSON objects'),
        )
        for payload, message in cases:
            with self.subTest(payload=payload):
                captions.write_text(json.dumps(payload), encoding='utf-8')
                result = subprocess.run([
                    sys.executable, str(ROOT / 'scripts/digest.py'), str(source),
                    '--captions', str(captions),
                ], capture_output=True, text=True, env=env)

                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn('Traceback', result.stderr)
                evidence = Path(result.stdout.strip())
                self.assertTrue(evidence.is_file())
                manifest = json.loads((evidence.parent / 'manifest.json').read_text(encoding='utf-8'))
                self.assertIn(message, manifest['errors'][0])
                self.assertFalse((evidence.parent / 'transcript.txt').exists())
                self.assertFalse((evidence.parent.parent / 'current.json').exists())

    def test_generated_caption_provenance(self):
        temp, state, fixtures, env = isolated_state()
        try:
            source = fixtures / 'generated-source.mp4'
            captions = fixtures / 'generated-captions.json'
            source.write_bytes(b'identity only; generated provenance fixture')
            captions.write_text(json.dumps({
            'transcript_source': 'transformers.js-whisper-browser',
            'transcription': {'model': 'Xenova/whisper-tiny.en', 'generated': True},
            'segments': [{'start': 0.1, 'duration': 0.7, 'text': 'generated words'}],
            }), encoding='utf-8')
            result = subprocess.run([
                sys.executable, str(ROOT / 'scripts/digest.py'), str(source),
                '--captions', str(captions), '--refresh',
            ], capture_output=True, text=True, check=True, env=env)
            entry = Path(result.stdout.strip()).parent
            manifest = json.loads((entry / 'manifest.json').read_text(encoding='utf-8'))
            evidence = (entry / 'EVIDENCE.md').read_text(encoding='utf-8')
            self.assertEqual(manifest['transcript_source'], 'transformers.js-whisper-browser')
            self.assertTrue(manifest['transcription']['generated'])
            self.assertIn('Speech recognition generated this transcript', evidence)
            self.assertTrue(entry.is_relative_to(state))
        finally:
            temp.cleanup()


if __name__ == '__main__':
    unittest.main()
