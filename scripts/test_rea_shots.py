"""Regression coverage for the separate optional REA Video profile."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from rea_shots import FACE, OCR, shot_command, verified_shot_count


class ReaShotTests(unittest.TestCase):
    @patch('rea_shots.shutil.which', side_effect=lambda name: name)
    def test_ocr_asset_is_checked_only_for_the_ocr_profile(self, _which):
        root = Path.cwd()
        with (
            patch.dict(os.environ, {'VIDEO_DIGEST_REA_CLI': 'rea-video'}),
            patch('rea_shots.checked_model', side_effect=lambda path, expected: path.name == FACE[0]) as checked,
        ):
            command, _ = shot_command(root, root / 'work', root / 'video.mp4', root / 'shots', False)
            self.assertIn('--no-ocr', command)
            self.assertIn('--no-packaging', command)
            self.assertIn('--no-vlm', command)
            self.assertEqual(checked.call_count, 1)
            with self.assertRaisesRegex(ValueError, '--prepare-models --ocr'):
                shot_command(root, root / 'work', root / 'video.mp4', root / 'shots', True)

    @patch('rea_shots.shutil.which', side_effect=lambda name: name)
    @patch('rea_shots.checked_model', return_value=True)
    def test_ocr_uses_the_explicit_cached_english_model(self, _model, _which):
        root = Path.cwd()
        command, env = shot_command(root, root / 'work', root / 'video.mp4', root / 'shots', True)
        self.assertNotIn('--no-ocr', command)
        self.assertNotIn('--no-packaging', command)
        self.assertEqual(command[-2:], ['--ocr-lang', 'en'])
        self.assertEqual(Path(env['REA_OCR_REC_MODEL']).name, OCR[0])
        self.assertIn('--no-asr', command)

    def test_reference_frames_are_required_for_a_successful_package(self):
        with TemporaryDirectory() as scratch:
            folder = Path(scratch)
            (folder / 'shots').mkdir()
            for name in ('VIDEO.md', 'report.html', 'storyboard.jpg', 'shots/shot_001_first.jpg'):
                (folder / name).write_bytes(b'fixture')
            result = {'shots': [{'id': 'shot_001'}]}
            with self.assertRaisesRegex(ValueError, 'reference frames'):
                verified_shot_count(folder, result)
            (folder / 'shots/shot_001_last.jpg').write_bytes(b'fixture')
            self.assertEqual(verified_shot_count(folder, result), 1)


if __name__ == '__main__':
    unittest.main()
